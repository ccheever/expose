# N-CLEAR: Nothing Phone (4a) Pro Clear

Updated: 2026-05-04T11:07:11Z
Agent: Codex N-CLEAR lane

## Current State

- Device: Nothing Phone (4a) Pro Clear
- Serial: `00339362A001843`
- Host: this Mac when attached
- Active slot: `_a` in latest recorded stock returns
- Stock baseline: `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- D-level reached: attended D4 keyboard/shell semantics are proven in the manual hub topology; D6 metadata-rootfs write/readback is proven on Clear; transient primer-era built-in display output (`EXPOSE D3`) is reported on Clear; foreground and shell-only D6 line-editor entry are proven; D6 physical keyboard/HID input and `MARK CLEARD6` command execution are proven in the metadata-rootfs shell; completed visible D6 shell display is not proven
- Risk role: integration
- Restore path: temporary `fastboot boot` lane normally returns to bootloader or stock Android; use serial-pinned `fastboot -s 00339362A001843 reboot` for normal return and `fastboot -s 00339362A001843 erase metadata` only if the approved metadata-rootfs contents must be wiped for recovery
- Last known phone state: corrected XR24 D6 shell run `013` wrote/read back metadata-rootfs evidence, returned through fastboot/readback, and recovered to stock Android on slot `_a`. Readback found `fb_format=XR24` and `fb_method=addfb2-XR24`, but display still failed at `setplane_commit errno=13`; the line editor and keyboard path worked with Type-C `host`/`source`, xHCI, 6 downstream USB devices, 5 HID nodes, 43 key events, and `DONE` exit. The operator later reported `013` never visually passed the Nothing logo. Prior run `011` is the positive `MARK CLEARD6` proof: it captured 67 key events, 5 HID nodes, 6 downstream USB devices, all four requested commands, and checkpoint marker `CLEARD6`. Post-readback Android evidence shows stock fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`, `sys.boot_completed=1`, and slot `_a`.

## Current Blocker

N-CLEAR is the fastest Nothing integration lane because temporary boot,
same-boot ACM/HID control, manual powered-hub keyboard input, metadata staging,
and stock recovery are all strong on this unit. The first destructive D6
metadata-rootfs write has now been run and read back successfully: `/metadata/d6`
contains the BusyBox seed, init, marker, manifest, and pre-shell diagnostics
after stock reboot. Echo retry `003` proved the RC reaches the shell command
boundary (`phase=enter_shell`), but the generic line-editor loop did not start.
Checkpoint `004` localized that failure to the foreground DRM wrapper before
the line editor. Shell-only `005` proved the generic line editor can enter and
write post-shell evidence. Modefix hosttrace `007` then fixed the foreground
wrapper's mode-selection stop and also reached `phase=after_shell`.

D6 is now blocked on visible D6 shell display only. The D4-derived USB closure
fixed the live Mac-to-powered-hub handoff: runs `011` and `013` both enumerate
the keyboard through Type-C host/source, xHCI, downstream USB, HID, input
devices, and real key events. The foreground shell display path draws one
framebuffer but full connector atomic, active-CRTC plane-only atomic, and
legacy `SETPLANE` fallback still fail with `errno=13`; `013` proves this is
not AB24-specific because the corrected shell wrapper used XR24 and still
failed at `setplane_commit errno=13`. The SGM primer in the same boot still
produces transient visible `EXPOSE D3`, so the next display variable should
bridge from that successful primer/atomic-child path rather than repeat
format/fallback changes.

Durable AIQE inventory runs `152` and `153` improved the evidence path but did
not expose usable panel-feature data: run `152` proved ACM status and durable
readback but ended while `/dev/dri/card0` was still absent, and run `153`
proved the long control/readback window but omitted the corrected RM69260
module closure and therefore captured only DRM-open failures. RM-closure run
`154` fixed that readiness issue and recovered a complete 51 KB live DRM
property report from `/dev/dri/card0`. Follow-up report analysis found many
live DSPP, SPR, DEMURA, LTM, and histogram properties, but no
`SDE_DSPP_AIQE_AI_SCALER_V1` and no property name containing `AIQE`, so there is
no named AIQE property/blob to write directly.

Expected-present/early-wakeup repaint run `155` improved the display telemetry:
the atomic repaint pump completed with `ok=160 failed=0`, and live measured FPS
briefly reached `fps: 1.9 duration:1000000 frame_count:2`. It still did not
prove built-in text or sustained scanout: `num_bl_frames` stayed `0`, userspace
`VSYNC` stayed `0`, command-DMA frame fields stayed `0000`, and post-close
DRM/RM state released. The automatic runner timed out waiting for Android or
fastboot, but serial-pinned recovery found Clear in bootloader fastboot and
returned it to stock Android on slot `_a`.

Static SDM refresh/framebuffer review after run `155` closed another broad
branch. `DisplayBase::ScreenRefresh()`, `DisplayBase::Refresh()`, and
`CompManager::TriggerRefresh()` are SDM event dispatch around already-crossed
commit machinery; `SetFrameBufferConfig()` is a mode/mixer reconfigure wrapper;
and `CacheFrameBuffer()` / `UpdateFrameBuffer()` are internal framebuffer-cache
and fd-lifetime paths. The post-close RM/DRM drop is expected harness cleanup
after the foreground fd removes its framebuffer; the decisive display negative
is that run `155` still had no `num_bl_frames`, userspace `VSYNC`, command-DMA
frame fields, or visible text while the fd was alive.

The corrected `sv_bl_scale` branch is now closed negative on Clear. Static
decode mapped stock `HWPeripheralDRM::SetBLScale()` to DPPS feature `0xb` /
connector `sv_bl_scale`, not the failed sibling `bl_scale` write from run
`147`; Clear's recovered run-154 live inventory exposed `sv_bl_scale=65535` on
connector `62`. Run `156` used that one-property artifact and retained metadata
proving the property was set, but produced no ACM/control text and no
display-start improvement before returning to fastboot and then stock Android.

Static dimming decode produced a new one-variable candidate. Stock
`DisplayBase::SetDimmingEnable(1)` builds a PP feature payload with feature id
`0x15`, connector marker `0xC0C0C0C0`, and value `1`, then reaches
`DRMAtomicReq::Perform` op `0x49`; `DRMPPManager::Init` maps that feature slot
to connector property `dimming_dyn_ctrl`. Clear run `154` reported that
property live on connector `62` with id `65`, current `0`, and a wide range, so
run `157` wrote only `dimming_dyn_ctrl=1`. The sibling `dimming_min_bl` path
was deliberately not included in the first run. The run accepted the property
write and foreground tuple, but produced no sustained display-start improvement
before Clear returned to stock Android.

## Next Work

- Next unattended: review/stage `014` only; no Clear phone command while the operator is asleep and no active N-CLEAR phone claims are held.
- Next semi-attended: none; the next useful Clear phone run still needs attended hub movement and keyboard typing.
- Next attended: after the operator returns, reacquire fresh `operator`, `this-mac-usb`, `powered-hub-keyboard`, `metadata-destructive-write`, and `nothing-destructive-write` claims, then run staged brightness-shell `014` if it builds cleanly. This reuses the primer's `brightness=16383` atomic target request in the D6 shell wrapper; do not rerun `011`, `012`, or `013` unchanged.
- Next host-only rootfs work: treat the Clear metadata rootfs seed as already written and readable; build follow-up images only if they preserve `/metadata/d6` and add evidence value.
- Next aggressive/sacrificial: none for Clear by default; move installed-boot/destructive experiments to `N-PINK` unless the board explicitly promotes Clear.
- Work explicitly not worth repeating: generic KMS tuple/mode/format sweeps; plane-only/no-modeset commits; fbcon/VT attempts; idle-PC, reset-panel-feature, `vm_request_state`, CWB teardown, 144-to-120 DFPS, first-frame 120 refresh, vid-on/brightness replay, SyncPoints fence offsets, HWEvents/SDM events, DisplayEarlyWakeUp, NotifyExpectedPresent, bridge/post-enable, SDM `ScreenRefresh`/`Refresh`/`TriggerRefresh`, `SetFrameBufferConfig`, framebuffer cache/update, generic fd-lifetime/post-close, `bpp_mode=1`, `bl_scale=1024`, `sv_bl_scale=65535`, `dimming_dyn_ctrl=1`, or `dim_layer_v1=0` unchanged; keyboard enumeration proofs without added display/rootfs value.

## Evidence

| Time | Label | Result | Evidence path | Notes |
| --- | --- | --- | --- | --- |
| 2026-05-02T09:31:06Z | Clear D4 keyboard evdev `195` | positive, attended | `docs/nothing-d4-clear-keyboard-ssusb-evdev-195-capsule.yaml` | Manual switch to powered hub captured real key events. |
| 2026-05-02T10:25:25Z | Clear D4 display/keyboard command `197` | partial, attended | `docs/nothing-d4-clear-keyboard-ssusb-display-command-197-capsule.yaml` | Combined DRM pre-open with keyboard command path, but display text remained absent. |
| 2026-05-03T10:41:47Z | Clear D6 prewrite baseline | positive, unattended capture | `docs/nothing-rootfs-target-decision.md` | Metadata is 64 MiB; stock fingerprint and fastboot baseline captured. |
| 2026-05-03T11:16:36Z | Nothing D6 metadata rootfs bundle | positive, build-only | `docs/nothing-rootfs-target-decision.md` | 2,368,975-byte non-destructive bundle staged; target approval was still pending at bundle time. |
| 2026-05-04T04:26:07Z | Clear metadata target approval | approved, attended decision | `docs/nothing-rootfs-target-decision.md` | Charlie approved `metadata` as the Clear D6 destructive rootfs target; no write has been run or scheduled by this approval alone. |
| 2026-05-04T04:30:59Z | Clear metadata rootfs host staging | positive, build-only | `docs/d6-fleet/runs/20260504T043059Z-n-clear-metadata-rootfs-host-staging.md` | Clear-specific payload RC staged and host-side rootfs bundle reviewed `PASS` (`37/0`); no boot image or phone write was run. |
| 2026-05-04T06:10:49Z | Clear SGM metadata-rootfs keyboard shell `002` | partial, rootfs write/readback passed, D6 still blocked | `docs/d6-fleet/runs/20260504T053845Z-n-clear-sgm-metadata-rootfs-keyboard-shell-aggressive-run.md` | Builder 2 artifact `a8e33e6d...` wrote `/metadata/d6`; durable readback artifact `93da6813...` copied summaries to `/metadata/aconfig`; stock Android returned on slot `_a`; readback proved `bin/busybox`, `init`, manifest, marker, and primer evidence persisted; operator follow-up reported transient rainbow `EXPOSE D3`, but phase stayed `pre_shell`, marker stayed seed, and no `EXPOSE D6 SHELL` transcript/result was present. |
| 2026-05-04T07:00:20Z | Clear SGM metadata-rootfs keyboard shell echo `003` | partial, command boundary reached, no line-editor loop | `docs/d6-fleet/runs/20260504T064558Z-n-clear-sgm-metadata-rootfs-keyboard-shell-echo-003.md` | Builder 2 artifact `8a7077fa...` wrote `/metadata/d6`, reached `phase=enter_shell`, returned to fastboot, and recovered stock Android on slot `_a`; durable readback proved rootfs seed and primer evidence persisted but `shell-transcript`, `shell-summary`, `shell-result`, `shell-display`, marker update, and post-shell diagnostics were absent, so the generic echoed line editor never started. |
| 2026-05-04T07:34:00Z | Clear SGM metadata-rootfs keyboard shell checkpoint `004` | partial, DRM wrapper localized before mode lookup | `docs/d6-fleet/runs/20260504T070911Z-n-clear-sgm-metadata-rootfs-keyboard-shell-checkpoint-004.md` | Builder 2 artifact `8b0c6074...` wrote `/metadata/d6`; targeted readback artifact `8875e8e2...` recovered `shell-display.txt` with `checkpoint=before_mode`, `phase=enter_shell`, and no shell transcript/result, proving the foreground DRM keyboard-shell wrapper stopped before the generic line editor. |
| 2026-05-04T07:52:15Z | Clear SGM metadata-rootfs shell-only `005` | partial, line editor entered, no keyboard events | `docs/d6-fleet/runs/20260504T073506Z-n-clear-sgm-metadata-rootfs-keyboard-shellonly-005.md` | Builder 2 artifact `3eb691f0...` bypassed the DRM wrapper and started `keyboard-shell-session-nothing-ssusb-loop`; operator observed multicolor `EXPOSE D3` then black screen; primary runner timed out with no adb/fastboot until direct-Mac USB plus power-button recovery; targeted readback found `phase=after_shell`, `shell-transcript` and `shell-summary`, but `key_events=0`, `command_count=0`, `usb_counts=0/0/0`, `hidraw_entries=0`, marker unchanged, and stock Android recovered on slot `_a`. |
| 2026-05-04T08:24:16Z | Clear SGM metadata-rootfs hosttrace `006` | staged, blocked by active N-PINK attended claim | `docs/d6-fleet/runs/20260504T081847Z-n-clear-sgm-metadata-rootfs-hosttrace-006.md` | Builder 2 artifact `c5fa0ca...` keeps the shell-only rootfs route and adds durable per-second `shell-host-current.txt` plus `shell-host-trace.txt`; updated readback artifact `fa2fbb71...` copies those files to stock-readable metadata/aconfig; no phone run yet because `N-PINK` holds `operator` and `powered-hub-keyboard` until `2026-05-04T09:30:00Z`. |
| 2026-05-04T09:01:56Z | Clear SGM metadata-rootfs modefix hosttrace `007` | partial, foreground shell reached line editor, no display/input proof | `docs/d6-fleet/runs/20260504T083407Z-n-clear-sgm-metadata-rootfs-modefix-hosttrace-007.md` | Builder 2 artifact `45816444...` fixed the `drm_find_target_mode()` null-output stop and used active-CRTC mode selection; targeted readback found `phase=after_shell`, `shell-display result=display_failed step=atomic_test errno=13`, `shell-summary result=ok`, `key_events=0`, `usb_counts=0/0/0`, `hidraw_entries=0`, marker unchanged, and a 65,535-byte truncated host trace with `xhci=1` but no downstream USB/HID/key events. Clear returned to stock Android on slot `_a`. |
| 2026-05-04T09:14:55Z | Clear SGM metadata-rootfs display fallback `008` | staged, build passed, not run | `docs/d6-fleet/runs/20260504T091455Z-n-clear-sgm-metadata-rootfs-displayfallback-008.md` | Builder 2 artifact `935ce368...` keeps the `007` foreground/rootfs/hosttrace route and adds display fallback after full connector atomic-test `EACCES`: active-CRTC plane-only atomic test/commit, then legacy `SETPLANE`, before shell-only fallback. It is blocked by active N-PINK operator/hub claims and still does not address the `007` no-downstream-USB/HID trace. |
| 2026-05-04T09:21:15Z | Clear SGM metadata-rootfs USB closure display fallback `009` | staged, build passed, not run | `docs/d6-fleet/runs/20260504T092115Z-n-clear-sgm-metadata-rootfs-usbclosure-displayfallback-009.md` | Builder 2 artifact `4efe4472...` keeps the `008` display fallbacks and adds the D4 `195` USB closure: stage0 USB control/bind/gadget HID, 13 second dispatch delay, four module-load passes, 186 expanded module entries, and the missing USB/PMIC/PHY/repeater/xHCI sideband modules. It is the next Clear attended candidate after N-PINK operator/hub claims release. |
| 2026-05-04T09:30:16Z | Clear SGM metadata-rootfs USB closure display fallback trace `010` | partial, USB host/root-hub progress, no D6 input, stock recovered | `docs/d6-fleet/runs/20260504T093016Z-n-clear-sgm-metadata-rootfs-usbclosure-displayfallback-trace-010.md` | Operator saw `EXPOSE D3` then black and typed the four D6 commands; readback found `fb_format=AB24` and `setplane_commit errno=13`, Type-C `host`/`source`, xHCI and root hubs, but `usb_counts=4/2/0`, no HID/key events, no commands, marker unchanged, and stock Android recovered on slot `_a`. |
| 2026-05-04T10:00:45Z | Clear SGM metadata-rootfs USB closure display fallback XR24 `011` | staged, build passed, claimed for attended run | `docs/d6-fleet/runs/20260504T100045Z-n-clear-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-011.md` | Builder artifact `55ec4ff...` keeps the `010` USB/display route but defaults the shell framebuffer to XR24, with AB24 fallback only if XR24 is unsupported; readback `003` artifact `209c0fca...` copies up to 256 KiB of `shell-host-trace.txt`. |
| 2026-05-04T10:00:45Z | Clear SGM metadata-rootfs USB closure display fallback XR24 `011` | partial, D6 keyboard and `MARK CLEARD6` proven, display negative, stock recovered | `docs/d6-fleet/runs/20260504T100045Z-n-clear-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-011.md` | Operator saw `EXPOSE D3` then black and keyboard LEDs flashed; readback found 67 key events, 5 HID nodes, 6 downstream USB devices, commands `STATUS`/`MARK CLEARD6`/`READMARK`/`DONE`, checkpoint marker `CLEARD6`, but shell display still used AB24 and failed at `setplane_commit errno=13`; Clear returned to stock Android on slot `_a`. |
| 2026-05-04T10:15:50Z | Clear SGM metadata-rootfs USB closure display fallback XR24 fix `012` | invalid, misbuilt default RC, stock recovered | `docs/d6-fleet/runs/20260504T101550Z-n-clear-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-012.md` | Artifact used the default smoke-test `expose-rc`, not the D6 shell RC; runner returned stock Android and readback only repeated stale `011` metadata. |
| 2026-05-04T10:26:29Z | Clear SGM metadata-rootfs USB closure display fallback XR24 fix `013` | partial, corrected XR24 display negative, keyboard positive, stock recovered | `docs/d6-fleet/runs/20260504T102629Z-n-clear-sgm-metadata-rootfs-usbclosure-displayfallback-xr24-fix-013.md` | Correct D6 shell RC and XR24 shell wrapper ran; readback found `fb_format=XR24`, `addfb2-XR24`, and `setplane_commit errno=13`; keyboard path stayed positive with 43 key events, 5 HID nodes, 6 downstream USB devices, and `DONE` exit; operator later reported it never visually passed the Nothing logo; Clear returned to stock Android on slot `_a`. |
| 2026-05-04T11:03:40Z | Clear SGM metadata-rootfs brightness shell `014` | build passed; not run; no active phone run | `docs/d6-fleet/runs/20260504T104950Z-n-clear-sgm-metadata-rootfs-brightness-shell-014.md` | Boot SHA `781c7054b2fc9bef6e79ee420827cc9814417f64fcb98492db579d3939ab49b8`; payload tool SHA `631b3fa4c7df32f2d66992480b2073a7229bc370345a198f17270d1b59b8bb60`; source tool SHA `761ddce78d2aada1939e67e888f43ab40317e41cc6f75931bb540eba60439e40`. Reuses the primer's `brightness=16383` atomic target request in the D6 shell wrapper before plane-only/legacy fallback; user is asleep, so no attended run may proceed until fresh claims are made. |
| 2026-05-03T22:24:56Z | Clear ACM BL-scale `147` | negative, recovered | `docs/d6-unattended-completion-audit-2026-05-03.md` | `bl_scale=1024` accepted and live RM/Cesta state held, but no visible scanout evidence. |
| 2026-05-03T23:51:36Z | Clear ACM dim-layer-clear `148` | negative, recovered | `docs/d6-fleet/runs/20260503T235010Z-n-clear-dimlayer-clear-acm-148.md` | `dim_layer_v1=0` accepted on CRTC `164` and live RM/Cesta state held, but `num_bl_frames`, VSYNC, FPS/frame count, command-DMA frame fields, and visible text stayed absent. |
| 2026-05-04T00:47:34Z | AIQE panel-feature inventory artifact `151` | positive, build-only | `docs/d6-fleet/runs/20260504T004734Z-n-clear-aiqe-inventory-artifact.md` | Passive inventory artifact staged on builder and Mac from commit `848311d`; `boot.img` sha256 `27f7b09bee95c4d83fb0007a4f90a7832e4ba4edcf14094d31a2ae871bfda9df`. |
| 2026-05-04T00:55:35Z | AIQE panel-feature inventory run `151` | inconclusive, recovered | `docs/d6-fleet/runs/20260504T005535Z-n-clear-aiqe-inventory-run-151.md` | Runner saw fastboot handoff and host serial `/dev/cu.usbmodem2101`, but ACM read `0` bytes, `status`/`reboot` writes failed, and no AIQE property report was recovered; Clear reappeared in fastboot and returned to stock Android via serial-pinned reboot. |
| 2026-05-04T01:13:32Z | Durable AIQE inventory artifact `152` | positive, build-only | `docs/d6-fleet/runs/20260504T011332Z-n-clear-aiqe-inventory-durable-artifact-152.md` | Replacement artifact staged from commit `6eb1aba`; `boot.img` sha256 `e4a65f3b54a780d4df8e526cc00c09fb983990136faf76541ffa1da936284b90`; payload writes report copies to `/metadata/aconfig/expose-clear-d3-aiqe-inventory-*`. |
| 2026-05-04T01:15:42Z | Durable AIQE panel-feature inventory run `152` | negative, recovered | `docs/d6-fleet/runs/20260504T011542Z-n-clear-aiqe-inventory-durable-run-152.md` | ACM `status` succeeded and durable metadata readback worked, but only `phase=start` and `card0-wait exists=0` were recovered; no `panel-feature-drm`, AIQE, plane-props, or target report was captured; Clear returned to stock Android via serial-pinned fastboot reboot. |
| 2026-05-04T01:28:44Z | Long-control AIQE inventory run `153` | negative, recovered | `docs/d6-fleet/runs/20260504T012844Z-n-clear-aiqe-inventory-longctl-run-153.md` | ACM `status` succeeded and retained `10586` bytes through tick `210`; durable readback completed, but `/dev/dri/card0` stayed absent and the recovered DRM reports were open failures because the build omitted the corrected RM69260 module closure. |
| 2026-05-04T01:41:34Z | RM-closure AIQE inventory run `154` | full inventory recovered | `docs/d6-fleet/runs/20260504T014134Z-n-clear-aiqe-inventory-rmclosure-run-154.md` | ACM `status` succeeded, `/dev/dri/card0` was found immediately, a 51 KB `panel-feature-drm` report and atomic test-only target summary were recovered, literal `AIQE` scan returned `hits=0`, and Clear returned to stock Android on slot `_a`. |
| 2026-05-04T01:59:26Z | RM-closure report analysis | live AIQE absent | `docs/d6-fleet/runs/20260504T015926Z-n-clear-aiqe-rmclosure-report-analysis.md` | Parsed the run `154` live report; no `AIQE`/`SDE_DSPP_AIQE_AI_SCALER_V1` property was exported, only `dest_scaler` matched `scaler`, and present blobs were limited to `hdr_properties`, `DEMURA_PANEL_ID`, and `dspp_caps`. |
| 2026-05-04T02:13:43Z | Expected-present/early-wakeup atomic repaint run `155` | frame-count improvement, stock recovered, D6 negative | `docs/d6-fleet/runs/20260504T021343Z-n-clear-expected-early-repaint-run-155.md` | Target commit returned `result=ok`; atomic repaint completed `ok=160 failed=0`; measured FPS briefly reached `fps: 1.9 ... frame_count:2`; no built-in text or sustained `num_bl_frames`; runner wait timed out, then serial-pinned fastboot capture/reboot returned Clear to stock Android. |
| 2026-05-04T02:38:42Z | SDM refresh/framebuffer static closure | no phone run; broad branch closed | `docs/d6-fleet/runs/20260504T023842Z-n-clear-sdm-refresh-buffer-static.md` | `ScreenRefresh`/`Refresh`/`TriggerRefresh` are SDM dispatch, `SetFrameBufferConfig` is reconfigure, and framebuffer cache/update are fd-lifetime paths; post-close drop is expected cleanup, so no repaint/fd-lifetime rerun without a new source-backed variable. |
| 2026-05-04T02:50:11Z | Clear `sv_bl_scale` artifact/capsule `156` | positive, build-only | `docs/d6-fleet/runs/20260504T025011Z-n-clear-svblscale-artifact-capsule.md` | Clean builder artifact staged and copied to this Mac; boot SHA `9d91f442d25e359719385ec1b01c7fe2f74db07cb560c19061cd262c12b3f97c`; payload writes only stock-corrected `sv_bl_scale=65535` plus retained diagnostics under `expose-clear-d3-svblscale-*`. |
| 2026-05-04T03:12:00Z | Clear `sv_bl_scale` run `156` | negative, stock recovered | `docs/d6-fleet/runs/20260504T030732Z-n-clear-svblscale-run-156-outcome.md` | Boot SHA matched and temporary boot returned to fastboot; ACM enumerated as `/dev/cu.usbmodem2101` but read `0` bytes and the `status` write failed with `Device not configured`; retained metadata shows atomic `sv_bl_scale=65535` with `fps=0`, `num_bl_frames=0`, and `VSYNC=0`; serial-pinned recovery returned Clear to stock Android on slot `_a`. |
| 2026-05-04T03:37:16Z | Clear `dimming_dyn_ctrl=1` artifact/capsule `157` | positive, build-only | `docs/d6-fleet/runs/20260504T033716Z-n-clear-dimming-enable-artifact-capsule.md` | Clean builder artifact staged and copied to this Mac; boot SHA `6eb8b95e14d68e4756758a736495c8d6950a65922cd407f321f5432116d4c87b`; payload writes only stock `SetDimmingEnable(1)` connector `dimming_dyn_ctrl=1` plus retained diagnostics under `expose-clear-d3-dimming-enable-*`. |
| 2026-05-04T03:50:05Z | Clear `dimming_dyn_ctrl=1` run `157` | negative, stock recovered | `docs/d6-fleet/runs/20260504T035005Z-n-clear-dimming-enable-run-157-outcome.md` | ACM serial captured `payload_drm_atomic_dimming_dyn_ctrl_prop id=65 value=1`, real atomic `ret=0 errno=0`, foreground latch `conn_crtc=164 active=1 mode=63 fb=71`, and no sustained display-start improvement; serial-pinned recovery returned Clear to stock Android on slot `_a`. |

## Risks

- Serial/host: Clear must use serial `00339362A001843`; verify it is physically attached to this Mac before any `adb` or `fastboot`.
- Recovery: temporary boots are well exercised; Clear now contains an approved D6 rootfs seed under metadata. Do not erase metadata unless recovery requires it or the board explicitly schedules cleanup.
- Display: the active blocker is no sustained D6 shell display despite transient D3 primer visibility, and remains below accepted KMS, live video-engine enablement, expected-present, early-wakeup, real FB_ID repaint, bridge/post-enable, bpp, BL-scale, dim-layer, and panel-feature inventory side effects.
- Input: proven keyboard path requires physical Mac-to-powered-hub movement; it is attended until a validated switch rig exists.
- Storage: metadata is the selected and approved D6 target; the first destructive S1b write/readback passed on Clear, but keyboard-shell and visible-display proof are still missing.
