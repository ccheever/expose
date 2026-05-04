# D6 Unattended Completion Audit - 2026-05-03

**Status:** Blocked; D6 not achieved
**Author:** Charlie Cheever / Codex
**Date:** 2026-05-03
**Related:** `docs/d6-on-device-shell-demo.md`, `docs/nothing-rootfs-target-decision.md`, `docs/nothing-phone-usb-host-static-findings.md`, `docs/nothing-phone-4a-pro-display-path-decision.md`, `docs/pixel-usb-host-static-findings.md`, `docs/pixel-display-path-decision.md`, LLP 0120, LLP 0126, LLP 0130

This audit records the end state of the unattended D6 attempt requested on
2026-05-03. It is intentionally stricter than the probe logs: proxy progress
such as root hubs, committed DRM state, or staged rootfs bundles is counted
only when it covers a D6 requirement directly.

## Objective Restatement

Achieve D6 on both a Nothing Phone (4a) Pro and Pixel 10 Pro XL while the
operator is absent. The unattended constraint means no request for the
operator to:

- move a phone between the host cable and powered hub;
- press keys on a physical keyboard;
- read or confirm the phone screen;
- connect a keyboard, hub, cable, KVM, or USB switching rig.

For each phone, D6 requires the demo contract in
`docs/d6-on-device-shell-demo.md`: Expose-built kernel, Expose-owned PID 1
with no stock `/init` handoff, repeatable boot path, visible built-in-display
text, physical USB-C keyboard characters in an on-screen shell, rootfs file
write, persistence across reboot and physical power cycle, recovery docs, and
recorded evidence/control transition through the USB-host keyboard phase.

## Prompt-To-Artifact Checklist

| Requirement | Nothing evidence | Pixel evidence | Audit result |
| --- | --- | --- | --- |
| Work unattended, with no operator screen read, keypress, or cable movement | Current Clear and silver stock health can be checked by serial-pinned ADB. Unattended no-hub probes are allowed by LLP 0130 only when they do not require hub movement or keyboard proof. | Current Pixel stock health can be checked by serial-pinned ADB. Corrected probe 013 ran and recovered without operator action. | Partial. Health checks and no-hub probes are unattended; the remaining keyboard/display proof is not. |
| Expose-built kernel active | Multiple Nothing temporary boot artifacts exist and run under Expose stage0. | Pixel D3/D4/013 artifacts run under Expose stage0. | Partial. Existing artifacts prove this for specific runs, but no final D6 image is locked for both phones. |
| Expose-owned PID 1; no stock `/init` handoff during demo | No-handoff Stage0 payloads exist in the Nothing D1/D3/D4 lanes. | Pixel no-handoff D3/D4 payloads exist and corrected 013 used the direct role-write stage0 path. | Partial. This is demonstrated in probe lanes, not in a completed D6 shell demo. |
| Repeatable boot path from stock baseline | Nothing temporary boot and recovery flows are proven on Clear/silver. | Pixel temporary boot plus recovery-watch stock restore are proven; corrected 013 returned to stock. | Partial. Repeatable probe boot exists; D6 reproduction doc is still a stub until a winning lane is locked. |
| Visible built-in display text | Nothing RM69260 commits latch but remain not D3-visible: `num_bl_frames=0`, VSYNC/fps/frame accounting stay dead; see `docs/nothing-phone-4a-pro-display-path-decision.md`. | Pixel has an attended human-observed D3 visible DRM/KMS path; see `docs/pixel-display-path-decision.md`. | Missing for unattended D6. Nothing display is not proven visible; Pixel visibility was attended and not tied to completed keyboard/rootfs proof. |
| Physical USB-C keyboard produces characters in on-screen shell | Nothing Clear run 194 proves powered-hub HID/input enumeration after manual cable switch; 195 captures evdev key events; 196 triggers a stage0 action; 198 proves one-line shell semantics. All require manual switch and physical typing. | Pixel stock Android hub topology is proven, and stage0 direct role-write 013 creates xHCI/root hubs. Under the current build-machine cable, USB devices stay root hubs only and HID is empty. | Missing. Nothing keyboard proof is attended-only; Pixel lacks a downstream keyboard in current unattended topology. |
| File written from shell to on-device rootfs | Nothing metadata target selected and non-destructive rootfs bundle staged; metadata writes under `/expose-metadata/aconfig/` are proven by D4 evidence. Charlie sign-off for D6 destructive metadata write is still unchecked. | Pixel has no D6 rootfs target decision or shell write proof. | Missing. Nothing has staging and target decision, not approved D6 shell write; Pixel lacks rootfs write proof. |
| File survives reboot and physical power cycle | Nothing metadata persistence is proven for evidence files across reboot to stock Android; D6 rootfs marker across power cycle is not run. | No Pixel D6 rootfs marker persistence proof. | Missing. |
| Evidence/control transition through USB-host keyboard phase | Nothing same-boot Mac HID control works before host transition, and powered-hub keyboard works after manual switch, but the transition itself is attended and loses the Mac control cable. | Pixel corrected 013 records pre/post durable root-hub state but has no downstream HID device. | Missing. No unattended transition has both control/evidence and physical keyboard proof. |
| Recovery / repro docs complete | `docs/d6-on-device-shell-demo.md` is a stub. Nothing rootfs target/recovery decision is drafted. Pixel and Nothing static findings record many lane states. | Pixel recovery docs and static findings are updated; D6 demo recipe is not complete. | Missing. |

## Current Device State

At the end of this audit, all attached devices were back in stock Android:

```text
Clear Nothing 00339362A001843:
sys.boot_completed=1
fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
slot=_a

Silver Nothing 00339362A000940:
sys.boot_completed=1
fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
slot=_a

Pixel 58160DLCQ001ZL:
sys.boot_completed=1
fingerprint=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
slot=_b
```

The repo was clean on `main` at `532cc28` (`Advance unattended D6 prep`) when
this audit started.

Post-audit continuation note: Clear `124`
(`bootimg-d6-clear-drm-rm69260-postkickoff-kmsg-hid-124`,
`boot.img sha256=0c2b2dfe3d030a878335134c3356e4e9461a7acd022bd41eb289ace4ed3b12c9`)
was built to instrument the `dsi_conn_post_kickoff` blocker. Two temporary
Clear runs on 2026-05-03 were survivable and recovered to stock Android on slot
`_a`, but they produced no display/payload evidence: the Stage0 HID device
enumerated, macOS output reports failed with `0xe00002c2`, no input reports
arrived, and post-reboot Android did not retain pmsg/logcat-last data. This
does not change the audit result; D6 remains blocked on visible scanout,
unattended keyboard topology, and rootfs proof.

Post-audit continuation note 2: Clear ACM `125`
(`bootimg-d6-clear-drm-rm69260-postkickoff-kmsg-acm-125`,
`boot.img sha256=21b5bdcfcd483eac6bb156b503d281581e472505718994813813c56251460029`)
reran the same postkickoff payload over CDC ACM and supersedes `124` for
display classification. Evidence
`/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T120139Z-d6-clear-drm-rm69260-postkickoff-kmsg-acm-125-orchestrator/`
captured 118737 serial bytes, completed `/expose-rc` with zero failures, sent
`status` and `reboot`, and returned Clear to stock Android on slot `_a`. The
foreground target atomic request returned ok and latched connector `62`, CRTC
`164`, plane `86`, `ACTIVE=1`, fb `192`, and full `1260x2800` geometry, but
scanout did not start: `num_bl_frames=0`, `VSYNC=0`, FPS/frame count zero,
trace had vblank hits but no `frame_done` or `retire`, RM engines were off by
the post15 sample, and kmsg showed `dsi_display_set_mode` at `fps=144` followed
by DFPS/mode failures ending in `dsi_conn_post_kickoff ... rc=-22` and
`sde_kms_complete_commit ... Connector Post kickoff failed rc=-22`. This
narrows the Nothing display blocker but still does not satisfy D6 visible
display.

Post-audit continuation note 3: Clear ACM mode-isolation probes `126` and
`127` completed without operator action and returned Clear to stock Android.
`126` (`bootimg-d6-clear-drm-rm69260-mode120-firstframe-acm-126`,
`boot.img sha256=9db1f4224cb2d83618bf47fac9bf93e9725b890934e97267f498279b8f9166e3`)
shows that first-frame 120 Hz avoids the `125` DFPS/postkickoff `rc=-22` path:
the target atomic request returned ok, no `dsi_conn_post_kickoff` or
`sde_kms_complete_commit` error hit appeared, and RM `CTRL_ENGINE` /
`VIDEO_ENGINE` plus Cesta `dsi0` stayed on through post15/posthold. It still
did not produce visible-display evidence: `num_bl_frames=0`, `VSYNC=0`,
measured FPS and frame count stayed zero, and there were no `frame_done` or
`retire` trace hits. `127`
(`bootimg-d6-clear-drm-rm69260-mode144-firstframe-acm-127`,
`boot.img sha256=72612250bee27b04e78692724bf39892e6f644a6d95bc46c328f89b3908afc8e`)
hit `dsi_display_prepare ... DMS not supported on first frame` and left RM
engines off. These probes narrow Nothing display work to the missing frame
start/done side effect in the 120 Hz first-frame branch; they do not change
the D6 audit result.

Post-audit continuation note 4: Clear ACM refresh-command probes `128` and
`129` also completed unattended and returned Clear to stock Android. `128`
(`bootimg-d6-clear-drm-rm69260-mode120-refresh-after-commit-acm-128`,
`boot.img sha256=0b8ff1bf6ceb73b93d101b74e074ecba9b3236e1c3643f507d46eb2ff3d1c0eb`)
proved the RC-level refresh-command placement was too late: its `tx120` write
ran after `drm-target-smoke` closed the foreground DRM fd, with RM engines and
Cesta `dsi0` already off. `129`
(`bootimg-d6-clear-drm-rm69260-mode120-refresh-during-hold-acm-129`,
`boot.img sha256=25dde925cc7052f795c7cb5ba42689031c01757732bffce0faf217edd390ced1`)
added an internal `stock-mode120-firstframe-refresh120-real-compact` target
option and sent the stock `15010040000002fe00150100000000023701` refresh
command while the first-frame 120 foreground fd was live. The live write
succeeded (`last_cmd_tx_sts:0x1`, command-DMA success with nonzero line
values) and RM/Cesta stayed on, but scanout still did not start:
`num_bl_frames=0`, `VSYNC=0`, frame count returned to zero by post3, and
there were no `frame_done`, `retire`, or `vsync` trace hits. These runs close
the stock 120 Hz refresh command as accepted-but-insufficient and do not change
the D6 result.

Post-audit continuation note 5: Clear ACM trace-wide probes `130` and `131`
also completed unattended and returned Clear to stock Android. `130`
(`bootimg-d6-clear-drm-rm69260-mode120-trace-wide-acm-130`,
`boot.img sha256=8a46de4721f42dc46b3ec538bc24f5b76ca9c01b0ad0803aede12d86f78c1a1d`)
is only a timing-negative: without the 4 second card0 settle delay used by the
successful first-frame payloads, `drm-target-smoke` failed at `atomic_cap` with
`errno=25`. `131`
(`bootimg-d6-clear-drm-rm69260-mode120-trace-wide-acm-131`,
`boot.img sha256=37d80dec0fa711146d0c35c9ee0bef044582dd7dd24779656caef913695936e6`)
restored that delay and completed with `payload_done ... failures=0`. It
confirmed that the first-frame 120 branch reaches the late SDE/DSI path:
`compact=r=ok,st=atomic_foreground`, connector `62`, CRTC `164`, plane `86`,
`fb=71`, full `1260x2800` geometry, RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`
by post3/post15/posthold, Cesta `dsi0 en:1`, SDE commit/kickoff, DSI kickoff,
CRTC frame-event work, fence signal, repeated video vblank IRQ/callbacks, DSI
command-DMA wait, and DSI ISR. It still did not produce visible-display
evidence: `num_bl_frames=0`, userspace `VSYNC=0`, measured FPS/frame count
returned to zero, exact `frame_done`, `framedone`, `retire`, `signal_frame`,
and `vsync` trace terms were absent, and `_sde_encoder_wait_timeout` appeared.
This closes broad trace widening on the live first-frame 120 path and does not
change the D6 result.

Post-audit continuation note 6: Clear ACM live vid-on probes `132` and `133`
completed unattended and returned Clear to stock Android. `132`
(`bootimg-d6-clear-drm-rm69260-mode120-vidon-during-hold-acm-132`,
`boot.img sha256=09fec06454b7aa4cd023094fb9046dd5fdc44911fc82a14771c0ebeac3eae367`)
moved the DT-extracted 48-packet RM69260 vid-on sequence into the live
first-frame 120 foreground window; all writes succeeded, DSI-1 reported
enabled, command-DMA success used nonzero line fields, and CRTC retire time
became nonzero. `133`
(`bootimg-d6-clear-drm-rm69260-mode120-vidon-brightness-during-hold-acm-133`,
`boot.img sha256=5f34bdbc8808e162de5688f409fb8ba48fea8e411be930d861141795b9ff27bc`)
then sent the full DCS brightness packet after vid-on while the fd/fb were
still live; tx status and command-DMA also succeeded. Neither produced D6
visible display evidence: `actual_brightness=0`, `num_bl_frames=0`, userspace
`VSYNC=0`, measured frame count returned to zero, and trace still lacked
`frame_done`, `framedone`, `retire`, or `vsync` hits. This closes live
vid-on/full-brightness replay as accepted-but-insufficient and does not change
the audit result.

Post-audit continuation note 7: Clear ACM stock PowerOn fence-offset probe
`134` completed unattended and returned Clear to stock Android. The image
(`bootimg-d6-clear-drm-rm69260-mode120-fence-offsets-acm-134`,
`boot.img sha256=a9200ab26699b52ef8e024606c63f5a64717f6cc26464a23890df8de8ab66350`)
tested the static stock SDM `DRMAtomicReq::Perform(0x32, display_id,
sync_points)` path by adding a 136-byte source-shaped SyncPoints payload to
CRTC `output_fence_offset` on the live first-frame 120 foreground request.
The properties were present and the `TEST_ONLY` request still passed, but the
real foreground atomic failed with `EINVAL`; connector/plane state then stayed
released, RM engines were off, Cesta `dsi0` was disabled, `num_bl_frames=0`,
`VSYNC=0`, `RETIRE_FRAME_TIME=0`, measured frame count stayed zero, and trace
had no vblank, DSI ISR, command-wait, frame-done, or retire hits. This closes
the minimal `output_fence_offset`/SyncPoints replay as invalid for the real
foreground commit and does not change the audit result.

Post-audit continuation note 8: Clear ACM stock HWEvents/vblank probes `135`
and `136` completed the next source-informed display branch. `135`
(`bootimg-d6-clear-drm-rm69260-mode120-hwevents-acm-135`,
`boot.img sha256=bc439bde3d8d151c7248d0a21053c84a609a9b2a11c28944e8f877973b6f8d1c`)
proved the registrations and vblank queue path but is partial because its
40 second control window killed the payload at post15. `136`
(`bootimg-d6-clear-drm-rm69260-mode120-hwevents-longctl-acm-136`,
`boot.img sha256=3c9e1d06a6df32b1c54a01ebe1e0f8021642e85324946468d6a24fde737548d0`)
completed with a 120 second control window, intentionally returned to
bootloader fastboot, and was manually rebooted to stock Android on slot `_a`.
The base MSM event set registered `6/7`, all five stock HWEvent candidates
registered, the foreground first-frame 120 atomic returned ok, and explicit
wait-vblank calls delivered generic `DRM_EVENT_VBLANK` records at post15 and
posthold. This moved CRTC-side evidence: userspace `VSYNC` became nonzero and
`RETIRE_FRAME_TIME=6043821663`. It did not produce visible display evidence:
`AVR_STATUS=-61`, measured FPS stayed `0.0`, `frame_count:0`, `num_bl_frames=0`,
and there was no physical text. This closes stock HWEvents/wait-vblank as
accepted-but-insufficient and does not change the D6 result.

Post-audit continuation note 9: static SDM `DisplayEventIntfImpl::EnablePPEvent`
decode corrected the event naming from the previous HWEvents note: SDM
`FrameDone` is event `0x08000011`, while `0x80000013` is COPR/status. The
`stock-mode120-firstframe-sdm-events-real-compact` target registers `opr`,
`misr`, `backlight`, `frame_done`, `art_done`, and `copr_status` around the
known first-frame 120 foreground anchor. `137`
(`bootimg-d6-clear-drm-rm69260-mode120-sdm-events-longctl-acm-137`,
`boot.img sha256=49a54d375bf97955c81439745d282fad0f480f3a1bd3f8b4c8a39795299de1d4`)
and delayed-dispatch `138`
(`bootimg-d6-clear-drm-rm69260-mode120-sdm-events-delay-acm-138`,
`boot.img sha256=6b32d8ef8761aeb077b22cda6a200f17aa8312e2a721f507057e6edca7047b9c`)
booted safely but were not display-classifiable because ACM evidence failed.
The no-write wrapper fix plus durable metadata RC made the branch classifiable.
`139`
(`bootimg-d6-clear-drm-rm69260-mode120-sdm-events-durable-acm-139`,
`boot.img sha256=f9b7e0da3c110ef65e50dc48bcf9bebc173a835777383b693db3d058372ffb77`)
proved durable metadata capture but is invalid as display evidence because it
omitted the source-kernel/MSM-DRM module closure and `/dev/dri/card0` was
absent. `140`
(`bootimg-d6-clear-drm-rm69260-mode120-sdm-events-durable-acm-140`,
`boot.img sha256=030faaa527d5a237a4e32b8ddfdcf31a07297e27db1fb3727c78b4545f3eeb2c`)
restored the source-kernel path and RM69260 `msm_drm.ko dsi_display0=...` load;
evidence is
`20260503T165542Z-d6-clear-drm-rm69260-mode120-sdm-events-durable-acm-140-nowrap-orchestrator`.
The foreground atomic returned ok, base MSM events registered `6/7`, all six
SDM DisplayEvent candidates registered including `frame_done`, and generic
wait-vblank records arrived. It still did not satisfy display: durable evidence
shows `num_bl_frames=0`, `fps: 0.0 frame_count:0`, no
`frame_done`/`retire`/`vsync` trace hits, and no on-device text proof. This
closes SDM DisplayEvent/FrameDone as accepted-but-insufficient and does not
change the D6 result.

Post-audit continuation note 10: static `libsdmdal.so` decode identified
`HWDeviceDRM::DisplayEarlyWakeUp()` as the next source-named Nothing display
side effect. It issues private msm_drm ioctl `0x40106485` with a 16-byte
request that points to `{enable=1, display_id}`; adjacent DAL paths indicate
the display id is the active CRTC id, so the staged target uses CRTC `164`.
The new `stock-mode120-firstframe-early-wakeup-real-compact` option and
`expose-drm-rm69260-mode120-early-wakeup-target.rc` persist
`/metadata/aconfig/expose-clear-d3-early-wakeup-*` evidence. This is staged
for classification only and does not change the D6 result until a source-kernel
Clear run produces evidence.

Post-audit continuation note 11: the first source-kernel DisplayEarlyWakeUp
Clear run, `bootimg-d6-clear-drm-rm69260-mode120-early-wakeup-durable-acm-141`
(`boot.img sha256=94e5e60135e4e65ede72c86fbfa7d0c0f9c147309469747ddab71120a07de9bb`),
is invalid as display evidence. Durable metadata survived and shows the payload
ran to `phase=done`, but the target failed at `step=open` with `errno=2` after
the 8-second resource wait, so `/dev/dri/card0` was absent and the early-wakeup
ioctl was never issued. The target RC now waits durably up to 60 seconds for
`card0` and uses a 60-second target resource wait before the next classification
run. This does not change the D6 result.

Post-audit continuation note 12: the hardened source-kernel DisplayEarlyWakeUp
rerun, `bootimg-d6-clear-drm-rm69260-mode120-early-wakeup-waitcard0-acm-142`
(`boot.img sha256=b48ba9ee9e073dfaa9faf0b8c8568b677e316fa3a2fa5dca3fdfc54fddb5fc96`),
is classifiable and accepted-but-insufficient. Evidence is
`20260503T174812Z-d6-clear-drm-rm69260-mode120-early-wakeup-waitcard0-acm-142-nowrap-orchestrator`
and post-Android durable pull
`20260503T180050Z-post-d6-clear-drm-rm69260-mode120-early-wakeup-waitcard0-acm-142`.
The durable `card0` wait found `/dev/dri/card0`, the private
`0x40106485` ioctl returned success for display/CRTC `164`, and the foreground
first-frame 120 atomic returned ok on connector `62`, CRTC `164`, plane `86`,
AB24 `fb=71`. Retained evidence still shows `num_bl_frames=0`, `VSYNC=0`,
`fps: 0.0 frame_count:0`, command-DMA frame fields `0000`, no
`frame_done`/`retire`/`vsync` trace hits, and no on-device text proof. This
closes DisplayEarlyWakeUp as another accepted stock side effect that does not
change the D6 result.

Post-audit continuation note 13: static decode then corrected the older
early-EPT hypothesis. Stock `HWDeviceDRM::NotifyExpectedPresent` uses private
msm_drm ioctl `0x40186486` with `{expected_present_time_ns,
frame_interval_ns, display_id, type=70}`, where `display_id` is the active
CRTC/display id `164`. `bootimg-d6-clear-drm-rm69260-mode120-expected-present-acm-143`
(`boot.img sha256=d0f11d8d53777e81117e04dcf4257c770af111ec4d05c9af9478be778dbd05a0`)
ran that stock-shaped expected-present hint plus DisplayEarlyWakeUp before the
foreground first-frame 120 atomic. Evidence is
`20260503T182450Z-d6-clear-drm-rm69260-mode120-expected-present-acm-143-nowrap-orchestrator`
and post-Android durable pull
`20260503T183332Z-post-d6-clear-drm-rm69260-mode120-expected-present-acm-143`.
Durable metadata proves the expected-present ioctl returned success
(`display=164`, `offset_ms=80`, `interval_ns=8333333`, `type=70`,
`ret=0`), DisplayEarlyWakeUp again returned success, and the foreground atomic
returned ok on connector `62`, CRTC `164`, plane `86`, AB24 `fb=71`. The
display result is still negative: `num_bl_frames=0`, `VSYNC=0`,
`fps: 0.0 frame_count:0`, command-DMA frame fields `0000`, post-fd-close RM
engines off, and no on-device text proof. This closes stock-shaped
NotifyExpectedPresent as accepted-but-insufficient and does not change the D6
result.

Post-audit continuation note 14: Clear ACM bridge/post-enable probe `144`
also completed and recovered to stock Android. DTBO inspection first closed a
possible shortcut: Clear's raw DTBO readback contains RM69260 on/vid-on/switch
120 command data but no `mdss-dsi-post-panel-on-command` or
`mdss-dsi-post-on-command` property. `bootimg-d6-clear-drm-rm69260-mode120-bridge-postenable-acm-144`
(`boot.img sha256=ffd06ae033c47f62ce8f5605a844aced5d8fd2b403addfa2b55183e53b8c93fe`)
ran the strongest expected-present plus early-wakeup first-frame 120 path.
Evidence is
`20260503T190258Z-d6-clear-drm-rm69260-mode120-bridge-postenable-acm-144-nowrap-orchestrator`
and durable pull
`20260503T191145Z-post-d6-clear-drm-rm69260-mode120-bridge-postenable-acm-144`.
It improves the internal display classification while still failing D6:
during the live foreground hold DSI-1 became enabled, RM `CTRL_ENGINE` /
`VIDEO_ENGINE` were on, Cesta showed `dsi0 en:1`, command-DMA line counters
advanced, retire time became nonzero, and one measured-FPS sample briefly saw
`frame_count:1`. After the DRM fd closed the durable p5 sample returned to
RM engines off, Cesta `dsi0 en:0`, `VSYNC=0 AVR_STATUS=-32`, and
`fps: 0.0 frame_count:0`; throughout, `num_bl_frames=0`, sustained VSYNC/FPS
and on-device text proof were absent. This closes the bridge/post-enable and
DT post-on replay hypothesis as insufficient and does not change the D6 result.

Post-audit continuation note 15: Clear ACM bpp-mode probes `145` and `146`
completed and recovered to stock Android. Static stock
`DisplayBuiltIn::SetBppMode(unsigned int)` decode pointed at connector
`bpp_mode` as the next source-backed side effect: Clear exposes connector `62`
enum values `0/none`, `1/dsi_24bpp`, and `2/dsi_30bpp`, with current value `0`.
`bootimg-d6-clear-drm-rm69260-mode120-bpp24-reconfigure-acm-145`
(`boot.img sha256=6ad1eae831a9942b95e8be51ba3bdda0c91246baac475652f96186efbc7ec664`)
ran the pre-disable/reconfigure approximation. Evidence is
`20260503T213455Z-d6-clear-drm-rm69260-mode120-bpp24-reconfigure-acm-145-nowrap-orchestrator`
and durable pull
`20260503T214417Z-post-d6-clear-drm-rm69260-mode120-bpp24-reconfigure-acm-145`.
The atomic accepted `bpp_mode=1`, expected-present, and DisplayEarlyWakeUp, but
the live hold was worse than the previous baseline: RM `CTRL_ENGINE` /
`VIDEO_ENGINE` were off, command-DMA frame fields stayed `0000`, and
`num_bl_frames=0`, `VSYNC=0`, and FPS `0.0 frame_count:0` persisted.

`bootimg-d6-clear-drm-rm69260-mode120-bpp24-acm-146`
(`boot.img sha256=69d897ef1692704a7e6532e893038e1a68f526cb675a871963f4fcafeb16452d`)
then isolated `bpp_mode=1` without pre-disable. Evidence is
`20260503T215047Z-d6-clear-drm-rm69260-mode120-bpp24-acm-146-nowrap-orchestrator`
and durable pull
`20260503T220011Z-post-d6-clear-drm-rm69260-mode120-bpp24-acm-146`. This
restored the known live foreground state: RM `CTRL_ENGINE=ON` /
`VIDEO_ENGINE=ON`, Cesta `dsi0 en:1`, and command-DMA nonzero line fields
through posthold. It still failed D6: `num_bl_frames=0`,
`VSYNC=0 AVR_STATUS=-61`, FPS `0.0 frame_count:0`, post-close RM/Cesta release,
and no on-device text proof. Close connector `bpp_mode=1` and the pre-disable
reconfigure approximation as insufficient; the D6 result is unchanged.

Post-audit continuation note 16: Clear ACM BL-scale probe `147` completed and
recovered to stock Android. Static `HWPeripheralDRM::SetBLScale(unsigned int)`
decode identified stock DRM op `0x4b` as a connector `bl_scale` write.
`bootimg-d6-clear-drm-rm69260-mode120-blscale-acm-147`
(`boot.img sha256=26d16281423af391834d764f8384555405c04dea750d1b20b8dfb3649324ab28`)
set `bl_scale=1024` on the first-frame 120 foreground request. Evidence is
`20260503T221534Z-d6-clear-drm-rm69260-mode120-blscale-acm-147-nowrap-orchestrator`
and durable pull
`20260503T222456Z-post-d6-clear-drm-rm69260-mode120-blscale-acm-147`. The
payload completed with zero RC failures; connector property `bl_scale` existed
as id `56`; and serial plus durable kmsg captured
`payload_drm_atomic_bl_scale_prop id=56 value=1024`. The foreground atomic
accepted and kept the known live RM/Cesta state through posthold, but it still
failed D6: `num_bl_frames=0`, `VSYNC=0 AVR_STATUS=-61`, FPS
`0.0 frame_count:0`, command-DMA frame fields `0000`, post-close RM/Cesta
release, and no on-device text proof. Close `bl_scale=1024` as
accepted-but-insufficient; the D6 result is unchanged.

Post-audit continuation note 17: Clear ACM dim-layer-clear probe `148`
completed and recovered to stock Android. Static `libsdmdal.so` decode of stock
`HWDeviceDRM::NullCommit(bool,bool)` showed `AddDimLayerIfNeeded()` clears the
CRTC dim-layer path through DRM op `0x36`; live Clear inventory maps that side
effect to CRTC `164` property `dim_layer_v1`.
`bootimg-d6-clear-drm-rm69260-mode120-dimlayer-clear-acm-148`
(`boot.img sha256=65d0da2309b7c4d1590e2ee95673efa8c2be5660b38be78478c87905173cff55`)
added `dim_layer_v1=0` to the known first-frame 120 foreground request.
Evidence is
`20260503T235136Z-d6-clear-drm-rm69260-mode120-dimlayer-clear-acm-148-nowrap-orchestrator`
and durable pull
`20260503T235923Z-post-d6-clear-drm-rm69260-mode120-dimlayer-clear-acm-148-nowrap`.
The payload logged `payload_drm_atomic_dim_layer_clear_prop id=184 value=0`;
the foreground atomic returned ok on connector `62`, CRTC `164`, plane `86`,
AB24 `fb=71`, mode `1260x2800x120vid`, LP `0`, brightness `16383`, and
`idle_pc_state=1`; and the live hold preserved RM `CTRL_ENGINE=ON` /
`VIDEO_ENGINE=ON`, Cesta `dsi0 en:1`, and command-DMA nonzero line fields. It
still failed D6: `num_bl_frames=0`, `VSYNC=0 AVR_STATUS=-61`, FPS
`0.0 frame_count:0`, command-DMA frame fields `0000`, post-close RM/Cesta
release, and no on-device text proof. Close CRTC `dim_layer_v1=0` as
accepted-but-insufficient; the D6 result is unchanged.

## Pixel Topology Audit

Corrected Pixel probe 013 is the strongest unattended Pixel evidence:

- image:
  `/home/ccheever/expose-build/images/pixel-d4-direct-role-write-013-rebuilt-20260503T110500Z/init_boot.img`
- image sha256:
  `1d0d0e4ad441e6f8d057048bb425d549fd77dd0a5d270cd47699e55a8c6234cf`
- run summary:
  `/home/ccheever/expose-build/images/pixel-d1b-prekeyboard-20260503T105854Z.summary.txt`
- pulled durable files:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T111022Z/durable-013`

The durable result shows `c450` and desired role changed from `device` to
`host`, and `c400000.dwc3` gained `xhci-hcd.3.auto`. `/sys/bus/usb/devices`
contained only `usb1`, `usb2`, `1-0:1.0`, and `2-0:1.0`; `1-1` descriptors
returned `open_errno=2`; HID and hidraw listings were empty. This proves the
direct role-write host-controller path, not keyboard enumeration.

Host capability checks also close the software-emulated-keyboard idea for the
current physical layout:

- `build-machine` sees Pixel as a Google USB device on Bus 005 Port 001.
- `build-machine` has no `/sys/class/udc`, so it cannot become a USB device
  and emulate HID over the same cable.
- The JetKVM `1d6b:0104` multifunction gadget is attached to `build-machine`
  as a HID/storage device for that host; it is not downstream of the Pixel.
- The local Mac has no Linux USB gadget surface.

Therefore the Pixel cannot receive a physical USB keyboard over the current
unattended tether. Another direct-cable role-write rerun would only reproduce
root hubs without downstream devices.

Missed-switch Pixel rerun `pixel-d4-direct-role-write-013-attended-hub-20260503T192515Z`
does not change this audit result. The run was launched for an attended hub
test, but the operator later reported that Pixel was never moved to the
powered hub. Classify it as another direct-cable 013 run, not as powered-hub
evidence. The wrapper saw fastboot return at `seconds=643`, restored stock
`init_boot_b`, and Android returned with `sys.boot_completed=1`; summary/poll
evidence is under
`/home/ccheever/expose-build/images/pixel-d4-direct-role-write-013-attended-hub-20260503T192515Z/`
and postrestore evidence is
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T193642Z`.
Durable files pulled under `durable-013-attended-hub` show the same result as
unattended 013: `c450` and desired role reached `host`, `xhci-hcd.3.auto`
appeared, but `/sys/bus/usb/devices` stayed at root hubs only and HID/hidraw
were empty. This rerun therefore does not test downstream hub/keyboard
enumeration; the next Pixel attended artifact needs an unmissable switch/ack
point or repeated late descriptor captures across the hub window.

Follow-up attended Pixel rerun `pixel-d4-direct-role-write-014-attended-wait-run-20260503T195946Z`
did use an explicit spoken/chat switch cue, a 60-second pre-role delay, and
durable captures through t+60 after role writes. Evidence is under
`/home/ccheever/expose-build/images/pixel-d4-direct-role-write-014-attended-wait-run-20260503T195946Z/`
and
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T202711Z/durable-014-attended-wait`.
It reached `c450`/`desired_role=host` and `xhci-hcd.3.auto`, but USB devices
remained root hubs only, `1-1`/`1-1.1` descriptors returned `open_errno=2`, and
HID/hidraw stayed empty. Recovery required manual Power+Volume Down entry into
fastboot before stock `init_boot_b` could be restored. This makes Pixel
keyboard proof still absent and keeps role-write hub tests out of the
unattended D6 evidence set.

Follow-up attended Pixel `gcpm` diagnostic
`pixel-d4-card0-google-charger-gcpm-diag-nohandoff-001-run-20260503T203445Z`
used the read-only charger/PMIC module-list artifact instead of another
role-write payload. Pixel was moved to the powered hub after the spoken switch
cue, then back to the Linux build machine for recovery. The runner caught
fastboot at second 806, restored stock `init_boot_b`, and booted stock Android
with `sys.boot_completed=1`. Evidence is under
`/home/ccheever/expose-build/images/pixel-d4-card0-google-charger-gcpm-diag-nohandoff-001-run-20260503T203445Z/`
and
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T204907Z`.
This run is not D6 progress evidence: the post-restore collector retained no
run-specific `gcpm`/Type-C diagnostic files and only found a stale ladder marker.
Treat it as an orchestration/recovery result and fix durable `gcpm` diagnostics
before any repeat.

The durable follow-up
`pixel-d4-card0-gcpm-durable-nohandoff-015-run-20260503T210139Z` fixed the
retained-evidence problem and recovered stock cleanly. Evidence is under
`/home/ccheever/expose-build/images/pixel-d4-card0-gcpm-durable-nohandoff-015-run-20260503T210139Z/`
and
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T211218Z`.
The retained marker was `phase=done`. The run is a useful negative: `gcpm` was
absent before and after attach, the powered hub appeared as a PD partner with
5 V / 3 A sink power, but Type-C and USB role state remained `device`/`sink`,
`desired_role=device`, `xhci-hcd.6.auto` was absent, `/sys/bus/usb/devices` was
empty, and HID stayed empty. This lowers the priority of read-only `gcpm`
follow-ups and does not change the D6 result.

The stock-role durable follow-up
`pixel-d4-card0-stockrole-durable-nohandoff-016-run-20260503T223738Z` then
tested the explicit `typec-stock-role-display-first` trigger under the same
powered-hub topology. Evidence is under
`/home/ccheever/expose-build/images/pixel-d4-card0-stockrole-durable-nohandoff-016-run-20260503T223738Z/`
and
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T224820Z`.
Manual durable files were pulled to
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T224820Z/durable-016-manual`.
This is another useful negative: the hub reached PD (`partner_pd=yes`, TCPM
online, 5 V / 3 A), but the Type-C source/host request did not move c450/eUSB
or `desired_role` out of `device`, DWC3 stayed on `gadget.0`/`udc`, no xHCI
child appeared, `/sys/bus/usb/devices` stayed empty, and HID stayed empty. This
closes the unchanged stock Type-C role trigger as a D4/D6 candidate.

## Nothing Topology Audit

The Nothing USB-host lane has stronger keyboard progress than Pixel, but its
successful keyboard evidence is explicitly attended:

- run 190 validates `/sys/class/usb_role/a600000.ssusb-role-switch/role=host`
  as the controller host trigger and creates xHCI/root hubs;
- run 194 uses a manual switch from Mac fastboot cable to powered hub and
  proves downstream hub + keyboard HID/input enumeration;
- run 195 synthesizes `/dev/input` and records real key events;
- run 196 uses `A,S,D,ENTER` to trigger a durable stage0 control action;
- run 198 proves one-line shell semantics from the same physical topology;
- build-only 199 stages multi-command shell-session semantics;
- build-only 200 stages a display-materialization retry with the MSM DRM
  module closure.

Those are not unattended D6 evidence because the operator must move Clear from
the Mac control cable to the powered hub/keyboard topology and type on the
keyboard. The current Mac-control topology can drive Stage0 HID before the
switch, but after the phone changes to host mode the direct Mac cable is not a
downstream keyboard.

The Nothing display lane is also still not D6-visible. The corrected RM69260
surface accepts and latches atomic commits, powers DSI/SDE engines in several
probes, and keeps DRM core state alive, but `num_bl_frames`, VSYNC, measured
FPS, and frame accounting remain absent. `docs/nothing-phone-4a-pro-display-path-decision.md`
requires the next display probe to be source/stock-informed around a named
panel-feature, display-power, refresh, frame-event, or video-engine side
effect, not another generic KMS write.

## Rootfs Audit

Nothing has a credible D6 rootfs target but not an approved D6 write:

- primary target decision: `metadata`;
- prewrite baseline:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-bundles/20260503T104147Z-clear-d6-prewrite/`;
- non-destructive rootfs bundle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260503T111636Z-nothing-d6-metadata-rootfs/`;
- payload bytes: `2,368,975`;
- tarball sha256:
  `2dcf18d96342788b698a0d31a475050b12953c81c8b182f8e575fafa82c7676d`.

The destructive write is intentionally not run: `docs/nothing-rootfs-target-decision.md`
still requires Charlie sign-off before the first S1b metadata write. Pixel has
no equivalent D6 rootfs target decision or persistence proof.

## Blocker

The active goal is blocked by hardware topology and one missing Nothing display
breakthrough:

1. Pixel needs a real downstream USB device, a validated gadget-capable
   intermediary, or the LLP 0131 USB switching/control rig. The current
   build-machine cable cannot be converted into a keyboard in software.
2. Nothing needs the powered-hub/keyboard topology without manual cable
   movement, or a validated switching rig that can perform the Mac-control to
   hub-keyboard transition unattended.
3. Nothing still lacks a proven visible built-in display path long enough to
   host the D6 shell.
4. D6 rootfs destructive writing remains gated on explicit sign-off, and Pixel
   rootfs persistence is not started.

## Next Productive Actions

No further unattended phone run should be promoted as D6 evidence unless one
of these preconditions changes:

- Pixel is already attached to a powered hub/keyboard topology with a control
  route that does not require manual cable movement;
- a validated USB switching/gadget rig can put a keyboard downstream of Pixel
  or move Nothing from Mac control to hub/keyboard automatically;
- Nothing display work lands a source-backed RM69260 side effect that produces
  visible built-in display text;
- Charlie signs off on the Nothing metadata D6 write after the display and
  keyboard shell path is actually ready.

Until then, the safe work is build/static/doc preparation: source-backed
Nothing display analysis, Pixel/Nothing run-capsule preparation for an
already-hubbed topology, and rig integration.
