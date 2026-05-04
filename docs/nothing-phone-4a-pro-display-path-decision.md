# Nothing Phone (4a) Pro Display Path Decision

Status: Draft
Date: 2026-04-29
Related: LLP 0120, LLP 0122, LLP 0114

## Decision

Pink/Windows update: the installed-mode safety run of the `060c` SGM force image produced an attended momentary Expose rainbow-screen observation on Pink, then returned to bootloader fastboot, restored stock `boot_a`, and passed a post-observation no-flash readiness review. Treat this as the first transient Pink-visible signal for the RM69260 path, not as a stable D3 classification: there was no Pink same-boot telemetry, no camera capture, and no durable no-handoff counter for the visible interval.

Current classification: **Path B confirmed; no-handoff stock-KMI DRM/KMS is active, fbcon/VT is not viable yet, and generic DRM enumeration is no longer the blocker. Silver `024` explained the panel mismatch: `msm_drm.ko` was being loaded through stage0 without its `dsi_display0=...rm69260...:` module parameter, so the driver fell back to the VTD/R6130 1080x2400 command-mode surface. After module options were preserved, Silver `025` and Clear `035` both targeted the corrected stock RM69260 BOE 1260x2800 video-mode tuple (`connector 62`, `CRTC 164`, primary plane `86`): atomic `TEST_ONLY` and real nonblocking commits returned `0`, the framebuffer latched, DSI-1 became enabled, and the RM panel reported `CTRL_ENGINE=ON` plus `VIDEO_ENGINE=ON`. Clear `049` and Silver `047`/`049` with SPMI pinctrl bind SGM38120 at `0-0035` with `DRIVER=sgm38120`, and Clear `048b`/`051`/`052` plus Silver `049` prove Cesta DSI votes, RM video clocks, accepted DSI command tx, DSC/topology toggles, and command-DMA success are all present while the panel remains dark. Corrected active-CRTC plane-only (`049f`) and no-`ALLOW_MODESET` current-state atomic (`053`) both fail `EINVAL`, while plane property parsing (`050`) shows plane `86` supports linear `XR24`/`AR24`; therefore pure plane-only/no-modeset D3 is not viable on this RM path. Clear `054` confirms connector/sysfs brightness can be set to `16383` after an allowed full commit, but static inspection now shows `sde_backlight_device_get_brightness()` always returns zero, so `actual_brightness=0` is not meaningful evidence. Clear `058` and Silver `049` showed the rail gap: SGM binds and registers `SGM_L1M` through `SGM_L7M`, but no stock consumer opened those regulators after the accepted RM commit. Clear `060c` and Silver `050` then force-held the stock-observed display rails `SGM_L4M`, `SGM_L7M`, `SGM_L2M`, `SGM_L3M`, and `SGM_L1M` open before and after the same RM commit; `num_bl_frames` still stayed `0`. Clear `061` and Silver `052` then captured bounded SDE/DSI state with the rails held: RM resources, DSI register windows, clocks, Cesta votes, and command-DMA success were visible, but `evtlog_dump`, `hw_fence_status`, command-DMA frame fields, Cesta SCC fields, and `num_bl_frames` did not advance. The active blocker has moved deeper than generic SGM rail enablement into the RM panel/video kickoff path, not connector/mode selection, SGM chip probe, Cesta votes, format/modifier constraints, ftrace availability, exported brightness values, or the stock-observed rail consumers by themselves.**

Latest update: Silver `071`, `072`, `074`, `075`, `076`, `078`, and `080` moved the RM69260 blocker past CRTC event-file access, the simple stock `HWDeviceDRM::NullCommit` mimic, the stock PowerOn fence path, DEMURA panel-feature cloning, CRTC idle-PC disable, same-fd child-core observation, and downstream MSM/SDE event subscription. The known-good commit still latches connector `62` / CRTC `164` / plane `86`, full-screen geometry, brightness `16383`, RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`, Cesta `dsi0` votes, command-DMA wait/ISR cleanup, repeated video-mode vblank IRQs, CRTC frame-event work, and encoder commit completion. `071` proved stage0 root can read `/sys/class/drm/card0-sde-crtc-*`: `retire_frame_event` becomes nonzero once, while `VSYNC`, measured fps, and frame count stay dead. `072` then accepted a stock-like connector/CRTC pre-null modeset before the framebuffer commit. `074` fixed the CRTC `OUT_FENCE_PTR` userland fd type, requested connector `RETIRE_FENCE` and CRTC `OUT_FENCE_PTR` around both the pre-null and framebuffer atomic commits, and both returned real fds that signaled (`null_modeset` connector `8` / CRTC `9`; atomic connector `8` / CRTC `10`). `075` confirmed connector `62` has an immutable `DEMURA_PANEL_ID` blob (`0122e70000000471`), but cloning it into the null modeset made atomic `TEST_ONLY` fail with `EINVAL`. `076` proved `idle_pc_state=2` is accepted and keeps Silver RM engines on; `078` proved the active DRM latch persists inside the committing child on the same DRM fd. `080` registered six downstream events (`crtc_power`, `sde_power`, `idle_notify`, `histogram`, `panel_dead`, `sys_backlight`) and observed power/backlight event delivery around the same accepted pre-null and framebuffer commits. The remaining negative is now specific: no sustained `VSYNC`, no measured FPS/frame count after the framebuffer commit, no `num_bl_frames`, command-DMA frame fields remain `0000`, and exact `frame_done`/`retire`/`vsync` trace terms stay absent. Stock Android logs still show SDM/HWC power/refreshrate/panel-feature activity that stage0 does not reproduce. The user's possible later Silver rainbow sighting remains a timing clue, not proof of stable scanout; repeat it only with stronger evidence before calling D3 visible.

Clear `098` through `107` then closed the remaining generic KMS-lifetime and scalar panel-feature branches on the HID lane. `102` parsed plane `86` `IN_FORMATS` and confirmed linear `XR24`/`AR24`/`AB24` support; `103` and `104` proved stock-SDM-style all-plane pre-null pruning can unset all 12 target-CRTC planes before the accepted framebuffer commit; and `105` kept the target commit in the foreground process on the same DRM fd. In `105`, all-plane pre-null `TEST_ONLY` and real commits succeeded, the AB24 target atomic `TEST_ONLY` and real commit succeeded, stock fence fds were returned, and foreground samples at 0/3/15 seconds kept connector `62`, CRTC `164`, plane `86`, `ACTIVE=1`, `fb=256`, and a full `0,0,1260,2800` box latched. `106` mapped the live Clear panel-feature surface: connector `62` had 30 properties, CRTC `164` had 60, connector `DEMURA_PANEL_ID` was immutable blob `79` (`0122e70000000471`), `dspp_caps` was blob `192`, and the CRTC SPR/DEMURA/RC feature properties were present with zero values, including `SDE_DEMURA_BACKLIGHT_V1` as a `0..4294967295` range. `107` then tried the standalone CRTC `SDE_DEMURA_BACKLIGHT_V1=16383` atomic write before the known liveness anchor; the property existed, but atomic `TEST_ONLY` failed with `EINVAL`, so no real scalar write was attempted. Across `105` through `107`, the same foreground AB24/all-plane anchor still accepted and latched while `num_bl_frames=0`, bounded `framedone` hits stayed absent, `VSYNC`/FPS counters stayed dead, and command-DMA frame accounting did not advance. Treat unused-plane cleanup, foreground fd lifetime, linear framebuffer format, LP/brightness/idle-PC, stock-fence waits, panel-feature inventory, and standalone CRTC demura-backlight as closed. `bootimg-d6-clear-drm-rm69260-panel-feature-reset-crtc-hid-108`, fallback batch-reset `bootimg-d6-clear-drm-rm69260-panel-feature-reset-batch-crtc-hid-110`, and reset-in-null `bootimg-d6-clear-drm-rm69260-panel-feature-reset-in-null-hid-111` have passed Pink/Windows installed-mode safety but remain pending for Clear/macOS same-boot HID execution; `bootimg-d6-clear-drm-rm69260-panel-feature-real-hid-109` is built/staged and remains unrun on Pink. When serial `00339362A001843` returns, run the staged individual ResetPanelFeatures-style zero/null CRTC sequence first, then use the reset-in-null, batch, or source-shaped panel-feature real-commit variant based on that result rather than building another generic KMS or scalar property variant.

Reset-family closure, 2026-04-30 UTC: the pending Clear reset artifacts described above have now run. `108` ran the individual ResetPanelFeatures-style CRTC writes and all seven failed `TEST_ONLY` with `EINVAL`, while the foreground AB24/all-plane anchor still accepted and returned Android. `111` folded all seven reset properties into the null commit and failed pre-null `TEST_ONLY`; `112` isolated the failure to `SDE_DEMURA_BOOT_PLANE_V1`; `113` removed that boot-plane member and accepted both pre-null null commits plus the foreground AB24 target commit, but `num_bl_frames` stayed `0`, bounded `framedone` stayed absent, and RM state returned `CTRL_ENGINE = OFF`. Static `libsdedrm` decode then identified the stock `DRMPanelFeatureMgr::ResetPanelFeatures` mappings as only the SPR init and DEMURA init feature pair for this panel (`SDE_SPR_INIT_CFG_V2` enum `171` / feature `5`, `SDE_DEMURA_INIT_CFG_V3` enum `144` / feature `8`). `114` used just that stock-mapped pair (`mask=0x3`) inside the null commit with stock retire/out-fence requests around both null and target commits. Null `TEST_ONLY`, null real, target AB24 `TEST_ONLY`, and target real commits all returned `0`, both returned fence fds signaled, and Android returned with `sys_boot_completed=1`; the negative remained exact: `VSYNC=0`, frame count zero, `num_bl_frames=0`, no bounded `framedone`, and post-RM `CTRL_ENGINE = OFF` / `VIDEO_ENGINE = OFF`. Reset-in-null and stock fence waits are therefore closed as sufficient causes; the next payload should come from a named stock SDM panel-feature, display-power, refresh, frame-event, or video-engine side effect rather than another reset mask.

`vm_request_state` closure, 2026-04-30 UTC: static `libsdedrm` decode found stock `HWPeripheralDRM::PowerOn` writing CRTC `vm_request_state=1` before the base PowerOn/null-commit path. Follow-up static correction, 2026-05-04 UTC: CRTC op `0x3b` maps to `idle_pc_state`, while `vm_request_state` maps to op `0x3d`; the `115` through `118` probes remain valid because the harness set the named DRM property directly. `115` was a build-configuration miss because it omitted the display module load list and therefore had no `/dev/dri/card0`; `115b` rebuilt with the display-capable module list, accepted `vm_request_state=1` in the stock-shaped null commit, latched current value `1`, then failed the following AB24 target `TEST_ONLY` with `EINVAL` when `vm_request_state=1` was repeated on the framebuffer request. `116` kept `vm_request_state=1` only in the null commit and still failed the target `TEST_ONLY` with `EINVAL`; `117` explicitly set target `vm_request_state=0` and still failed; `118` tried null-only `vm_request_state=2/vm_req_acquire` and failed the null `TEST_ONLY` itself. All runs returned safely to Android on Clear. Treat `vm_request_state` as closed for the D3 unlock: value `1` is accepted only in the null commit but poisons the next framebuffer validation, target clear does not recover it, and value `2` is rejected at null validation. The next work should name a different SDM/HWC side effect, not another VM-request variant.

Stock-oracle/CWB closure, 2026-04-30 UTC: the Clear stock Android oracle bundle at `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle/20260430T123139Z-clear-stock-sf-sdm-oracle` confirms the active display as 1260x2800 at 120 Hz, video primary, topology `7`, full ROI, UBWC device layers, and SDM's `CWB_TARGET` table. Direct stock KMS dumping from `/dev/dri/card0` is blocked by Android SELinux/no-root policy. Static `libsdmdal`/`libsdedrm` decode shows the repeated stock `SetupConcurrentWriteback: Tear down the Concurrent Writeback topology` line is `DRMAtomicReq::Perform(0x48, cwb_connector, 0)`: connector `CRTC_ID=0` on the writeback connector. Neighboring op `0x40` is connector `RETIRE_FENCE`. This closes CWB teardown as the likely D3 unlock; the next source-informed payload should target display-power, video-engine, frame-event, or a stock panel-feature side effect rather than writeback/topology cleanup.

Stock idle-PC-enable closure, 2026-04-30 UTC: static `HWPeripheralDRM::PowerOn` decode showed stock writes CRTC `idle_pc_state=1` before the base PowerOn/null-commit path, so Clear tested that exact value instead of the earlier liveness-anchor `idle_pc_state=2`. `119` proved the value accepts and latches but was killed by a too-short 40 second stage0 control window. `120` rebuilt with a longer control window and completed: null `TEST_ONLY`, null real, target AB24 `TEST_ONLY`, and target real nonblocking atomic commits all returned `0`, with connector `62`, CRTC `164`, plane `86`, `ACTIVE=1`, `fb=256`, and full 1260x2800 geometry latched. `121` (`bootimg-d6-clear-drm-rm69260-idlepc-enable-compact-postread-hid-121`, `boot.img sha256=eaf81d8db1e07f206ba0b7c79b144ecdb1dcdd8cfa511eb0d9f943802fbfd525`, evidence `20260430T131734Z-...-orchestrator`, `20260430T131738Z-...`, and `20260430T132014Z-...`) added post-hold readbacks and is the closure-quality result: after the committing fd closed, connector/CRTC/plane state released, `num_bl_frames=0`, RM engines were off, CRTC0/2 `VSYNC=0`, measured FPS stayed `0.0` with frame count `0`, and only the known one-time CRTC0 retire timestamp appeared. Treat stock idle-PC enable as accepted-but-insufficient and closed; do not build more idle-PC enum variants. The next source-informed payload should target a different stock SDM/HWC side effect.

Stock 144-to-120 mode-transition update, 2026-04-30 UTC: the stock Android oracle showed RM69260 mode programming at 144 Hz before the default 120 Hz transition, so Clear `122` added a pre-null/target refresh split to `drm-target-smoke`. `bootimg-d6-clear-drm-rm69260-mode144-to-120-hid-122` (`boot.img sha256=983365a01d42c4050add0a48bc0651690acdfdf637b498cf93e899f2b6d76c81`, evidence `20260430T135428Z-...-orchestrator`, `20260430T135431Z-...`, and `20260430T135707Z-...`) used `1260x2800x144vid` for the PowerOn-shaped pre-null commit and `1260x2800x120vid` for the foreground AB24 target. The pre-null 144 Hz `TEST_ONLY` and real commits returned `0`; the target 120 Hz AB24 `TEST_ONLY` and foreground nonblocking real commit also returned `0`; foreground samples through 15 seconds kept connector `62`, CRTC `164`, plane `86`, `ACTIVE=1`, `fb=192`, and full-screen geometry latched. After the fd closed, state released, `num_bl_frames=0`, RM engines were off, `VSYNC=0`, measured FPS/frame count stayed zero, trace had eight vblank hits but no frame-done or retire hits, and kmsg showed `dsi_conn_post_kickoff` / `Connector Post kickoff failed rc=-22`. There was no retained stage0 `dsi_display_set_mode` or `send_refreshrate_cmd` line; the later 120 Hz mode-set line in post evidence is stock Android after handoff. Treat the 144-to-120 KMS transition as accepted-but-insufficient and closed; the 2026-05-04 DSI connector postkickoff static decode below now classifies its `rc=-22` as a DFPS/timing-DB transition branch rather than the current first-frame 120 blocker.

Clear postkickoff-kmsg diagnostic update, 2026-05-03 UTC: `bootimg-d6-clear-drm-rm69260-postkickoff-kmsg-hid-124` was built from the current clean local `main` source staged onto the Nothing builder because the local Mac lacks `aarch64-linux-gnu-gcc` and the builders' live checkouts are intentionally dirty. The resulting temporary `boot.img` is `sha256=0c2b2dfe3d030a878335134c3356e4e9461a7acd022bd41eb289ace4ed3b12c9`; builder provenance is `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-postkickoff-kmsg-hid-124/`, and the copied local image is `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-postkickoff-kmsg-hid-124/boot.img`. The first Clear run (`20260503T113603Z-...-orchestrator`, runner `20260503T113606Z-...`, post-Android `20260503T114128Z-...-postreboot`) reached fastboot handoff and enumerated the `Expose Stage0 HID` device, but the HID helper captured `input_report_count=0`, sent only `status`, and the runner timed out before noticing the phone had returned to fastboot. A manual fastboot reboot returned Clear to stock Android on slot `_a` with the expected Android 16 fingerprint. The longer rerun (`20260503T114250Z-...-rerun-orchestrator`, runner `20260503T114253Z-...-rerun`, post-Android `20260503T114821Z-...-rerun-postreboot`) confirmed the same endpoint-level failure: the HID device enumerated, but macOS `IOHIDDeviceSetReport` returned `0xe00002c2` for both `status` and `reboot`, no input reports arrived, the runner cleanly classified `result=fastboot`, and a fastboot reboot again returned Clear to stock Android on slot `_a`. Android post-capture did not retain stage0 pmsg/logcat-last data in either run, so `124` is survivability and host-control evidence only, not postkickoff payload evidence.

Clear ACM rerun `bootimg-d6-clear-drm-rm69260-postkickoff-kmsg-acm-125` then ran the same postkickoff payload over CDC ACM and supersedes `124` as the diagnostic record. The image (`boot.img sha256=21b5bdcfcd483eac6bb156b503d281581e472505718994813813c56251460029`) was built from the same payload source (`expose-tool.c` sha256 `55a077a2a36cf284d944c2ddd8446b92ab3fbce088bf645877fd86495d1982b7`, RC sha256 `6be3669cae8bbafc213cc52507b38da108494c51379cbfd932cd3d47d6f7cdec`) with `native_init_stage0_usb_gadget_hid=0`. Builder provenance is `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-postkickoff-kmsg-acm-125/`, local image path is `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-postkickoff-kmsg-acm-125/boot.img`, and evidence is rooted at `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T120139Z-d6-clear-drm-rm69260-postkickoff-kmsg-acm-125-orchestrator/`. The host serial console used `/dev/cu.usbmodem2101`, read 118737 bytes, sent `status` and `reboot` successfully, and the runner returned Clear to stock Android on slot `_a`. The payload completed (`payload_done script=/expose-rc lines=48 failures=0`) and records the failure precisely: the foreground target atomic commit returned ok and briefly latched connector `62`, CRTC `164`, plane `86`, `ACTIVE=1`, fb `192`, full `1260x2800` geometry, and Cesta `dsi0 en:1`, but `num_bl_frames=0`, CRTC0 `VSYNC=0`, FPS/frame count stayed zero, trace had vblank IRQ hits but no `frame_done` or `retire` hits, RM engines were already off by post15, and kmsg captured `dsi_display_set_mode` for `fps=144` followed by `failed to dfps update host_0, rc=-22`, `DSI dfps update failed, rc=-22`, `failed to set mode`, `dsi_conn_post_kickoff ... failed to dfps update rc=-22`, and `sde_kms_complete_commit ... Connector Post kickoff failed rc=-22`. Treat the 144-to-120 stock-like path as narrowed to the DSI DFPS/mode-update failure after accepted KMS, not as D3 visible or as a reason to instrument the first-frame 120 branch again.

Clear ACM first-frame mode isolation update, 2026-05-03 UTC: `bootimg-d6-clear-drm-rm69260-mode120-firstframe-acm-126` (`boot.img sha256=9db1f4224cb2d83618bf47fac9bf93e9725b890934e97267f498279b8f9166e3`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T121647Z-d6-clear-drm-rm69260-mode120-firstframe-acm-126-orchestrator/`) and `bootimg-d6-clear-drm-rm69260-mode144-firstframe-acm-127` (`boot.img sha256=72612250bee27b04e78692724bf39892e6f644a6d95bc46c328f89b3908afc8e`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T122715Z-d6-clear-drm-rm69260-mode144-firstframe-acm-127-orchestrator/`) both ran safely over ACM and returned Clear to stock Android on slot `_a`. `126` is the stronger liveness branch: the foreground `120 Hz` target atomic returned ok, latched the same connector/CRTC/plane/full-screen state, emitted only `dsi_display_set_mode ... fps=120`, had no `dsi_conn_post_kickoff` or `sde_kms_complete_commit` error hits, and kept RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON` plus Cesta `dsi0 en:1 pwr_override:1` through post15/posthold. Its negative remained exact: `num_bl_frames=0`, `VSYNC=0`, measured FPS `0.0`, frame count `0`, trace vblank hits but no `frame_done` or `retire`, and command-DMA frame accounting stayed `0000`. `127` proves first-frame `144 Hz` is not the route: the target atomic still returned ok, but kmsg captured `dsi_display_prepare ... DMS not supported on first frame`, RM engines were off through post15/posthold, and the same frame counters stayed dead. The RM69260 blocker has moved past the DFPS `rc=-22` branch: first-frame 120 can keep the video engine nominally on, but the panel/video path still does not produce frames. Next work should focus on the missing frame-start/frame-done side effect in the 120 Hz first-frame branch, not another refresh transition or first-frame 144 attempt.

DSI connector postkickoff static closure, 2026-05-04 UTC: stock `msm_drm.ko` decode of `dsi_conn_post_kickoff()` (`0x159d68`) shows the `failed to dfps update rc=-22` line comes from `dsi_ctrl_timing_db_update()` in the connector post-kickoff path when display state bit `0x10` is set; the same function then optionally waits for dynamic-refresh completion and clears dynamic-refresh state under bit `0x20`, clears both state bits, and only toggles AVR setup if the caller requests it. The run `125` failure is therefore the 144-to-120 dynamic-refresh/timing-DB branch, not a fresh display-start side effect for the first-frame 120 path. Runs `126`, `129`, `131`, and later first-frame-120 closures already had zero `dsi_conn_post_kickoff` / `sde_kms_complete_commit` error hits while still failing `num_bl_frames`, measured FPS, and visible text. Close further DSI connector postkickoff/DFPS-error instrumentation as a next build target unless a future live trace shows that branch on the first-frame 120 path.

Clear ACM 120 Hz refresh-command closure, 2026-05-03 UTC: `bootimg-d6-clear-drm-rm69260-mode120-refresh-after-commit-acm-128` (`boot.img sha256=0b8ff1bf6ceb73b93d101b74e074ecba9b3236e1c3643f507d46eb2ff3d1c0eb`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T124330Z-d6-clear-drm-rm69260-mode120-refresh-after-commit-acm-128-orchestrator/`) added the stock `15010040000002fe00150100000000023701` 120 Hz DCS refresh command after the first-frame 120 foreground target. It ran safely and returned Clear to stock Android, but it also exposed a payload timing mistake: the RC-level `tx120` write executes only after `drm-target-smoke` finishes its internal 75 second foreground hold and closes the committing DRM fd. By the time the command was sent, RM `CTRL_ENGINE` / `VIDEO_ENGINE` were off and Cesta `dsi0 en:0`; this is therefore a closure of the RC-level approach, not a valid live-refresh test. `bootimg-d6-clear-drm-rm69260-mode120-refresh-during-hold-acm-129` (`boot.img sha256=25dde925cc7052f795c7cb5ba42689031c01757732bffce0faf217edd390ced1`, replacement kernel `sha256=303e62f18b0faecacec353d51050c90b7beb44683ee981e7055bddc26f8c80ac`, payload tool `sha256=56772b91cab97475015682340373b09dc0d4b1c634405bc8e39e8ee4682b3f64`, payload RC `sha256=a6915d3ecca3f7227d39d7dada6cc0a62aaec3ec6dc16aae4901cfc40307490b`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T125442Z-d6-clear-drm-rm69260-mode120-refresh-during-hold-acm-129-orchestrator/`) added a `stock-mode120-firstframe-refresh120-real-compact` internal target option so the same DCS refresh command runs while the foreground fd is live. That live write succeeded (`last_cmd_tx_sts:0x1`, command-DMA success at nonzero line values), kept connector `62` / CRTC `164` / plane `86` / `fb=71` latched, and preserved RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON` plus Cesta `dsi0 en:1` through posthold. It still did not start scanout: `num_bl_frames=0`, `VSYNC=0`, frame count fell back to `0` by post3, trace had vblank hits but no `frame_done`, `retire`, or `vsync`, kmsg had only `dsi_display_set_mode ... fps=120`, and there were no `dsi_conn_post_kickoff` / `sde_kms_complete_commit` errors. Treat the stock 120 Hz refresh command as accepted-but-insufficient on the live first-frame 120 branch; do not rerun it outside the foreground window.

Clear ACM first-frame 120 Hz trace-wide closure, 2026-05-03 UTC: `bootimg-d6-clear-drm-rm69260-mode120-trace-wide-acm-130` (`boot.img sha256=8a46de4721f42dc46b3ec538bc24f5b76ca9c01b0ad0803aede12d86f78c1a1d`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T131200Z-d6-clear-drm-rm69260-mode120-trace-wide-acm-130-orchestrator/`) ran safely but is only an RC timing-negative: without the 4 second card0 settle delay used by the successful first-frame payloads, `drm-target-smoke` failed at `atomic_cap` with `errno=25`, leaving RM engines and Cesta off for the later samples. `bootimg-d6-clear-drm-rm69260-mode120-trace-wide-acm-131` (`boot.img sha256=37d80dec0fa711146d0c35c9ee0bef044582dd7dd24779656caef913695936e6`, replacement kernel `sha256=7a7296b1a88baf7f967fdf7abc476dfe3c7ee743779ab65edc88ce1b4a7c6b91`, payload tool `sha256=56772b91cab97475015682340373b09dc0d4b1c634405bc8e39e8ee4682b3f64`, payload RC `sha256=a5247ef36bafbee52197cfdbd4f162bd7f8ed721c2eb58bc024913989ecac82b`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T132142Z-d6-clear-drm-rm69260-mode120-trace-wide-acm-131-orchestrator/`) restored that settle delay and completed with `payload_done ... failures=0`. The foreground `stock-mode120-firstframe-real-compact` request returned `compact=r=ok,st=atomic_foreground,m=target-atomic-foreground-nonblock,t=62:164:86:1260x2800:AB24:71:e0`; it selected `1260x2800x120vid`, latched connector `62`, CRTC `164`, plane `86`, `fb=71`, full-screen geometry, and by post3/post15/posthold had RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`, command-DMA success at nonzero lines, and Cesta `dsi0 en:1`. The widened trace proves the 120 Hz first-frame branch reaches `sde_crtc_commit_kickoff`, `_sde_encoder_kickoff_phys`, `dsi_kickoff_msg_tx`, `dsi_ctrl_hw_cmn_kickoff_command`, `sde_crtc_frame_event_work`, `sde_fence_signal`, repeated video vblank IRQ/callbacks, `dsi_ctrl_dma_cmd_wait_for_done`, and `dsi_ctrl_isr`; it also records `_sde_encoder_wait_timeout` events. The negative is now equally specific: `num_bl_frames=0`, userspace `VSYNC=0`, measured FPS/frame count return to zero, exact `frame_done` / `framedone` / `retire` / `signal_frame` / `vsync` trace terms stay absent, and kmsg still has no `dsi_conn_post_kickoff` or `sde_kms_complete_commit` error. The next display probe should target the named stock side effect that arms frame-done/retire progression after this already-proven SDE/DSI/vblank path, not more broad tracing of the same first-frame 120 branch.

Clear ACM live vid-on/brightness update, 2026-05-03 UTC: `bootimg-d6-clear-drm-rm69260-mode120-vidon-during-hold-acm-132` (`boot.img sha256=09fec06454b7aa4cd023094fb9046dd5fdc44911fc82a14771c0ebeac3eae367`, replacement kernel `sha256=1e97bfb9ee8142a51c4e5f865af2bcf69e616072106093264db0b6fb5f191d42`, payload tool `sha256=f8c8234552effdbcb15848ec7f21109be08c06df44a33f3595ad934b6f15adf6`, payload source `sha256=e562f3d83299410d3efbecf0e06c6568eabf529184a0a18ed46b3d29625907e3`, payload RC `sha256=79d562a8bf2521112008c9728cea461a88a5ca8e219609924c78406c258c1cc1`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T134123Z-d6-clear-drm-rm69260-mode120-vidon-during-hold-acm-132-orchestrator/`) replayed the DT-extracted 48-packet RM69260 video-on sequence from inside `drm-target-smoke` while the first-frame 120 Hz foreground fd was still live. It ran safely and returned Clear to stock Android on slot `_a`; the foreground request stayed on the proven tuple (`compact=r=ok,st=atomic_foreground,m=target-atomic-foreground-nonblock,t=62:164:86:1260x2800:AB24:71:e0`), all 48 writes succeeded, DSI-1 changed from `enabled=disabled` before vid-on to `enabled=enabled` after vid-on, command-DMA success used nonzero line fields, `RETIRE_FRAME_TIME` became nonzero, and RM/Cesta stayed on. The negative stayed decisive: `actual_brightness=0`, `num_bl_frames=0`, userspace `VSYNC=0`, measured frame count returned to zero, and trace still lacked `frame_done`, `framedone`, `retire`, or `vsync` hits. `bootimg-d6-clear-drm-rm69260-mode120-vidon-brightness-during-hold-acm-133` (`boot.img sha256=5f34bdbc8808e162de5688f409fb8ba48fea8e411be930d861141795b9ff27bc`, replacement kernel `sha256=3b2de2866405932bfd622bab1085d31285cff0a78e5f397000b4b02c029bc96a`, payload tool `sha256=7bf2264d9389538b89d61590d0117b796faad2e567a0c618026ae5ac8ec83ab2`, payload RC `sha256=b0223a38dd8dead6f75592b09111942c3748611ad2ea5f294f432b4be9d6c1bd`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T135206Z-d6-clear-drm-rm69260-mode120-vidon-brightness-during-hold-acm-133-orchestrator/`) then added the full DCS brightness packet after vid-on in the same live foreground window. The brightness tx was accepted (`last_cmd_tx_sts:0x1`) and command-DMA again succeeded at nonzero lines, but `actual_brightness` stayed zero and all scanout negatives persisted. Treat live DT vid-on as a partial DSI-enable/retire-time side effect and live full brightness as accepted-but-insufficient; next work should target the remaining stock side effect that makes frame-done/retire/`num_bl_frames` progress, not another post-fd-close DCS replay or full-packet brightness retry.

Clear ACM stock PowerOn fence-offset closure, 2026-05-03 UTC: static `libsdmdal`/`libsdedrm` decode showed stock `HWPeripheralDRM::PowerOn` calls `DRMAtomicReq::Perform(0x32, display_id, sync_points)` before the base PowerOn path, and the DRM-side decode routes op `0x32` to CRTC `output_fence_offset` with a copied 136-byte SyncPoints payload. `bootimg-d6-clear-drm-rm69260-mode120-fence-offsets-acm-134` (`boot.img sha256=a9200ab26699b52ef8e024606c63f5a64717f6cc26464a23890df8de8ab66350`, replacement kernel `sha256=aa520a1c6f919d70ba171fb5713bc5c8dd347187070e0488dc8bfc84a687dd0d`, payload tool `sha256=d4f5cdf8968999ea228c99deb2b2c7c477feea0fc974a7a9ad09222c5f2540a6`, payload source `sha256=7755ab71362257c9f8cfedca73f680aced828f8ad16b44816d705792bd00b60c`, payload RC `sha256=71674fa0a8c5f1e88c53ed8c7f2fab57f27700e2a066ca6ebdf65a3780681f57`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T143323Z-d6-clear-drm-rm69260-mode120-fence-offsets-acm-134-orchestrator/`) added connector `RETIRE_FENCE`, CRTC `OUT_FENCE_PTR`, and a minimal source-shaped CRTC `output_fence_offset` SyncPoints pointer to the live first-frame 120 foreground request. The properties were present (`RETIRE_FENCE` `52`, `OUT_FENCE_PTR` `19`, CRTC `output_fence_offset` `167`, connector `RETIRE_FENCE_OFFSET` `53` logged only), and the `TEST_ONLY` request still passed, but the real foreground atomic failed with `EINVAL` (`ret=-1 errno=22`) before any latch. The connector retire fence fd still signaled, the CRTC out fence was absent, and post-failure state stayed dead: connector/plane released, RM engines off, Cesta `dsi0 en:0`, `num_bl_frames=0`, `VSYNC=0`, `RETIRE_FRAME_TIME=0`, measured frame count `0`, and no vblank/DSI ISR/command-wait/frame-done/retire trace hits. Treat this minimal SyncPoints replay as source-shaped but invalid for the real foreground commit; do not repeat the same `count=1 flags=3` `output_fence_offset` shape as a display-start attempt.

Clear ACM stock HWEvents/vblank closure, 2026-05-03 UTC: static stock `HWEventsDRM` decode showed additional event registrations beyond the earlier downstream event set plus the stock VSYNC path through `DRM_IOCTL_WAIT_VBLANK`. `bootimg-d6-clear-drm-rm69260-mode120-hwevents-acm-135` (`boot.img sha256=bc439bde3d8d151c7248d0a21053c84a609a9b2a11c28944e8f877973b6f8d1c`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T151349Z-d6-clear-drm-rm69260-mode120-hwevents-acm-135-orchestrator/`) proved the new registrations and vblank queue path but used a 40 second control window and killed the payload at post15, so it is partial evidence only. `bootimg-d6-clear-drm-rm69260-mode120-hwevents-longctl-acm-136` (`boot.img sha256=3c9e1d06a6df32b1c54a01ebe1e0f8021642e85324946468d6a24fde737548d0`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T152125Z-d6-clear-drm-rm69260-mode120-hwevents-longctl-acm-136-orchestrator/`) completed the same payload with a 120 second control window, then intentionally returned to fastboot and was manually rebooted back to stock Android on slot `_a`. The base downstream event registrations remained `6/7` (`ad_backlight` still `EINVAL`), and all five stock HWEvents candidates registered (`hw_recovery`, `mmrm`, `vm_release`, `vm_reclaim`, and COPR/status event `0x80000013`). The foreground first-frame 120 atomic returned `0` and kept the known connector `62` / CRTC `164` / plane `86` / `fb=71` latch with RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON` through posthold. The first wait-vblank ioctl before active scanout failed `EINVAL`, but later waits returned ok and delivered generic `DRM_EVENT_VBLANK` records: post15 read sequence `9` for CRTC `164`, posthold read sequence `11` for CRTC `164`, and kmsg grep retained seven wait-vblank lines. This is a real advance in CRTC-side event visibility: userspace `VSYNC` changed from `0` to `9052165360` at post15 and `21052206761` at posthold, while `RETIRE_FRAME_TIME` became `6043821663`. It is not a visible-display result: `AVR_STATUS` stayed `-61`, measured FPS still reported `0.0` with `frame_count:0`, `num_bl_frames=0`, exact panel frame-done/retire accounting remained absent, and no physical display text was observed. Treat stock HWEvents plus explicit wait-vblank as accepted and insufficient; the remaining blocker is now below generic CRTC vblank delivery, in the vendor video/panel frame-accounting path that increments `num_bl_frames` and arms real frame-done/retire progression.

Clear ACM SDM DisplayEvent closure, 2026-05-03 UTC: static `libsdmextension` decode shows SDM `DisplayEventIntfImpl::EnablePPEvent` maps `FrameDone` to event `0x08000011`; the earlier `0x80000013` event is COPR/status. `bootimg-d6-clear-drm-rm69260-mode120-sdm-events-longctl-acm-137` (`boot.img sha256=49a54d375bf97955c81439745d282fad0f480f3a1bd3f8b4c8a39795299de1d4`) and delayed-dispatch `bootimg-d6-clear-drm-rm69260-mode120-sdm-events-delay-acm-138` (`boot.img sha256=6b32d8ef8761aeb077b22cda6a200f17aa8312e2a721f507057e6edca7047b9c`) booted safely but were not classifiable because ACM evidence failed. The follow-up no-write wrapper fix plus durable metadata RC made the branch classifiable. `bootimg-d6-clear-drm-rm69260-mode120-sdm-events-durable-acm-139` (`boot.img sha256=f9b7e0da3c110ef65e50dc48bcf9bebc173a835777383b693db3d058372ffb77`) proved the durable channel but is invalid as display evidence because it was built through the generic built-in initramfs path and omitted the source-kernel/MSM-DRM module closure, so `/dev/dri/card0` was absent. `bootimg-d6-clear-drm-rm69260-mode120-sdm-events-durable-acm-140` (`boot.img sha256=030faaa527d5a237a4e32b8ddfdcf31a07297e27db1fb3727c78b4545f3eeb2c`, replacement kernel `sha256=e61df57e5949b1013ba0a67aa1b9a0af6d2d3c08d4328b71afe14c683f49dd7a`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T165542Z-d6-clear-drm-rm69260-mode120-sdm-events-durable-acm-140-nowrap-orchestrator/`) restored the source-kernel path and `msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:` load. The foreground first-frame 120 atomic returned ok on connector `62`, CRTC `164`, plane `86`, `fb=71`, and AB24; base MSM events registered `6/7`; all six SDM DisplayEvent candidates registered, including `frame_done` event `0x08000011`; and explicit wait-vblank again delivered generic vblank records. This is accepted and insufficient: durable evidence shows `num_bl_frames=0`, `fps: 0.0 frame_count:0`, trace greps for `frame_done`, `retire`, and `vsync` all had zero hits, and no on-device text proof was produced. Close SDM DisplayEvent/FrameDone registration as another CRTC/event-surface bridge that does not arm the vendor panel frame-accounting path.

DisplayEarlyWakeUp static target, 2026-05-03 UTC: static `libsdmdal.so` decode identifies `HWDeviceDRM::DisplayEarlyWakeUp()` as a distinct stock DAL side effect not covered by the prior early-EPT or event-registration probes. It calls private msm_drm ioctl `0x40106485` with a 16-byte request `{items_ptr, count=1}` pointing at a single `{enable=1, display_id}` item; the display id is sourced from the same HWDeviceDRM member that maps to the active CRTC id in adjacent PowerOn paths, so the stage0 probe uses CRTC `164`. The new `stock-mode120-firstframe-early-wakeup-real-compact` target invokes this ioctl immediately before the real first-frame 120 Hz foreground atomic request, and `expose-drm-rm69260-mode120-early-wakeup-target.rc` persists `/metadata/aconfig/expose-clear-d3-early-wakeup-*` evidence alongside RM frame counters, CRTC retire/vsync files, trace greps, and the ioctl result. The first source-kernel Clear run, `bootimg-d6-clear-drm-rm69260-mode120-early-wakeup-durable-acm-141` (`boot.img sha256=94e5e60135e4e65ede72c86fbfa7d0c0f9c147309469747ddab71120a07de9bb`, evidence `20260503T172904Z-d6-clear-drm-rm69260-mode120-early-wakeup-durable-acm-141-nowrap-orchestrator` plus post-Android durable pull `20260503T173551Z-post-d6-clear-drm-rm69260-mode120-early-wakeup-durable-acm-141`), is invalid as display evidence: the payload ran and durable metadata worked, but `/dev/dri/card0` was still absent when the target's 8-second resource wait expired (`step=open`, `errno=2`, `waited=9`), so the early-wakeup ioctl was never reached and retained `payload_msm_display_early_wakeup` hits were zero. The RC now durably waits up to 60 seconds for `card0` and gives the target a 60-second resource window before reclassification; do not draw a display conclusion from `141`.

DisplayEarlyWakeUp closure, 2026-05-03 UTC: `bootimg-d6-clear-drm-rm69260-mode120-early-wakeup-waitcard0-acm-142` (`boot.img sha256=b48ba9ee9e073dfaa9faf0b8c8568b677e316fa3a2fa5dca3fdfc54fddb5fc96`, replacement kernel `sha256=8cf6d7c5c01c1bdc3003f41f0cf0782c492d0b115af64b24b0c6d368b0ebaf65`, payload tool `sha256=757e5fdfb1c44a826283c43f9c0a0940c13814451e1a1044f9d026ac38a05533`, payload RC `sha256=fad2aa44965a0b0e6130f0d1e45de6073a0bce73c926f226fa635fc791af1351`) reran the source-kernel Clear target with durable `card0` readiness. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T174812Z-d6-clear-drm-rm69260-mode120-early-wakeup-waitcard0-acm-142-nowrap-orchestrator/` plus post-Android durable pull `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T180050Z-post-d6-clear-drm-rm69260-mode120-early-wakeup-waitcard0-acm-142/`; the serial console captured 132913 bytes, the boot runner classified `fastboot`, and Clear was manually rebooted to stock Android on slot `_a`. The durable `card0` wait found `/dev/dri/card0`, the private ioctl reached `payload_msm_display_early_wakeup ... display=164 enable=1 count=1 req=0x40106485 ret=0 errno=0`, and the foreground `stock-mode120-firstframe-early-wakeup-real-compact` atomic returned ok on connector `62`, CRTC `164`, plane `86`, mode `1260x2800x120vid`, AB24 `fb=71`, brightness `16383`, LP `0`, and CRTC `idle_pc_state=1`. The retained negative did not move: post-run `num_bl_frames=0`, `VSYNC=0`, `fps: 0.0 frame_count:0`, command-DMA frame fields stayed `0000`, RM engines and Cesta were off after the foreground fd closed, and trace greps still had zero `frame_done`, `retire`, and `vsync` hits while vblank/DSI wait/DSI ISR activity was present. Close `HWDeviceDRM::DisplayEarlyWakeUp()` as accepted-but-insufficient for D3/D6; the remaining Nothing display blocker is still the vendor video/panel frame-accounting path below generic CRTC vblank, DSI command wait/ISR, SDM event registration, and this DAL display-power wakeup.

NotifyExpectedPresent closure, 2026-05-03 UTC: static stock `HWDeviceDRM::NotifyExpectedPresent(unsigned long, unsigned int)` decode showed that the earlier `MSM_EARLY_EPT` probe shape was incomplete. Stock sends private msm_drm ioctl `0x40186486` with a 24-byte payload `{expected_present_time_ns, frame_interval_ns, display_id, type=70}`, where `display_id` is the same active CRTC/display id used by `DisplayEarlyWakeUp`, not connector `62`. `bootimg-d6-clear-drm-rm69260-mode120-expected-present-acm-143` (`boot.img sha256=d0f11d8d53777e81117e04dcf4257c770af111ec4d05c9af9478be778dbd05a0`, replacement kernel `sha256=66e8cfd65aea443278f41e5b419f87d7aba8fd53d3c7a2c6fd47c72fca79572f`, payload tool `sha256=591082747ee27f9ed8e68678a0259c5a447ca51f0baba56761c08e9b16caf79e`, payload RC `sha256=697511b7c5b9738d13cfb487eac0361d555ee82fba4b476c74f910afd09da236`) ran this stock-shaped expected-present hint plus `DisplayEarlyWakeUp` immediately before the foreground first-frame 120 atomic. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T182450Z-d6-clear-drm-rm69260-mode120-expected-present-acm-143-nowrap-orchestrator/` plus post-Android durable pull `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T183332Z-post-d6-clear-drm-rm69260-mode120-expected-present-acm-143/`; the host ACM opened but captured zero bytes, the boot runner classified `fastboot`, and Clear was rebooted back to stock Android on slot `_a`. Durable metadata proves `card0` was present immediately, `payload_msm_expected_present_hint ... display=164 offset_ms=80 interval_ns=8333333 type=70 req=0x40186486 ret=0 errno=0`, `payload_msm_display_early_wakeup ... req=0x40106485 ret=0 errno=0`, and the foreground `stock-mode120-firstframe-expected-present-early-wakeup-real-compact` atomic returned ok on connector `62`, CRTC `164`, plane `86`, mode `1260x2800x120vid`, AB24 `fb=71`, brightness `16383`, LP `0`, and `idle_pc_state=1`. The dark counters remained exact: `num_bl_frames=0`, `VSYNC=0 AVR_STATUS=-32`, `fps: 0.0 frame_count:0`, command-DMA frame fields `0000`, post-fd-close RM `CTRL_ENGINE = OFF` / `VIDEO_ENGINE = OFF`, and Cesta `dsi0 en:0` with only `pwr_override:1`. Close stock `NotifyExpectedPresent` as accepted-but-insufficient; the old connector-only early-EPT closure is superseded by this stock-shaped display-id/type-70 result.

Clear/ACM bridge/post-enable trace update, 2026-05-03 UTC: DTBO inspection of the Clear raw readback `ReadBack_COM3_0x43cb8c00_dtbo_a_dtbo.img` found an Android DT table with 128 entries and no `mdss-dsi-post-panel-on-command` / `mdss-dsi-post-on-command` strings. Follow-up selected-entry inspection on N-SILVER found that the active `dtbo_idx=49` RM69260 video node has no separate `qcom,mdss-dsi-on-command` payload; it only has `qcom,mdss-dsi-on-command-state`, and its `qcom,vid-on-commands` are 48 packets / 430 bytes / SHA-256 `d70d3a3229ca916a5012c90ae3b95f759839f378d8a5070a999ee9e31cc8370c`, exactly matching the existing foreground vid-on replay. `bootimg-d6-clear-drm-rm69260-mode120-bridge-postenable-acm-144` (`boot.img sha256=ffd06ae033c47f62ce8f5605a844aced5d8fd2b403addfa2b55183e53b8c93fe`, replacement kernel `sha256=f974a6146c997f106e5c48759b97841fa093d08032054aaa9f7f61ec50592744`, payload RC `sha256=7870935671b24d113f27b672e87a752ab338ecc0a397054f9e95f837846063dc`) reran the strongest first-frame 120 branch with expected-present, early-wakeup, bridge/post-enable kmsg greps, and durable `/metadata/aconfig/expose-clear-d3-bridge-postenable-*` files. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T190258Z-d6-clear-drm-rm69260-mode120-bridge-postenable-acm-144-nowrap-orchestrator/` plus post-Android durable pull `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T191145Z-post-d6-clear-drm-rm69260-mode120-bridge-postenable-acm-144/`; the boot runner classified `fastboot`, then Clear was rebooted to stock Android on slot `_a`. The new fact is temporal: while the foreground DRM fd was alive, the target atomic returned ok, `payload_msm_expected_present_hint` and `payload_msm_display_early_wakeup` both returned `0`, DSI-1 became `enabled=enabled`, RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`, Cesta `dsi0 en:1 vote_state:1 aoss_cp_level:4`, command-DMA line counters advanced, `RETIRE_FRAME_TIME` became nonzero, and one immediate FPS sample reported `frame_count:1`. The remaining negative is still decisive: `num_bl_frames=0`, userspace `VSYNC=0 AVR_STATUS=-61` during the live hold, measured FPS returned to zero, command-DMA frame fields stayed `0000`, and after the foreground fd closed the p0/p5 samples released to `ACTIVE=0`, RM engines off, Cesta `dsi0 en:0`, `VSYNC=0 AVR_STATUS=-32`, and `fps: 0.0 frame_count:0`. Tracefs enable/marker writes were mechanically inconclusive (`EINVAL`/`EBADF`), and kmsg still had no `dsi_bridge`, `DSI_CMD_SET_ON`, or `DSI_CMD_SET_POST_ON` hits beyond the usual `dsi_display_set_mode ... fps=120`. This keeps the blocker below accepted KMS, live video-engine enablement, CRTC retire/vblank plumbing, expected-present, early-wakeup, selected DT vid-on/brightness replay, and any absent DT post-on or separate RM on-command payload.

Bpp-mode closure, 2026-05-03 UTC: static `DisplayBuiltIn::SetBppMode(unsigned int)` decode found the next unclosed source-backed side effect after bridge/post-enable. Stock calls the hardware path, then `DisplayBase::ReconfigureDisplay()`, and cycles display state; live Clear inventories show connector `62` exposes connector property `bpp_mode` as enum `0/none`, `1/dsi_24bpp`, `2/dsi_30bpp` with current value `0`. `bootimg-d6-clear-drm-rm69260-mode120-bpp24-reconfigure-acm-145` (`boot.img sha256=6ad1eae831a9942b95e8be51ba3bdda0c91246baac475652f96186efbc7ec664`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T213455Z-d6-clear-drm-rm69260-mode120-bpp24-reconfigure-acm-145-nowrap-orchestrator/` plus post-Android durable pull `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T214417Z-post-d6-clear-drm-rm69260-mode120-bpp24-reconfigure-acm-145/`) wrote `bpp_mode=1`, used `pre_disable=1` as the stage0 approximation of the stock blank/reconfigure cycle, and kept stock-shaped `NotifyExpectedPresent` plus `DisplayEarlyWakeUp` before the first-frame 120 atomic. The atomic returned ok, but the pre-disable approximation was actively worse than the bridge/post-enable baseline: durable hold state had RM `CTRL_ENGINE=OFF` / `VIDEO_ENGINE=OFF`, command-DMA frame fields `0000`, `num_bl_frames=0`, `VSYNC=0 AVR_STATUS=-61`, and FPS `0.0 frame_count:0`.

Clear `146` then isolated bpp from the pre-disable approximation. `bootimg-d6-clear-drm-rm69260-mode120-bpp24-acm-146` (`boot.img sha256=69d897ef1692704a7e6532e893038e1a68f526cb675a871963f4fcafeb16452d`, replacement kernel `sha256=ab196cadd6b39baabbeafd4de15aaaa65cd1993137c356ab388c7e9d7c9e2e00`, payload tool `sha256=0a2b64f927ce9141486e15775ba8de72e9cb67288ef84ad202d5c19ecfdf9d74`, payload RC `sha256=b7c90c9ce221df9036d4278ecfd0ec4ac883151f412f63a7aaa1712d29394f28`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T215047Z-d6-clear-drm-rm69260-mode120-bpp24-acm-146-nowrap-orchestrator/` plus post-Android durable pull `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T220011Z-post-d6-clear-drm-rm69260-mode120-bpp24-acm-146/`) used `stock-mode120-firstframe-bpp24-real-compact` with `pre_disable=0`, `bpp_mode=1`, expected-present, and early-wakeup. This restored the known live foreground state: RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`, Cesta `dsi0 en:1`, and command-DMA nonzero line fields through posthold. It still failed the display proof: `num_bl_frames=0`, userspace `VSYNC=0 AVR_STATUS=-61`, FPS returned to `0.0 frame_count:0`, post-close RM/Cesta released, and no on-device text proof was produced. Close connector `bpp_mode=1` as accepted-but-insufficient, and treat the stock blank/reconfigure approximation as rejected for this stage0 path.

BL/SV BL scale correction, 2026-05-04 UTC: follow-up static decode corrects the earlier `HWPeripheralDRM::SetBLScale(unsigned int)` target claim. Stock `SetBLScale()` calls `DRMAtomicReq::Perform(op=0x4b, display_id, feature_id=0xb, scale)`; op `0x4b` dispatches to `DRMDppsManagerImp::CacheDppsFeature`; and DPPS init maps feature `0xb` to DRM property enum `0x72` / connector property `sv_bl_scale`, while feature `0xc` maps to enum `0x73` / sibling connector property `bl_scale`. The Clear `bootimg-d6-clear-drm-rm69260-mode120-blscale-acm-147` run (`boot.img sha256=26d16281423af391834d764f8384555405c04dea750d1b20b8dfb3649324ab28`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T221534Z-d6-clear-drm-rm69260-mode120-blscale-acm-147-nowrap-orchestrator/` plus post-Android durable pull `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T222456Z-post-d6-clear-drm-rm69260-mode120-blscale-acm-147/`) remains a valid accepted-but-insufficient sibling-property result for connector `bl_scale=1024`: it completed with zero RC failures, logged `payload_drm_atomic_bl_scale_prop id=56 value=1024`, and preserved the known live hold state (`CTRL_ENGINE=ON`, `VIDEO_ENGINE=ON`, Cesta `dsi0 en:1`, command-DMA nonzero line fields), but still had `num_bl_frames=0`, `VSYNC=0 AVR_STATUS=-61`, FPS `0.0 frame_count:0`, command-DMA frame fields `0000`, post-close RM/Cesta release, and no on-device text proof. Do not rerun `bl_scale`-only variants from the old misdecode. Silver build-only artifact `bootimg-d6-silver-drm-rm69260-mode120-svblscale-acm-151` carried the source-backed stock `SetBLScale()` side effect by writing connector `sv_bl_scale=65535`; Clear artifact `bootimg-d6-clear-drm-rm69260-mode120-svblscale-acm-156` was the same corrected one-variable side effect adapted to Clear's current Mac ACM lane (`boot.img sha256=9d91f442d25e359719385ec1b01c7fe2f74db07cb560c19061cd262c12b3f97c`, payload RC `sha256=525acb10ffe3341a10eab5682d9230000974340a44c13946c75e5d48018a568c`).

SV BL scale cross-lane closure, 2026-05-04 UTC: Clear `156` has now run that corrected `sv_bl_scale=65535` side effect on the same RM69260 first-frame 120 tuple. The retained post-Android metadata proved `payload_drm_atomic_sv_bl_scale_prop id=57 value=65535`, `sv_bl_scale_set=1`, target atomic `result=ok`, connector `62`, CRTC `164`, plane `86`, and `1260x2800x120vid`, but the display-start proof stayed negative: `fps=0.0 frame_count=0`, `num_bl_frames=0`, and `VSYNC=0`. Treat Silver `151` as superseded rather than the next attended slot unless a board update records a Silver-specific reopen reason. Evidence: `docs/d6-fleet/runs/20260504T030732Z-n-clear-svblscale-run-156-outcome.md` and `docs/d6-fleet/runs/20260504T031929Z-n-silver-svblscale-crosslane-closure.md`.

Dimming enable cross-lane closure, 2026-05-04 UTC: static decode maps stock `DisplayBase::SetDimmingEnable(1)` to PP feature `0x15` and connector property `dimming_dyn_ctrl=1`, while sibling `SetDimmingMinBl()` is a separate PP feature `0x16` / connector `dimming_min_bl` path. Clear `157` ran only the `dimming_dyn_ctrl=1` side effect on the same RM69260 first-frame 120 tuple (`boot.img sha256=6eb8b95e14d68e4756758a736495c8d6950a65922cd407f321f5432116d4c87b`) and returned to stock Android after serial-pinned recovery. Retained serial and metadata evidence proved `payload_drm_atomic_dimming_dyn_ctrl_prop id=65 value=1`, real atomic `ret=0 errno=0`, `dimming_dyn_ctrl_set=1`, and foreground latch `conn_crtc=164 active=1 mode=63 fb=71 plane_crtc=164`, but sustained display proof stayed negative: `num_bl_frames=0`, userspace `VSYNC=0`, command-DMA frame fields `0000`, `actual_brightness=0`, and FPS returned from a single `0.1 frame_count:1` sample to `0.0 frame_count:0`. Do not queue a duplicate Silver `dimming_dyn_ctrl=1` run; keep `dimming_min_bl` split until a stock value or callsite is found. Evidence: `docs/d6-fleet/runs/20260504T035005Z-n-clear-dimming-enable-run-157-outcome.md` and `docs/d6-fleet/runs/20260504T035011Z-n-silver-dimming-enable-crosslane-closure.md`.

Dimming min-backlight static review, 2026-05-04 UTC: follow-up source review confirmed `DisplayBase::SetDimmingMinBl(int)` is a separate adjacent stock API from `SetDimmingEnable(int)`, with PP payload feature `0x16`, payload size `8`, negative-value clamp to zero, and a live connector `dimming_min_bl` range property on connector `62` (`id=66`, current `0`, range `0..16383`). The same firmware search found no stock display config, client, log, or callsite naming a concrete nonzero `SetDimmingMinBl()` value. Do not queue `dimming_min_bl` from property existence alone, and do not combine it with `dimming_dyn_ctrl=1` without a stock value/callsite or explicit board-approved non-stock experiment. Evidence: `docs/d6-fleet/runs/20260504T041127Z-n-silver-dimming-min-bl-static.md`.

Jitter/dynamic-clock closure, 2026-05-04 UTC: static decode of stock `DisplayBuiltIn::SetJitterConfig()` maps the stock path to pointer-shaped connector `jitter_config` plus pointer `transfer_time` ops, not the scalar `dyn_transfer_time` branch already tested. Retained live connector inventories for connector `62` expose neither `jitter_config` nor pointer `transfer_time`, and no historical live evidence exposes `dyn_bit_clk`; selected RM69260 capabilities/DT also leave dynamic bit-clock unsupported. Do not build jitter, transfer-time, or dynamic-bitclk variants unless a current live connector inventory contradicts this. Evidence: `docs/d6-fleet/runs/20260504T022824Z-n-silver-jitter-dynclk-static.md`.

DSPP/LTM/color-manager static closure, 2026-05-04 UTC: retained Clear run `154` exposes a broad CRTC `164` DSPP/LTM/histogram/SPR/DEMURA/RC property surface, but all candidate values are zero or missing, `dspp_caps` blob payload is `00`, and the selected live report has no `AIQE` / `SDE_DSPP_AIQE_AI_SCALER_V1`. Static decode maps stock `ColorManagerProxy::Validate()` / `Commit()` and `HWDeviceDRM::SetPPFeature()` to PP color-feature conversion and submission, `DRMDppsManagerImp::CacheDppsFeature()` / `CommitDppsFeatures()` to DPPS property and LTM buffer cache/commit plumbing, `InitLtmBuffers()` to a non-null 96-byte caller-payload path, and `DRMPanelFeatureMgr::ApplyDirtyFeature()` to generic scalar/blob property submission. Do not build broad DSPP/LTM/color/histogram/SPR/DEMURA/RC blob probes from the live inventory alone; only revisit this family if stock Android logs, assets, or deeper source work identify a concrete nonzero payload with proof signals below the already-crossed KMS/DSI/vblank/CRTC-frame-event path. Evidence: `docs/d6-fleet/runs/20260504T023757Z-n-silver-dspp-ltm-color-static.md`.

QDCM color asset triage, 2026-05-04 UTC: stock RM69260 QDCM config `qdcm_calib_data_rm69260_amoled_vid_mode_dsi_boe_panel_with_DSC.json` (`sha256=8d8c52f50dd5c348f83e91cf149e1242e6fa9ea6b7c6045d17b35be65e9c4eb8`) does contain concrete `PostBlend` GC/Gamut/IGC/PCC/PA/Game/HDR calibration assets for `Custom`, `Game`, `HDR`, `Native`, `P3`, and `sRGB`. Static `libsdmcore.so` / `libsdmclient.so` decode routes those assets through SDM/QDCM color-mode selection, `ColorManagerProxy::UpdateModeHwassets()`, Snapdragon Color Manager hardware-asset generation, and `ConvertToPPFeatures()` before kernel-facing PP feature commits. The QDCM JSON/XML/hex payloads are therefore not raw DRM property blobs and should not be written directly to CRTC `SDE_DSPP_*` / `SDE_DSPP_LTM_*` properties. Revisit only if stock logs or source work expose the generated PP feature id, bytes, blob size, and a proof signal below the current KMS/DSI/vblank/CRTC-frame-event blocker. Evidence: `docs/d6-fleet/runs/20260504T024831Z-n-silver-qdcm-color-assets-static.md`.

Stock SF vsync oracle closure, 2026-05-04 UTC: retained stock SurfaceFlinger dumps show visible stock can have `PresentFences=true`, `KernelIdleTimer=false`, `Current color mode: ColorMode::SRGB (7)`, long 120 Hz residency, and app `VSyncState` counts while `hwVsyncState` is `Disabled` or `Disallowed` and `No Last HW vsync` is printed. Android shell could not read stock CRTC sysfs `vsync_event` / `retire_frame_event` / `measured_fps`, so this is not kernel counter proof; it is a closure for SF scheduler/app-vsync state as a low-level target. Do not build SurfaceFlinger scheduler, HW-vsync-state, app-vsync, or framework present-fence mimics as Silver display-start candidates. Keep the proof bar on lower signals: physical text, durable kernel/display FPS or frame counters, `num_bl_frames`, command-DMA frame fields, or a named kernel-facing SDM/DAL/MSM side effect. Evidence: `docs/d6-fleet/runs/20260504T025351Z-n-silver-stock-sf-vsync-oracle-static.md`.

DisplayDeviceConfig/backlight closure, 2026-05-04 UTC: stock Android maps the RM69260 built-in display to `local:4630947050240568210`; `displayconfig/display_id_4630947050240568210.xml` (`sha256=b80fd39539afad7aeb05c979032c8b31bb294ae850922500b1fd3095af42e8d7`) is a framework brightness/HBM policy file, not a DRM/DCS/DPPS payload. The stock display config directory has RM69260 QDCM color JSON but no RM69260/RM692J0 `backlight_calib_*.xml`; Android brightness logs operate in normalized brightness/nits and framework integer brightness values. Clear run `155` already wrote connector `brightness=16383` and `/sys/class/backlight/panel0-backlight/brightness=16383` while retained `actual_brightness=0`, so displayconfig/HBM/backlight-calibration is not a fresh Silver payload shortcut. Evidence: `docs/d6-fleet/runs/20260504T030212Z-n-silver-displayconfig-backlight-static.md`.

ARP/Video PSR closure, 2026-05-04 UTC: selected stock DTBO entry `49` from the retained readback has the active RM69260 BOE video node but no `vrr`, `arp`, `psr`, `qsync`, dynamic-clock, or ARP command properties. Stock `msm_drm.ko` contains ARP/Video PSR strings and helpers, but `dsi_panel_get()` only reads `qcom,arp-enable` and `qcom,video-psr-enable` inside a `qcom,vrr-enable` branch, and clears ARP/Video PSR if QSync state is missing. Do not build ARP debugfs/frequency-step, Video PSR self-refresh, or ARP DCS command payloads as Silver display-start shortcuts for the selected RM69260 boot path. Evidence: `docs/d6-fleet/runs/20260504T031325Z-n-silver-arp-videopsr-static.md`.

Dim layer clear closure, 2026-05-03/04 UTC: static `libsdmdal.so` decode of stock `HWDeviceDRM::NullCommit(bool,bool)` showed `AddDimLayerIfNeeded()` writes CRTC op `0x36` with value `0` when no dim layer is active, and live inventory maps that path to CRTC `164` property `dim_layer_v1`. `bootimg-d6-clear-drm-rm69260-mode120-dimlayer-clear-acm-148` (`boot.img sha256=65d0da2309b7c4d1590e2ee95673efa8c2be5660b38be78478c87905173cff55`, payload tool source `sha256=6bde8bf7b4c04ff659e06919b00098bf4b582afafdb65fad66363e92fb02fda7`, payload RC `sha256=434820237f28689bf7d4bcb915dafbefc7d5f653febce49b9ebe8bb6f69f81a2`, stage0 payload manifest `sha256=388d1f622e95fdb53d893039ee2b364708600461fd2e65773c2008ac86df2717`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T235136Z-d6-clear-drm-rm69260-mode120-dimlayer-clear-acm-148-nowrap-orchestrator/` plus post-Android durable pull `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T235923Z-post-d6-clear-drm-rm69260-mode120-dimlayer-clear-acm-148-nowrap/`) used `stock-mode120-firstframe-dimlayer-clear-real-compact`. The payload accepted the property write (`payload_drm_atomic_dim_layer_clear_prop id=184 value=0`) and the foreground first-frame 120 atomic returned ok on connector `62`, CRTC `164`, plane `86`, AB24 `fb=71`, mode `1260x2800x120vid`, LP `0`, brightness `16383`, and `idle_pc_state=1`. The known live RM/Cesta state held during the 75 second window, but the display proof stayed negative: `num_bl_frames=0`, `VSYNC=0 AVR_STATUS=-61`, FPS `0.0 frame_count:0`, command-DMA frame fields `0000`, post-close RM/Cesta release, and no physical text proof. Close CRTC `dim_layer_v1=0` as accepted-but-insufficient; the next probe needs a different stock side effect below live KMS/RM/Cesta liveness.

Stock AI-scaler panel-feature static closure, 2026-05-04 UTC: stock `HWPeripheralDRM::PowerOn` conditionally calls `SetPanelFeature(id=14, size=1968)` for `kPanelFeatureAIScalerCfg`. The DAL map converts id `14` to DRM panel-feature index `15`; the SDE DRM panel-feature manager maps feature `15` to `SDE_DSPP_AIQE_AI_SCALER_V1` and value type `2`, meaning a DRM property blob. Follow-up static inspection on N-SILVER supersedes the earlier property-name mismatch claim: stock `msm_drm.ko` stores base string `SDE_DSPP_AIQE_AI_SCALER_V` and format `%s%d`, then `_dspp_ai_scaler_install_property()` appends the parsed AI-scaler DT version. With version `1`, the kernel-generated name is `SDE_DSPP_AIQE_AI_SCALER_V1`, matching user space, and the installer creates a CRTC blob property with max size `0x7b0`. Selected-DT parsing then closes this branch for the stock boot path: retained Android evidence consistently reports `ro.boot.dtb_idx=2` and `ro.boot.dtbo_idx=49`; vendor_boot DTB index `2` has zero AIQE properties; selected DTBO entry `49` has the active RM69260 panel overlay but zero AIQE properties; and AIQE MDP catalog fragments appear only in non-selected DTBO entries `70..114`. Treat AI-scaler as closed unless a current live `/proc/device-tree` capture contradicts the static parse or the board deliberately changes boot-chain selection.

AIQE inventory-retention update, 2026-05-04 UTC: `drm-panel-feature-inventory` now writes a self-contained connector/CRTC property report to `panel-feature-drm.txt`, preserves target property metadata in that report, and emits full panel-feature blob chunks through retained kmsg/ACM/PMSG markers. Clear RM-closure run `154` completed that current inventory: `/dev/dri/card0` was ready immediately, connector `62` reported 30 properties, CRTC `164` reported 60 properties, and the 51 KB report was not truncated. The live report did not contain `AIQE` or `SDE_DSPP_AIQE_AI_SCALER_V1`; the retained grep returned `hits=0 needle=AIQE scanned=51328 lines=405`. Treat the static AI-scaler branch as not live on Clear's recovered DRM surface. Do not build a speculative AIQE write candidate; the next step is a different stock SDM/DAL side effect mapped to an already-live DSPP/panel-feature property with a known safe payload shape, or a deliberate boot-chain selector change that makes the non-selected AIQE catalog fragments live.

Expected-present/early-wakeup repaint closure, 2026-05-04 UTC: Clear run `155` used `stock-mode120-firstframe-expected-present-early-wakeup-atomic-repaint-real-compact`, built from pre-rebase commit `e656af0d675056e07f2c838c859d07668d73a13e` with the equivalent source patch published on `main` as `3f9745f`. Evidence is rooted at `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T021343Z-d6-clear-drm-rm69260-mode120-expected-early-repaint-acm-155-nowrap-orchestrator/` and post-Android durable pull `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T022227Z-post-d6-clear-drm-rm69260-mode120-expected-early-repaint-acm-155-nowrap/`. The target accepted `NotifyExpectedPresent` (`offset_ms=80`, `interval_ns=8333333`), `DisplayEarlyWakeUp`, the AB24 foreground atomic commit, and real nonblocking repaint flips on plane `86`; the live repaint loop reached `ok=160 failed=0`, and one live FPS sample reached `fps: 1.9 duration:1000000 frame_count:2`. This is the strongest Clear frame-accounting signal so far, but it still failed the display proof: `num_bl_frames=0`, userspace `VSYNC=0 AVR_STATUS=-61`, command-DMA frame fields stayed `0000`, no visual text was observed, and post-close state returned to RM engines off / FPS `0.0 frame_count:0`. Clear was recovered through serial-pinned bootloader fastboot to stock Android. Treat real repaint plus expected-present plus early-wakeup as accepted-but-insufficient and closed; the next Clear candidate needs a different stock SDM/DAL side effect or an explanation for the live-to-postclose frame-accounting drop.

SDM refresh/framebuffer static closure, 2026-05-04 UTC: follow-up static review of stock `libsdmcore.so` closes the broad SDM refresh and framebuffer-lifetime branch raised by run `155`. `DisplayBase::ScreenRefresh()`, `DisplayBase::Refresh()`, and `CompManager::TriggerRefresh(int)` are SDM event dispatch around already-crossed commit machinery, not lower panel/DRM property side effects. `DisplayBase::SetFrameBufferConfig(...)` is a display reconfigure/mixer wrapper, and `CacheFrameBuffer()` / `UpdateFrameBuffer()` are internal layer/framebuffer cache and fd-management paths. The run-155 post-close drop is expected because the harness removes its framebuffer and dumb buffers after the foreground fd exits; the decisive negative happened while that fd was alive, when `num_bl_frames`, userspace `VSYNC`, command-DMA frame fields, and visible text still did not appear. Do not build a Clear probe whose only variable is SDM `ScreenRefresh`/`Refresh`/`TriggerRefresh`, `SetFrameBufferConfig`, framebuffer cache/update, or generic fd-lifetime/post-close behavior. The next valid Clear work is still source/static: an exact stock ColorManager/AIQE/ABC/DPPS/LTM/histogram payload or enabled state mapped to a live property/blob, or a boot-chain/selected-DT explanation for why that surface is absent.

AIQE/ABC AIDL static closure, 2026-05-04 UTC: stock `vendor.qti.hardware.display.aiqe-V2-ndk.so` exposes binder proxy/stub methods for SSRC, ABC, and COPR (`setSsrcMode`, `setABCState`, `setABCMode`, `enableCopr`, `getCoprStats`, `setABCReconfig`), but it is Android binder transaction scaffolding and does not itself name a DRM property, RM69260 panel payload, or stage0-safe display-start side effect. Stock SDM has matching `DisplayBuiltIn` wrappers, but their string surface is gated by missing AIQE/ABC feature interfaces and enable state (`Skipping AIQE setup. No panel feature property interface`, `AIQE SSRC Enable property not set`, `ABC feature is not enabled`, `COPR is not enabled`). `libsdedrm.so` carries static AIQE property-name strings such as `SDE_DSPP_AIQE_ABC_V1`, `SDE_DSPP_AIQE_COPR_V1`, and `SDE_DSPP_AIQE_SSRC_*`, but selected DT has no AIQE properties and Clear run `154` found zero live `AIQE` hits on connector `62` / CRTC `164`. Do not build AIQE/ABC/SSRC/COPR binder-client probes or direct `SDE_DSPP_AIQE_*` property-name-only writes unless a later inventory proves a live property/blob and safe payload. Evidence: `docs/d6-fleet/runs/20260504T033059Z-n-silver-aiqe-abc-aidl-static.md`.

Clear D4 keyboard-observe update, 2026-05-01 UTC: `bootimg-d6-clear-drm-rm69260-keyboard-observe-hid-123` (`boot.img sha256=e7a13ca7ed006d969ec5bb60fbc5a937b8fc2bea8b4ada061fa5f993e4c60d47`) reused the foreground RM69260 anchor for an attended keyboard window. The first run (`20260501T052539Z-...-orchestrator`) is invalid as keyboard evidence because the wrapper converted an explicitly empty `FINAL_COMMAND` into the default `reboot` and sent that host command immediately. The clean rerun (`20260501T053458Z-...-attended-clean-orchestrator`, post-fastboot `20260501T053735Z-...`, post-Android `20260501T053906Z-...`) fixed the wrapper so `FINAL_COMMAND=` stays empty; host HID sent only `status`, reached foreground samples through post15, then the Stage0 HID endpoint disappeared at `05:36:02Z` and Clear returned to fastboot before stock Android recovered on slot `_a`. Treat this as a D4 topology/evidence-transition datapoint, not a keyboard proof: the foreground commit still latched connector `62`, CRTC `164`, plane `86`, `ACTIVE=1`, `fb=256`, and full `1260x2800` geometry with RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`, but `num_bl_frames=0`, `VSYNC=0`, FPS `0.0`, and no retained `payload_keyboard_observe_*` or key-event marker was captured. The next D4 run needs an on-device key-event/self-proof path after USB-C leaves the Mac gadget channel.

The stock artifacts strongly point to a vendor-module display path. The normal boot module list omits the main Qualcomm DRM/display helpers, while the recovery module list carries the display, panel notifier, touch, and DRM stack. A source-built in-tree MSM DRM + fbcon/VT candidate kernel built successfully, but the silver non-persistent probe returned to stock Android without the expected candidate kernel marker in `/proc/version`.

The 2026-04-29 silver/Linux D1b handoff probes split the remaining display question in two. With the stock-compatible kernel config, the 170-module display closure loads completely and reaches Qualcomm MSM DRM / SDE / DSI initialization. With fbcon/VT/DRM fbdev enabled, stock display modules fail KMI symbol-version checks. The follow-up Clear/macOS and silver/Linux no-handoff probes then proved that explicitly loading `msm_drm.ko` and dependencies exposes `/dev/dri/card0` before stock Android. Do not spend the next attempt on fbcon.

The first D3 DRM smoke renderer opened `/dev/dri/card0`, selected connector `33` at `5120x2560`, allocated and mapped a dumb XRGB8888 buffer, and drew the proof pattern, but both legacy `DRM_IOCTL_MODE_SETCRTC` and a direct atomic fallback returned `EINVAL`. The 2026-04-29 silver/Linux diagnostic pass found the then-current tuple instead: connector `62`, encoder `61`, CRTC `166`, primary plane `88`, mode `1080x2400x144vid_cmd`, and `XR24`. Atomic `TEST_ONLY | ALLOW_MODESET` passed there, and the real nonblocking atomic commit returned `ret=0`; follow-up bounded child-commit runs repeated that result with a framebuffer hold, including Clear/macOS temporary HID runs. An attended silver visual check saw only a black panel after the Nothing logo disappeared. A corrected Clear/macOS active-CRTC plane-only smoke then failed for both `XR24` and `AR24` without connector/CRTC property writes or `ALLOW_MODESET`. Later Clear and Silver runs showed linear `XR24`/`AR24` support in `IN_FORMATS`, immediate latch of the target framebuffer/plane geometry after the full commit, persistent disabled DSI/backlight state, SDE Cesta reporting `dsi0 en:0` with zero core/bandwidth votes, and command-mode framedone timeouts or stable-but-black posted-start states. Those results now read as diagnostics against the fallback VTD/R6130 surface. Silver `024` changed the target on silver: the same no-handoff stack can expose RM69260 with `1260x2800` modes once `msm_drm.ko` receives its module parameter through `finit_module`. Silver `025` used that corrected tuple and moved silver from "accepted KMS state on the wrong panel" to "accepted KMS state with DSI/video engines on the stock panel." Clear `034` then proved plain kernel cmdline text was insufficient for the loadable module: `/proc/cmdline` carried the RM selector, but live `/sys/module/msm_drm/parameters/dsi_display0` and `dsi_display1` were empty. With the module-loader fix applied, Clear `035` reached the same corrected RM69260 tuple as Silver and Clear `036` proved it is stable over time.

## Evidence

Stock-artifact inventory bundle:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/display-module-inventory/20260429T042448Z-d1a-silver-stock-artifact-inventory/
```

Inventory facts:

- stock artifact set: `FroggerPro_B4.1-260323-1635`
- silver serial: `00339362A000940`
- `modules.load` count: 121
- `modules.load.recovery` count: 347
- display/touch/GPU extra request count: 15
- expanded display closure count: 170
- normal `modules.load` has `gpucc-sun.ko` and `dispcc-sun.ko`, but not `msm_drm.ko` or `drm_display_helper.ko`
- recovery `modules.load.recovery` has `drm_dp_aux_bus.ko`, `drm_display_helper.ko`, `panel_event_notifier.ko`, `touchpanel_event_notify.ko`, `nt_display_notifier.ko`, `msm_drm.ko`, `msm_ext_display.ko`, `msm-mmrm.ko`, `spi-msm-geni.ko`, `q2spi-geni.ko`, and `goodix_fp.ko`
- `dtbo.img` and `vendor_boot` DTB strings confirm the RM69260 BOE DSI panel, Qualcomm SDE/KMS bindings, DSI controller/PHY paths, and FroggerPro AMOLED power supply strings

Candidate in-tree kernel build:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1a-fbcon-msm-001-silver/
```

Important hashes and markers:

- output `boot.img` sha256: `ccd05ce3df0d0cb374c0c3970bf65471a6200a2a24511b1853ebf409f3092b4b`
- replacement kernel sha256: `36a1af06c13a492b24447ca9e8360e15e300c2240d2e6feac86b8d9f46328e1f`
- kernel marker expected in `/proc/version`: `kleaf@expose-d1a-fbcon-msm-001`
- source marker: `expose.d1a.fbcon.msm.001`
- enabled candidate options include `CONFIG_DRM_MSM=y`, `CONFIG_DRM_MSM_MDSS=y`, `CONFIG_DRM_MSM_DPU=y`, `CONFIG_DRM_MSM_DSI=y`, `CONFIG_DRM_FBDEV_EMULATION=y`, `CONFIG_FB=y`, `CONFIG_FRAMEBUFFER_CONSOLE=y`, `CONFIG_VT=y`, and `CONFIG_VT_CONSOLE=y`

Silver non-persistent probe:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T043138Z-d1a-fbcon-msm-001-silver/
```

Result:

- `fastboot boot` accepted the 98 MiB candidate image
- runner observed `saw_fastboot_handoff=yes`
- runner result was `android`
- post-probe Android returned as silver serial `00339362A000940`, slot `_a`, verified boot `orange`, `sys.boot_completed=1`
- post-probe `/proc/version` showed the stock-looking `kleaf@build-host` string, not `kleaf@expose-d1a-fbcon-msm-001`
- stock user restrictions denied `/proc/cmdline`, `dmesg`, pstore listing, and last-kmsg capture

Interpretation: the build artifact was real and contained the marker, but the phone-side evidence did not prove that this kernel reached Android as the active kernel. Treat the run as a candidate-kernel negative/fallback result, not as display evidence.

## Silver/Linux D1b Module-Closure Probes

Two non-persistent handoff probes ran on silver from the Linux build machine on 2026-04-29. Both used strict serial pinning for silver serial `00339362A000940` and returned to Android on slot `_a` with verified boot `orange`.

### fbcon/VT Kernel Config

Artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-vendor-display-closure-handoff-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T044421Z-d1b-vendor-display-closure-handoff-001-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T044510Z/
```

Result:

- active kernel marker: `kleaf@expose-d1b-vendor-display-001`
- module closure: 170 requested, 166 loaded, 4 failed
- failures: `drm_display_helper.ko`, `msm_drm.ko`, `qti_amoled_ecm.ko`, `goodix_fp.ko`
- failure class: symbol-version and missing-symbol errors, including `devm_backlight_device_register`, DRM DP helpers, backlight helpers, `drm_panel_*`, `of_drm_find_panel`, and `drm_helper_mode_fill_fb_struct`
- storage remained healthy: stage0 later saw 115 by-name entries and mounted `metadata` read-only

Interpretation: enabling fbcon/VT/DRM fbdev support before loading stock display modules changes enough exported-symbol ABI to break the Path B module stack. This is not the next viable console route.

### Stock-KMI Kernel Config

Artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-vendor-display-closure-stockkmi-handoff-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T045224Z-d1b-vendor-display-closure-stockkmi-handoff-001-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T045313Z/
```

Result:

- active kernel marker: `kleaf@expose-d1b-stockkmi-display-001`
- module closure: 170 requested, 170 loaded, 0 failed
- display modules loaded successfully, including `drm_display_helper.ko`, `msm_drm.ko`, `qti_amoled_ecm.ko`, and `goodix_fp.ko`
- MSM DRM / SDE / DSI logs show SMMU domains created, DSI PHY/controller probes succeeding, `msm_drm` binding display components, and DRM initializing `msm_drm 1.4.0` on minor 0
- during the immediate stage0 inventory, `/sys/class/drm` contained only `version`; `/sys/class/graphics` was absent because the stock-KMI config has no framebuffer console/fbdev substrate
- storage stayed healthy: stage0 saw 115 by-name entries and mounted `metadata` read-only

Interpretation: the Path B stock module closure is viable under the stock-compatible KMI. The display bring-up path is now about getting a usable Expose rendering/control surface after the vendor DRM stack binds, not about discovering the basic module order.

## Clear/macOS No-Handoff Probe

Artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-prekbd-hid-msmdrm-001/
```

Evidence:

```text
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T050143Z-d6-clear-prekbd-hid-msmdrm-001-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T050259Z-d6-clear-prekbd-hid-msmdrm-001/
```

Result:

- Clear serial: `00339362A001843`
- output `boot.img` sha256: `9afa077edcb4774bd53cf0b5ab13049409d32537e74060361c4e96a4d582e2c1`
- same-boot HID control returned all six status lines, then `ack reboot`
- stage0 status after explicit `msm_drm.ko` dependency-expanded load: `drm=11`, `dri=1`, `card0=1/1`
- DRM samples included `card0-sde-crtc-*` and `renderD128`
- framebuffer and VT substrate remained absent: `graphics=-1`, `fb=0/0`, `tty0=0/0`, `tty1=0/0`
- Android returned cleanly to slot `_a` with `sys.boot_completed=1`

Interpretation: D1b is no longer blocked on creating a DRM device in no-handoff mode. The viable display substrate is DRM/KMS under stock-compatible KMI. There is still no evidence for fbcon, `/dev/fb0`, or `/dev/tty1`.

## Silver/Linux No-Handoff Cross-Check

Artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-display-prekeyboard-acm-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T051108Z-d1b-stockkmi-display-prekeyboard-acm-001-silver-linux-acm-orchestrator/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T051252Z/
```

Result:

- silver serial: `00339362A000940`
- output `boot.img` sha256: `e8875de3729313556106ade0714683b5dc654833bdfaefd80eb3698947f303e9`
- source stage0 marker: `kleaf@expose-d1b-prekbd-acm-001`
- module bundle: 178 entries, starting from the proven 170-module display closure plus USB ACM/status dependencies
- pmsg-retained no-handoff status at tick 0: `drm=11`, `graphics=-1`, `fb0=0/0`, `tty0=0/0`, `tty1=0/0`, `role=1`, `udc=0`, `bound=0`
- samples included DRM nodes such as `card0-sde-crtc-2`, `renderD128`, and `/dev/dri/card0`
- USB role force then exposed `a600000.dwc3`, bound ACM successfully, and the Linux host enumerated `Expose Stage0 Console` on `/dev/ttyACM0`
- the host user could not open `/dev/ttyACM0` due permissions, so the authoritative status channel for this run is pmsg rather than live ACM text
- silver returned cleanly to Android on slot `_a` with verified boot `orange`

Interpretation: the Clear/macOS DRM result reproduces on silver/Linux with strict serial pinning. The remaining Linux-host issue is operator access to the ACM device node, not phone-side USB gadget creation.

## Silver/Linux DRM Smoke Renderer

The first stock-KMI no-handoff D3 renderer attempts ran on silver serial `00339362A000940` from the Linux build machine.

Legacy-only artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-smoke-acm-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T053243Z-d1b-stockkmi-drm-smoke-acm-001-silver-linux-acm-orchestrator/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T053453Z/
```

Result:

- output `boot.img` sha256: `250b0b99a4d198e0b061da7f11539214cfe8896f7949a6d088ec472051d43070`
- pmsg reached `payload_drm_smoke_begin`
- renderer opened `/dev/dri/card0` and got far enough to report mode `5120x2560`
- `payload_drm_smoke_done result=failed step=setcrtc errno=22 mode=5120x2560`
- USB ACM still enumerated as `Expose Stage0 Console`, but host permissions blocked `/dev/ttyACM0` reads
- silver returned to Android on slot `_a` with verified boot `orange` and `sys.boot_completed=1`

Atomic-fallback artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-smoke-atomic-acm-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T054327Z-d1b-stockkmi-drm-smoke-atomic-acm-001-silver-linux-acm-orchestrator/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T054535Z/
```

Result:

- output `boot.img` sha256: `06e8ed7752b095d3a00cdca436120836fc9e28f6cd2c497578ecb5ab422c546f`
- pmsg recorded `payload_drm_smoke_legacy_failed errno=22 mode=5120x2560`
- atomic fallback also failed: `payload_drm_smoke_done result=failed step=atomic method=none errno=22 mode=5120x2560`
- USB ACM enumerated again, but the host user still could not open `/dev/ttyACM0`
- silver returned to Android on slot `_a` with verified boot `orange` and `sys_boot_completed=1`

Interpretation: the stock-KMI no-handoff lane can enumerate DRM/KMS and can allocate/mmap/draw a dumb-buffer proof, but the display-up gate is now the actual modeset commit. Treat `/dev/dri/card0` presence as D1b success, not D3 success.

Instrumented/driver-preferred artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-kms-target-nonblock-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T063625Z-d1b-stockkmi-kms-target-nonblock-001-silver-manual/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T064014Z/
```

Result:

- output `boot.img` sha256: `3ca9519a31ff70909bcda998088db48973009e65cf4b877f3afe022d89b551de`
- DRM resources reported 3 connectors, 3 encoders, 4 CRTCs, and max dimensions `20480x8640`
- CRTC `166` was already active/mode-valid at `1080x2400`
- active-CRTC plane-only attempts on primary plane `88` failed first: `XR24` and `AR24` both reported `atest=22`; legacy `SETPLANE` also reported `errno=22`
- the full atomic scan then selected connector `62`, encoder `61`, CRTC `166`, primary plane `88`, mode index `0`, `1080x2400x144vid_cmd`, `XR24`
- submitted property IDs included connector `CRTC_ID=20`, CRTC `MODE_ID=23`, CRTC `ACTIVE=22`, plane `FB_ID=17`, plane `CRTC_ID=20`, source props `9/10/11/12`, and CRTC box props `13/14/15/16`
- atomic `TEST_ONLY` succeeded on the connector-62 tuple, then the real nonblocking atomic commit returned `payload_drm_atomic_result req=3 test=0 nb=1 ret=0 errno=0`
- silver returned to Android on slot `_a` with verified boot `orange` and `sys_boot_completed=1`

Interpretation: raw KMS was not the blocker; the blocker was choosing the wrong connector/mode path and using a blocking commit. The viable D3 substrate is the stock-KMI MSM DRM path with full atomic commit on connector `62`/CRTC `166`/plane `88` at `1080x2400`. Physical visual confirmation is still not recorded because the Linux host ACM path remains blocked and the run relied on pmsg after Android return.

### Targeted Child-Commit Confirmation

Two follow-up silver/Linux no-handoff runs kept the same connector `62` / CRTC `166` / primary plane `88` / `1080x2400` tuple, moved the real nonblocking commit into a child process, and used the parent payload as the bounded reporting surface.

First child artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-kms-target-child-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T070118Z-bootimg-d1b-stockkmi-kms-target-child-001-silver-manual/
```

Result:

- output `boot.img` sha256: `653b725091a08a499cedf590466a8c50b29774fc0de906c7ea9c7736bb010722`
- `fastboot boot` succeeded and silver returned to Android on slot `_a` with verified boot `orange`
- pmsg preserved the target tuple, connector state, CRTC state, mode selection, property IDs, submitted atomic values, and `payload_drm_atomic_result req=1 test=1 nb=0 ret=0 errno=0`
- pmsg volume was still too high: `logcat -L` ended with `Unexpected EOF` before the child commit result

Bounded-pmsg child artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-kms-target-child-lite-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T071338Z-bootimg-d1b-stockkmi-kms-target-child-lite-001-silver-manual/
```

Result:

- output `boot.img` sha256: `e0ce002fef387ffab61aedc102a35ed05dd8da3105ab5ed10bd62c7a41352cae`
- runner timing was clean: the device left fastboot after `fastboot boot`, then returned over adb; final Android state was slot `_a`, verified boot `orange`, `sys_boot_completed=1`
- stage0 bound the ACM gadget internally (`usb_bind result=ok`, `usb_tty_open result=ok`, `usb_tty_write result=49`) but the Linux host monitor saw no `/dev/ttyACM*`
- host kernel logs during the run showed repeated USB enumeration failures (`error -62`, `error -110`, `error -71`) before stock Android re-enumerated as serial `00339362A000940`
- pmsg retained the decisive KMS path: `payload_drm_atomic_result req=1 test=1 nb=0 ret=0 errno=0`, then child real commit `payload_drm_atomic_result req=2 test=0 nb=1 ret=0 errno=0`, `payload_drm_atomic_done plane=88 nb=1 result=ok`, and `payload_drm_target_child_result ret=0 errno=0 hold=45`

Interpretation: the software KMS commit gate is repeatably crossed on the stock-KMI MSM DRM path. The remaining uncertainty is physical visibility, not generic KMS mechanics. The Linux host same-boot channel has two separate issues to keep distinct: one run enumerated ACM but user permissions blocked opening it; the later child-lite run failed earlier at USB enumeration, despite the phone-side gadget bind reporting success.

### Attended Physical Visibility Check

Attended silver/Linux rerun, 2026-04-29 UTC:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T072546Z-bootimg-d1b-stockkmi-kms-target-child-lite-001-silver-manual/
```

Result:

- reused `bootimg-d1b-stockkmi-kms-target-child-lite-001-silver` (`sha256=e0ce002fef387ffab61aedc102a35ed05dd8da3105ab5ed10bd62c7a41352cae`)
- operator watched the panel during the proof window and reported that after the Nothing logo disappeared, the screen stayed black; no color-band proof or text was visible
- software result still succeeded: `payload_drm_atomic_result req=1 test=1 nb=0 ret=0 errno=0`, child real commit `payload_drm_atomic_result req=2 test=0 nb=1 ret=0 errno=0`, and `payload_drm_target_child_result ret=0 errno=0 hold=45`
- phone returned cleanly to stock Android: slot `_a`, verified boot `orange`, `sys_boot_completed=1`
- host ACM still did not appear as `/dev/ttyACM*`; host kernel logs again showed repeated USB descriptor/enumeration errors before stock Android re-enumerated

Interpretation: this is a **negative physical-visibility result**, not a KMS commit failure. The framebuffer commit is accepted by the driver, but the committed buffer is not visible on the built-in panel under the current stage0 conditions.

### Silver Visibility Diagnostics

Visibility-target artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-kms-visibility-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T075646Z-bootimg-d1b-stockkmi-kms-visibility-001-silver-manual/
```

Result:

- output `boot.img` sha256: `437b0d88381e7234852cb8fa815fcaf5f669644a9f71dd033e3f2acc8128fe32`
- pre-target visibility markers survived through pmsg; later target/post markers did not survive, so this run is pre-state evidence rather than another commit result
- panel backlight state before KMS target: `panel0-backlight b=3276 a=0 max=8191 p=0`; writing `bl_power=0` and max brightness reported success as `after=8191/0`
- DRM sysfs had `card0-DSI-1:connected/disabled/On/-`; the connector property dump already had `CRTC_ID=166`, while CRTC `166` had `ACTIVE=1` and `MODE_ID=258`
- plane `88` was primary (`type=1`), attached to CRTC `166`, but had `FB_ID=0` and all CRTC/SRC dimensions still zero before the proof path
- plane `88` `IN_FORMATS` blob parsed successfully: 48 formats, one linear modifier; the compact list includes `AR24`, `XR24`, and related RGB/XRGB/ARGB variants
- host ACM did not appear for this run; post-Android pmsg remained the only useful telemetry

Visibility-only artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-kms-visibility-only-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T080806Z-bootimg-d1b-stockkmi-kms-visibility-only-001-silver-manual/
```

Result:

- output `boot.img` sha256: `e3459627672c72f76dd53ef2a16803833ee146cc31f639ac37bd8b78036aa163`
- the payload avoided KMS buffer allocation and commit; it was intended to isolate backlight/property state
- Linux host ACM enumerated and opened successfully as `/dev/ttyACM0`; udev identified `Expose Stage0 Console`, `ID_VENDOR_ID=1d6b`, `ID_MODEL_ID=0104`, `ID_SERIAL_SHORT=expose-stage0-clear`
- live serial capture succeeded with 574 bytes: `EXPOSE stage0 tick=1...11` plus `EXPOSE ack command=status tick=2`
- manual post-Android collection returned silver to `device`, slot `_a`, verified boot `orange`, `sys.boot_completed=1`
- `logcat -L` did not recover previous-boot pmsg for this run, so payload visibility markers were not available after Android return

Interpretation: the panel looks logically connected and the active CRTC path exists before our target commit, but `actual_brightness=0` is suspicious and must be measured after the unblank write in a telemetry path that actually survives. The important operational change is that the Linux host ACM bottleneck is now cleared for at least the visibility-only payload; the next Silver probe should send the payload summary over ACM, not only PID1 tick/status lines and not only pmsg.

Visibility-only ACM artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-kms-visibility-only-acm-006-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T092000Z-bootimg-d1b-stockkmi-kms-visibility-only-acm-006-silver-manual/
```

Result:

- output `boot.img` sha256: `7bd45473ba88b20751f5e5a65d569e8da9d5428efdce495611fc0185d97d3564`
- Linux host ACM opened `/dev/ttyACM0` as `ccheever` and captured 9347 bytes of same-boot telemetry
- PID1 delayed payload dispatch until ACM was live: `stage0_control_dispatch tick=2 by_name=115 usb_ready=1`
- `/expose-tool` inherited the PID1 ACM fd and emitted live payload markers, including `payload_enter`, `payload_drm_visibility_begin`, property dumps, `IN_FORMATS`, and `payload_drm_visibility_done result=ok errno=0 waited=0`
- after the unblank write, `panel0-backlight` still reported `brightness=8191 actual_brightness=0 bl_power=0`
- DRM sysfs still reported `card0-DSI-1:connected/disabled/On/-`; connector `62` had `CRTC_ID=166`, CRTC `166` had `ACTIVE=1` and `MODE_ID=258`, and plane `88` remained primary with linear `AR24`/`XR24` support
- the payload exited status 1 because two non-critical rc commands failed, but the visibility diagnostic itself returned `result=ok`

Interpretation: the Silver/Linux same-boot ACM path is now usable for payload results. The repeated `actual_brightness=0` and disabled DSI state make the next display work a panel/DSI/SDE enable-path probe, not another generic DRM enumeration pass.

### Silver SDE/Panel Debugfs Follow-Up

Silver then carried the Linux-side no-handoff debugfs lane with live ACM, strict serial pinning, and the same stock-KMI target tuple.

Postdebugfs ACM artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-postdebugfs-acm-010-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T100053Z-bootimg-d1b-stockkmi-drm-postdebugfs-acm-010-silver-manual/
```

Result:

- output `boot.img` sha256: `cffe8741e0f45ab559e0dcd245bc50afd17dcbaec45be63f809c944dfb131ed2`
- ACM opened `/dev/ttyACM0` and captured live stage0/payload text
- pre-target and post-target DSI state both remained `connected/disabled/On/-`
- backlight writes reached `brightness=8191`, but `actual_brightness` stayed `0`
- the accepted target commit still latched the DRM state: `conn_crtc=166 active=1 mode=63 fb=72 plane_crtc=166`, `box=0,0,1080,2400`
- immediate SDE debugfs reads completed for `evtlog_dump`, `rm_status`, `hw_fence_status`, `dsi0_ctrl_reg`, and `disp_cc_reg`
- `rm_status` showed allocated display resources including two LM/DSPP/pingpong blocks, one CTL, one INTF, and two DSC blocks
- Android returned with `vendor.restart_reason=[_sde_encoder_phys_cmd_handle_framedone_timeout]`

No-commit panel/debugfs inventory artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-debugfs-panel-acm-011-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T101305Z-bootimg-d1b-stockkmi-drm-debugfs-panel-acm-011-silver-manual/
```

Result:

- output `boot.img` sha256: `d67379016068b3e57d7ccb73baa998e69c7168ce94d1fb241bac87133aff5380`
- no KMS commit was attempted, and the run returned cleanly without a new kernel-panic restart reason
- panel debugfs exists at `/sys/kernel/debug/qcom,mdss_dsi_vtdr6130_fhd_plus_cmd`
- useful panel entries include `clk_gating_config`, `cmd_sched_params`, `dsi-ctrl-0`, `dump_info`, `ulps_status`, `dsi-phy-0_allow_phy_power_off`, and `dsi-phy-0_regulator_min_datarate_bps`
- SDE Cesta debugfs exists at `/sys/kernel/debug/sde_cesta_0` with `debug_mode` and `status`
- DSI-1 status was still idle: `num_bl_frames=0`, `output_bpc` maximum `0`, and `vrr_range` min/max `0`
- SDE `rm_status`, `disp_cc_reg`, `dsi0_ctrl_reg`, and `dsi0_phy_reg` were readable before any target commit

Expanded postdebugfs ACM artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-postdebugfs-expanded-acm-012-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T102027Z-bootimg-d1b-stockkmi-drm-postdebugfs-expanded-acm-012-silver-manual/
```

Result:

- output `boot.img` sha256: `61c5e0603d98e7b7db5e069cc62dc9ecb2111af3f0bcbff8106140a490655fb5`
- `TEST_ONLY` and the child real nonblocking commit again returned `ret=0`
- the target framebuffer and plane geometry again latched immediately after commit
- DSI-1 still reported `num_bl_frames=0`, `output_bpc` maximum `0`, and `vrr_range` min/max `0`
- panel `ulps_status` was `N`, so the panel does not look stuck in ULPS
- panel command scheduling remained unset: `Schedule command window start: 0` and `width: 0`
- SDE Cesta reported `client1:dsi0 en:0`, `pwr_override:0`, `vote_state:0`, `aoss_cp_level:4`, and zero core-clock/bandwidth votes
- Android again returned with `_sde_encoder_phys_cmd_handle_framedone_timeout`

No-commit panel detail artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-debugfs-panel-detail-acm-013-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T104044Z-bootimg-d1b-stockkmi-drm-debugfs-panel-detail-acm-013-silver-manual/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T104439Z/
```

Result:

- output `boot.img` sha256: `f0eeca8fd4d0a009860a68cb4932fabf5fd6e1e3fc54a5b219e3bfb6b46d533d`
- payload exited status `0` with zero rc failures and retained 10,356 bytes of Linux ACM evidence
- `dsi-ctrl-0` is a directory, not a broken debugfs entry; it exposes `cmd_dma_stats`, `enable_cmd_dma_stats`, `reg_dump`, and `state_info`
- panel detail reads succeeded: `dump_info` identified `vtdr6130 amoled cmd mode dsi visionox panel with DSC`, but reported `Resolution = 0x0...@0fps`
- panel PHY/power policy read as `dsi-phy-0_allow_phy_power_off=Y`, `dsi-phy-0_regulator_min_datarate_bps=0`, `ulps_feature_enable=Y`, `ulps_suspend_feature_enable=N`, and `esd_check_mode=reg_read`
- `dsi1_force` read as `unspecified`; Cesta `debug_mode` was `0x00000000`; Cesta status again kept `client1:dsi0 en:0` with zero clock/bandwidth votes
- the first run intentionally made no KMS commit and no debugfs writes; it parked in fastboot after stage0, then silver was manually rebooted to stock Android on slot `_a`

No-commit DSI controller detail/status artifacts:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-debugfs-dsi-ctrl-detail-acm-014-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T104908Z-bootimg-d1b-stockkmi-drm-debugfs-dsi-ctrl-detail-acm-014-silver-manual/
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-debugfs-dsi-ctrl-status-acm-015-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T105722Z-bootimg-d1b-stockkmi-drm-debugfs-dsi-ctrl-status-acm-015-silver-manual-r2/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T105852Z/
```

Result:

- output `014` `boot.img` sha256: `e88a7736c26886d1b87302f41a48735857a373b31526a5b5aecf132f5d658a1c`
- output `015` `boot.img` sha256: `bf104b4876269296df6d6ebd6ea1532a61a14959866e8be8ac066eac9b43e676`
- `state_info` showed the DSI controller is completely idle before any target commit: `CTRL_ENGINE = OFF`, `VIDEO_ENGINE = OFF`, `COMMAND_ENGINE = OFF`, `BYTE_CLK = 0`, `PIXEL_CLK = 0`, and `ESC_CLK = 0`
- `cmd_dma_stats` was readable and zeroed: command triggered line/frame `0000`, command successful line/frame `0000`
- `enable_cmd_dma_stats` read as `N`, making it a good low-risk observability write candidate for the next post-commit run
- `reg_dump` is not a good routine read in this state; the `014` payload reached `state_info` and then stalled or took long enough on `reg_dump` that the delayed reboot interrupted the remaining reads
- the narrowed `015` payload skipped `reg_dump`, reached `payload_done ... failures=0`, accepted ACM `status` and `reboot`, and returned to stock Android with `sys_boot_completed=1`

Commit-side command-DMA stats artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-postdebugfs-cmd-dma-acm-016-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T110929Z-bootimg-d1b-stockkmi-drm-postdebugfs-cmd-dma-acm-016-silver-manual/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T110932Z-bootimg-d1b-stockkmi-drm-postdebugfs-cmd-dma-acm-016-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T111111Z/
```

Result:

- output `016` `boot.img` sha256: `0e4dcf8bdfd17663a6f9a9ca16119fa0bc84f2e0b91018fd6cc562b6d258042f`
- payload enabled `enable_cmd_dma_stats` from `N` to `Y`, read pre-commit `cmd_dma_stats` and `state_info`, and then repeated the accepted connector `62` / CRTC `166` / plane `88` full atomic commit
- atomic `TEST_ONLY` returned `0`, and the child real nonblocking commit returned `0`
- immediate post-commit state latched the target surface: DSI sysfs changed to `connected/enabled/On/-`, connector `CRTC_ID=166`, CRTC `ACTIVE=1`, mode blob nonzero, plane `FB_ID=72`, plane `CRTC_ID=166`, and plane box `0,0,1080,2400`
- immediate DSI controller state did not start the command path: `CTRL_ENGINE=OFF`, `VIDEO_ENGINE=OFF`, `COMMAND_ENGINE=OFF`, `cmd_dma_stats` remained zero, and DSI-1 `num_bl_frames=0`
- the commit did turn DSI clocks on after the latch: `BYTE_CLK=101742000`, `PIXEL_CLK=135656000`, and `ESC_CLK=19200000`
- SDE Cesta still reported `client1:dsi0 en:0` with zero core-clock/bandwidth votes
- Android returned to stock slot `_a`, verified boot `orange`, `sys.boot_completed=1`, and retained `vendor.restart_reason=[_sde_encoder_phys_cmd_handle_framedone_timeout]`

Source/binary review then decoded the relevant vendor connector enum values: `frame_trigger_mode=0 default`, `1 serialize_frame_trigger`, and `2 posted_start`; `dsc_mode=0 none`, `1 dsc_enabled`, `2 dsc_disabled`; and topology names including `sde_singlepipe_dsc`. Clear follow-up runs below show that `posted_start` is the only useful frame-trigger variant so far: it avoids the immediate framedone reboot and powers the command engine, while `serialize_frame_trigger` still drops into the framedone timeout path.

Posted-start frame-trigger artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-ft-posted-acm-017-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T112820Z-bootimg-d1b-stockkmi-drm-ft-posted-acm-017-silver-manual/
```

Result:

- output `017` `boot.img` sha256: `e50973c1836e1b9ad970f1099bdfaca7748ba18cfb3886dd83b04f22a8eb1a62`
- `frame_trigger_mode` property `55` was included with value `2` on both atomic requests
- atomic `TEST_ONLY` returned `0`, and the child real nonblocking commit returned `0`
- immediate post-commit state again latched the target surface: connector `CRTC_ID=166`, CRTC `ACTIVE=1`, mode blob `63`, plane `FB_ID=72`, plane `CRTC_ID=166`, and plane box `0,0,1080,2400`
- command-DMA still did not move: `cmd_dma_stats` remained zero, `COMMAND_ENGINE=OFF`, DSI-1 `num_bl_frames=0`, and Cesta still reported `client1:dsi0 en:0`
- DSI clocks still turned on after the commit: `BYTE_CLK=101742000`, `PIXEL_CLK=135656000`, `ESC_CLK=19200000`
- the payload recorded `result=ok` for `d3-drm-ft-posted-cmd-dma-target`; the overall rc had one failure from an early `stat /dev/dri/card0` before the node was ready
- the run parked silver in fastboot for review, then silver was manually rebooted to Android on slot `_a`

Serialized frame-trigger artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-ft-serialize-acm-018-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T113533Z-bootimg-d1b-stockkmi-drm-ft-serialize-acm-018-silver-manual/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T113536Z-bootimg-d1b-stockkmi-drm-ft-serialize-acm-018-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T113715Z/
```

Result:

- output `018` `boot.img` sha256: `3df32cf3d012dc1ae010666b2743a5e758b914ebb05fdf39a6e1bbd0dbf0cfa7`
- `frame_trigger_mode` property `55` was included with value `1` on both atomic requests
- atomic `TEST_ONLY` returned `0`, the child real nonblocking commit returned `0`, and the boot runner returned cleanly to Android (`boot_rc=0`, `monitor_rc=0`)
- immediate post-commit state again latched the target surface: connector `CRTC_ID=166`, CRTC `ACTIVE=1`, mode blob `63`, plane `FB_ID=72`, plane `CRTC_ID=166`, and plane box `0,0,1080,2400`
- command-DMA still did not move: `cmd_dma_stats` remained zero, `COMMAND_ENGINE=OFF`, DSI-1 `num_bl_frames=0`, and Cesta still reported `client1:dsi0 en:0`
- DSI clocks still turned on after the commit: `BYTE_CLK=101742000`, `PIXEL_CLK=135656000`, `ESC_CLK=19200000`
- Android returned on slot `_a`, `sys_boot_completed=1`, verified boot `orange`, and retained `_sde_encoder_phys_cmd_handle_framedone_timeout`; the captured post-probe bundle recorded `panic_log_2026-04-29-04-37-20`, and the later live property read showed `panic_log_2026-04-29-04-38-02`

DSC-enabled connector artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-dsc-enabled-acm-019-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T114510Z-bootimg-d1b-stockkmi-drm-dsc-enabled-acm-019-silver-manual/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T114513Z-bootimg-d1b-stockkmi-drm-dsc-enabled-acm-019-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T114653Z/
```

Result:

- output `019` `boot.img` sha256: `7398575bc70dfb85ca5b4c454e8740d818fafe166c13716961206ea8d96239d9`
- `dsc_mode` property `75` was included with value `1` on both atomic requests
- atomic `TEST_ONLY` returned `0`, the child real nonblocking commit returned `0`, and the boot runner returned cleanly to Android (`boot_rc=0`, `monitor_rc=0`)
- immediate post-commit state again latched the target surface: connector `CRTC_ID=166`, CRTC `ACTIVE=1`, mode blob `63`, plane `FB_ID=72`, plane `CRTC_ID=166`, and plane box `0,0,1080,2400`
- command-DMA still did not move: `cmd_dma_stats` remained zero, `COMMAND_ENGINE=OFF`, DSI-1 `num_bl_frames=0`, and Cesta still reported `client1:dsi0 en:0`
- DSI clocks still turned on after the commit: `BYTE_CLK=101742000`, `PIXEL_CLK=135656000`, `ESC_CLK=19200000`
- Android returned on slot `_a`, `sys_boot_completed=1`, and retained `_sde_encoder_phys_cmd_handle_framedone_timeout` with `panic_log_2026-04-29-04-47-39`

First ftrace kickoff artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-ftrace-kickoff-acm-020-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T115853Z-bootimg-d1b-stockkmi-drm-ftrace-kickoff-acm-020-silver-manual/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T115856Z-bootimg-d1b-stockkmi-drm-ftrace-kickoff-acm-020-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T120035Z/
```

Result:

- output `020` `boot.img` sha256: `a82425e6e42bd4e4f74b63827c75490c0022cc8618aa8b331e4ceca2895aad6d`
- the payload added newline/append debugfs writes and attempted to filter ftrace around the accepted commit path
- `/sys/kernel/debug/tracing` existed as a directory, but the expected tracefs files were not there: `set_ftrace_filter` and `trace` were missing, while `tracing_on` and `current_tracer` writes returned `EINVAL`
- the DRM commit path itself still behaved like the prior runs: both atomic requests returned `0`, command-DMA remained zero, `COMMAND_ENGINE=OFF`, DSI clocks turned on, DSI-1 frame count stayed `0`, and Cesta still reported no `dsi0` vote
- Android returned on slot `_a`, `sys_boot_completed=1`, and retained `_sde_encoder_phys_cmd_handle_framedone_timeout` with `panic_log_2026-04-29-05-01-22`

Panel-selector inventory artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-panel-selector-inventory-acm-020-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T120230Z-bootimg-d1b-stockkmi-drm-panel-selector-inventory-acm-020-silver-manual/
```

Result:

- output `020` `boot.img` sha256: `a21eee041955e3f77e6733d6703b3b220e38fbd792e3b54ce1f94679ea68a760`
- the run completed cleanly over live ACM (`fastboot_boot_status=0`, `linux_acm_monitor_status=0`, `result_status=0`, `serial_read_bytes=81548`) and Android returned on slot `_a`, `sys_boot_completed=1`, verified boot `orange`
- `/proc/cmdline` and `/proc/device-tree/chosen/bootargs` still carried `msm_drm.dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`
- `/proc/bootconfig` carried the same stock hardware selectors seen earlier: `androidboot.dtbo_idx="49"`, `androidboot.dtb_idx="2"`, and `androidboot.vendor.qspa.display1="enabled"`
- the RM69260 BOE debugfs path was absent, while `/sys/kernel/debug/qcom,mdss_dsi_vtdr6130_fhd_plus_cmd` and its `dsi-ctrl-0` directory were present
- VTD/R6130 `dump_info` identified `vtdr6130 amoled cmd mode dsi visionox panel with DSC`, but still reported `Resolution = 0x0...@0fps`; controller state was idle (`CTRL_ENGINE=OFF`, `VIDEO_ENGINE=OFF`, `COMMAND_ENGINE=OFF`, all DSI clocks zero) and command-DMA counters stayed zero
- DRM inventory reported connector `62` connected to encoder `61` with four `1080x2400` modes (`144vid_cmd`, `120cmd`, `90cmd`, `60cmd`), while stock Android immediately afterward logged `LCM name = qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`, bound that display panel, and exposed the built-in screen as `1260 x 2800` with 120/144/90/60/30 Hz modes
- connector `62` properties included `CRTC_ID=166`, `dsc_mode=0`, `panel_mode=2`, `DEMURA_PANEL_ID=81`, and `brightness=0`; CRTC `166` was active on `1080x2400x144vid_cmd`; primary planes `88` and `121` both supported linear `AR24`/`XR24`
- the payload ended with five non-critical `list-dir` argument failures because the first RC asked for more pmsg entries than the helper permits; the RC has since been capped at 64 entries per list operation
- Android retained `_sde_encoder_phys_cmd_handle_framedone_timeout` with `panic_log_2026-04-29-05-07-13`

Panel OF-node inventory artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-panel-ofnode-inventory-acm-021-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T122339Z-bootimg-d1b-stockkmi-drm-panel-ofnode-inventory-acm-021-silver-manual/
```

Result:

- output `021` `boot.img` sha256: `a513485515fd363d7f25bded319efe2a081c0ff405b0a15c6c61d636048dc9cf`
- live ACM completed cleanly (`linux_acm_monitor_status=0`, `result_status=0`, `serial_read_bytes=80994`) and Android returned on slot `_a`, `sys_boot_completed=1`, verified boot `orange`
- `/proc/cmdline` and `/proc/device-tree/chosen/bootargs` still carried `msm_drm.dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`
- `/sys/class/drm/card0-DSI-1` was `connected` but `disabled`, exposed only the `1080x2400` VTD/R6130 modes, and its `device` link resolved back to `../../card0`; no connector-level `driver` or `of_node` link was present
- `/sys/class/drm/card0/device` resolved to `../../../ae00000.qcom,mdss_mdp`, with driver `msm_drm` and `of_node` `soc/qcom,mdss_mdp@ae00000`
- `/sys/bus/mipi-dsi/devices` and `/sys/bus/mipi-dsi/drivers` were empty, and `/sys/bus/platform/drivers/dsi_display` was absent
- `/sys/firmware/devicetree/base` did contain the selected RM69260 BOE node and many VTD/R6130 variants under the same MDP parent; `/proc/device-tree` string search did not surface those panel names
- RM69260 debugfs was still absent, while VTD/R6130 debugfs was present

Panel DT-property inventory artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-panel-dt-property-inventory-acm-022-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T124806Z-bootimg-d1b-stockkmi-drm-panel-dt-property-inventory-acm-022-silver-manual/
```

Result:

- output `022` `boot.img` sha256: `cdb50dbc4e9ecd230a8494a2ad8b661e36f303c8a2cee3b1f3dd03f8c7728ea4`
- live ACM completed cleanly (`linux_acm_monitor_status=0`, `result_status=0`, `serial_read_bytes=98581`, `payload_done ... failures=0`) and Android returned on slot `_a`, `sys_boot_completed=1`, verified boot `orange`
- `/proc/cmdline`, `/proc/bootconfig`, and `/proc/device-tree/chosen/bootargs` still carried the stock selectors: `msm_drm.dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`, `androidboot.dtbo_idx="49"`, `androidboot.dtb_idx="2"`, and `androidboot.vendor.qspa.display1="enabled"`
- `/proc/device-tree` string search now follows the root symlink and finds both families: `rm69260` hits `2`, `vtdr6130` hits `12`
- the RM69260 node is `dsi_video_mode`, BOE, `lane_map_0123`, `bpp=24`, backlight max `0x3fff`, and has one `timing@0` at `1260x2800`
- the VTD/R6130 node is `dsi_cmd_mode`, Visionox, `lane_map_0123`, `bpp=24`, backlight max `0x0fff`, and has `timing@0` through `timing@3`; `timing@0` is `1080x2400`
- the same run's DRM inventory still exposed connector `62` / encoder `61` / CRTC `166` on the VTD/R6130 `1080x2400` mode set, while post-Android logs bound `qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`, set `hactive=1260, vactive=2800, fps=120`, and reported the built-in screen at `1260 x 2800`
- Android reported `NT_EVENT_LOG: reboot not because of kernel panic`; there was no new display panic from this read-only run

Topology reserve-lock artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-topology-lock-acm-023-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T123502Z-bootimg-d1b-stockkmi-drm-topology-lock-acm-023-silver-liveacm-manual-liveacm/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T123505Z-bootimg-d1b-stockkmi-drm-topology-lock-acm-023-silver-liveacm/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T123645Z/
```

Result:

- output `023` `boot.img` sha256: `fc5010bf4820f41fbad4e33698891a3a2d0d8c39fe8d59b49f6a4255d6d8622c`
- the live ACM monitor opened `/dev/ttyACM0` and captured `13284` bytes before Android returned
- the payload found connector property `topology_control` as property `59` and set it to `1` on both the foreground `TEST_ONLY` and real nonblocking commit
- `TEST_ONLY` returned `ret=0`, and the real nonblocking commit also returned `ret=0` with the usual connector `62` / CRTC `166` / plane `88` / `1080x2400` target
- post-commit debugfs still showed command-DMA counters at `0000`, `COMMAND_ENGINE=OFF`, DSI-1 frame count `0`, and Cesta `dsi0 en:0` with zero core-clock/bandwidth votes; DSI clocks turned on (`BYTE_CLK=101742000`, `PIXEL_CLK=135656000`, `ESC_CLK=19200000`)
- Android returned on slot `_a`, `sys_boot_completed=1`, and retained `_sde_encoder_phys_cmd_handle_framedone_timeout` with `panic_log_2026-04-29-05-36-50`

Panel module-parameter artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-panel-param-ofnode-acm-024-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T125938Z-bootimg-d1b-stockkmi-drm-panel-param-ofnode-acm-024-silver-manual-liveacm/
```

Result:

- output `024` `boot.img` sha256: `013c8dd2ac5c5cd71950709b5fe69ffe3a7d3b8d9c9de2cd30f37afd2214074e`
- stage0 now passes `msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:` through `finit_module`, preserving the stock module selector instead of relying on kernel command-line parsing for a loadable module
- live ACM captured `93064` bytes and retained the decisive inventory before the temporary boot parked in fastboot; Silver was then manually rebooted and returned to Android on slot `_a`, verified boot `orange`, `sys_boot_completed=1`
- `/sys/class/drm/card0-DSI-1/modes` exposed RM69260 modes: `1260x2800x120vid`, `1260x2800x144vid`, `1260x2800x90vid`, `1260x2800x60vid`, and `1260x2800x30vid`
- `/sys/kernel/debug/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe` was present and the VTD/R6130 panel debugfs path was absent
- platform DSI display devices were bound under `/sys/bus/platform/drivers/msm-dsi-display`, and DSI controller devices were bound under `/sys/bus/platform/drivers/drm_dsi_ctrl`
- DRM inventory now reported connector `62`, encoder `61`, CRTC `164`, and primary plane `86`; CRTC `164` was mode-valid at `1260x2800x120vid`, and plane `86` supports linear `AR24`/`XR24`
- the old VTD/R6130 tuple (`CRTC 166`, plane `88`, `1080x2400`) is invalid for this corrected RM69260 inventory
- the payload exit status was nonzero because the inherited RC still had some non-critical `list-dir` argument/count failures; the panel-selection evidence itself is decisive

Interpretation: the panel mismatch was not an unexplained DT or vendor-init side effect. The stage0 module loader was dropping `msm_drm` module parameters, causing the loadable driver to ignore the stock `dsi_display0` selector and fall back to VTD/R6130. With module options preserved, Silver exposes the same RM69260 BOE panel family that stock Android binds. Silver's next highest-value work is a correct-panel target commit on connector `62` / CRTC `164` / plane `86` at `1260x2800`, with bounded post-min evidence and no additional generic connector/mode scanning.

RM69260 postmin target artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-postmin-acm-025-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T130818Z-bootimg-d1b-stockkmi-drm-rm69260-postmin-acm-025-silver-manual/
```

Result:

- output `025` `boot.img` sha256: `df7a59b4bf388df23f90a122f5b8163224f75ea94f291fa69799f9966e6155e8`
- stage0 preserved the RM69260 module selector and ran the corrected tuple: connector `62`, CRTC `164`, primary plane `86`, and `1260x2800`
- live ACM captured `21026` bytes, `fastboot_boot_status=0`, `linux_acm_monitor_status=0`, `result_status=0`, and `payload_done script=/expose-rc lines=28 failures=0`
- RM69260 debugfs was present, VTD/R6130 debugfs was absent, and `/sys/class/drm/card0-DSI-1/modes` still exposed the `1260x2800` video-mode set
- before commit, DSI-1 was `disabled`, the RM panel controller reported `CTRL_ENGINE=OFF`, `VIDEO_ENGINE=OFF`, and `COMMAND_ENGINE=OFF`, and command-DMA counters were zero
- atomic `TEST_ONLY | ALLOW_MODESET` returned `ret=0`, and the real nonblocking atomic commit also returned `ret=0` for framebuffer `71`
- immediately after commit, DRM core state latched connector `62 -> CRTC 164`, CRTC active mode blob `63`, plane `86 -> fb 71`, and the full `0,0,1260,2800` plane box
- after the one-second post sample, `/sys/class/drm/card0-DSI-1/enabled` reported `enabled`; RM `state_info` reported `CTRL_ENGINE=ON`, `VIDEO_ENGINE=ON`, `COMMAND_ENGINE=OFF`, `BYTE_CLK=170035200`, `PIXEL_CLK=226713600`, and `ESC_CLK=19200000`
- command-DMA stats moved from zeros to successful command lines (`0a65` trigger, `0b59` success), but `actual_brightness` still reported `0`
- Android returned cleanly on slot `_a`, verified boot `orange`, `sys_boot_completed=1`, and stock Android again bound `qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe` at `1260x2800`

Interpretation: the correct stock panel path now accepts both the atomic test and real commit, latches the framebuffer, enables DSI-1, and turns on the RM69260 video engine. This is real progress beyond the VTD/R6130 false path. It is not D3 complete yet because there is no attended visual proof and `actual_brightness` remains `0`; the next probe should hold the corrected RM69260 state longer and sample backlight, DSI, command-DMA, panel state, and DRM core state over time.

### Clear Panel-Selection Cross-Check

Clear/macOS then repeated the panel-selection inventory on the lead same-boot HID lane. The result is narrower than Silver: Clear has the RM selector, RM firmware node, and correct platform driver binding, but no-handoff DRM/debugfs still exposes the VTD/R6130 command-mode surface. Therefore, do not assume the Silver RM tuple on Clear until the selector-link/module-parameter probe records the actual live `msm_drm` parameter state after module load.

Platform DSI/ofnode artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-platform-dsi-hid-032/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T125532Z-d6-clear-drm-platform-dsi-hid-032-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T125535Z-d6-clear-drm-platform-dsi-hid-032/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T125745Z-d6-clear-drm-platform-dsi-hid-032/
```

Result:

- output `032` `boot.img` sha256: `55c7c469e3c3d08170cba4b721148d7600678c571cda197c1e1466d1671c877a`
- replacement kernel sha256: `c9efdf2d8a0cac21c59cf6ed0575f57eaf2d98d5768abc96a4fb93641033cba5`
- the payload still saw `msm_drm.dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:` in `/proc/cmdline` and chosen bootargs
- the correct display platform driver name is `msm-dsi-display`; primary and secondary DSI display devices were bound there, while DSI controller devices were bound under `drm_dsi_ctrl`
- `/sys/bus/mipi-dsi/devices` and `/sys/bus/mipi-dsi/drivers` were empty
- RM69260 and VTD/R6130 nodes were both present in firmware DT, but RM69260 panel debugfs was absent and VTD/R6130 debugfs was present
- no-handoff DRM still exposed the VTD/R6130 `1080x2400` command-mode surface, while stock Android after return bound RM69260 and reported `1260x2800`

Panel DT-property artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-panel-dt-props-hid-033/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T131033Z-d6-clear-drm-panel-dt-props-hid-033-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T131036Z-d6-clear-drm-panel-dt-props-hid-033/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T131245Z-d6-clear-drm-panel-dt-props-hid-033/
```

Result:

- output `033` `boot.img` sha256: `43f9c4572c54dee3da37044f89d901662df72b23b5b99f7fb3390806b22eb87a`
- replacement kernel sha256: `2cf4cc4bf13c0fc8b65886f547dc9d337dbf8cb26c03815eb6ec8f9dd74a8902`
- HID stayed healthy (`input_report_count=102`, `send_report_count=2`) and the payload completed cleanly (`payload_done lines=55 failures=0`)
- RM69260 is the BOE `dsi_video_mode` panel with one `timing@0` at `1260x2800`, `lane_map_0123`, `bpp=24`, and backlight max `0x3fff`
- VTD/R6130 is the Visionox `dsi_cmd_mode` panel with `timing@0` at `1080x2400`, `lane_map_0123`, `bpp=24`, and backlight max `0x0fff`
- DRM resources were still 3 connectors / 3 encoders / 4 CRTCs, and connector `62` remained attached to CRTC `166` with the VTD/R6130 `1080x2400` mode set
- post-Android logs again bound `qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`, set `hactive=1260`, `vactive=2800`, `fps=120`, and exposed the built-in screen at `1260 x 2800`

Interpretation: Clear is not suffering from the earlier assumed missing `dsi_display` platform driver, and DT selection alone does not explain the mismatch. The next Clear probe should be a no-handoff selector-link read that records `/sys/module/msm_drm/parameters/dsi_display0`, `/sys/module/msm_drm/parameters/dsi_display1`, `msm_drm` init/refcount state, and `/proc/modules` before any target commit.

## Clear/macOS DRM Smoke Renderer

The Clear/macOS HID route is the authoritative attended lane for same-boot no-handoff D3 follow-ups.

Atomic-fallback artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-smoke-hid-004/
```

Evidence:

```text
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T055619Z-d6-clear-drm-smoke-hid-004-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T055759Z-d6-clear-drm-smoke-hid-004/
```

Result:

- output `boot.img` sha256: `e8f1b34b5ff9f4acae8ca8a274d910598afd2a96ae99957a703bef35a3d0d08a`
- HID status/reboot worked and Android returned on Clear serial `00339362A001843`, slot `_a`, verified boot `orange`
- legacy `SETCRTC` failed with `errno=22` for mode `5120x2560`
- atomic fallback selected connector `33`, CRTC `166`, primary plane `88`, and also failed atomic commit with `errno=22`

Instrumented atomic-scan artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-smoke-hid-005/
```

Evidence:

```text
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T061051Z-d6-clear-drm-smoke-hid-005-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T061233Z-d6-clear-drm-smoke-hid-005/
```

Result:

- output `boot.img` sha256: `e206f7cb7720cc8932a07f2c0c67c10c83080cb2e1209c790a25e077967aee2d`
- DRM resources reported 3 connectors, 3 encoders, 4 CRTCs, and max dimensions `20480x8640`
- CRTC `166` was already mode-valid at `1080x2400`; CRTCs `231`, `240`, and `249` were also enumerated
- connected connector `33` was type `15` with 37 modes and encoder `32`
- primary plane `88` had `possible=0xf` and supported both `XR24` and `AR24`
- the scan logged modes from `5120x2560` and `2160x5120` down through common fallback modes such as `1920x1080`, `1366x768`, `1360x768`, `1280x800`, and `1280x768`
- every observed atomic `TEST_ONLY` candidate returned `errno=22`; no `ret=0` candidate was seen
- Android returned cleanly with `sys_boot_completed=1`; the host HID monitor found the gadget but received no status reports during the logging-heavy scan

Interpretation: generic raw KMS is no longer the fastest Nothing display route by itself. The remaining display work needs an MSM/SDE-specific missing piece: a DRM-client-helper path, an Android/HWC-style private property sequence, a panel/topology sysfs trigger, or a smaller named setup step. Further raw KMS attempts should change one of those variables explicitly.

Active-CRTC plane-only artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-smoke-hid-009/
```

Evidence:

```text
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T071413Z-d6-clear-drm-smoke-hid-009-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T071416Z-d6-clear-drm-smoke-hid-009/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T071552Z-d6-clear-drm-smoke-hid-009/
```

Result:

- output `boot.img` sha256: `bc3b7f250dcb96305da2cb911502956d1f6af61efaa35feae872f63278b0248e`
- payload `expose-tool` sha256: `907b8e37a137ba5818c0132b9c1f05b582ccdb64531f3e9f066ac88e565c8128`
- payload rc sha256: `077febcfceabfd714745d0e696a01ec3915e9a26b732d841e104dba828c51a5c`
- the payload rc was the one-line active-CRTC smoke: `drm-smoke d3-drm-smoke /dev/dri/card0 8 24 /tmp/drm-smoke.txt`
- HID status/reboot remained healthy: 15 input reports, two host commands, `ack status`, and `ack reboot`
- DRM resources reported 3 connectors, 3 encoders, 4 CRTCs, and max dimensions `20480x8640`
- CRTC `166` was active at `1080x2400`
- the build submitted only legacy `SETPLANE` and atomic plane-only updates against plane `88`; it did not submit connector `CRTC_ID`, CRTC `MODE_ID`, CRTC `ACTIVE`, `ALLOW_MODESET`, or connector-plane fallback commits
- `XR24` failed with legacy `SETPLANE errno=22` and atomic plane-only `TEST_ONLY errno=22`
- `AR24` also failed with legacy `SETPLANE errno=22` and atomic plane-only `TEST_ONLY errno=22`; final marker was `payload_drm_smoke_done result=failed step=plane_only method=none errno=22 mode=1080x2400`
- Android returned to Clear serial `00339362A001843`, slot `_a`, verified boot `orange`, `sys_boot_completed=1`

Interpretation: the active plane by itself is not enough to write the current scanout buffer with a dumb-buffer FB under these constraints. The next useful probe should parse the `IN_FORMATS` blob and SDE plane/private properties for plane `88` and the active CRTC path. Do not spend another run on connector `33`, generic mode lists, or adding `ALLOW_MODESET` back to this lane.

Target-child Clear artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-target-child-hid-001/
```

Evidence:

```text
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T075013Z-d6-clear-drm-target-child-hid-001-r3-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T075153Z-d6-clear-drm-target-child-hid-001-r3/
```

Result:

- output `boot.img` sha256: `8ed5ee576a45901dc04cbcc3f5f468dae731fbca80b4c9f1379d44848e44028e`
- built on Hetzner Builder 3 (`expose-builder-nothing`) from `/home/ccheever/projects/expose-codex-llp0120`, then copied back to the Mac for the attended Clear run
- runner environment pinned `ANDROID_SERIAL=00339362A001843` and `FASTBOOT_SERIAL=00339362A001843`; earlier unpinned attempts failed in pre-capture selection and are not image behavior evidence
- payload rc targeted connector `62`, CRTC `166`, primary plane `88`, mode `1080x2400`, and a 45 second hold
- stage0 pre-keyboard tick still had no fbdev/TTY substrate: `drm=1`, `fb0=0/0`, `tty0=0/0`, `tty1=0/0`; by payload time DRM resources were available
- the target tuple passed foreground atomic `TEST_ONLY`: `payload_drm_atomic_result req=1 test=1 nb=0 ret=0 errno=0`
- the forked real nonblocking commit also returned immediately: `payload_drm_atomic_result req=2 test=0 nb=1 ret=0 errno=0`, `payload_drm_atomic_done plane=88 nb=1 result=ok`, and `payload_drm_target_child_result ret=0 errno=0 hold=45`
- HID enumerated as `Expose Stage0 HID`; the host could send `status` and attempted `reboot`, but received zero input reports in this run
- Clear returned to stock Android on slot `_a` with verified boot `orange` and `sys_boot_completed=1`

Interpretation: Clear now repeats the silver software KMS result in the preferred same-boot temporary lane. The result does not prove physical visibility and does not fix HID input-report delivery; it only confirms that the full connector/CRTC/plane atomic path is accepted on Clear when the run is serial-pinned and built from the Hetzner Nothing builder.

### Clear Target-Commit Visibility Diagnostics

Clear/macOS follow-ups on 2026-04-29 UTC narrowed the remaining D3 question from "can KMS commit?" to "does the accepted commit become visible scanout?"

Decisive target-child repeat:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-target-child-hid-006/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T072658Z-d6-clear-drm-target-child-hid-006-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T072701Z-d6-clear-drm-target-child-hid-006/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T072838Z-d6-clear-drm-target-child-hid-006/
```

Result:

- output `boot.img` sha256: `564177fddf45eae874de83ab75387cf8d4e0913c88d64d30dfa20cdbb22c9911`
- foreground `TEST_ONLY` succeeded: `payload_drm_atomic_result req=1 test=1 nb=0 ret=0 errno=0`
- child real nonblocking commit succeeded: `payload_drm_atomic_result req=2 test=0 nb=1 ret=0 errno=0`, `payload_drm_atomic_done plane=88 nb=1 result=ok`, and `payload_drm_target_child_result ret=0 errno=0 hold=45`
- Clear returned to Android on slot `_a`

Visibility/property diagnostic:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-visibility-target-hid-007/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T074427Z-d6-clear-drm-visibility-target-hid-007-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T074430Z-d6-clear-drm-visibility-target-hid-007/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T074607Z-d6-clear-drm-visibility-target-hid-007/
```

Result:

- output `boot.img` sha256: `0dff71277241276a70eca14dbaded369c3f4bd798c050976a6ebd478d92620dc`
- no backlight class entries were visible at payload time: `payload_display_backlight entries=0 errno=0`
- no useful `/sys/class/drm` entries were visible to the payload: `payload_display_drm_sysfs entries=0 data=-`
- connector `62` already had `DPMS=0`, `CRTC_ID=166`, `panel_mode=2`, `bl_scale=1024`, `sv_bl_scale=65535`, `LP=0`, `frame_trigger_mode=0`, `dsc_mode=0`, `topology_control=0`
- CRTC `166` had `ACTIVE=1`, `MODE_ID=258`, `core_clk=660000000`, and high AB/IB votes
- primary plane `88` had `FB_ID=0`, `CRTC_ID=166`, zero CRTC/SRC geometry before the target commit, `alpha=65535`, and `zpos=0`
- plane `88` `IN_FORMATS` parsed as 48 formats and one linear modifier; `XR24` and `AR24` are supported, so the earlier plane-only failures are not explained by a missing fourcc/modifier
- target commit again returned `ret=0` with a 70 second hold, but HID did not attach this run

Core-state/post-commit diagnostics:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-core-state-target-hid-009/
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-child-post-state-hid-010/
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-child-post-state-hid-011/
```

Result:

- `-009` (`boot.img` sha256 `c93eeca7314c315ce77ae08b4f2eb3a755112bf0328bd5f939b8a707d74eda83`) proved pre-target core state: connector/CRTC active, but plane `88` still had `fb=0` and zero CRTC/SRC geometry before the target commit
- `-010` (`boot.img` sha256 `ee45d364e1b736a1041d6084998ab8d0d5d15b6d51d9bc1c1f23acee8b0e1361`) inserted post-commit child state reads; pmsg stopped after `payload_drm_atomic_done plane=88 nb=1 result=ok`, before any child-post state marker
- `-011` (`boot.img` sha256 `8c78071c47821fcd269c7e82d8043ea892cb8637be84c23c390b78c2fa8e8aed`) added checkpoints and HID attached; pmsg reached `payload_drm_target_child_commit_result ret=0 errno=0` and `payload_drm_target_child_post_step step=sleep_begin seconds=1`, but never reached `sleep_done`
- Clear returned to Android after `-010` and `-011`; `-011` created Android minidump/crashlog traces and `sys.first.rescue_reboot=1`, but pstore/last-kmsg remained inaccessible from stock Android

Visibility-post Clear artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-visibility-post-hid-011/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T084554Z-d6-clear-drm-visibility-post-hid-011-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T084734Z-d6-clear-drm-visibility-post-hid-011/
```

Result:

- output `boot.img` sha256: `05dd44aa265a611a88dd4ba0396e002151d23586683f3bdf99a7f2e73be7e4de`
- built on Hetzner Builder 3 (`expose-builder-nothing`) from `/home/ccheever/projects/expose-codex-llp0120`, then copied back to the Mac for the serial-pinned Clear run
- the build used system Ubuntu clang 18.1.3 for this operational artifact because the current invocation did not use the staged canonical Android clang prebuilt path
- HID enumerated and the host sent both commands, but `input_report_count=0`; the structured status evidence is still pmsg/logcat after Android return
- pre-keyboard status still had no fbdev or TTY substrate: `drm=1`, `graphics=-1`, `fb0=0/0`, `tty0=0/0`, `tty1=0/0`
- backlight unblank/write reported success on `panel0-backlight`, changing `brightness` from `3276` to `8191`, but `actual_brightness` stayed `0` and `bl_power` stayed `0`
- `/sys/class/drm` had `card0-DSI-1:connected/disabled/On/-`; connector `62` had `CRTC_ID=166`, CRTC `166` had `ACTIVE=1` and `MODE_ID=258`, and plane `88` was primary but still had `FB_ID=0` and zero CRTC/SRC geometry before the target path
- plane `88` `IN_FORMATS` parsed as 48 formats with one linear modifier; the compact list includes `XR24` and `AR24`
- foreground atomic `TEST_ONLY` and child real nonblocking commit both returned `ret=0`; retained pmsg stopped at `payload_drm_target_child_post_step step=sleep_begin seconds=1` before `sleep_done`, child post-state, or `payload_done`

Interpretation: the accepted real commit still appears to wedge or reboot the temporary stage0 environment before even a one-second child sleep can complete. The newest clue is that the easy format/modifier explanation is gone while the panel path remains logically disabled: brightness writes succeed, but `actual_brightness=0` and DSI sysfs says `disabled`. This explains why software commit success has not become D3: the KMS API accepts the request, but the panel/DSI/display pipeline does not produce a stable observable session under the current stage0 conditions.

Visible-hold Clear artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-visible-target-hid-012/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T085411Z-d6-clear-drm-visible-target-hid-012-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T085414Z-d6-clear-drm-visible-target-hid-012/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T085550Z-d6-clear-drm-visible-target-hid-012/
```

Result:

- output `boot.img` sha256: `e63a297dae94dc374759a5e6628a725668fd36c25701d9a67b52a706e5639a81`
- payload `expose-tool` sha256: `19b7059550445ba4bb86ca4e67941525b72b24730ed66d1c7e1a9d4170560ea1`
- payload rc sha256: `e0275986cc51ae280abfbec1cc314cd39244a226ea6851da9934c13e762b39a0`
- packaged `expose-drm-visible-target.rc`, which disables post-commit diagnostics and uses a 100 second visible hold
- foreground `TEST_ONLY` succeeded: `payload_drm_atomic_result req=1 test=1 nb=0 ret=0 errno=0`
- child real commit returned success and the child result marker survived: `payload_drm_atomic_result req=2 test=0 nb=1 ret=0 errno=0`, `payload_drm_target_child_commit_result ret=0 errno=0`, `payload_drm_target_child_result ret=0 errno=0 hold=100 post_diag=0`
- HID attached (`device_found_count=1`) and accepted two host reports, but produced zero input reports after the commit
- Clear returned to Android on slot `_a`, verified boot `orange`, `sys_boot_completed=1`
- Android minidump extraction reported `restart_info = _sde_encoder_phys_cmd_handle_framedone_timeout`; `sys.first.rescue_reboot=1` and `vendor.nt_dump.last_dump=panic_log_2026-04-29-01-55-55`

Interpretation: the blocker is now named. The accepted KMS request enters the SDE command-mode path and times out waiting for framedone. Next work should inspect the TE/vsync/frame-trigger path, DSI command-mode kickoff, panel low-power state, topology/private SDE properties, and any Android/HWC sequence needed before a standalone KMS client can present a frame.

Postmin Clear artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-postmin-hid-013/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T091829Z-d6-clear-drm-postmin-hid-013-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T091832Z-d6-clear-drm-postmin-hid-013/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T092009Z-d6-clear-drm-postmin-hid-013/
```

Result:

- built on Hetzner Builder 3 (`expose-builder-nothing`) from `/home/ccheever/projects/expose-codex-llp0120` with Android clang `11368308` / `r510928`, then copied back to the Mac for the serial-pinned Clear run
- output `boot.img` sha256: `d1721f02741746e25b0e86c85083d787069d0f9d90b30f7b61f5f8acd5d095b4`
- source `expose-tool.c` sha256: `50d6c3d8fd9eb95c0685ab0af41ee3b3be89f3719c8209446ab09ce82de8707d`
- payload rc sha256: `658c961d84f7c305aeb400d22c9c6838c11aee3a7dae03a0485b0d9a0a4b09b2`
- packaged `expose-drm-postmin-target.rc`, which logs DSI/backlight/core latch state immediately after the real nonblocking commit
- foreground `TEST_ONLY` still succeeded; the retained pmsg line is truncated, but the child real commit completed with `ret=0`
- child real commit returned success, then immediate post-commit DRM state latched: `conn_crtc=166 active=1 mode=63 fb=72 plane_crtc=166`, `box=0,0,1080,2400`, `src=0,0,70778880,157286400`
- DSI and backlight did not enable even after the DRM latch: `card0-DSI-1` stayed `connected/disabled/On/-`, and `panel0-backlight` stayed `brightness=8191 actual_brightness=0 bl_power=0`
- pmsg reached `payload_drm_target_child_post_min_done` and `payload_drm_target_child_result ret=0 errno=0 hold=20 post_diag=0 post_min=1`
- HID attached and accepted two host reports, but again produced zero input reports after commit
- Clear returned to Android on slot `_a`, verified boot `orange`, `sys_boot_completed=1`; Android retained `vendor.restart_reason=[_sde_encoder_phys_cmd_handle_framedone_timeout]`, `sys.first.rescue_reboot=1`, and minidump extraction created `panic_log_2026-04-29-02-20-15`

Interpretation: the KMS core state is now proven to latch the framebuffer and plane geometry before the timeout. The remaining blocker is below the generic DRM property state: SDE command-mode framedone, TE/vsync/frame-trigger, DSI kickoff, panel enable/low-power exit, or a private topology/property sequence normally supplied by Android/HWC.

Debugfs discovery Clear artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-debugfs-discovery-hid-014/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T092534Z-d6-clear-drm-debugfs-discovery-hid-014-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T092537Z-d6-clear-drm-debugfs-discovery-hid-014/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T092714Z-d6-clear-drm-debugfs-discovery-hid-014/
```

Result:

- output `boot.img` sha256: `9136345120b52b3caab54035cc8664aa5325a2da049f76eee58f8e6617ccaa6f`
- payload `expose-tool` sha256: `9818d3e5fbc154d506d1bc405815b8ea230f028af8e13527e903c3d5e49d3591`
- payload rc sha256: `9ff0254f7bf17db4c6914140f695dfefe1f3cf7649f60c675acf0654ba92794e`
- packaged a non-commit `expose-drm-debugfs-discovery.rc`; no full KMS commit was attempted
- `debugfs` was already mounted (`result=busy errno=16`)
- `/sys/kernel/debug/dri` exposed nodes `0` and `128`
- `/sys/kernel/debug/dri/0` reported 34 entries; retained pmsg included `DP-1`, `DSI-1`, `Virtual-1`, `bridge_chains`, `clients`, `crtc-0`, `crtc-1`, and `crtc-2`
- `/sys/kernel/debug/dri/0/debug` reported 48 entries; retained pmsg included `core_irq`, `core_perf`, `dbg_ctrl`, `disable_early_EPT_handling`, `disp_cc_off`, `disp_cc_reg`, `dsi0_ctrl_off`, and `dsi0_ctrl_reg`
- `/sys/kernel/debug/dri/0/name` identified `msm_drm dev=ae00000.qcom,mdss_mdp`
- HID stayed healthy (`input_report_count=15`), and Clear returned to Android on slot `_a`

Interpretation: we now have a safe SDE/DRM debugfs surface for framedone diagnostics. Broad debugfs dumping should stay out of the crash-path probe; the useful surface is the focused SDE and DSI files under `/sys/kernel/debug/dri/0/debug` and `/sys/kernel/debug/dri/0/DSI-1`.

Targeted Builder 2 debugfs/SDE read:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-debugfs-sde-hid-015/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T093755Z-d6-clear-drm-debugfs-sde-hid-015-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T093758Z-d6-clear-drm-debugfs-sde-hid-015/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T093924Z-d6-clear-drm-debugfs-sde-hid-015/
```

Result:

- built on Hetzner Builder 2 (`expose-builder-pixel`) with Android clang `11368308` / `r510928`; output `boot.img` sha256: `066ee4801c7cfc7787bdd265f07747607abfde33c95f302b7900662a5c17b348`
- packaged `expose-drm-debugfs-sde-read.rc`, a no-commit payload using chunked retained reads for selected debugfs files
- HID stayed healthy (`input_report_count=18`, two host reports accepted), and Clear returned to Android on slot `_a`, verified boot `orange`, `sys_boot_completed=1`
- `/sys/kernel/debug/dri/0` exposed connector, CRTC, encoder, plane, `bridge_chains`, `clients`, `internal_clients`, and `state`; `clients` was empty at this stage
- `/sys/kernel/debug/dri/0/debug` exposed the SDE-specific nodes `evtlog_dump`, `hw_fence_status`, `rm_status`, `dump`, `dump_mode`, `enable`, `core_irq`, `core_perf`, `dsi0_ctrl_reg`, `dsi0_phy_reg`, `disp_cc_reg`, and register-window files
- `/sys/kernel/debug/dri/0/DSI-1` exposed `esd_status_interval`, `force`, `num_bl_frames`, `output_bpc`, `rx_cmd`, `tx_cmd`, and `vrr_range`
- pre-commit core state stayed attached-but-idle: `conn_crtc=166 active=1 mode=258 fb=0 plane_crtc=166`, `box=0,0,0,0`
- selected reads succeeded for `dbg_ctrl` (`0x0`), `disp_cc_reg`, `dsi0_ctrl_reg`, `bridge_chains`, and DRM `state`; `core_irq` read as zero bytes

Interpretation: the next crash-path probe should add the smallest immediate post-commit reads for `evtlog_dump`, `rm_status`, `hw_fence_status`, `dsi0_ctrl_reg`, and `disp_cc_reg` before any one-second sleep. That is the highest-value way to connect the accepted DRM latch to the `_sde_encoder_phys_cmd_handle_framedone_timeout` without returning to broad property scans.

Post-commit debugfs attempt:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-postdebugfs-hid-016/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T095624Z-d6-clear-drm-postdebugfs-hid-016-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T095627Z-d6-clear-drm-postdebugfs-hid-016/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T095804Z-d6-clear-drm-postdebugfs-hid-016/
```

Result:

- built on Hetzner Builder 3 with Android clang `11368308` / `r510928`; output `boot.img` sha256: `e2a0444cd3fa2f3fdced61a316e8cfd2e14b66df251b68aac23815218ed8e2a0`
- packaged `expose-drm-postdebugfs-target.rc`, which mounts debugfs and requests a post-commit selected SDE read after the accepted connector `62` / CRTC `166` / plane `88` target commit
- HID attached and returned one status report, but no reports after the payload entered the target path
- retained pmsg reached `payload_drm_target_begin ... post_debugfs=1`, DRM resources, the `1080x2400x144vid_cmd` mode selection, and `payload_drm_target_step step=buffer`; it did not retain `TEST_ONLY`, child commit, or selected post-commit debugfs lines
- Clear returned to Android on slot `_a`, verified boot `orange`, `sys_boot_completed=1`; Android retained `vendor.restart_reason=[_sde_encoder_phys_cmd_handle_framedone_timeout]` and minidump extraction created `panic_log_2026-04-29-02-58-10`

Follow-up retained-pmsg no-commit control:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-debugfs-panic-hid-016/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T095954Z-d6-clear-drm-debugfs-panic-hid-016/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T100228Z-d6-clear-drm-debugfs-panic-hid-016/
```

Result:

- built on Hetzner Builder 3 with Android clang `11368308` / `r510928`; output `boot.img` sha256: `64e23acbfdaef8ccbb3b7d20bf45e01f0f21a876321b5a1ce23823480a90ec0d`
- packaged the no-commit debugfs discovery payload with a deliberate sysrq crash exit to preserve pmsg
- retained full SDE/DRI discovery: `/sys/kernel/debug/dri` exposed `0` and `128`; `/sys/kernel/debug/dri/0` exposed 34 entries including `DP-1`, `DSI-1`, `Virtual-1`, `bridge_chains`, `clients`, `crtc-0` through `crtc-3`, `crtc166`, and `debug`; `/sys/kernel/debug/dri/0/debug` exposed 48 entries including `evtlog_dump`, `hw_fence_status`, `hw_log_mask`, `core_irq`, `core_perf`, `dbg_ctrl`, `disp_cc_reg`, `dsi0_ctrl_reg`, and `dsi0_phy_reg`
- `/sys/kernel/debug/dri/0/DSI-1` exposed `esd_status_interval`, `num_bl_frames`, `rx_cmd`, `tx_cmd`, and `vrr_range`; DRM core state stayed pre-commit with `conn_crtc=166 active=1 mode=258 fb=0 plane_crtc=166`, `box=0,0,0,0`
- selected pre-commit register reads worked for `disp_cc_reg` and `dsi0_ctrl_reg`; `core_irq` read as zero bytes

Interpretation: the safe no-commit path can retain detailed debugfs evidence, but the first post-commit selected-read hook did not survive far enough to capture it. That result was superseded by the quieter Builder 2 rerun below.

Corrected post-commit debugfs rerun:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-postdebugfs-hid-016/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T100729Z-d6-clear-drm-postdebugfs-hid-016-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T100732Z-d6-clear-drm-postdebugfs-hid-016/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T100911Z-d6-clear-drm-postdebugfs-hid-016/
```

Result:

- rebuilt on Hetzner Builder 2 (`expose-builder-pixel`) with canonical Android clang `11368308` / `r510928`; copied-back `boot.img` sha256: `a2f3a8d043c2ffa01edf880754d337ea57d4f464945e2f0935864e28f2c9834b`
- `TEST_ONLY` returned `ret=0`, the child real nonblocking commit returned `ret=0`, and the post-commit plane box latched to `0,0,1080,2400`
- retained pmsg captured all five immediate post-commit debugfs reads before `payload_drm_target_child_post_min_sleep_begin`
- `rm_status` showed allocated LM/DSPP/DS/CTL/pingpong resources; `evtlog_dump` and `hw_fence_status` were two-byte reads; `dsi0_ctrl_reg` stayed readable/nonzero; the retained `disp_cc_reg` window was effectively zero beyond the first register row
- Clear returned to Android on slot `_a`, verified boot `orange`, `sys_boot_completed=1`; Android retained `vendor.restart_reason=[_sde_encoder_phys_cmd_handle_framedone_timeout]` and minidump extraction created `panic_log_2026-04-29-03-09-15`

Interpretation: the target frame is accepted, the DRM plane state latches, and the SDE resource manager allocates a display pipeline before the command-mode framedone timeout. The next useful work is not more generic DRM enumeration; it is the SDE/HWC sequencing gap around TE/vsync/frame-trigger, DSI kickoff, panel low-power/enable state, and topology/private properties.

Panel/DSI debugfs inventory and post-commit panel-state read:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-debugfs-panel-read-hid-018/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T102944Z-d6-clear-drm-debugfs-panel-read-hid-018-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T102947Z-d6-clear-drm-debugfs-panel-read-hid-018/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T103112Z-d6-clear-drm-debugfs-panel-read-hid-018/

/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-postdebugfs-panel-hid-019/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T103732Z-d6-clear-drm-postdebugfs-panel-hid-019-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T103735Z-d6-clear-drm-postdebugfs-panel-hid-019/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T103914Z-d6-clear-drm-postdebugfs-panel-hid-019/

/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-postdebugfs-panel-phy-on-hid-020/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T105426Z-d6-clear-drm-postdebugfs-panel-phy-on-hid-020-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T105429Z-d6-clear-drm-postdebugfs-panel-phy-on-hid-020/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T105608Z-d6-clear-drm-postdebugfs-panel-phy-on-hid-020/

/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-debugfs-dsi-ctrl-status-hid-021/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T110552Z-d6-clear-drm-debugfs-dsi-ctrl-status-hid-021-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T110555Z-d6-clear-drm-debugfs-dsi-ctrl-status-hid-021/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T110730Z-d6-clear-drm-debugfs-dsi-ctrl-status-hid-021/

/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-postdebugfs-mini-hidmark-021/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T110829Z-d6-clear-drm-postdebugfs-mini-hidmark-021-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T110832Z-d6-clear-drm-postdebugfs-mini-hidmark-021/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T111127Z-d6-clear-drm-postdebugfs-mini-hidmark-021/
```

Result:

- `-018` built a no-commit panel/debugfs inventory image (`boot.img` sha256 `aa6790b90bb3c720271c9945fb67662fcc14c15c829df5357ce7d62d8b5185f0`) and returned cleanly with HID healthy (`input_report_count=13`)
- `-018` proved the panel debugfs node is `/sys/kernel/debug/qcom,mdss_dsi_vtdr6130_fhd_plus_cmd`; it exposes `clk_gating_config`, `cmd_sched_params`, `dsi-ctrl-0`, `dsi-phy-0_allow_phy_power_off`, `dsi-phy-0_regulator_min_datarate_bps`, `dump_info`, `esd_check_mode`, `esd_trigger`, `misr_data`, `parser`, `ulps_feature_enable`, `ulps_status`, and `ulps_suspend_feature_enable`
- `-018` also confirmed DSI connector files `num_bl_frames`, `rx_cmd`, `tx_cmd`, and `vrr_range`, plus SDE-Cesta files `debug_mode` and `status`
- `-019` built the post-commit panel-state image (`boot.img` sha256 `a725712d20cd7b2ff07a57c9e3b9642976660ecfc4687471792ce831253efa23`) and returned to Android on slot `_a`, verified boot `orange`, `sys_boot_completed=1`
- `-019` again accepted the real nonblocking commit (`ret=0`) and latched the plane box to `0,0,1080,2400`, then retained the immediate panel reads before the one-second sleep marker
- post-commit panel state was not simply ULPS or clock gating: `ulps_status=N`, `clk_gating_config=0`, `cmd_sched_params` reported start `0` / width `0`, and `num_bl_frames=0`
- `dump_info` identified the active panel as `qcom,mdss_dsi_vtdr6130_fhd_plus_cmd`, a `vtdr6130 amoled cmd mode dsi visionox panel with DSC`, `1080x2400@144fps`, clock master `dsi-ctrl-0`
- `dsi-phy-0_allow_phy_power_off` read `Y`; `sde_cesta_0/status` reported `client1:dsi0 en:0`, `aoss_cp_level:4`, and zero core-clock/bandwidth votes
- Android again retained `vendor.restart_reason=[_sde_encoder_phys_cmd_handle_framedone_timeout]` and `panic_log_2026-04-29-03-39-18`
- `-020` built the controlled panel PHY power-off nudge image (`boot.img` sha256 `e74c5a001e3c30263c200cc108626598af0bafc8b2b607b13e14d456b6bd83c1`) and returned to Android on slot `_a`, verified boot `orange`, `sys_boot_completed=1`
- `-020` proved the debugfs write path works: retained pmsg showed `dsi-phy-0_allow_phy_power_off` read `Y`, accepted `write-file-text ... value=N`, and read back `N`
- the nudge did not advance D3: retained payload evidence stopped at `payload_drm_target_step step=buffer`, before the `TEST_ONLY`/child commit/postdebugfs markers that survived in `-019`; Android again retained `vendor.restart_reason=[_sde_encoder_phys_cmd_handle_framedone_timeout]` and `panic_log_2026-04-29-03-56-14`
- `-021` built the no-commit Clear DSI controller status image (`boot.img` sha256 `afd07564552995339d50556ecfe89a200360caf54260937867e7729851590700`) and returned cleanly with `sys_boot_completed=1`
- `-021` matched the Silver DSI-controller result on the lead Clear lane: `state_info` reported `CTRL_ENGINE=OFF`, `VIDEO_ENGINE=OFF`, `COMMAND_ENGINE=OFF`, `BYTE_CLK=0`, `PIXEL_CLK=0`, and `ESC_CLK=0`; `cmd_dma_stats` stayed zeroed; `enable_cmd_dma_stats=N`; Cesta kept `client1:dsi0 en:0` with zero core-clock/bandwidth votes; and DRM pre-state stayed `conn_crtc=166 active=1 mode=258 fb=0 plane_crtc=166 box=0`
- `-021` also validated the 8 second payload dispatch delay and HID payload markers: host HID captured 42 input reports / 2688 bytes, including DSI chunks, which is a usable same-boot telemetry path for future non-crash and early-crash payloads
- `postdebugfs-mini-hidmark-021` is not a D3 datapoint: it returned to Android, but UDC never appeared (`udc=0`, `device_found_count=0`), no payload ran, and Android recorded `vendor.restart_reason=[sysrq triggered crash]` rather than the framedone path
- corrected `postdebugfs-mini-hidmark-022` (`boot.img` sha256 `4002497fa3eda19998d28b0e34660aaf015b732fc4b642ea8b966a8ceb773459`) fixed that evidence-channel failure: HID saw the structured pre-keyboard status and payload markers, the full atomic commit and mini DSI debugfs read both returned, and Android later retained `_sde_encoder_phys_cmd_handle_framedone_timeout`

Interpretation: the command-mode panel is known and not in ULPS, but the accepted DRM commit still leaves DSI0 without an SDE-Cesta enable/vote and never produces a backlight/frame count. Disabling DSI PHY power-off gating is not the missing sequence and should not be repeated. Silver `016` has now run the command-DMA-stats version of this probe and showed DSI clocks turn on while command-DMA, command engine, Cesta votes, and frame count remain idle. The next commit-side probes should change a named command-mode sequencing variable, starting with connector `frame_trigger_mode`, while retaining only the small command-DMA/Cesta/frame-count/latch post-read set.

Clear/macOS command-DMA/frame-trigger follow-up, 2026-04-29 UTC: baseline `bootimg-d6-clear-drm-postdebugfs-cmd-dma-hid-023` (`sha256=8a4b733b8477e0a44b23dd458e64c8f5059e6945414eb502cb5436f583b50a38`) accepted the same full commit and turned on the DSI controller/command engine/clocks, but command-DMA counters, DSI frame count, Cesta `dsi0 en`, and backlight actual brightness stayed at zero before Android recorded `_sde_encoder_phys_cmd_handle_framedone_timeout`. `bootimg-d6-clear-drm-ft-posted-cmd-dma-hid-025` (`sha256=dc92c4d2e6173ec45e6f41d7ad21c62a3d11a805a7d41f0d1753643a4d2a24c9`) added connector `frame_trigger_mode=2 posted_start`; both atomic requests returned `0`, HID retained `post_cmd_dma_done` and `ack reboot`, and Android came back without a new framedone minidump. `bootimg-d6-clear-drm-ft-posted-cmd-dma-delay-hid-026` (`sha256=88f2bc27b6a915155494e6febf9ecacd237277472f37926c87ca02551840de86`) added immediate, 1 second, and 5 second post samples: `COMMAND_ENGINE=ON` and DSI clocks stayed on, `aoss_cp_level` rose to `4`, but command-DMA counters, `num_bl_frames`, actual brightness, and Cesta core/bandwidth votes still did not move. The longer posted observe run `bootimg-d6-clear-drm-ft-posted-observe-hidmark-026` (`sha256=c99f1769dcde35189ae109f18dccf33a4ccace794e2e9d3a09918422b9fe2aad`) held that state through roughly 80 seconds while DRM core state still showed `fb=72` and the `1080x2400` plane box latched. `bootimg-d6-clear-drm-dsc-ft-posted-observe-hidmark-027` (`sha256=673f858e1a7634e75f7017089abc0d0c11c0b4a09eb391f19e3116e9335938f6`) then added `dsc_mode=1` on top of posted-start; both atomic requests still returned `0`, but the result was identical: command-DMA counters and `num_bl_frames` stayed zero, actual brightness stayed `0`, Cesta remained at `pwr_override:1` with zero core/bandwidth votes, and Android reported no new kernel-panic reboot. `bootimg-d6-clear-drm-ft-serialize-cmd-dma-delay-hid-027` (`sha256=bf5b6d4c9a4ad0bd26bd8ac8e2b8b1d7b79e6a1b26bdd564a34369d2d2d02660`) set `frame_trigger_mode=1 serialize_frame_trigger`; it accepted the commit, then lost the HID tail and reboot ACK and Android recorded `_sde_encoder_phys_cmd_handle_framedone_timeout` with `panic_log_2026-04-29-05-04-17`. Interpretation: `posted_start` is a stable observation base but not display-up, and DSC-on-posted is not sufficient. Park serialize and another PHY-gating nudge; the next Clear probe should either map the stage0 panel identity mismatch or combine posted-start with topology/pre-kickoff/Cesta/TE-style sequencing, while Pink remains the installed-mode recovery bench.

Clear/macOS RM69260 correction, 2026-04-29 UTC: selector-link probe `bootimg-d6-clear-drm-selector-link-hid-034` (`sha256=13f7247465775517e7d84c6508fd76a60cfdb98c02fa097b9213ca690499a8e2`) explained why Clear still exposed VTD/R6130: the boot cmdline included `msm_drm.dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`, but the live loadable-module parameters `dsi_display0` and `dsi_display1` were blank. After the stage0 loader began preserving module options, `bootimg-d6-clear-drm-rm69260-postmin-hid-035` (`sha256=bfcf28add73ccaafbb4046c2f9a9fd929c20aaeb95293f9859da6152d08665e8`) exposed the corrected RM69260 surface on the lead Clear lane: RM debugfs present, VTD absent, DSI modes `1260x2800x120vid` through `30vid`, connector `62`, CRTC `164`, plane `86`, and both atomic requests returned `0`. The framebuffer latched at `fb=71` with box `0,0,1260,2800`; DSI-1 was `enabled`; RM reported `CTRL_ENGINE=ON`, `VIDEO_ENGINE=ON`, `COMMAND_ENGINE=OFF`, `BYTE_CLK=170035200`, `PIXEL_CLK=226713600`, and `ESC_CLK=19200000`; command-DMA counters moved; HID ACK/reboot stayed usable; and Android returned. `bootimg-d6-clear-drm-rm69260-observe-hid-036` (`sha256=445b5fb181c905155036623cc9d0527fd2173e179f4b388fe595b0bbcecacdd4`) held the same state through `s75`, with `input_report_count=124` and clean Android return. Across Silver `026` and Clear `035`/`036`, `brightness` reaches `16383` but `actual_brightness` remains `0`, so the next useful probe is a source-informed panel/backlight/DCS/debugfs discovery, not another connector/mode/plane variant.

Clear/macOS clean RM69260 brightness rerun, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-brightness-hid-038` was rebuilt on Hetzner Builder 2 from the current payload source (`boot.img` sha256 `820460c0599645b31cdcd590b2ed6ffc3533c7f616dcb6fe1273ca84b3bc6d80`; replacement kernel sha256 `fb41448112d71a8daa7479f011151b62ed6fb327dc6bca857b81d86d6c770296`; `linux_host_name=expose-builder-pixel`). Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T135920Z-d6-clear-drm-rm69260-brightness-hid-038-orchestrator/`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T135923Z-d6-clear-drm-rm69260-brightness-hid-038/`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T140233Z-d6-clear-drm-rm69260-brightness-hid-038/`. The payload used the corrected RM selector module option, found connector brightness property `78`, set it to `16383`, and both the atomic `TEST_ONLY` and real nonblocking commit returned `0`. The framebuffer latched to `conn=62 crtc=164 plane=86 mode=1260x2800 fb=71`; DSI-1 stayed `enabled`; RM stayed `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`; `backlight/brightness` read `16383`; but `actual_brightness` remained `0` at `s0`, `s5`, and `s25`. Payload status was `0` with `failures=0`, HID control captured `97` input reports, and Android returned cleanly. A duplicate shorter host-side 038 monitor started and was terminated before its reboot command; the DCS/DRM payload evidence above is still the clean datapoint.

Clear/macOS RM69260 debugfs discovery, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-debugfs-discovery-hid-038` (`sha256=7d6b11aa589bff617d83ebad388986ee57ac2e91dcbcf8dfdaee86a0dadf0610`) ran as a read-only Clear/HID probe after the module-option fix. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T140320Z-d6-clear-drm-rm69260-debugfs-discovery-hid-038-orchestrator/`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T140323Z-d6-clear-drm-rm69260-debugfs-discovery-hid-038/`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T140528Z-d6-clear-drm-rm69260-debugfs-discovery-hid-038/`. It confirmed the live `msm_drm` parameter is `qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`, RM debugfs is present, VTD debugfs is absent, and `/sys/kernel/debug/dri/0/DSI-1` exposes `tx_cmd`, `rx_cmd`, `force`, `num_bl_frames`, `output_bpc`, and `vrr_range`. The RM panel node exposes `parser`, `cmd_sched_params`, `clk_gating_config`, `esd_check_mode`, `misr_data`, `ulps_*`, and `dsi-ctrl-0/{state_info,cmd_dma_stats,enable_cmd_dma_stats,reg_dump}`; `/sys/panel_feature` and `panel0-backlight` are present; DT reports `qcom,mdss-dsi-bl-pmic-control-type=bl_ctrl_dcs`, min `10`, max `16383`. Before any commit, DSI-1 was `disabled`, `brightness=6553`, `actual_brightness=0`, `CTRL_ENGINE=OFF`, `VIDEO_ENGINE=OFF`, `COMMAND_ENGINE=OFF`, command-DMA stats were zero, and Cesta kept `client1:dsi0 en:0`. The only payload failure was the mistaken attempt to read `debug/core_perf` as a file (`EISDIR`); HID still carried `79` input reports, ACK/reboot worked, and Android returned. Interpretation: the next probe should read/stat the DSI connector command files and nearby panel debugfs controls to discover the expected `tx_cmd`/`rx_cmd` format before any DCS write.

Module inspection update, 2026-04-29 UTC: the stock `msm_drm.ko` from the 038 initramfs has exported/local symbols for `_sde_debugfs_conn_cmd_tx_write`, `_sde_debugfs_conn_cmd_rx_write`, `nt_tx_cmd`, `nt_rx_cmd`, `dsi_display_dcs_cmd_tx`, `dsi_panel_dcs_cmd_tx`, and `dsi_panel_update_backlight`. Disassembly shows `tx_cmd` parses a whitespace-separated list of byte tokens up to 256 bytes and passes them to `dsi_display_cmd_transfer`; `rx_cmd` uses the first parsed byte as the requested read length and the remaining bytes as the command. The same module's backlight path confirms the RM panel uses a DCS update path with max `0x3fff`; with the missing subtype property it keeps the normal big-endian DCS brightness value. Subsequent phone evidence corrected the practical debugfs format: short `rx_cmd` reads returned `EINVAL`, while a full-packet brightness transmit (`39 01 00 00 14 00 03 51 3f ff`) succeeded.

Clear/macOS RM69260 DCS and AMOLED follow-ups, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-dcs-brightness-hid-039` (`sha256=6a95f8869254984b6e833106c7f287b06d7a06a44675d695b4353a3b00fa4434`) repeated the corrected KMS commit successfully, but its short `rx_cmd` reads failed with `errno=22` before the later sysfs/tx steps could run. `bootimg-d6-clear-drm-rm69260-dcs-brightness-tx-hid-039` (`sha256=f3b9608b3d53f601dde749997ba69ebb4174a7734c8db4176ba9eb6e8c85528b`) then wrote the full packet `39010000140003513fff` to `/sys/kernel/debug/dri/0/DSI-1/tx_cmd`; `last_cmd_tx_sts` changed from `0x0` to `0x1`. Disassembly confirms `0x1` means the transfer returned `0`, so the debugfs DCS packet was accepted. Even after that accepted transmit, `actual_brightness` and `num_bl_frames` remained `0`, with DSI/RM engines still live. AMOLED observe runs `040`/`041` held the corrected RM state over time and reached the same conclusion: stable KMS/DSI/RM state is not enough to turn on observable light. The next probe should therefore exercise the kernel backlight sysfs path after the known-good RM69260 commit, then use the known-good full-packet DCS transmit as a comparator; do not reintroduce short `rx_cmd` reads until their packet format is understood.

Clean DCS-tx rerun, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-dcs-brightness-tx-hid-040` (`sha256=db02c5b45a98b3e40461996b896ae8031a8d43163ab30c6669ad89c68ea5fa85`) was rerun cleanly as `040b` after an overlapping host process contaminated the first `040` attempt. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T144932Z-d6-clear-drm-rm69260-dcs-brightness-tx-hid-040b-orchestrator/`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T144935Z-d6-clear-drm-rm69260-dcs-brightness-tx-hid-040b/`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T145226Z-d6-clear-drm-rm69260-dcs-brightness-tx-hid-040b/`. This run proves the buffer path was not the blocker: the 1260x2800 XR24 dumb buffer completed create/addfb/map/mmap/draw/msync, the RM69260 atomic `TEST_ONLY` and real nonblocking commit both returned `0`, and the DRM core latched `fb=71` on connector `62` / CRTC `164` / plane `86`. DSI-1 stayed `enabled`, RM stayed `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`, and HID delivered `108` input reports plus ACK/reboot. The full DCS brightness packet `39 01 00 00 14 00 03 51 3f ff` was accepted (`last_cmd_tx_sts:0x0` to `0x1`) but `actual_brightness` and `num_bl_frames` stayed `0` through the `s6` sample. `bootimg-d6-clear-drm-rm69260-amoled-observe-hid-042` then added AMOLED-related modules and held the corrected RM state through `s75`; it likewise left `actual_brightness=0`, `num_bl_frames=0`, and RM video clocks on. These are useful negatives against "missing AMOLED helper module" and "buffer creation died early"; they keep the next step focused on the kernel backlight and panel command sequencing.

Wrapper correction, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-sysfs-backlight-hid-042` (`sha256=8bf55c936cab56f1d2a27930c6a58a30001fafbeaeccb328db43a99bbde4a855`) was built on `expose-builder-nothing` from the intended sysfs-backlight RC, but with the generic pre-keyboard wrapper instead of the DRM-smoke wrapper. It loaded only the base USB/storage module set and never created `/dev/dri/card0`, RM69260 debugfs, `panel0-backlight`, or `DSI-1/tx_cmd`; the payload therefore failed at DRM open and all sysfs/DCS writes returned `ENOENT`. Treat this run as a wrapper/build-selection negative, not as evidence against the sysfs backlight theory.

Clear/macOS backlight and panel-feature validation, 2026-04-29 UTC: the corrected sysfs-backlight/AMOLED run `bootimg-d6-clear-drm-rm69260-sysfs-backlight-amoled-hid-043` (`sha256=b440eefcb5358dd2fd63ac6d6d1e26195d18987dc025382966514aa783e3b3ed`) used the DRM-smoke wrapper and RM/AMOLED module closure. It accepted the corrected RM69260 KMS commit, kept DSI-1 enabled, latched `bl_power=0`, and latched sysfs `brightness=8191` then `16383`; `actual_brightness` and `num_bl_frames` stayed `0`, and the comparator full-packet DCS brightness tx only advanced `last_cmd_tx_sts` to `0x1`. `bootimg-d6-clear-drm-rm69260-sysfs-backlight-sgm-hid-045` (`sha256=abe0185620b5642a55014ed6dc0beaf0b039886bfd8756b8f657811b4ffd7586`) added `sgm38120-regulator.ko` before `msm_drm.ko` and repeated the same stable but dark result. `bootimg-d6-clear-drm-rm69260-lcm-debug-hid-045` (`sha256=ecc3b3187d6a33c391361b55b80abc793ba26a7cd40c4c2f28f57f603994a434`) wrote Nothing `panel_feature/lcm_debug` brightness commands; DSI tx was accepted, DRM core stayed latched, but `actual_brightness=0`, `brightness=6553`, and `num_bl_frames=0`. These runs rule out the generic connector/sysfs/DCS brightness paths, missing AMOLED companion modules, missing SGM38120 module coverage, and the visible Nothing `lcm_debug` brightness writes as the current blocker.

Clear/macOS RM69260 display-on sequence validation, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-regulator-backlight-fullregs-hid-046` (`sha256=5b42401f0c49afef0d8c08c81e51800f23a8e5e094f21c3268da84c1416fbec9`) and `bootimg-d6-clear-drm-rm69260-regulator-backlight-i2cgeni-hid-047` (`sha256=e7b794c872c330deab6447af2e19da11fdd655e3b7c48dd74066c4a11ecbf624`) kept the corrected RM tuple stable while expanding regulator/I2C/GENI observation; both returned to Android cleanly and still left `actual_brightness=0` and `num_bl_frames=0`. `bootimg-d6-clear-drm-rm69260-vid-on-sequence-hid-047` (`sha256=67cee761f0f0c09e57c71f13723f6545547e6029ef7546a1b20e48e069d6f6e3`, payload RC `sha256=53e781e3881cd5ae13aa249839df04be6114c5495dc290caaec7f908f5fea0b0`) replayed the 48 DT-extracted RM69260 `timing@0` `vid-on-commands` packets, including sleep-out and display-on, after the known-good KMS commit. Evidence is `20260429T160901Z-d6-clear-drm-rm69260-vid-on-sequence-hid-047-orchestrator`, `20260429T160904Z-d6-clear-drm-rm69260-vid-on-sequence-hid-047`, and `20260429T161206Z-d6-clear-drm-rm69260-vid-on-sequence-hid-047`. HID captured `113` input reports, the atomic TEST_ONLY and real commits returned `0`, DSI-1 stayed enabled, RM `CTRL_ENGINE`/`VIDEO_ENGINE` stayed on, and the DT sequence completed with `last_cmd_tx_sts=0x1`; `actual_brightness` and `num_bl_frames` still stayed `0`. Interpretation: command delivery and display-on/brightness packet acceptance are no longer the leading suspects. The next Clear D3 work should inspect SDE/Cesta/power-vote/frame-kickoff state and private DRM/SDE properties on the corrected RM69260 video-mode surface.

Clear/macOS rail/probe-order validation, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-i2cgeni-rails-vidon-bind-hid-048` (`sha256=c46b9f1e046d911e212d3da03b3c7256c17d06a6c40da4f4a1632fe81fb6675d`, payload RC `sha256=800498909778f77c4dab03798f918d03ac8b5e76f03ae8d1b5728b5e59817d1d`) was built on Hetzner Builder 2 (`expose-builder-pixel`) with the display-rails staging tree augmented by `msm_gpi.ko` and `i2c-msm-geni.ko`. Evidence is `20260429T162702Z-d6-clear-drm-rm69260-i2cgeni-rails-vidon-bind-hid-048-orchestrator`, `20260429T162705Z-d6-clear-drm-rm69260-i2cgeni-rails-vidon-bind-hid-048`, and `20260429T163016Z-d6-clear-drm-rm69260-i2cgeni-rails-vidon-bind-hid-048`. The run cleanly returned to Android, enumerated I2C bus `0`, bound AW37004 at `0-0028`, enumerated SGM38120 at `0-0035` without a driver symlink, and showed forced binds failing as expected for AW (`EBUSY`) but unexpectedly for SGM (`EAGAIN`) and qcom-amoled (`EINVAL`). Kernel messages name the qcom-amoled failure: `amoled_parse_dt: Unknown peripheral type 0x0` followed by `Failed to parse DT params`. The same payload still latched the corrected KMS state, accepted the 48 DT display-on packets and a full-packet DCS brightness tx, and reported Cesta `client1:dsi0 en:1`, `vote_state:1`, `aoss_cp_level:4`, core clock `660000000`, and bandwidth vote `14200000000`; nevertheless `actual_brightness=0` and `num_bl_frames=0`. Interpretation: Cesta vote absence is ruled out for the current failure. Focus the next Clear D3 probe on qcom-amoled/SGM38120 bind failure inputs, not another brightness-only or Cesta-only variant.

Clear/macOS SGM38120 bind diagnostic, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-sgm38120-binddiag-hid-049` (`sha256=8979c3882dc468ca554faa229f91d79f33257937bd5ea15b49ee05cbace5c445`, payload RC `sha256=364aff60d920c4bf736ea2ba57c20907bf1f0ecb1019e978e65e144148b5628e`) was also built on Hetzner Builder 2. Evidence is `20260429T164855Z-d6-clear-drm-rm69260-sgm38120-binddiag-hid-049-orchestrator`, `20260429T164858Z-d6-clear-drm-rm69260-sgm38120-binddiag-hid-049`, and `20260429T165208Z-d6-clear-drm-rm69260-sgm38120-binddiag-hid-049`. The stage0 payload saw the SGM DT node as `okay`, with `irq-gpios`, `reset-gpios`, `vin12`, `vin34`, `vin5`, `vin6`, `vin7`, and regulators `SGM_L1M` through `SGM_L7M`; `0-0035` had the expected `sunshine,sgm38120` modalias but no driver symlink. Three delayed bind attempts over roughly nine seconds all failed with `EAGAIN`, no `chip_id` or `RESET GPIO` driver log appeared before handoff, and no `SGM_` regulators appeared in debugfs. After stock Android took over on the same boot, the same device logged `sgm38120 0-0035: RESET GPIO number is 720`, `chip_id 0xd9`, `sgm38120 probe`, and the expected LDO reads/enables. Stock Android also logged the same qcom-amoled `Unknown peripheral type 0x0` / `-22` failure, so qcom-amoled is not by itself fatal. The next probe should avoid `sgm38120` in its label/log prefixes, extend the pre-handoff bind window, capture GPIO/pinctrl readiness around GPIO 720, and search for exact SGM driver messages only after the bind attempts.

Clear/macOS SGM/Cesta/property closure, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-sde-cesta-props-hid-048b` (`sha256=77fa49cf4aa5bcabb744ef5938b1c40b2a8729a4f4bdbafbc0e3c20c22e95664`) proved the corrected RM KMS commit already drives Cesta for DSI: after the commit, Cesta reported `client1:dsi0 en:1`, `pwr_override:1`, `vote_state:1`, core clock `660000000`, and bandwidth `14200000000`, while `actual_brightness=0` and `num_bl_frames=0` stayed dark. `bootimg-d6-clear-drm-rm69260-sgm-deferred-hid-049` (`sha256=7653537d16b3f7ac504d1a5ca5d1ed97e7c790cb4deff124b1676d0847d2040c`) added `pinctrl-spmi-gpio.ko` and `pinctrl-spmi-mpp.ko`; SGM was then already bound at `0-0035` with `DRIVER=sgm38120`, and manual SGM bind changed to the expected `EBUSY`. The corrected RM commit still latched with DSI-1 enabled, RM `CTRL_ENGINE`/`VIDEO_ENGINE` on, Cesta votes present, and accepted DSI command tx, but the backlight/frame counters stayed zero. `bootimg-d6-clear-drm-rm69260-ft-posted-pinctrl-hid-050b` showed `frame_trigger_mode` is absent on corrected RM connector `62` (`errno=2`), and `bootimg-d6-clear-drm-rm69260-dsc-enabled-pinctrl-hid-051` (`sha256=05896b36c44b806269ce2ebda00a2b601d85ee696da52a80fedb6fec9a40ebb5`) showed explicit `dsc_mode=1` accepts and latches but still leaves `actual_brightness=0` and `num_bl_frames=0`. `bootimg-d6-clear-drm-rm69260-topology-lock-pinctrl-hid-052` (`sha256=6432089555e96a8fb05cb637f0139bbfc5c7581ace083d541f0a23cdf89f025c`) repeated the same result with the topology lock path. These runs rule out SGM probe absence, Cesta vote absence, `frame_trigger_mode`, explicit DSC, and topology-lock as the missing display-up lever.

Clear/macOS active-plane and no-modeset closure, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-plane-only-hid-049f` (`sha256=5726efd5895624a4827b428701876276e3538787309ccc6061bad3cd6bbb840e`, evidence `20260429T181045Z-...-orchestrator`, `20260429T181048Z-...`, `20260429T181409Z-...`) finally ran the intended active-CRTC plane-only smoke on corrected RM: current CRTC `164`, mode `1260x2800`, plane `86`, a 1080x2400 dumb buffer, no connector CRTC write, no CRTC mode/active write, no `ALLOW_MODESET`, and both `XR24` and `AR24`. Legacy `SETPLANE` and atomic plane-only `TEST_ONLY` failed `EINVAL` for both formats. The follow-up property diagnostic `bootimg-d6-clear-drm-rm69260-plane-props-hid-050` (`sha256=4fdc2d1cbb2b75f2e76d2fe514c61f37ef8bfeb2625bccaf37d648f609c39e5d`, evidence `20260429T182147Z-...-orchestrator`, `20260429T182150Z-...`, `20260429T182510Z-...`) parsed `IN_FORMATS` for plane `86`: 48 formats, one linear modifier, and both `XR24` and `AR24` supported. Plane private props were neutral. The useful clue is state coupling, not format support: a fresh DRM-master view sees connector `62` `CRTC_ID=0` while CRTC `164` remains active and plane `86` still has `CRTC_ID=164`. `bootimg-d6-clear-drm-rm69260-current-no-modeset-hid-053` (`sha256=06a5d9a2fcf13197ddc9629ff980df8eaa893e13a4ad158573c43343e909a084`, evidence `20260429T182827Z-...-orchestrator`, `20260429T182830Z-...`, `20260429T183152Z-...`) then explicitly restated connector `62`, CRTC `164`, plane `86`, and the current `1260x2800` mode without `DRM_MODE_ATOMIC_ALLOW_MODESET`; atomic `TEST_ONLY` failed `EINVAL`. Interpretation: the RM path requires an allowed modeset to rebind connector/CRTC for our stage0 master, so D3 cannot be unlocked by a pure plane-only/no-modeset overlay.

Clear/macOS brightness closure, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-brightness-hid-054` (`sha256=879d6f709a6a3cad1ff72f99259c215d12510c475b95d3be0169102cd36d19db`, evidence `20260429T183440Z-d6-clear-drm-rm69260-brightness-hid-054-orchestrator`, `20260429T183443Z-d6-clear-drm-rm69260-brightness-hid-054`, and `20260429T183814Z-d6-clear-drm-rm69260-brightness-hid-054`) repeated the allowed full RM target with brightness set to `16383`. The atomic `TEST_ONLY` and real commit both returned `0`; framebuffer `71` latched on connector `62` / CRTC `164` / plane `86`; DSI-1 became `enabled`; RM byte clock was `170035200`; Cesta votes and command-DMA success lines were present; and the sysfs/exported brightness value read `16383` at s0, s5, and s25. At the time this looked like a tight negative because `actual_brightness=0` and `num_bl_frames=0` persisted through the same samples. Static inspection now supersedes the `actual_brightness` part: the getter always returns zero. Keep `num_bl_frames=0` and the attended dark panel as the meaningful negatives.

Clear/macOS tracefs and static backlight update, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-tracefs-discovery-hid-056` (`sha256=813ab2fa48693943118299125e6f2b2cf861ccac1c8e0c22e5acc66dcb229b35`, payload RC `sha256=ffa94de2de897a94693c9538a97f9e225d366cda76fae74b20c4b27a0bcecb28`, evidence `20260429T192720Z-...-orchestrator`, `20260429T192723Z-...`, and `20260429T192900Z-...`) mounted tracefs at both `/sys/kernel/tracing` and `/sys/kernel/debug/tracing`, but the stock user build exposed only the `nop` tracer: `set_ftrace_filter` was absent and writes to `tracing_on` / `current_tracer` returned `EINVAL`. Do not spend more phone boots on ftrace unless a new kernel config or boot mode changes that surface. Builder-side disassembly of the same stock `msm_drm.ko` then showed `sde_backlight_device_get_brightness()` is just `mov w0, wzr; ret`, so `/sys/class/backlight/panel0-backlight/actual_brightness` is a dead evidence path. The useful static shape is that sysfs brightness queues SDE backlight work, `lcm_debug` only calls `nt_tx_cmd`, and the command-mode `sde_connector_trigger_cmd_backlight_update` path may not explain the RM69260 video-mode latch. Next evidence should compare stage0 regulator consumers/enable counts and stock SGM LDO enable order around the accepted RM commit.

Clear/macOS SGM regulator-consumer update, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-regulator-compare-hid-057` (`sha256=c8995c838d4a9a77f943d4f29fe9732ce69a392157a1b673042c73245191386f`) kept HID alive through the accepted RM commit, but the final reboot command raced the stage0 control-window boundary and left only live HID as authoritative evidence. The clean follow-up `bootimg-d6-clear-drm-rm69260-regulator-hid-summary-hid-058` (`sha256=851d53dbbbabbf288c893fd23bc5cf8a46fc00e41b3eef497c6748ff04051913`, payload RC `sha256=2f9b090cbc4671399e90b0255730347537a2ac688c8f60cec0a02eb0d2a176c2`, payload tool `sha256=7e4fbffb7bd6a2171bdb582db6f8d2933837b29f8f22bfa4f2cd4cf9d3c1e26f`, evidence `20260429T202131Z-...-orchestrator`, `20260429T202134Z-...`, and `20260429T202341Z-...`) confirms the narrowed rail state. SGM38120 is bound before KMS with `chip_id 0xd9`; `debugfs/regulator_summary` lists `SGM_L1M` through `SGM_L7M` at their programmed voltages, but all remain `use=0`, `open=0`, and `current=0mA` at both s0 and s8 after the allowed RM commit. The RM target still accepts both atomic requests, latches the framebuffer, enables DSI-1, turns `CTRL_ENGINE`/`VIDEO_ENGINE` on, preserves Cesta votes, and records command-DMA success, while `num_bl_frames=0` persists. No stage0 kmsg contains the stock Android `Set enable` / `ldo en` SGM rail sequence. The next Clear probe should directly test whether holding the display-relevant SGM regulators enabled changes the frame/backlight latch; if not, rail consumers are another closed branch and the blocker moves further inside the panel/kickoff path.

Clear/macOS SGM force-enable result, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-sgm-force-hid-060c` was built on Hetzner Builder 2 (`expose-builder-pixel`) and run on Clear/macOS with same-boot HID evidence. The boot runner captured the actual booted image SHA-256 as `51a2195a634871545c5926c1ebf50ced0da6fa4fa84187634667ed94fab74f83`; artifact manifest SHA-256 is `9d78bb63c7a7382703e7eb9d874c652dfd19ed5a5173e46463d42334e61b3223`, helper module source SHA-256 is `9f00ef88a580d699664e115b415a3702dc4911abe8f72926baefb340140c101b`, and helper module binary SHA-256 is `66265fdc6d2a6255150ba8f0df9702c5dff680d92b2272ccedcbfb2d3ae62408`. Evidence is `20260429T204915Z-d6-clear-drm-rm69260-sgm-force-hid-060c-orchestrator`, `20260429T204918Z-d6-clear-drm-rm69260-sgm-force-hid-060c`, and `20260429T205125Z-d6-clear-drm-rm69260-sgm-force-hid-060c`; the wrapper exited `0`, HID returned `ack reboot`, and Android returned cleanly. The helper was loaded before the payload (`/sys/module/expose_sgm_force_regulators` present), and `regulator_summary` showed `SGM_L1M`, `SGM_L2M`, `SGM_L3M`, `SGM_L4M`, and `SGM_L7M` at `use=1`, `open=1` before KMS and still held at s0/s8. `SGM_L5M` and `SGM_L6M` remained `0/0`, matching the narrower stock-observed display rail set tested by this probe. The same RM target still passed atomic `TEST_ONLY` and real nonblocking commit, latched `fb=71` on connector `62` / CRTC `164` / plane `86`, enabled DSI-1, kept RM `CTRL_ENGINE=ON` and `VIDEO_ENGINE=ON`, preserved Cesta `dsi0` votes, and reported command-DMA success. The useful negative did not move: `num_bl_frames=0` at s0 and s8. Four RC failures came from non-critical `kmsg-grep-optional` needles in the payload script, not from the KMS/rail evidence. Interpretation: missing SGM consumer enablement for the stock-observed rails is not sufficient to explain the dark panel. The small panel/video-kickoff diagnostic it called for is represented by the `061` kickoff snapshot and `sgm-sde-debugfs-full-hid-062` closure below.

Clear/macOS RM69260 kickoff snapshot, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-kickoff-snapshot-hid-061` was built on Hetzner Builder 2 with the same SGM force helper and a bounded snapshot payload. The boot runner captured boot image SHA-256 `fbf435b8859f9c406a6e921c6699f179c437337a6fa368d1879237cb1b5897d6`; manifest SHA-256 is `c2591258fc3d5c2e4b275499ec50d701850345d35da799c5976c821255e5fe0e`, stage0 payload manifest SHA-256 is `6881d0663a8904f6be250c9229c580eaece8b40cd0d14e5b724159e06a6746fb`, and payload RC SHA-256 is `6cf67c2fccc51089fcd8e4467ccff91ec7c31bb09d29222c102c19fb7016838f`. Evidence is `20260429T211348Z-d6-clear-drm-rm69260-kickoff-snapshot-hid-061-orchestrator`, `20260429T211351Z-d6-clear-drm-rm69260-kickoff-snapshot-hid-061`, and `20260429T211558Z-d6-clear-drm-rm69260-kickoff-snapshot-hid-061`; the wrapper exited `0`, HID stayed healthy, and Android returned cleanly. The payload confirmed the RM selector, accepted the same `1260x2800` connector `62` / CRTC `164` / plane `86` commit, latched DRM core state to `fb=71`, enabled DSI-1, set brightness to `16383`, turned RM `CTRL_ENGINE=ON` and `VIDEO_ENGINE=ON`, preserved Cesta `client1:dsi0 en:1` votes with core clock `660000000` and bandwidth `14200000000`, allocated SDE resources, and recorded command-DMA trigger/success lines at both s0 and s6. The negative stayed precise: `num_bl_frames=0`, command-DMA frame fields stayed `0000`, `cmd_sched_params` stayed `start=0 width=0`, `ulps_status=N`, and Cesta SCC fields did not show frame-region/handshake movement. The payload intentionally skipped full `reg_dump` because earlier `014`/`015` evidence showed it can stall. Interpretation: the dark path is not missing debugfs, ULPS exit, SDE allocation, Cesta voting, SGM rail opens, or DCS command delivery; the active gap is the downstream RM video-scanout kickoff/latch that Android display userspace normally completes.

Clear/macOS RM69260 blocking-commit result, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-blocking-commit-hid-062` (`sha256=4b084bb04b4eca5e3d04387efd43f2484eb7fffb2f8da310de0a02d1e5a84319`, manifest `sha256=50474f71b5fac3e6b635131d080c6bfb1b1a7d815a6eda6c32299499f6c696db`, payload RC `sha256=c7d147cdd0a7af4f10e70ed42ac39379a94e9c38a5493baa88a48e5228dee7bc`, payload source `sha256=887a4d243990353f391d557f3167641b7c74612fc1fde1080e3434382ac18c46`) added a `drm-target-smoke` option that removes `DRM_MODE_ATOMIC_NONBLOCK` from the real child commit. Evidence is `20260429T213112Z-d6-clear-drm-rm69260-blocking-commit-hid-062-orchestrator`, `20260429T213115Z-d6-clear-drm-rm69260-blocking-commit-hid-062`, and `20260429T213321Z-d6-clear-drm-rm69260-blocking-commit-hid-062`; the wrapper exited `0`, HID returned `ack reboot`, Android returned cleanly, and the payload ended with `payload_done lines=40 failures=0`. The blocking real commit returned `ret=0 errno=0` with `pending=0` and method `target-atomic-child-blocking`, so the missing visible frame is not an artifact of the earlier nonblocking submit path. The post samples repeated the same downstream state: DRM latched `fb=71`, DSI-1 was enabled, brightness read back `16383`, RM `CTRL_ENGINE=ON` and `VIDEO_ENGINE=ON`, `COMMAND_ENGINE=OFF`, DSI clocks were live, Cesta `client1:dsi0 en:1` votes were present, SDE resources were allocated, and command-DMA reported successful lines; `num_bl_frames=0`, command-DMA frame fields `0000`, `cmd_sched_params=0/0`, and Cesta SCC `frame_region=0` / `scc_hshake=0` persisted through b6. Interpretation: commit mechanics are closed. The next lane should be Android/HWC/SDM sequencing or a specific RM/video private latch, not more blocking/nonblocking KMS variants.

Clear/macOS SGM-held SDE/DSI debugfs full-closure update, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-sgm-sde-debugfs-full-hid-062` (`sha256=3ca8712b3bd2d72e86c34ca3b0765292820928fd9000154eafb655ad937f0640`, manifest `sha256=1a7d6755c81b1e378a18b11a45f280d041201b19ab9da11c899e273e03af052e`, stage0 payload manifest `sha256=cb7b191a54ad1226a00a8456f1a70461e77c389d44ea58bdc4b42fb63a5d05c2`) reran the tight SDE/DSI snapshot with the full module closure: `msm_gpi.ko`, `i2c-msm-geni.ko`, `sgm38120-regulator.ko`, `pinctrl-spmi-gpio.ko`, the `expose_sgm_force_regulators` helper, and the corrected RM `msm_drm.ko` selector. Evidence is `20260429T213602Z-d6-clear-drm-rm69260-sgm-sde-debugfs-full-hid-062-orchestrator`, `20260429T213605Z-d6-clear-drm-rm69260-sgm-sde-debugfs-full-hid-062`, and `20260429T213841Z-d6-clear-drm-rm69260-sgm-sde-debugfs-full-hid-062`; the wrapper exited `0`, HID stayed healthy, Android returned cleanly, and `/expose-rc` completed with `payload_done lines=61 failures=0`. This supersedes the earlier `061b` SGM/SDE attempt, whose artifact omitted the I2C/GENI closure and produced missing `sgm_i2c`/driver-link evidence. In the full run, SGM was present at `0-0035` and linked to `bus/i2c/drivers/sgm38120`; the helper held `SGM_L1M`, `SGM_L2M`, `SGM_L3M`, `SGM_L4M`, and `SGM_L7M` at `use=1`, `open=1` before KMS and through s14. The RM target accepted atomic `TEST_ONLY` and real nonblocking commit on connector `62` / CRTC `164` / plane `86`, latched `fb=71`, enabled DSI-1, kept RM `CTRL_ENGINE=ON` and `VIDEO_ENGINE=ON`, preserved Cesta `dsi0` votes, and produced readable compact `evtlog_dump`, `hw_fence_status`, `rm_status`, `dsi0_ctrl_reg`, `dsi0_phy_reg`, and `disp_cc_reg` windows. The negative matched the other closures: `num_bl_frames=0` before the commit and at s0/s2/s14, command-DMA frame fields stayed `0000`, `evtlog_dump=2`, `hw_fence_status=0`, and Cesta SCC fields stayed zeroed. Interpretation: Clear is now past SGM binding, helper-held display rail opens, generic KMS/commit mechanics, SDE allocation visibility, Cesta voting, RM/DSI clocks, compact SDE/DSI debugfs visibility, and command-DMA success. The remaining D3 work should be source-informed Android/HWC/SDM sequencing or one named RM/video kickoff latch, not another inventory pass.

Clear/macOS RM69260 pre-disable/off-on closure, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-predisable-hid-063` (`sha256=58fe9c0f9bb49554dcd9d570160bcd9f74cddbb3b1580ebf09d22c270c334042`, manifest `sha256=792ead5d7776020bfe84ff535e0a9279b98ab8268c15991fa809fa505be7673f`, stage0 payload manifest `sha256=152cfe8689588bb814c5bf5b8cf3a335eca47f6edc07015995a154fbac625e6a`, payload RC `sha256=01ef51a1800a1117d85274edf6351bc1d61dfd8e223f5d80dfdc9988f008eccc`) added an explicit atomic pre-disable before re-enabling the same connector `62` / CRTC `164` / plane `86` target. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T221612Z-d6-clear-drm-rm69260-predisable-hid-063-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T221615Z-d6-clear-drm-rm69260-predisable-hid-063`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T221853Z-d6-clear-drm-rm69260-predisable-hid-063`; the wrapper exited `0`, HID captured `240` input reports with two host commands, Android returned, and `stage0_payload_exit` reported `timed_out=0 status=0`. The pre-disable atomic request returned `ret=0 errno=0`, the follow-up `TEST_ONLY` and real nonblocking commit both returned `0`, DRM latched `fb=71` and the `0,0,1260,2800` plane box, DSI-1 became enabled, brightness read back `16383`, SGM rails stayed helper-held, and Cesta `client1:dsi0 en:1` votes were present. The new negative is important: after the clean pre-disable/re-enable, RM debugfs reported `CTRL_ENGINE=OFF`, `VIDEO_ENGINE=OFF`, and `COMMAND_ENGINE=OFF` at s0/s2/s14, and `num_bl_frames` stayed `0`. The longer control rerun `bootimg-d6-clear-drm-rm69260-predisable-offon-longctl-hid-064` (`sha256=bce97291f572f1b2c98f6771aba9d83ca5ea67bbe305066d3af06fe32141f0fb`, replacement kernel `sha256=e2651150b58cf876a277174c0bc3568812c72cd2b32cf72428a16929ee1958bf`, manifest `sha256=502e6732fb5a391e8f9f4adc7aaef680e9e1c87be5cb9273deae503d0fa52496`, stage0 payload manifest `sha256=97f98a542e6e97519a253a1318b56b6d336b1e9d42be21a525b11899b2b2fc03`, payload RC `sha256=d5883c9b2543c8611131b02dc0051c4f047a76c7e80c1b9546d26edd3f15c856`) repeated the result with evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T222145Z-d6-clear-drm-rm69260-predisable-offon-longctl-hid-064-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T222148Z-d6-clear-drm-rm69260-predisable-offon-longctl-hid-064`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T222529Z-d6-clear-drm-rm69260-predisable-offon-longctl-hid-064`. `064` completed with `payload_done lines=56 failures=0`, `stage0_payload_exit timed_out=0 status=0 elapsed=38`, HID captured `133` input reports, Android returned, and p0/p6/p30 still showed `num_bl_frames=0`, RM engines `OFF`, command-DMA frame fields `0000`, Cesta votes present, and no `framedone` or timeout hits in the bounded kmsg grep. Interpretation: clearing inherited connector/CRTC/plane state before the allowed RM modeset is not the D3 latch. It actually drops the RM engines that earlier accepted-commit runs kept on, so the next Clear work should not be another clean off/on variant.

Clear/macOS RM69260 connector `power_mode` closure, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-power-mode-hid-065` (`sha256=d964fffa420e4091b69ab682789288a2550f1cd6f48f40556ed41a4e17604fda`, replacement kernel `sha256=6d84a84b6b59a243fc311408aa86b2d6a3ffc8556fd3338c7f59ee9a841953bd`, manifest `sha256=cb8119b7ab9aecffbce12a99d9692ba25bc90b95814e26c542b710f442bede3f`, stage0 payload manifest `sha256=d4f8f5d541a4c0e9535fc788ce13cb02346cce60b091119be7116850613593d0`, payload RC `sha256=0fa5de472702ba640722f7c7bdde0fbc44565ff9a36f950b3851ce1706b48fce`) tested stock-SDM-style connector `power_mode=0` plus brightness `16383` with the same SGM helper-held module closure. The valid boot evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T223632Z-d6-clear-drm-rm69260-power-mode-hid-065-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T223636Z-d6-clear-drm-rm69260-power-mode-hid-065`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T224018Z-d6-clear-drm-rm69260-power-mode-hid-065`; a later overlapping `20260429T223649Z-...-orchestrator` was a host-side duplicate whose boot runner exited before booting because Clear was already in transition, and should not be treated as a second payload run. The valid run returned to Android on slot `_a`, HID captured `219` input reports, and Android logged `reboot not because of kernel panic`. The payload selected `power=1/0 bright=1/16383`, then failed the foreground atomic test at property lookup with `payload_drm_atomic_power_mode_prop_failed conn=62 errno=2`; `payload_drm_target_done` reported `result=failed step=atomic_test method=none errno=2`, and `/expose-rc` ended with `payload_done lines=50 failures=1` / `stage0_payload_exit timed_out=0 status=1 elapsed=38`. The post samples stayed in the pre-commit state: DSI-1 `disabled`, RM engines and clocks `OFF/0`, Cesta `dsi0 en:0`, command-DMA frame fields `0000`, and `num_bl_frames=0` through p30. Interpretation: connector `power_mode` is not exposed on corrected RM connector `62`, so it is not the missing SDM latch available to the stage0 atomic path.

Clear/macOS RM69260 connector `DPMS` closure, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-dpms-hid-066` (`sha256=2b716dbf6d12db2183f4ca6f69068156cd4df44436b7fe2f2d4a6956a7145b83`, replacement kernel `sha256=6c6e865d1bc1c6791fda540c880b2078230b047ab6bc1dab01a241751c9998bd`, manifest `sha256=a8e5c5f82511b3b52061bf30aaa3d3a46a28df21334ba583fe8089faf32d9289`, stage0 payload manifest `sha256=30b00dbb7155d6d618941dc826c678fecdb8f09e833a10645a828575cecc3e31`, payload RC `sha256=1043609777423393d4c41dd5e2ca873b60971c50527d1e43ce359e041cb05886`) tested the RM connector `DPMS=0` property plus brightness `16383`. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T224735Z-d6-clear-drm-rm69260-dpms-hid-066-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T224739Z-d6-clear-drm-rm69260-dpms-hid-066`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T225120Z-d6-clear-drm-rm69260-dpms-hid-066`; the wrapper exited `0`, HID captured `233` input reports, Android returned on slot `_a`, and Android logged `reboot not because of kernel panic`. Unlike `power_mode`, `DPMS` was present (`payload_drm_atomic_dpms_prop id=2 value=0`), but the foreground atomic test failed with `payload_drm_atomic_result req=1 test=1 nb=0 ret=-1 errno=22`, so no real commit ran. `/expose-rc` ended with `payload_done lines=41 failures=1` / `stage0_payload_exit timed_out=0 status=1 elapsed=38`. Post samples stayed pre-commit: `num_bl_frames=0` through p30, RM engines `OFF`, Cesta `dsi0 en:0`, command-DMA frame fields `0000`, and bounded kmsg grep found no `kickoff`, `framedone`, or timeout hits. Interpretation: the RM connector has a `DPMS` property, but composing it with the known RM modeset is rejected by the driver, so `DPMS` is not the missing display-up latch either.

Clear/macOS RM69260 connector `LP` closure, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-lp-hid-067` (`sha256=52b05c165abd2f88d1199f2afa406bddcf221bf0134ddc997b4bf9440bdda83c`, replacement kernel `sha256=4e16c9eb6e8d8b58fc65e14b212864dc9576696279ef3f4ef58e033ff74251a7`, manifest `sha256=b44179df7a91b42fd965209ef5a50434ca5bca7c58b4a1177a117650c638faee`, stage0 payload manifest `sha256=807dbe2064039e883c3fead8a90416ffc2ef44630d53460294fd42f80f734ab2`) tested the RM connector `LP=0` property plus brightness `16383`. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T230837Z-d6-clear-drm-rm69260-lp-hid-067-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T230840Z-d6-clear-drm-rm69260-lp-hid-067`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T231222Z-d6-clear-drm-rm69260-lp-hid-067`; the wrapper exited `0`, HID captured `242` input reports, and Android returned cleanly. `LP` was present and accepted (`payload_drm_atomic_lp_prop id=60 value=0`), both the foreground `TEST_ONLY` and real atomic commit returned `0`, DRM latched the RM tuple with `fb=71`, connector `CRTC_ID=164`, plane `CRTC_ID=164`, and brightness `16383`, and DSI-1 plus RM `CTRL_ENGINE`/`VIDEO_ENGINE` stayed enabled with command-DMA success lines. The useful negative did not move: `num_bl_frames=0` at pre/p0/p6/p30, command-DMA frame fields stayed `0000`, and bounded kmsg found no `framedone` or timeout hits. Therefore connector `LP=0` is present and accepted, but is not sufficient to unlock scanout; SDM display-power connector mapping is closed as the missing stage0 latch.

Clear/macOS RM69260 Android-active 60 Hz mode closure, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-sgm-mode60-hid-068` (`sha256=0a669bc263946d22e1787e21c0478cbf67c2439e8b16f44ac98c56394c3740e7`, replacement kernel `sha256=fa27ed35a81fac497bebfd7e086874766280fc18c4f3934b1f2ec8fb6268c24d`, manifest `sha256=0960a920dd878636336931ac54648ee2d47176be9a0b9fb734402fcb2b479aae`, stage0 payload manifest `sha256=bdfa18572861a5397fe0cf3c0762a5a26b8c4a275e430082789977d8efa68b3c`) selected connector `62` mode index `3`, `1260x2800x60vid`, rather than the default 120 Hz mode. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T232438Z-d6-clear-drm-rm69260-sgm-mode60-hid-068-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T232441Z-d6-clear-drm-rm69260-sgm-mode60-hid-068`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T232823Z-d6-clear-drm-rm69260-sgm-mode60-hid-068`; the wrapper exited `0`, HID captured `233` input reports, Android returned, and Android logged `reboot not because of kernel panic`. The 60 Hz `TEST_ONLY` and real atomic commit both returned `0`; DRM latched connector `62` / CRTC `164` / plane `86` with `fb=71`, `MODE_ID=63`, full-screen `0,0,1260,2800` geometry, and brightness `16383`. Cesta votes stayed present. The useful negative stayed exact: `num_bl_frames=0` at pre/p0/p6/p30, RM debugfs reported all engines `OFF` in the post samples, command-DMA frame fields stayed `0000`, Cesta SCC `frame_region`/`scc_hshake` stayed `0`, and bounded kmsg found no `kickoff`, `framedone`, or timeout hits. Android-active 60 Hz mode selection is therefore closed on Clear as a sufficient cause; keep it only as a replay baseline.

Clear/macOS RM69260 connector `autorefresh=1` closure, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-autorefresh-hid-069` (`sha256=b4a953b7d96181d4d7ad1d10539a113b767410c7f1af26b4cc64a05b0ec29075`, replacement kernel `sha256=144b8801a89413360766f12697fd26aad533c3820942be9537404228ab05f25d`, manifest `sha256=312670c97caf8b169854a49f81e6a7d502cc93c31bf10f30ed1800fb485f33f4`, stage0 payload manifest `sha256=49d09a9782461f3aa579071d513bc7aebcbe630046076418064cc04a9065b4a8`, payload tool `sha256=8fdfd3736ed58e7979f816c8d8ef5c5d6ae548e8a9f6b3e0166752c92969c554`, payload RC `sha256=9c3219b956d37b4b8d22dde5e00bc3ed4a9d4c4f8d1aed4285b259261493e7fe`) tested SDM-style autorefresh enablement with brightness `16383` and helper-held SGM rails. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T234303Z-d6-clear-drm-rm69260-autorefresh-hid-069-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T234306Z-d6-clear-drm-rm69260-autorefresh-hid-069`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T234647Z-d6-clear-drm-rm69260-autorefresh-hid-069`; the wrapper exited `0`, HID captured `244` input reports, Android returned with `sys_boot_completed=1`, and Android logged `reboot not because of kernel panic`. Connector property `autorefresh` was found as property `54`, both the `TEST_ONLY` and real nonblocking commits returned `0`, connector readback showed `autorefresh=1`, brightness `16383`, `MODE_ID=63`, `fb=71`, and full-screen plane geometry. Unlike the 60 Hz run, RM debugfs kept `CTRL_ENGINE=ON` and `VIDEO_ENGINE=ON`, but the useful negative did not move: `num_bl_frames=0` at pre/p0/p6/p30, command-DMA frame fields stayed `0000`, Cesta SCC `frame_region`/`scc_hshake` stayed `0`, and bounded kmsg found no `kickoff`, `framedone`, or `timeout` hits. Connector `autorefresh=1` is therefore present and accepted, but it is not the missing scanout latch.

Clear/macOS RM69260 connector `avr_step_state=1` closure, 2026-04-30 UTC: `bootimg-d6-clear-drm-rm69260-avr-step-hid-070` (`sha256=cd61b4a97855742570d4a4f31e7ddd39a31813aa219f825ea8f2f55e9650329c`, replacement kernel `sha256=2a7fd8b1647b48e61f55cb9e8d44d1cef3d2d3be7bd3146c1b439a78ac7f9fd0`, manifest `sha256=a959d5b3ab30b4ac8cce97d3a8b3bbfdee9dbda669f81589d467adc142c64059`, stage0 payload manifest `sha256=6cfc7e30d45dd6fb0c97186cccb9c90219965144e10647bf034de720e53c6fe9`, payload tool `sha256=a0f6fd42f87fa566db4a71b57a8dca0518f9794d52d080803eea9d276c513de0`, payload RC `sha256=34de770b82aa289662b8d3f36b7a7026c876705e1eba23b3a7104f54d873233a`) tested the exposed SDM/QSync-adjacent AVR latch with brightness `16383` and helper-held SGM rails. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T000313Z-d6-clear-drm-rm69260-avr-step-hid-070-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T000316Z-d6-clear-drm-rm69260-avr-step-hid-070`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T000657Z-d6-clear-drm-rm69260-avr-step-hid-070`; the wrapper exited `0`, HID captured `245` input reports, Android returned with `sys_boot_completed=1`, and Android logged `reboot not because of kernel panic`. Connector property `avr_step_state` was found as property `72`; both the `TEST_ONLY` request and real nonblocking commit returned `0`; connector readback showed `avr_step_state=1`, brightness `16383`, `autorefresh=0`, `MODE_ID=63`, `fb=71`, and full-screen plane geometry. RM debugfs again kept `CTRL_ENGINE=ON` and `VIDEO_ENGINE=ON`, with clocks live, but the scanout blocker stayed unchanged: `num_bl_frames=0` at pre/p0/p6/p30, command-DMA frame fields stayed `0000`, Cesta SCC `frame_region`/`scc_hshake` stayed `0`, and bounded kmsg found no `qsync`, `kickoff`, `framedone`, or `timeout` hits. Connector `avr_step_state=1` is therefore present, accepted, and readable, but not the missing scanout latch.

Silver/Linux SGM-held SDE/DSI debugfs update, 2026-04-29 UTC: `bootimg-d1b-stockkmi-drm-rm69260-sgm-sde-debugfs-fixedinit-acm-052-silver` (`sha256=5af1fdbe5b90c2f15df636d07540b79de5110cf8d43a836fdbbb9f1c9f97be81`, replacement kernel `sha256=e1d6f95df73e1226b73c9267a7609d9cca67c9d235a1a85ec92e8ae0c298337b`, payload RC `sha256=86055b11eb6a66fa33b8d913763cf9e6285cc21bfae7321c9ed5678586613bf4`) repeated the same bounded snapshot on the Silver/Linux ACM lane after fixing the read caps from `051`. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T212049Z-bootimg-d1b-stockkmi-drm-rm69260-sgm-sde-debugfs-fixedinit-acm-052-silver-manual-adbbootloader/`, with an added `analysis-summary.txt`; ACM captured `58062` bytes, acknowledged `status` and `reboot`, `/expose-rc` completed with `failures=0`, and Android returned. The helper-held rails remained open, the RM target accepted atomic `TEST_ONLY` and real nonblocking commit on connector `62` / CRTC `164` / plane `86`, DSI-1 enabled, RM `CTRL_ENGINE`/`VIDEO_ENGINE` stayed on, Cesta votes and command-DMA success were present, and compact `dsi0_ctrl_reg`, `dsi0_phy_reg`, `disp_cc_reg`, and RM allocation windows were readable. The negative matched Clear: `num_bl_frames=0` at every sample, `evtlog_dump=2`, `hw_fence_status=0`, command-DMA frame fields stayed `0000`, Cesta SCC fields stayed zeroed, and the DSI controller register window was unchanged between s0 and s2. The user's later transient rainbow observation makes the next probe a timing/sequence question, not a return to broad KMS enumeration.

Silver/Linux ACM parser and pre-disable/off-on closure, 2026-04-29 UTC: the first Silver pre-disable artifact, `bootimg-d1b-stockkmi-drm-rm69260-sgm-predisable-fixedinit-acm-053-silver` (`sha256=09a5d6e4753ad44f58166c2ac01edf7d28094686c3ff21830a8c7b01d86c2d48`), exposed a control-plane bug before the payload could run: the ACM parser matched command substrings, so its own prompt `command=status|reboot|panic` could be read back and trigger `ack command=panic tick=1`. The parser was fixed to accept only exact command tokens. The patched rerun `bootimg-d1b-stockkmi-drm-rm69260-sgm-predisable-fixedinit-acm-054-silver` (`sha256=4ead0ac69c0995d902dabe958c01c22aaac1dc366af2e397b270921c1396f83c`, payload tool `sha256=bb28edda5baf4a1dbda7beb326278f7b506e1f5c271020f0c3ccb179166ea5dc`, payload RC `sha256=e35b00824bc4bf636f63d80739c4145109af0950c6b177e6ed347cddd0883a43`) ran cleanly with evidence `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T221543Z-bootimg-d1b-stockkmi-drm-rm69260-sgm-predisable-fixedinit-acm-054-silver-manual-adbbootloader/` and `analysis-summary.txt`. ACM captured `27128` bytes, returned six status lines plus `ack status`, accepted final `ack reboot`, and Android returned. The explicit atomic pre-disable returned `ret=0 errno=0`, and the follow-up `TEST_ONLY` and real nonblocking commit both returned `0` with `fb=71` latched on connector `62` / CRTC `164` / plane `86`. The negative remained `num_bl_frames=0` and command-DMA frame fields `0000`; importantly, RM `CTRL_ENGINE` and `VIDEO_ENGINE` were `OFF` at p0 with clocks live. Interpretation: clean connector/CRTC/plane off/on does not unlock scanout and can drop the RM engine state that the standard accepted-commit path keeps on.

Silver/Linux AB24 framebuffer closure, 2026-04-29 UTC: `bootimg-d1b-stockkmi-drm-rm69260-sgm-ab24-fixedinit-acm-055-silver` (`sha256=729522db9028efe0e726f02bd7a6ceb5e71c18b1b8d51bbc094789f67ce4c2a1`, payload tool `sha256=e1316b03025d9b448b8ff52e2123c78c484040882fbb043a1dd6c80232b430cc`, payload RC `sha256=2d7c2784ba2b2219f812d113f123f59813cdf6a6d8c73e488808868b5ceef727`) tested the stock-HWC framebuffer-surface format after the standard RM commit path. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T222727Z-bootimg-d1b-stockkmi-drm-rm69260-sgm-ab24-fixedinit-acm-055-silver-manual-adbbootloader/` with `analysis-summary.txt`; ACM captured `29153` bytes, monitor returned `0`, and Android returned. Plane `86` explicitly advertised `AB24` (`supported=1`, `possible=0xf`, `format_count=48`), and the target also logged nearby advertised formats including `AR24`, `XR24`, and `XB24`. The AB24 `TEST_ONLY` and real nonblocking commits both returned `0`; DRM latched `fb=71`, DSI-1 became enabled, RM `CTRL_ENGINE`/`VIDEO_ENGINE` stayed `ON` at p0/p6/p30, and command-DMA line counters moved. The decisive negative did not move: `num_bl_frames=0` at pre/p0/p6/p30 and command-DMA frame counters stayed `0000`. Interpretation: stock-HWC AB24 framebuffer format is supported and accepted, but generic format mismatch is not the D3 blocker.

Silver/Linux connector `power_mode` closure, 2026-04-29 UTC: `bootimg-d1b-stockkmi-drm-rm69260-sgm-power-mode-fixedinit-acm-056-silver` (`sha256=51a216cd0df099f2679a092c521047107b33f4e2e71c794b8f7d0ae5926261d9`, payload tool `sha256=598bd225d06d7776e6adfeb36a1fe4397f4913891be2d3f09c8f6feadbebd23b`, payload RC `sha256=0fa5de472702ba640722f7c7bdde0fbc44565ff9a36f950b3851ce1706b48fce`) repeated the connector `power_mode=0` test on the Silver/Linux ACM lane. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T225144Z-bootimg-d1b-stockkmi-drm-rm69260-sgm-power-mode-fixedinit-acm-056-silver-manual-adbbootloader/`; ACM captured `37257` bytes, the monitor returned `0`, and Android came back on slot `_a`. The payload failed before any real commit because corrected RM connector `62` has no `power_mode` property (`payload_drm_atomic_power_mode_prop_failed conn=62 errno=2`), leaving DSI-1 disabled, connector `CRTC_ID=0`, plane `fb=0`, RM engines off, and `num_bl_frames=0`. This confirms the Clear `065` result on Silver: connector `power_mode` is absent and should stay closed.

Stock Android live display oracle, 2026-04-29 UTC: Silver stock Android captures `057` and `058` used a stdout-enabled `expose-tool` (`sha256=808660195f180c669d846cca9941a36dad7f2a89cd08f49614ec3153c8de9bf8`) pushed to `/data/local/tmp` for read-only diagnostics. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T230111Z-stock-android-live-drm-inventory-silver-057/` and `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T230157Z-stock-android-wake-display-framework-silver-058/`. Android shell saw `/dev/dri/card0` as world-readable, but SELinux blocked direct DRM opens with `errno=13`, so live Android cannot be used as a simple shell DRM client. After wake, framework display state was `ON` and SurfaceFlinger/SDM reported the built-in display at 1260x2800 with HWC modes 120/144/90/60/30 Hz, active HWC config index `3` at `60 Hz`, topology `7`, qsync `0`, LM split enabled, and two split GPU-target pipes using `RGBA_8888_UBWC`. This made 60 Hz the next driver-preferred no-handoff mode to test before changing kernel config or moving to MSM private helpers.

Silver/Linux Android-active 60 Hz mode closure, 2026-04-29 UTC: `bootimg-d1b-stockkmi-drm-rm69260-sgm-mode60-fixedinit-acm-059-silver` (`sha256=687bd4224df807c0a4b55ef1f02f098e7bd569af8d1fbe7f98d4353c18714128`, payload tool `sha256=990bbef4f748aa73a895851d6b3502341974dbe5685a90f9c389393cace5add3`, payload RC `sha256=63c7ec1da29360c58af455e90e0160d49ffc9d77fe8cc742febcb8964051c77f`) forced the 60 Hz RM mode with helper-held SGM rails. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T231252Z-bootimg-d1b-stockkmi-drm-rm69260-sgm-mode60-fixedinit-acm-059-silver-manual-adbbootloader/` with `analysis-summary.txt`; `fastboot_boot_rc=0`, `monitor_rc=0`, `/expose-rc` completed with `failures=0`, and Android returned with `sys.boot_completed=1`. The 60 Hz `TEST_ONLY` request succeeded (`flags=0x500 ret=0 errno=0`), and the real nonblocking commit also succeeded (`flags=0x600 ret=0 errno=0`) on connector `62` / CRTC `164` / plane `86` with `fb=71`. Post samples latched `CRTC_ID=164`, `ACTIVE=1`, `MODE_ID=63`, and a full-screen `0,0,1260,2800` plane; DSI-1 became enabled by the post1 sample, brightness read back `16383`, and Cesta/core/bandwidth votes plus DSI clocks were present. The useful negative remained exact: `num_bl_frames=0` before the commit and at p0/p6/p30, command-DMA frame fields stayed `0000`, and bounded kmsg found no `framedone` or timeout hits. Android-active 60 Hz mode selection is therefore not sufficient; the remaining blocker is the MSM/SDM panel/video kickoff latch after an otherwise accepted RM modeset.

Silver/Linux RM69260 TEST_ONLY mode/format sweep, 2026-04-29 UTC: `bootimg-d1b-stockkmi-drm-rm69260-test-sweep-fixedinit-acm-060-silver` (`sha256=2775c05e9956d27733fe8ddc07d95996b46963fb96639709d2f72a6387c554c2`) was a control-plane bug run: it returned to Android, but the payload failed before tests because its manual connector reload produced `errno=14`. The corrected `bootimg-d1b-stockkmi-drm-rm69260-test-sweep-fixedinit-acm-061-silver` (`sha256=ff7caf3dd53d57ce1ad61ef4e5c26edbab0d9856b4ddb4bfca839b062335b372`, payload tool `sha256=f2a8b251fbcc376361351171eddd10ff1a91fae289cefc42deeba9cbccde79a7`, payload RC `sha256=690adffd70960b334835fa0335349c9be67ce0137f8e07898e75bbba779f6d23`) fixed connector loading and ran only atomic `TEST_ONLY | ALLOW_MODESET`, not a real commit. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T235046Z-bootimg-d1b-stockkmi-drm-rm69260-test-sweep-fixedinit-acm-061-silver-manual-adbbootloader/`; `fastboot_boot_rc=0`, `monitor_rc=0`, and Android returned. Connector `62` exposed five matching 1260x2800 modes, plane `86` exposed 48 formats and `possible_crtcs=0xf`, and all 20 tested combinations passed: `XR24`, `AR24`, `AB24`, and `XB24` across 120/144/90/60/30 Hz. Because TEST_ONLY does not enable scanout, post state stayed DSI disabled with `num_bl_frames=0`. The remaining issue was only an RC readback cap typo; ACM had the authoritative `tests=20 passes=20 skips=0` marker. Mode, refresh, CRTC, primary plane, and linear framebuffer format selection are now closed as generic blockers on Silver.

Silver/Linux RM69260 connector `avr_step_state=1` closure, 2026-04-30 UTC: `bootimg-d1b-stockkmi-drm-rm69260-avr-step-fixedinit-acm-062-silver` (`sha256=e5bb28ebe9e25fbd5641e337609ff40a257e55f630491009fe89c54603e610b6`, payload tool `sha256=a0f6fd42f87fa566db4a71b57a8dca0518f9794d52d080803eea9d276c513de0`, payload RC `sha256=34de770b82aa289662b8d3f36b7a7026c876705e1eba23b3a7104f54d873233a`) repeated the Clear AVR latch on the Silver ACM lane. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T001030Z-bootimg-d1b-stockkmi-drm-rm69260-avr-step-fixedinit-acm-062-silver-manual-adbbootloader/` with `analysis-summary.txt`; `fastboot_boot_rc=0`, `monitor_rc=0`, and Android returned with `sys.boot_completed=1`. Connector property `avr_step_state` was present as property `72`; atomic `TEST_ONLY | ALLOW_MODESET` passed, the real nonblocking commit passed, and readback latched `avr_step_state=1`, brightness `16383`, connector `62` / CRTC `164` / plane `86`, `MODE_ID=63`, and `fb=71`. DSI-1 moved to connected/enabled/On and RM `CTRL_ENGINE` plus `VIDEO_ENGINE` turned `ON` with live clocks. The useful negative remained unchanged: `num_bl_frames=0` at pre/p0/p6/p30, command-DMA frame fields stayed `0000`, and bounded kmsg found no `qsync`, `kickoff`, `framedone`, or `timeout` hits. AVR is therefore valid and latching, but not sufficient to start scanout.

Silver/Linux RM69260 SDE ROI closure, 2026-04-30 UTC: `bootimg-d1b-stockkmi-drm-rm69260-roi-fixedinit-acm-063-silver` (`sha256=7e814eab4c9262dffc2e2b0291ae0459e480b1cce505bab7f11b181d725eec82`, payload tool `sha256=a4c3b66fcac77f0eb3bef33a98701184591731dc9593e1d446d8136c59c1c348`, payload RC `sha256=372c625ab376ac4cea952a470649a45e945df80f6f4df81f488758e9bd2126c2`) tested Qualcomm SDE ROI sequencing by submitting full-screen `0,0,1260,2800` `sde_drm_roi_v1` user pointers to both connector `62` and CRTC `164`. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T002744Z-bootimg-d1b-stockkmi-drm-rm69260-roi-fixedinit-acm-063-silver-manual-adbbootloader/` with `analysis-summary.txt`; `fastboot_boot_rc=0`, `monitor_rc=0`, ACM captured `132613` bytes, and Android returned. Connector ROI property `49` and CRTC ROI property `182` were present; both TEST_ONLY and real nonblocking commit passed, and readback latched nonzero ROI pointer values on both objects. DRM state again latched connector `62` / CRTC `164` / plane `86`, `MODE_ID=63`, `fb=71`, brightness `16383`, and DSI-1 connected/enabled/On, with RM engines and clocks live. The useful negative again did not move: `num_bl_frames=0`, command-DMA frame fields stayed `0000`, Cesta frame-region/handshake stayed zero, CRTC `frame_data=0`, and bounded kmsg found no `kickoff`, `framedone`, or `timeout` hits. Full-screen SDE ROI is accepted and latching, but not the missing stage0 scanout latch.

Silver/Linux RM69260 private-property metadata update, 2026-04-30 UTC: `bootimg-d1b-stockkmi-drm-rm69260-private-prop-meta-fixedinit-acm-064-silver` (`sha256=eacab385c8cdebd83af3e761292d0e1d8127233ba7e0b0c2c916d10ecba10304`, payload tool `sha256=18f2d90536b59deb92c103468c8900187a746dd4095085a19e21a0373404fd33`, payload RC `sha256=aca116bd4b17f0cc38beacc23bb6c235e357a627afc7a930d90b53f158c5b1a0`) ran read-only over ACM. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T004847Z-bootimg-d1b-stockkmi-drm-rm69260-private-prop-meta-fixedinit-acm-064-silver-manual-adbbootloader/` with `analysis-summary.txt`; `fastboot_boot_rc=0`, `monitor_rc=0`, ACM captured `29138` bytes, and Android returned. The payload confirmed connector `62` properties: `dyn_transfer_time` property `69` range `0..1000000`, `autorefresh` property `54` range `0..6`, `avr_step_state` enum `none=0`/`enable=1`/`disable=2`, `EPT` property `73`, `dsc_mode` enum `none=0`/`dsc_enabled=1`/`dsc_disabled=2`, topology enums including `sde_dualpipemerge_dsc=7`, `LP` enum `ON=0`/`LP1=1`/`LP2=2`/`OFF=5`, and brightness range `0..16383`. It also confirmed CRTC `164` `idle_pc_state`, `sde_drm_roi_v1`, `dim_layer_v1`, and `frame_data`, plus plane `86` `scaler_v2`, `excl_rect_v1`, `src_config`, and `ubwc_stats_roi`. Clear `071`/`072` later repeated and hardened this metadata over HID/pmsg, and Clear `073` showed a nonzero `dyn_transfer_time=6451` write latches without advancing scanout.

Silver/Linux RM69260 connector text-blob metadata update, 2026-04-30 UTC: `bootimg-d1b-stockkmi-drm-rm69260-blob-meta-fixedinit-acm-065-silver` (`sha256=77d3790f9523062da1bf465a0e0c130b4931bd8f178741e529b1dbe2423e0f42`, replacement kernel `sha256=6dcda2f36fca1a5d5bdf32112ddd606c7773350939e17ec72b13f478003daffa`, payload tool `sha256=7bc0722b21d6f2704cc0a253756301aa59cedf44fb1e28dd3201058718b52d36`, payload RC `sha256=aca116bd4b17f0cc38beacc23bb6c235e357a627afc7a930d90b53f158c5b1a0`) dumped connector text blobs over ACM without a modeset. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T010618Z-bootimg-d1b-stockkmi-drm-rm69260-blob-meta-fixedinit-acm-065-silver-manual-adbbootloader/` with `analysis-summary.txt` (`sha256=83e93251a7cfec81122601ad8d0ce94a4082ba2f08ea3ba8b2a1864d8697b6ed`); `fastboot_boot_rc=0`, `monitor_rc=0`, ACM captured `32731` bytes, `/expose-rc` completed with `lines=28 failures=0`, and Android returned. Connector `capabilities` blob `63` identifies the panel as `rm69260 amoled vid mode dsi boe panel with DSC`, `panel mode=video`, `qsync support=false`, `dfps support=true`, `min_fps=30 max_fps=144`, `dyn bitclk support=false`, and DCS backlight max `16383`. Connector `mode_properties` blob `71` lists 1260x2800 video modes at 120/144/90/60/30 Hz; all use `dsc_mode=1`, `topology=sde_dualpipe_dscmerge`, and `mdp_transfer_time_us=0`. Since the live `dyn_transfer_time` property already reads `0`, Silver does not need a transfer-time write. The next property-setting step must therefore be source-backed EPT/frame-data/idle-power/kickoff sequencing; pointer-shaped properties should not be set without struct definitions from source.

Clear/macOS RM69260 private-property metadata update, 2026-04-30 UTC: `bootimg-d6-clear-drm-rm69260-private-prop-meta-hid-071` (`sha256=8e3f40dbe3734a4a42799a38dd3ca5acb5f34298c1eede36d647b3a572eb9493`, replacement kernel `sha256=e1ef107215ec42417e7be0b40ea433ef0b443b24cafb49c1e128524bc6c580d9`, payload tool `sha256=a4c3b66fcac77f0eb3bef33a98701184591731dc9593e1d446d8136c59c1c348`, payload RC `sha256=1515b352c8a519647ea753402c0c7be5e40de380c77440880f60c9d9f477c725`) ran the first no-commit private-property inventory on the lead Clear HID lane. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T002738Z-d6-clear-drm-rm69260-private-prop-meta-hid-071-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T002741Z-d6-clear-drm-rm69260-private-prop-meta-hid-071`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T002902Z-d6-clear-drm-rm69260-private-prop-meta-hid-071`; wrapper/HID/USB all exited `0`, Android returned, and the payload completed with `lines=27 failures=0`. It confirmed the same connector/CRTC/plane property names while deliberately leaving DSI disabled, RM engines off, and `num_bl_frames=0`; however, the first metadata lines were not durable enough over HID/pmsg. `bootimg-d6-clear-drm-rm69260-private-prop-meta-hid-072` (`sha256=c8e764872e26169fbd0e4fd90066ea679e30e8d331f08330eb88b4a3c80bdbc4`, replacement kernel `sha256=756ae476f9f1dad5133d564469196929dbe7d0715dfc4f40a91b35209e75de8b`, payload tool `sha256=18f2d90536b59deb92c103468c8900187a746dd4095085a19e21a0373404fd33`, payload RC `sha256=aca116bd4b17f0cc38beacc23bb6c235e357a627afc7a930d90b53f158c5b1a0`) added pmsg metadata and a short delay. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T003600Z-d6-clear-drm-rm69260-private-prop-meta-hid-072-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T003603Z-d6-clear-drm-rm69260-private-prop-meta-hid-072`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T003726Z-d6-clear-drm-rm69260-private-prop-meta-hid-072`; wrapper/HID/USB again exited `0`, HID captured `164` input reports, Android returned, and `/expose-rc` completed with `lines=28 failures=0`. Durable metadata matched Silver `064`: connector `62` exposes `dyn_transfer_time` range `0..1000000`, pointer-shaped `sde_drm_roi_v1` and `EPT`, `autorefresh` range `0..6`, `avr_step_state` enum `none/enable/disable`, `dsc_mode` enum `none/dsc_enabled/dsc_disabled`, `topology_name`, `LP`, and brightness `0..16383`; CRTC `164` exposes `idle_pc_state` enum `none/enable/disable` plus pointer-shaped `sde_drm_roi_v1`, `dim_layer_v1`, and `frame_data`; plane `86` exposes `IN_FORMATS`, `scaler_v2`, `excl_rect_v1`, `src_config`, and `ubwc_stats_roi`.

Clear/macOS RM69260 `dyn_transfer_time=6451` closure, 2026-04-30 UTC: `bootimg-d6-clear-drm-rm69260-dyn-transfer-hid-073` (`sha256=b9ec92c414899f57b2e55874950f43a8fe50a34e4cde2c8ac0ece7594caff663`, replacement kernel `sha256=bbc09f024ae7d7142f9038c02c6aa0322abd9aa215b29ac596d2b1aa58d841bd`, builtin initramfs manifest `sha256=e6106e4cd8007a12686f4c8f90024752b081ec205b6a2f1b1454dcb4ef6c3ad9`, stage0 payload manifest `sha256=e2732642d480bb20a7261d4a3dfea187986216f4001f4a02c5407ab9cc9482cb`, payload tool `sha256=27fc5b4288a9cd83b5c57e16e61b46f5d95af1e388b53a779aa4dd857e139668`, payload RC `sha256=c47c91413c278a815e989bf28f0d21e4ee101a8021f155877bac5e8a281ca484`) tested the exposed connector `dyn_transfer_time` latch with value `6451` and brightness `16383`. The first host attempt failed before `fastboot boot` during pre-bootloader capture because only `FASTBOOT_SERIAL` was pinned; the valid retry pinned both `FASTBOOT_SERIAL=00339362A001843` and `ANDROID_SERIAL=00339362A001843`. Valid evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T005115Z-d6-clear-drm-rm69260-dyn-transfer-hid-073-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T005118Z-d6-clear-drm-rm69260-dyn-transfer-hid-073`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T005259Z-d6-clear-drm-rm69260-dyn-transfer-hid-073`; the wrapper exited `0`, HID captured `579` input reports and two host sends, USB monitor saw no serial device churn, Android returned on slot `_a` with `sys_boot_completed=1`, and Android logged `reboot not because of kernel panic`. The atomic request logged `payload_drm_atomic_dyn_transfer_prop id=69 value=6451`, the child nonblocking commit returned `0`, and readback latched `dyn_transfer_time=6451` with connector `62` / CRTC `164` / plane `86`, `MODE_ID=63`, `fb=71`, brightness `16383`, and full-screen `0,0,1260,2800` geometry through p30. The negative did not move: DSI-1 was enabled and RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON` with live clocks, but `num_bl_frames=0` at p0/p6/p30, command-DMA frame fields stayed `0000`, Cesta `frame_region`/`scc_hshake` stayed `0`, and bounded kmsg found no useful `qsync`, `kickoff`, `framedone`, or `timeout` hits. Connector `dyn_transfer_time=6451` is therefore present, accepted, and latching, but not sufficient to start scanout.

Clear/macOS RM69260 EPT/debugfs update, 2026-04-30 UTC: `bootimg-d6-clear-drm-rm69260-ept-debugfs-hid-074` (`sha256=fe6c46e7bcac09a6ce68ba67c65590382a6c4387ab416ed8a750f54bd3d94f9c`, replacement kernel `sha256=52df70a1cf7ce9cb2a6e8eae89e9ee7a4541b40ea405ce33f77484ccde3d8acf`, builtin initramfs manifest `sha256=71ffdc76e729b20c55573e6826a35e265424bd169867f01eb424d9190bdbf274`, stage0 payload manifest `sha256=8b945741f090c199e69f6f2cb12c9525dce54cee8a985e150076b214e7814d61`, payload tool `sha256=27fc5b4288a9cd83b5c57e16e61b46f5d95af1e388b53a779aa4dd857e139668`, payload RC `sha256=b0dd49b9b5d087cbde5771b5da70aa563c6cbdddab5149f52ec1372e627f7d83`) ran a read-only EPT/kickoff snapshot around the same accepted RM commit. Valid evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T011717Z-d6-clear-drm-rm69260-ept-debugfs-hid-074-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T011720Z-d6-clear-drm-rm69260-ept-debugfs-hid-074`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T011857Z-d6-clear-drm-rm69260-ept-debugfs-hid-074`; wrapper/HID/USB exited `0`, HID captured `350` input reports and two host sends, Android returned with `sys_boot_completed=1`, and Android logged `reboot not because of kernel panic`. Builder-side `msm_drm.ko` inspection recovered the private `MSM_EARLY_EPT` ioctl as command `0x40186486`, a 24-byte write ioctl whose handler forwards two 64-bit fields and one 32-bit id to the SDE early-EPT hook, but this run deliberately did not call it. Stage0 read `disable_early_EPT_handling=0` before the commit and at p0/p6/p20, found no `early_ept_timeout` debugfs file and no per-CRTC `retire_frame_event` files, and confirmed `/sys/kernel/tracing/events/sde` exists with static events including `sde_evtlog`, `sde_perf_calc_crtc`, `sde_perf_crtc_update`, `sde_perf_uidle_cntr`, and `sde_perf_uidle_status`. The RM commit again accepted and latched `dyn_transfer_time=6451`, brightness `16383`, connector `62` / CRTC `164` / plane `86`, `MODE_ID=63`, `fb=71`, and full-screen geometry, while `num_bl_frames=0`, command-DMA frame fields `0000`, Cesta `frame_region=0` / `scc_hshake=0`, and bounded `kickoff`/`framedone`/`timeout` hits stayed unchanged.

Silver/Linux RM69260 EPT/debugfs update, 2026-04-30 UTC: `bootimg-d1b-stockkmi-drm-rm69260-ept-debugfs-fixedinit-acm-066-silver` (`sha256=a4309048ab7b54a5ee97e2a9ce0ad59d4439a03ddb9c6d1e6cc9cd2b6174e060`, payload RC `sha256=adf940ca0722d189ccb17339a9dc03ad1e638209c2a46a2604dbcedf02f07b90`, manifest `sha256=eeedf49b52d86126b53471acbf228e408436d13a258ed86e05cce4748407bfc2`) ran from the Linux phone host with strict Silver serial pinning and live ACM. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T012702Z-bootimg-d1b-stockkmi-drm-rm69260-ept-debugfs-fixedinit-acm-066-silver-manual-acm/` with `analysis-summary.txt` `sha256=593732932b7a573c8529f421382772b11e3d55f74c0200035d0c0ab8f7a5df32`, serial capture `sha256=bf0d88040f561ecef400175ed5e0700918823527e5d8e96f34052ecb9b7e0a00`, and summary `sha256=2a7f008b9802a2d7b49d4997dbcb2118d446125ca600dceecaab092a864cc774`. ACM opened as `/dev/ttyACM0` under `plugdev` udev access, `status` and `reboot` commands both acked, and Silver returned to Android on slot `_a` with `sys_boot_completed=1`. Both atomic requests returned `0`; connector `62`, CRTC `164`, plane `86`, `MODE_ID=63`, `fb=71`, and full-screen `1260x2800` geometry latched. The positive movement versus earlier snapshots is that RM `CTRL_ENGINE=ON` and `VIDEO_ENGINE=ON`, Cesta `dsi0` votes, and command-DMA line counters were live at p0/p6/p20. The negative remains `num_bl_frames=0`, command-DMA frame fields `0000`, no bounded `kickoff`/`framedone`/`timeout` hits, `disable_early_EPT_handling=0`, and missing `early_ept_timeout` / per-CRTC `retire_frame_event` files. The next Silver payload can now safely test the source-backed CRTC `frame_data` struct decoded from `_sde_crtc_set_frame_data_buffers`: `{ uint32_t count; uint32_t fb_ids[3]; }` with `count=1` and `fb_ids[0]=fb_id`, first via `TEST_ONLY`, then real commit if accepted.

Silver/Linux RM69260 `frame_data` closure update, 2026-04-30 UTC: `bootimg-d1b-stockkmi-drm-rm69260-frame-data-ept-fixedinit-acm-067-silver` (`sha256=b11316107b18977bded720c04a3e3613bf6418190c0cb5b42836201fa6a778e7`, replacement kernel `sha256=575e90c6a675ca336e6d0f71a4e92d159b73e5fcc55af4ed093397a59396a533`, manifest `sha256=7d2c1cae1472c12444eb1b28fcc50b20c5d5aa745eb8231b9028ce2130e632ad`, payload tool `sha256=4d231c4e86bc01a80eee40638a6c79a844236705c8e2de60d96227dbbc171a71`, payload RC `sha256=95b2a01180b61e833a4babdad3371228099f9102ef5525b4e2ffde7cad65b3e3`) tested that source-backed CRTC property over ACM. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T014203Z-bootimg-d1b-stockkmi-drm-rm69260-frame-data-ept-fixedinit-acm-067-silver-manual-acm/` with `analysis-summary.txt` `sha256=063e20b3079c62e152ef14c15e2b65155a4b0a852b64072fbca70275fc93ee45`, serial capture `sha256=5bb13a3704a8360d1b115386050211be0ce5da0dc9b77f3f627b73aa384aef83`, and summary `sha256=f45de72ef9da8cfce9428d5608f2ab4b2e7798c6e8a576a8a06489816243c19e`. ACM opened `/dev/ttyACM0`, both `status` and `reboot` writes returned `ok`, `/expose-rc` completed with `lines=76 failures=0`, and Silver returned to Android on slot `_a` with `sys_boot_completed=1`. CRTC `164` exposed `frame_data` as property `189`; the payload submitted the vendor-shaped 16-byte pointer struct `{count=1, fb_ids[0]=71, fb_ids[1]=0, fb_ids[2]=0}`. Both atomic `TEST_ONLY` (`flags=0x500`) and real nonblocking commit (`flags=0x600`) returned `0`, and the normal RM latch stayed intact: connector `62`, CRTC `164`, plane `86`, `MODE_ID=63`, `fb=71`, full-screen 1260x2800 `XR24`, DSI-1 enabled, brightness `16383`, RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`, Cesta `dsi0` votes, and command-DMA line counters. The decisive negative did not move: `num_bl_frames=0` at p0/p6/p20, command-DMA frame fields `0000`, `disable_early_EPT_handling=0`, no `early_ept_timeout` or per-CRTC `retire_frame_event` files, and no bounded `kickoff`/`framedone`/`timeout` hits. Therefore `frame_data` is present, source-shaped, accepted, and insufficient; the next Silver payload should use static SDE trace events around the known-good commit before trying the recovered private early-EPT ioctl.

Silver/Linux RM69260 SDE trace-grep update, 2026-04-30 UTC: `bootimg-d1b-stockkmi-drm-rm69260-sde-trace-events-fixedinit-acm-068-silver` proved `/sys/kernel/tracing/events/sde` is readable over ACM, and `bootimg-d1b-stockkmi-drm-rm69260-sde-trace-grep-fixedinit-acm-069-silver` (`sha256=2f2a4887ed1b953347a37d3472f083749624e146c1d68c1e94303bb2a43adac4`, payload tool `sha256=aab126f46b9dba5d987902862a5999f9fd9ea0d51b2bc4d4b255dc1fce6385d6`, payload RC `sha256=5085868d8c6c622064f4d86d4edb4552400780840c0c646bdee2cdf085c42bb1`) resolved the trace-head truncation. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T021813Z-bootimg-d1b-stockkmi-drm-rm69260-sde-trace-grep-fixedinit-acm-069-silver-manual-acm/` with `analysis-summary.txt` `sha256=1ee7cc2dd6bbfc2688361f12fed4ab4d8c6699e73d04b57121576b3daa8dd9c6`; `/expose-rc` completed with `lines=75 failures=0`, ACM captured `98397` bytes, and Android returned. The accepted RM commit reaches `sde_crtc_commit_kickoff`, `_sde_encoder_kickoff_phys`, `dsi_kickoff_msg_tx`, `dsi_ctrl_hw_cmn_kickoff_command`, `sde_crtc_frame_event_work`, and `sde_fence_signal`. The remaining gap is after kickoff: no `retire` trace hits, no kmsg `framedone`/`timeout`, `num_bl_frames=0`, command-DMA frame fields `0000`, and Cesta `frame_region=0` / `scc_hshake=0`. The next Silver trace pass should expand DSI/encoder/IRQ/frame-event greps rather than trying another generic KMS property.

Clear/macOS RM69260 static SDE trace-event update, 2026-04-30 UTC: after a first oversized trace read attempt in `075`, `bootimg-d6-clear-drm-rm69260-sde-trace-events-hid-076` (`sha256=ae2b7b3d80f308b36e1293d29da60dda6c45a68be53ca533e6d1fd8d71e8b78d`, replacement kernel `sha256=e5e09348f27b094249342ffc2e68727bb71d2213978dcca5b2f8950761f0d71d`, builtin initramfs manifest `sha256=c8ea8e4711757f9b9d531ef42ddc5b3e352159e457b5215cbad292d6468cb43e`, payload tool `sha256=27fc5b4288a9cd83b5c57e16e61b46f5d95af1e388b53a779aa4dd857e139668`, payload RC `sha256=f3708e56e16fb427c860e6d6f643c85eebfd6ef373f142fb004f0087a8567dd1`) proved the static SDE trace buffer is readable on Clear. Valid evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T014341Z-d6-clear-drm-rm69260-sde-trace-events-hid-076-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T014344Z-d6-clear-drm-rm69260-sde-trace-events-hid-076`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T014521Z-d6-clear-drm-rm69260-sde-trace-events-hid-076`; wrapper/HID/USB all exited `0`, HID captured `327` input reports, and Android returned with `sys_boot_completed=1`. The trace head contained SDE evtlog entries for `sde_cp_duplicate_state_info`, `sde_encoder_virt_atomic_check`, `sde_rm_reserve`, and `_sde_rm_print_rsvps` around the accepted atomic path, while the buffer reported hundreds of entries beyond the 2048-byte head. The normal negative persisted: p5 still latched connector `62` / CRTC `164` / plane `86` with `fb=71`, `num_bl_frames=0`, command-DMA frame fields `0000`, and no bounded `kickoff`, `framedone`, or `timeout` kmsg hits. Static SDE tracing is now a usable evidence path, but bulk trace-head reads are too shallow; the next trace run should grep the buffer for named later terms.

Clear/macOS RM69260 `frame_data` and early-EPT closure update, 2026-04-30 UTC: `bootimg-d6-clear-drm-rm69260-frame-data-ept-hid-077` (`sha256=34eef72278af90a0ce2742f517ee4765ea45c448fb97ee022bb69ce79c18bfd4`, replacement kernel `sha256=40e2beafda8ee2abdec9df20edf5fa1025ac9b6a00b136fab76dcc0f782205d3`, builtin initramfs manifest `sha256=e68e83623af17acca81780dc9c975b5079ea583f0eca6594437af9cf9265804f`, payload tool `sha256=4d231c4e86bc01a80eee40638a6c79a844236705c8e2de60d96227dbbc171a71`, payload RC `sha256=95b2a01180b61e833a4babdad3371228099f9102ef5525b4e2ffde7cad65b3e3`) repeated the Silver `frame_data` struct over HID. Evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T015340Z-d6-clear-drm-rm69260-frame-data-ept-hid-077-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T015343Z-d6-clear-drm-rm69260-frame-data-ept-hid-077`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T015530Z-d6-clear-drm-rm69260-frame-data-ept-hid-077`; `/expose-rc` completed with `lines=76 failures=0`, both atomic requests returned `0`, and CRTC `frame_data` property `189` accepted `{count=1, fb_ids[0]=71}`. `bootimg-d6-clear-drm-rm69260-early-ept-hint-hid-079` (`sha256=0a8f9fca993a0497b5fb8e1dee84520abe7058445ec9a84068b451de77da8f5a`, payload tool `sha256=aab126f46b9dba5d987902862a5999f9fd9ea0d51b2bc4d4b255dc1fce6385d6`, payload RC `sha256=7153866199d59d047e9fe8246108942725c9c1fa1fc17e00b4e236f43903a3c6`) then called private `MSM_EARLY_EPT` command `0x40186486` immediately before the real nonblocking atomic commit with connector `62` and `EPT=now+80ms`; valid evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T020922Z-d6-clear-drm-rm69260-early-ept-hint-hid-079-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T020925Z-d6-clear-drm-rm69260-early-ept-hint-hid-079`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T021112Z-d6-clear-drm-rm69260-early-ept-hint-hid-079`. HID captured `early_ept phase=pre-real-atomic conn=62 off=80 ret=0`, followed by `atomic_result req=2 test=0 ret=0 errno=0`, and Android returned cleanly. Neither accepted `frame_data` nor the successful early-EPT ioctl advanced the panel: `num_bl_frames=0` at p0/p6/p20, RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`, command-DMA line counters were nonzero but frame fields stayed `0000`, Cesta `frame_region=0` / `scc_hshake=0`, and bounded kmsg still found no `kickoff`, `framedone`, or `timeout`. Therefore the source-shaped `frame_data` branch and the plain connector-62 `early-EPT +80ms before real commit` branch are closed as sufficient causes.

Clear/macOS RM69260 expanded SDE trace-grep update, 2026-04-30 UTC: `bootimg-d6-clear-drm-rm69260-sde-trace-grep-hid-080` (`sha256=c485bee36eeab4f5d42a68e672509942190cd82c947e989bb94593f275439737`, replacement kernel `sha256=7b03e103b29ba455728927d95284ccd59ec8989bdf69f3ebbd0ae4a733f7ffe6`, builtin initramfs manifest `sha256=e92e660f62d8213e9cfc6606ce436f21f0099e78d7063c43182ac64ef9f5de09`, payload tool `sha256=aab126f46b9dba5d987902862a5999f9fd9ea0d51b2bc4d4b255dc1fce6385d6`, payload RC `sha256=b2771755518d56b888dccea27690f7975d40b8fa6463bda8d436e74a1b9fd28f`) widened the Clear trace grep to DSI, encoder, IRQ, wait, signal, error, and underrun terms. Valid evidence is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T022718Z-d6-clear-drm-rm69260-sde-trace-grep-hid-080-orchestrator`, `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T022721Z-d6-clear-drm-rm69260-sde-trace-grep-hid-080`, and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T022906Z-d6-clear-drm-rm69260-sde-trace-grep-hid-080`; wrapper, HID, and USB monitor all exited `0`, HID captured `547` input reports, and Android returned with `sys_boot_completed=1`. Both atomic requests returned `0`, with connector `62`, CRTC `164`, plane `86`, `MODE_ID=63`, `fb=71`, and full-screen geometry latched at p0/p5. The trace now proves the accepted RM commit reaches `sde_crtc_commit_kickoff`, `_sde_encoder_kickoff_phys`, `dsi_kickoff_msg_tx`, `dsi_ctrl_hw_cmn_kickoff_command`, command-DMA done ISR/wait cleanup, `sde_encoder_vblank_callback`, `sde_encoder_phys_vid_vblank_irq`, `sde_crtc_frame_event_work`, `sde_fence_signal`, and `sde_encoder_complete_commit`. The remaining negative is narrower: `retire`, `vsync`, `error`, and `underrun` greps had zero hits, p0/p5 `num_bl_frames=0`, command-DMA frame fields stayed `0000`, and Cesta `frame_region=0` / `scc_hshake=0`. The Silver post-070 Android sysfs check found the correct event attributes under `/sys/class/drm/card0-sde-crtc-*`, so the next payload should read those attributes with bounded timeouts and grep exact wait/retire/vsync terms. Do not return to broad connector/mode/property variation for this blocker.

Silver/Linux RM69260 CRTC event-sysfs update, 2026-04-30 UTC: `bootimg-d1b-stockkmi-drm-rm69260-sde-retire-trace-fixedinit-acm-071-silver` (`sha256=71fc1c2b9c768b360a73ea94cc4137435c009f32690d29616be4ad368c502a76`, replacement kernel `sha256=34a617bf2def16c0bdbdeb210f6467cb2d7145439f38be2aa6ff9988992e47f8`, manifest `sha256=e9fd2e3c679adc6e52d0578d7c73042bae49bebf828a73c1acc094e634a0a472`, stage0 payload manifest `sha256=2eabc276f91c9e075b0ebe2a9a28439f46ae8dbf8439477cc9a91865bbf37d9b`, payload tool `sha256=9a337e13d6a0f408031b51149530ffe9baf1487f497aaae8d6df4b6a43b3378a`, payload RC `sha256=4eadd887c609a1ebec6d55fa61f513c2752bcab4410f04e9419e8df8eca0a42b`) ran the root-only retire/vsync sysfs payload on Silver with strict serial pinning. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T030622Z-bootimg-d1b-stockkmi-drm-rm69260-sde-retire-trace-fixedinit-acm-071-silver-manual-acm/` with `analysis-summary.txt` `sha256=ab37ed76b1608c2a19076c7df303912dd17383ad02f64809ffe77fcf3704ef76`; ACM captured `129127` bytes, `status` and `reboot` writes returned `ok`, `/expose-rc` completed with `lines=143 failures=0`, and Silver returned to Android on slot `_a` with `sys_boot_completed=1`. The same RM tuple accepted atomic `TEST_ONLY` and real nonblocking commit, latched connector `62`, CRTC `164`, plane `86`, `MODE_ID=63`, framebuffer `71`, and full-screen 1260x2800 geometry. Stage0 root could read `/sys/class/drm/card0-sde-crtc-*`: before the commit CRTC0 had `VSYNC=0 AVR_STATUS=-32` and `RETIRE_FRAME_TIME=0`; after the commit CRTC0 had `RETIRE_FRAME_TIME=7197007704` at p0/p5/p25/p60, but `VSYNC=0 AVR_STATUS=-61`, `fps: 0.0`, `frame_count:0`, `num_bl_frames=0`, and command-DMA frame fields `0000` persisted. Exact trace greps found `sde_encoder_complete_commit`, `sde_crtc_frame_event_work`, `sde_crtc_event_notify`, repeated video vblank IRQ/callbacks, DSI command wait, and DSI ISR hits, but still found no `frame_done`, `framedone`, signal-frame-done, encoder-frame-done callback, CRTC-framedone handler, `retire_event`, `sde_crtc_vblank`, `tx_done`, `ctl_done`, `post_kickoff`, `error`, or `underrun`. Interpretation: the driver records a one-time retire timestamp after the accepted RM commit, but not sustained VSYNC/fps/frame accounting.

Silver/Linux RM69260 pre-null-commit closure update, 2026-04-30 UTC: `bootimg-d1b-stockkmi-drm-rm69260-pre-null-crtc-event-fixedinit-acm-072-silver` (`sha256=fd94c1d6791ad0aee89e537d4ac59b64f4f46e9d7d6727bcd44f41cf27e55f43`, replacement kernel `sha256=26d63ceedb2601a0a4b8f74bc2fef6b2213eceae5d42d3915f22d4c83f53b4a0`, manifest `sha256=833cc5eee441e69df1da078c2326fb3b557d1448ccf4c21832a2c22876dbb9b0`, stage0 payload manifest `sha256=d5055549bf9b3cc7f0abc92f52671cf7c0a609dcca8ac8c380c57a0f75296ef1`, payload tool `sha256=6b1b21e5db151225355d7950556061d596659916f407ca2797b54511800043c9`, payload RC `sha256=f60151af9b5387cf5d7f9ea002a6ff91a53969b5e266361d05399b9849160774`) mimicked stock SDM's `HWDeviceDRM::NullCommit` shape before the normal framebuffer commit. Evidence is `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T034306Z-bootimg-d1b-stockkmi-drm-rm69260-pre-null-crtc-event-fixedinit-acm-072-silver-manual-acm/` with `analysis-summary.txt` `sha256=4c675ee33d45aff0e1d52094a03ef097332e2e5f1c767f1321082b61637c50fa`; ACM captured `114536` bytes, `status` and `reboot` writes returned `ok`, `/expose-rc` completed with `lines=107 failures=0`, and Silver returned to Android. The pre-null modeset used connector `62`, CRTC `164`, plane `86`, and mode `1260x2800`; `TEST_ONLY` returned `0`, and the real null modeset returned `0`. The follow-up framebuffer commit also passed `TEST_ONLY` and real nonblocking commit, latching `fb=256`, `MODE_ID=258`, and the full-screen XR24 plane. Positive trace movement included `sde_encoder_complete_commit=2`, `sde_crtc_frame_event_work=2`, `sde_crtc_event_notify=2`, `vblank=16`, and DSI command wait/ISR hits. The decisive negative did not move: CRTC0 retire became nonzero, but `VSYNC=0`, measured FPS `0.0`, frame count `0`, `num_bl_frames=0`, command-DMA frame fields `0000`, and exact `frame_done`/`retire`/`vsync` greps all stayed absent. The simple stock NullCommit mimic is therefore accepted and insufficient; the next work is a named Qualcomm/MSM display power/refreshrate/frame-event side effect, not another generic KMS variant.

## Pink/Windows Installed-Mode DRM Safety Run

Pink validated that a D3-class DRM/KMS telemetry image remains recoverable when installed to `boot_a`, but it did not produce usable no-handoff display telemetry.

Artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-persistent-boot-a-pink-drm-kms-props-001/
```

Evidence:

```text
roms-etc/nothing-windows-evidence-zips/20260429T060738Z-bootimg-persistent-boot-a-pink-drm-kms-props-001.zip
/Users/ccheever/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T060754Z/
```

Result:

- output `boot.img` sha256: `ce5f72f69877eaed0a39cca88cfe5962416e4cf7fe9d0d2b3dc76c424d21dff8`
- Windows wrapper review passed with `gap_count=0`, two passive captures, `probe_fastboot_ok=True`, and `restore_boot_ok=True`
- the image used bootloader-fastboot exit and did not enable Pink/Windows same-boot USB control
- no `payload_drm*` no-handoff telemetry survived into the copied-back Android logs after stock restore

Interpretation: this strengthens Pink as an installed-mode fallback for risky display images, but it does not move D3. Continue to use Clear/macOS HID or another durable same-boot evidence path for actual DRM/KMS modeset diagnostics.

Follow-up installed-mode observation, 2026-04-29 UTC: `bootimg-d6-clear-drm-rm69260-sgm-force-hid-060c` (`sha256=51a2195a634871545c5926c1ebf50ced0da6fa4fa84187634667ed94fab74f83`) was installed to Pink `boot_a` through the Windows bench wrapper. The wrapper reached expected bootloader fastboot, restored stock `boot_a`, returned to Android, and review passed for `roms-etc/nothing-windows-evidence-zips/20260429T205708Z-bootimg-d6-pink-rm69260-sgm-force-060c-installed.zip` (`sha256=c019bf6556a2c57f7cf863f6eb86fecd6df7e265c663a2d6fb665cd644fc66d1`). During that run, the operator saw the Expose rainbow screen on Pink for a moment. A no-flash post-observation capture, `roms-etc/nothing-windows-evidence-zips/20260429T210542Z-pink-post-rainbow-observation-001.zip` (`sha256=83968b3860deffc0fb7e6c1dee9ea761fe100beeba9888d7f973af07f686f76b`), then reviewed cleanly with `gap_count=0`. Interpretation: this is a real attended visibility clue for Pink/SGM-force, but not enough to mark D3 complete until repeated with camera or live telemetry and a visible interval long enough to support the next input/evidence transition.

Pink installed-mode closure safety update, 2026-04-29 UTC: the latest Clear-built closure images also passed the Pink/Windows installed-mode wrapper. `bootimg-d6-clear-drm-rm69260-blocking-commit-hid-062` (`sha256=4b084bb04b4eca5e3d04387efd43f2484eb7fffb2f8da310de0a02d1e5a84319`) exported `roms-etc/nothing-windows-evidence-zips/20260429T215713Z-bootimg-d6-pink-rm69260-blocking-commit-062-installed.zip` (`sha256=488ad73dfcef4c158196f9db1f39be1488702437c2c5616ec78af4ac23a05fd8`), with local review `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T215731Z` passing at `gap_count=0`. `bootimg-d6-clear-drm-rm69260-sgm-sde-debugfs-full-hid-062` (`sha256=3ca8712b3bd2d72e86c34ca3b0765292820928fd9000154eafb655ad937f0640`) exported `roms-etc/nothing-windows-evidence-zips/20260429T220249Z-bootimg-d6-pink-rm69260-sgm-sde-debugfs-full-062-installed.zip` (`sha256=7e6b4bbb4630f54dd04e01a8bf0596fa3de4cca12780d714496eab2e37a36fbf`), with local review `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T220311Z` also passing at `gap_count=0`. Both runs reached expected bootloader fastboot, restored stock `boot_a`, and returned Pink to Android. Interpretation: Pink now has installed-mode recovery coverage for the `062` blocking-commit and full SGM/SDE debugfs closures, but no new same-boot telemetry or physical visibility claim.

Pink installed-mode branch safety update, 2026-04-30 UTC: the current Clear HID branch anchor and panel-feature probes also passed the Pink/Windows installed-mode wrapper. `bootimg-d6-clear-drm-rm69260-pre-null-allplanes-lp-foreground-hid-105` (`sha256=38b98b5d6b04eac2e995a9d1bc059e9110e034f17257f0d28d36f02afcb38fe0`) exported `roms-etc/nothing-windows-evidence-zips/20260430T093800Z-bootimg-d6-pink-rm69260-prenull-allplanes-lp-105-installed.zip` (`sha256=224bb35cd760ff36a9a2f6465ab25e59116b2e1ddcea728def2fbaf703b05e25`) and reviewed cleanly at `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260430T093819Z`. `bootimg-d6-clear-drm-rm69260-panel-feature-inventory-hid-106` (`sha256=8859a11edc1899d8c209cd4add27ecee8d3658e64357cb21003c871195fb03a9`) exported `roms-etc/nothing-windows-evidence-zips/20260430T093329Z-bootimg-d6-pink-rm69260-panel-feature-inventory-106-installed.zip` (`sha256=12d437ab6247f3913497dcb1079e916dc0986a2f8b51bec1fbc1714a34ab40a6`) and reviewed cleanly at `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260430T093345Z`. `bootimg-d6-clear-drm-rm69260-demura-backlight-crtc-hid-107` (`sha256=8a40f888f1c5e1682402e5a832ef36ed8380e71b4c30e8c8dafc61d178afa9f8`) exported `roms-etc/nothing-windows-evidence-zips/20260430T092933Z-bootimg-d6-pink-rm69260-demura-backlight-crtc-107-installed.zip` (`sha256=0cd650ea8ad5ae256cbada3a0a2cdc1a9e7e54fda792cfad9211c2c65b4e47b9`) and reviewed cleanly at `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260430T092950Z`. All three reviews had `gap_count=0`, `probe_fastboot_ok=True`, and `restore_boot_ok=True`, and Pink returned to Android. Interpretation: Pink now has installed-mode recovery coverage through the `105`-`107` Clear HID branch, but no new same-boot telemetry or physical visibility claim.

Pink installed-mode reset-CRTC safety update, 2026-04-30 UTC: `bootimg-d6-clear-drm-rm69260-panel-feature-reset-crtc-hid-108` (`sha256=30a6295f8867d27aa71329da95b8d44a74ce3895437a6b2a09a159f6c1d93c1d`) also passed the Pink/Windows installed-mode wrapper as `bootimg-d6-pink-rm69260-panel-feature-reset-crtc-108-installed`. The copied-back zip `roms-etc/nothing-windows-evidence-zips/20260430T094618Z-bootimg-d6-pink-rm69260-panel-feature-reset-crtc-108-installed.zip` has SHA-256 `fc486644599ea9a2cfa8bfd33d0f95129a014f166edd2a99a9fabea36483474a`, and local review `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260430T094634Z` passed with `gap_count=0`, `probe_fastboot_ok=True`, and `restore_boot_ok=True`. Pink returned to stock Android/ADB. Interpretation: this extends installed-mode survivability to the reset-CRTC panel-feature image after Clear stopped enumerating on Mac USB, but it is not same-boot telemetry or physical observation evidence; `bootimg-d6-clear-drm-rm69260-panel-feature-real-hid-108` remains unrun on Pink.

Pink installed-mode reset-panel-feature safety update, 2026-04-30 UTC: the reset-batch and reset-in-null panel-feature variants also passed the Pink/Windows installed-mode wrapper. Intermediate `bootimg-d6-clear-drm-rm69260-panel-feature-reset-batch-crtc-hid-109` (`sha256=5e4447e439439571fdacb43c5b57aa1bd77eed17e06446cb781f4ce9fbf46094`) exported `roms-etc/nothing-windows-evidence-zips/20260430T095806Z-bootimg-d6-pink-rm69260-panel-feature-reset-batch-crtc-109-installed.zip` (`sha256=de69bec0c30f409c3525f5320cb0d49d675642df0657028d576628287a45c13c`) and reviewed cleanly at `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260430T095820Z`. Current batch artifact `bootimg-d6-clear-drm-rm69260-panel-feature-reset-batch-crtc-hid-110` (`sha256=c24b3089315198264f97f4db27da1fd0573a249d95b1c26b20b895c653c9b316`) exported `roms-etc/nothing-windows-evidence-zips/20260430T100601Z-bootimg-d6-pink-rm69260-panel-feature-reset-batch-crtc-110-installed.zip` (`sha256=6f775f27779281cf17d7d7c618ebc2bf128568b9e36d4fb198469bad8124544c`) and reviewed cleanly at `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260430T100613Z`. `bootimg-d6-clear-drm-rm69260-panel-feature-reset-in-null-hid-111` (`sha256=d59f758b54a625a527d07dc87e54e5f87a50163f8d40c39a0e1b1fbdbff677a5`) exported `roms-etc/nothing-windows-evidence-zips/20260430T101056Z-bootimg-d6-pink-rm69260-panel-feature-reset-in-null-111-installed.zip` (`sha256=c54a9e516bc05d17487c91818df3c148493fc71e9d937ea12576183601e5b683`) and reviewed cleanly at `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260430T101109Z`. All three reviews had `gap_count=0`, `probe_fastboot_ok=True`, and `restore_boot_ok=True`, and Pink returned to Android. Interpretation: Pink now has installed-mode recovery coverage for the current reset-panel-feature variants, but no same-boot telemetry or physical visibility claim; `bootimg-d6-clear-drm-rm69260-panel-feature-real-hid-109` remains parked for a stronger same-boot lane.

## Console Substrate

Current substrate: **stock-KMI vendor DRM/KMS, no fbcon/VT. Preserving `msm_drm` module options fixes panel selection on both Silver and Clear. The old fallback VTD/R6130 surface accepted full atomic commits on connector `62`/CRTC `166`/plane `88` but stayed black; the corrected RM69260 surface exposes connector `62`, CRTC `164`, primary plane `86`, and `1260x2800` video modes. Silver `025` and Clear `035` accepted and latched correct-panel atomic commits, enabled DSI-1, and turned `CTRL_ENGINE`/`VIDEO_ENGINE` on. Clean Clear brightness/DCS/display-on follow-ups prove connector brightness, full debugfs DCS tx, Nothing `lcm_debug`, and the DT `vid-on-commands` are accepted, while `num_bl_frames=0` and attended darkness remain. Clear `049` and Silver `047`/`049` plus SPMI pinctrl get SGM38120 bound; Clear `048b`/`051`/`052` and Silver `049` prove Cesta votes, RM clocks, and command-DMA success are not sufficient; Clear `049f`/`050`/`053` prove plane-only/no-modeset D3 is not viable despite linear `XR24`/`AR24` support; Clear `054` proves exported brightness reaches max. Clear `056` and Silver `048` rule out stock function ftrace, and static inspection removes `actual_brightness=0` as meaningful evidence because the driver getter is stubbed to zero. Clear `058`/Silver `049` found missing SGM rail consumers; Clear `060c` and Silver `050` force-held the stock-observed SGM display rails open; Clear `061`, Clear `sgm-sde-debugfs-full-hid-062`, and Silver `052` proved SDE allocation, Cesta votes, RM clocks, command-DMA success, helper-held SGM rails, and bounded DSI/SDE debugfs visibility still coexist with `num_bl_frames=0`; Clear `blocking-commit-hid-062` ruled out the real atomic commit's nonblocking flag; Clear `063`/`064` and Silver `054` ruled out explicit pre-disable/off-on sequencing because it leaves RM engines `OFF` and `num_bl_frames=0`; Silver `055` ruled out stock-HWC AB24 framebuffer format because plane `86` supports it and the atomic commit accepts it while frame counters stay zero; Clear `065` proves connector `power_mode` is absent on corrected RM connector `62`; Clear `066` proves connector `DPMS=0` is present but rejected by the RM atomic modeset; Clear `067` proves connector `LP=0` is present and accepted but still leaves `num_bl_frames=0`; Clear `068` proves the Android-active 60 Hz RM mode is selected and accepted but still does not start frame scanout; Clear `069` proves connector `autorefresh=1` is present and accepted, keeping RM engines on; Clear `070` and Silver `062` prove connector `avr_step_state=1` is also present and accepted, again keeping RM engines on; Silver `063` proves full-screen SDE ROI on both connector and CRTC is present, accepted, and latching; Clear `071`/`072` and Silver `064` map the private-property shape; Clear `073` proves a nonzero connector `dyn_transfer_time=6451` is present, accepted, and latching; Silver `065` proves the stock RM69260 mode blob wants `mdp_transfer_time_us=0` for every advertised mode; Clear `074` proves `disable_early_EPT_handling` is readable and stays `0`; Clear `076` and Silver `068` prove static SDE trace events are readable; Clear `077` and Silver `067` prove source-shaped CRTC `frame_data={1, fb_id, 0, 0}` is accepted and insufficient; Clear `079` proves the private connector-62 `MSM_EARLY_EPT` +80ms hint returns `0` before the real commit but still does not advance frame/retire state; Clear `080` plus Silver `070` prove the accepted commit reaches SDE kickoff, DSI command DMA completion, video vblank IRQ/callback, CRTC frame-event work, fence signaling, and encoder commit completion; Silver `071` proves CRTC `retire_frame_event` becomes nonzero once while `VSYNC`, measured fps, frame count, `num_bl_frames`, and command-DMA frame fields stay zero; and Silver `072` proves a stock-like pre-null connector/CRTC modeset is accepted before the framebuffer commit but is also insufficient. None of those latches advances scanout. D3 is not complete until the downstream RM panel/video retire or frame-accounting latch is explained or bypassed after the allowed RM modeset, ideally with the transient rainbow observation repeated under a stronger evidence path.**

Clear `081` through `114` add the current HID-side closure beyond that baseline. The CRTC retire/vsync sysfs probes repeated the one-time-retire / dead-VSYNC shape; corrected active-CRTC plane-only and plane-property probes again ruled out no-modeset and `XR24`/`AR24` format/modifier constraints; the stock-like pre-null and AB24 paths are accepted but insufficient; the DT pathfinder found the RM timing and refresh-switch command nodes; HID hex reads preserved the DFPS arrays and exact 120 Hz command (`15010040000002fe00150100000000023701`); sending that command after the accepted AB24/pre-null commit succeeds through command DMA but does not advance frames; and function tracing remains unavailable on this stock user build. `095` closed connector `autorefresh=1` / self-refresh as sufficient. `096` then set CRTC `idle_pc_state=2` (`idle_pc_disable`) on the same AB24/pre-null/120 Hz liveness anchor: CRTC prop `179` was present, readback latched the disable enum, and both TEST_ONLY and real atomic requests returned `0`, but `num_bl_frames`, VSYNC/fps, frame-done, signal-frame, retire trace movement, and DSI ISR hits still stayed absent. `097` reran that anchor while the target child sampled core state from the same DRM fd; child 0/3/10 second samples and foreground p3/p15 samples all showed connector `62`, CRTC `164`, plane `86`, `ACTIVE=1`, `fb=256`, and full-screen geometry still latched. `098` through `102` then closed the all-plane builder and format/modifier loose ends, including the max-property accounting fix, zero/absent hidden DEMURA/SPR CRTC blobs, empty `/expose-persist/display`, and linear-only primary-plane modifiers. `103`/`104` proved the stock-SDM-style all-plane pre-null can unset all 12 planes before the target commit, and `105` proved the accepted target framebuffer remains latched at 0/3/15 seconds when the committing process holds the same DRM fd open. `106` inventoried the live op-`0x4e` surface on Clear, and `107` proved a standalone CRTC `SDE_DEMURA_BACKLIGHT_V1=16383` write is rejected at atomic `TEST_ONLY`. `108` through `114` then closed the reset family: individual reset writes are rejected, all-reset-in-null fails because boot-plane is invalid, the no-boot-plane subset accepts but does not start frames, and the exact stock-mapped reset pair plus stock fences accepts and signals but still leaves `VSYNC=0`, frame count zero, `num_bl_frames=0`, no bounded `framedone`, and RM `CTRL_ENGINE = OFF` / `VIDEO_ENGINE = OFF`. The blocker is now cleaner: the active DRM latch survives and unused-plane pruning is accepted, but no reset/property/fence variant has turned that accepted latch into scanout. Treat autorefresh, plain idle-PC disable, same-fd child-core observation, all-plane null pruning, foreground fd lifetime, panel-feature inventory, standalone demura-backlight, reset-in-null, and stock fence waits as closed; move the next Clear or Silver run to a named stock SDM display-power, refresh, panel-feature, frame-event, or video-engine side effect.

Silver adds the same closure on the Linux lane: `056` confirms `power_mode` is absent on connector `62`, stock Android `058` shows SDM/HWC actually running the built-in panel at 60 Hz with split `RGBA_8888_UBWC` GPU target pipes, `059` shows that forcing this Android-active 60 Hz RM mode still accepts and latches without advancing `num_bl_frames`, and `061` shows every advertised target mode across the tested linear primary-plane formats passes atomic `TEST_ONLY`. Clear `068` reproduces the 60 Hz closure on the HID lane, while Clear `069` and `070` close SDM-style `autorefresh=1` and `avr_step_state=1`; Silver `062` repeats AVR on Linux, Silver `063` closes connector+CRTC full-screen SDE ROI, Silver `064` and Clear `071`/`072` map private properties, Clear `073` closes a nonzero `dyn_transfer_time` latch, Silver `065` closes the source-of-truth transfer-time blob with `mdp_transfer_time_us=0` across the RM mode set, Clear `074` closes read-only EPT/debugfs inventory, Clear `076`/Silver `068` open static SDE trace events, Clear `077`/Silver `067` close source-backed `frame_data`, Clear `079` closes the plain recovered private early-EPT ioctl attempt, Clear `080`/Silver `070` close "does kickoff and vblank happen?" as the blocker, Silver `071` closes "can stage0 root read CRTC retire/vsync event files?" as a partial yes with a nonzero retire timestamp but dead VSYNC/fps counters, Silver `072` closes the simple stock NullCommit mimic, Silver `074` closes corrected stock fence waits, Silver `075` closes `DEMURA_PANEL_ID` blob cloning as a sufficient panel-feature path, Silver `076` closes plain idle-PC disable, Silver `078` closes same-fd child-core observation, and Silver `080` closes downstream MSM/SDE event registration as sufficient by itself. The next payload should be stock/source-informed: name one missing SDM panel-feature, display-power, refresh, frame-event, or video-engine side effect, then correlate that side effect with `core_irq`, CRTC retire/vsync files, event drains, and RM frame counters. Avoid another generic KMS property write or event-registration rerun unless static source or trace evidence names it.

Stock config does not enable VT, framebuffer console, or DRM fbdev emulation. The fbcon/VT kernel config breaks the stock display-module KMI. D3 should therefore treat fbcon as parked unless a later ABI-preserving config is found.

The leading substrate is still `/dev/dri/card0`, but the next work is below generic KMS, below generic DCS delivery, and below generic SGM rail-open state. The current question is why the corrected RM69260 video-mode path accepts the commit, powers the DSI engines, and still never increments the panel frame counter.

## Next Probe

Use Clear/macOS for attended same-boot HID-controlled temporary runs. Use silver/Linux for attached-phone orchestration, stock-artifact inventory, and parallel non-persistent display probes, with strict serial pinning. Build Nothing artifacts on Hetzner Builder 2 by default via `expose-builder-nothing-primary`; use Builder 3 via `expose-builder-nothing-secondary` for parallel Nothing jobs or when Builder 2 is busy, and copy artifacts back to the attached-phone host for the run.

1. Keep fbcon/VT disabled, preserve the stock-compatible KMI, and keep passing `msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:` through the stage0 module loader.
2. Do not rerun connector-33/5120x2560, legacy `SETCRTC`, old active-plane-only, VTD/R6130 connector-property probes, selector-link probes, long RM69260 observe-only probes, blocking/nonblocking real-commit variants, clean pre-disable/off-on variants, AB24/XR24 framebuffer-format variants, connector `power_mode`/`DPMS`/`LP`/`autorefresh`/`avr_step_state`/`dyn_transfer_time`/`bpp_mode`/`bl_scale` variants on corrected RM connector `62`, `jitter_config`/pointer-`transfer_time`/`dyn_bit_clk` variants without a current live property contradiction, direct QDCM hex/XML-as-DRM-blob writes without a color-manager-generated PPFeature payload, displayconfig/HBM/backlight-calibration shortcuts without a kernel-facing side effect, SF scheduler/HW-vsync/app-vsync mimics, broad DSPP/LTM/color/histogram/SPR/DEMURA/RC blobs without a concrete stock payload, plain CRTC `idle_pc_state=disable`, same-fd child-core observation, all-plane null-prune variants, foreground same-fd lifetime checks, Silver connector `mode_properties` blob dumping, full-screen connector+CRTC `sde_drm_roi_v1`, 60 Hz/mode-refresh probes, stock-like pre-null/AB24 commits, or exact 120 Hz refresh-command sends as another plain KMS selection test.
3. Build/run the next corrected stock-KMI no-handoff payload with bounded live output. On Silver, use ACM when the phone exposes it and auto-Android pmsg fallback when UDC stays absent; on Clear, use HID/pmsg. Make the next payload source/stock-informed: compare stock Android/SDM logs or static `libsdedrm`/`libsdmdal`/`msm_drm.ko` paths, name one missing panel-feature, display-power, refresh, frame-event, or video-engine side effect, and test that side effect while draining MSM/SDE events, `core_irq`, CRTC retire/vsync files, RM command-DMA counters, and SDE trace terms. The reset-in-null and stock-fence family is now closed through Clear `114`; do not build another reset mask unless source/static evidence names a different request shape. The leading static target is whatever stock SDM does after the accepted DRM latch but before video-engine/frame accounting, especially display-power/frame-event/panel-feature dispatch around `HWDeviceDRM::NullCommit`, `DRMAtomicReq`, and downstream MSM/SDE events. Op `0x64` is connector brightness, not the missing side effect.
4. Treat the bounded `061` kickoff snapshot, `sgm-sde-debugfs-full-hid-062` helper-held snapshot, `blocking-commit-hid-062` closure, `063`/`064` and Silver `054` pre-disable/off-on closure, Silver `055` AB24 closure, `065`/Silver `056` missing-`power_mode` closure, `066` rejected-`DPMS` closure, `067` accepted-`LP` closure, Silver `059` Android-active 60 Hz closure, Clear `068` 60 Hz closure, Clear `069` accepted-`autorefresh` closure, Clear `070` and Silver `062` accepted-`avr_step_state` closures, Silver `061` mode/format sweep, Silver `063` full-screen SDE ROI closure, Silver `064` plus Clear `071`/`072` private-property metadata, Clear `073` accepted nonzero `dyn_transfer_time` closure, Silver `065` `mode_properties`/`mdp_transfer_time_us=0` closure, Clear `074` read-only EPT/debugfs inventory, Clear `076`/Silver `068` static SDE trace visibility, Clear `077`/Silver `067` accepted source-shaped `frame_data` closure, Clear `079` successful-but-insufficient `MSM_EARLY_EPT` +80ms closure, Clear `080` SDE/DSI kickoff-through-vblank/fence evidence, Silver `071` CRTC retire/vsync sysfs evidence, Silver `072` pre-null closure, Silver `074` stock-fence closure, Silver `075` immutable `DEMURA_PANEL_ID` clone closure, Silver `076` accepted-but-insufficient CRTC `idle_pc_state=disable`, Silver `078` same-fd child-core DRM-latch observation, Clear `093` exact 120 Hz command closure, Clear `095` autorefresh/self-refresh negative, Clear `096` accepted-but-insufficient CRTC `idle_pc_state=disable`, Clear `097` same-fd child-core DRM-latch observation, Clear `102` linear `IN_FORMATS` closure, Clear `104`/`105` all-plane null-prune plus foreground-fd lifetime closure, Clear `106` panel-feature inventory, and Clear `107` standalone CRTC demura-backlight rejection as baselines: repeat the known-good RM69260 atomic commit only as a liveness anchor, keep full `reg_dump` out of routine payloads unless isolated, and use the next runs to isolate why the RM video engine remains off while DRM core state is latched, or why retire timestamp can appear while VSYNC/fps/frame accounting remains absent. Keep reading `actual_brightness` only as a compatibility marker if convenient; do not interpret zero as a hardware-brightness result.
5. Route the payload result summary over the live same-boot channel where possible, but do not depend on HID input reports after a full target commit; `-011`/`-012` showed HID can attach while no input reports return after commit.
6. Keep pmsg volume bounded enough that final result markers survive `logcat -L`; write larger property/blob dumps to a file only if the same-boot evidence path can retrieve them.
7. Re-attempt a terminal renderer only after a static proof is physically visible and survives long enough to support an input/evidence transition. If using Pink for this, repeat the `060c`-style installed-mode run under camera and with an evidence path that can prove whether the visible interval is the intended DRM buffer and how long it survives.

Updated Path B time budget: the KMS commit gate, command-delivery gate, Cesta-vote gate, SGM-bind gate, stock-observed SGM rail-open gate, and bounded SDE/DSI kickoff-observation gate are crossed or ruled insufficient on the corrected RM69260 panel. The remaining D3 budget should go to source-informed RM panel/video-kickoff diagnostics and one small controlled sequencing nudge at a time; defer the minimal text loop until a static proof is visible or the accepted scanout can be made visible by a named, repeatable panel sequence.

## Linux Host ACM Permissions

The build host has shown two ACM failure modes. In the earlier silver/Linux no-handoff run, the host enumerated the stage0 ACM gadget but did not allow user `ccheever` to open it. In the later child-lite KMS run, phone-side pmsg reported successful ACM bind and tty write, but the host never created `/dev/ttyACM*`; host kernel logs showed repeated USB descriptor/enumeration errors before stock Android re-enumerated.

The 2026-04-29 visibility-only run changed the operational state: `/dev/ttyACM0` enumerated as `Expose Stage0 Console`, opened successfully as user `ccheever`, and delivered live status text. Treat ACM permissions as fixed for the current Linux host session, but keep the rule installer documented for rebuilding the host or moving phones. Later Silver `079`/`080` did not expose ACM again, but their retained pmsg showed phone-side USB state (`udc=0`, `gadgets=0`, `usb_configfs result=busy`), not a host user/group permission failure. For Silver display diagnostics, keep auto-Android pmsg as the fallback evidence route whenever the stage0 UDC is absent.

Preferred one-time root fix:

```sh
sudo scripts/setup-expose-stage0-linux-usb-permissions.sh --install
```

Equivalent direct rule install:

```sh
printf '%s\n' 'SUBSYSTEM=="tty", KERNEL=="ttyACM[0-9]*", ENV{ID_VENDOR_ID}=="1d6b", ENV{ID_MODEL_ID}=="0104", ENV{ID_SERIAL_SHORT}=="expose-stage0-clear", GROUP="plugdev", MODE="0660", TAG+="uaccess", ENV{ID_MM_DEVICE_IGNORE}="1"' | sudo tee /etc/udev/rules.d/60-expose-stage0-acm.rules
sudo udevadm control --reload-rules
sudo udevadm trigger --subsystem-match=tty
```

Fallback generic fix:

```sh
sudo usermod -aG dialout ccheever
```

The group change requires a new login session before it affects `ssh` shells.

## Serial Discipline

The Linux build machine also has Pixel serial `58160DLCQ001ZL` attached. Every silver command must pin:

```text
ANDROID_SERIAL=00339362A000940
FASTBOOT_SERIAL=00339362A000940
adb -s 00339362A000940 ...
fastboot -s 00339362A000940 ...
```
