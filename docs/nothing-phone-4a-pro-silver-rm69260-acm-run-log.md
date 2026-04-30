# Nothing Phone (4a) Pro Silver RM69260 ACM Run Log

This records the Silver/Linux build-machine lane for LLP 0120 D3 display-up work. Silver serial is `00339362A000940`; all device-side runs must keep strict `adb -s` / `fastboot -s` pinning because Pixel is on the same host.

## Current Assessment

The RM69260 panel identity and generic KMS path are solved on Silver. The corrected target is connector `62`, encoder `61`, CRTC `164`, primary plane `86`, and mode `1260x2800x120vid`.

The remaining D3 blocker is panel visibility/backlight, not DRM tuple selection. Atomic `TEST_ONLY` and real nonblocking commits return `0`, DRM latches the framebuffer, DSI-1 enables, RM `CTRL_ENGINE`/`VIDEO_ENGINE` turn on, and Cesta votes are present in the corrected post-commit state. The panel still reports `actual_brightness=0` and `num_bl_frames=0`.

DCS brightness writes narrow the problem further. A packet-form `DSI-1/tx_cmd` write (`39 01 00 00 14 00 03 51 3f ff`) ended the live ACM stream before the payload could sample again. A raw `51 3f ff` write completed cleanly and changed `last_cmd_tx_sts` from `0x0` to `0x1`, but `actual_brightness` and `num_bl_frames` stayed `0` through the 6 second hold. The stock `/sys/panel_feature/lcm_debug` wrapper also accepted display-control and brightness writes, again changing `last_cmd_tx_sts` to `0x1` while leaving `actual_brightness=0` and `num_bl_frames=0`.

The most concrete lead is rail/binding state. The safe sysfs-backlight probe showed the AMOLED platform node exists but had no driver when the companion modules were absent. A full-regulator follow-up proved those modules can be loaded, but the same platform node still did not bind and the expected SGM/AW I2C child devices still did not exist.

The kmsg binding diagnostic captured the `qcom-amoled-regulator` failure directly: the driver reads `Unknown peripheral type 0x0` and rejects the DT node with `rc=-22`. That is useful but probably not the D3 blocker by itself, because stock Android logs show the same `qcom-amoled-regulator` failure while the panel still comes up.

The GENI/I2C follow-up reproduced the stock I2C bus creation in stage0. `msm_gpi` and `i2c_msm_geni` load, `i2c-0` appears, `0-0028` and `0-0035` exist under `/soc/qcom,qupv3_1_geni_se@ac0000/i2c@a80000`, and AW37004 binds. The next run identified the missing SGM dependency: adding `pinctrl-spmi-gpio.ko` makes `0-0035` bind to `sgm38120` and exposes its `regulator` directory.

Runs `040` through `045` must be interpreted carefully because the build source used for several of them did not include the stage0 module-option parser. In that old-native-init path, `msm_drm.ko dsi_display0=...rm69260...:` was treated as one literal filename, so `msm_drm` failed to load and `/dev/dri/card0` disappeared even though AW/SGM/ACM were healthy. Corrected run `046` restores the module-option parser and proves the full display-registration surface is back: `msm_drm` loads with the RM selector, `/dev/dri/card0` and RM debugfs appear, AW and SGM bind, and the primary display platform devices attach to their DRM/DSI drivers.

Corrected visible-frame run `047` removes the remaining Silver ambiguity. With fixed module options, `pinctrl-spmi-gpio.ko`, GENI/I2C, AW/SGM bound, and the DT vid-on plus raw brightness sequence, the RM KMS commit still passes and the panel remains dark: DSI-1 is `enabled`, RM `CTRL_ENGINE` and `VIDEO_ENGINE` are `ON`, Cesta votes are present, `brightness=16383`, and command-DMA reports success, but `actual_brightness=0` and `num_bl_frames=0`. Silver now matches the Clear conclusion: this is a downstream DSI/panel/backlight latch problem, not a KMS tuple, module-option, rail-bind, Cesta-vote, or command-delivery problem.

Tracefs discovery run `048` bounds one tempting diagnostic route: tracefs mounts, but the stock-KMI image only exposes the `nop` tracer and has no `set_ftrace_filter`, so function ftrace cannot observe `sde_crtc_commit_kickoff` or `dsi_panel_update_backlight` here. Regulator compare run `049` adds the next concrete clue. SGM38120 is bound before the commit and logs reset GPIO `720`, `chip_id 0xd9`, `probe`, `enable sys_en`, and LDO values. The RM KMS target still passes, DSI-1 enables, RM clocks and Cesta votes are present, and command-DMA succeeds. However, `regulator_summary` shows `SGM_L1M` through `SGM_L7M` with `use=0`, `open=0`, and `current=0mA` before the commit and at `s0`, `s5`, and `s25` after it. Stock Android immediately after return logs real `SGM_L*` regulator operations.

SGM force-enable run `050` closes that lead as sufficient cause. A small GPL helper module loaded after `sgm38120-regulator.ko` and before `msm_drm.ko`, looked up the display-relevant SGM regulators by name, and held `SGM_L4M`, `SGM_L7M`, `SGM_L2M`, `SGM_L3M`, and `SGM_L1M` enabled. `regulator_summary` then showed those rails at `use=1`, `open=1` before the commit and at the post-commit samples, while the same accepted RM KMS commit, DSI-1 enable, RM clocks, Cesta votes, and command-DMA success remained present. `num_bl_frames` still stayed `0`. Silver's active blocker is now below generic KMS and below missing SGM regulator opens: likely Qualcomm/SDE/DSI panel kickoff or latch state that stock init/userspace side effects still provide and stage0 does not.

SGM-held SDE/DSI debugfs run `052` makes that negative cleaner. With the helper-held rails still open, the RM target again accepted atomic `TEST_ONLY` and a real nonblocking commit, DSI-1 enabled, RM video clocks stayed on, Cesta votes were present, and bounded SDE/DSI register/debugfs windows were readable. The payload completed with `failures=0`, while `evtlog_dump` stayed `2`, `hw_fence_status` stayed `0`, `num_bl_frames` stayed `0` at all samples, command-DMA frame fields stayed `0000`, and the DSI controller register window did not move between `s0` and `s2`. Treat this as a downstream video-kickoff/latch problem, not a KMS candidate, SGM rail, or Cesta vote problem. The operator's later note that a rainbow was briefly visible means the next probe should preserve a longer visible hold and test one sequencing variable at a time rather than assuming scanout is impossible.

EPT/debugfs run `066`, source-backed `frame_data` run `067`, static SDE trace run `068`, trace-grep run `069`, widened SDE/DSI trace run `070`, and CRTC event-sysfs run `071` move the active Silver blocker below another layer of SDE plumbing. `066` proved the live ACM path is healthy on the Linux host, and that the accepted RM commit brings up RM `CTRL_ENGINE`/`VIDEO_ENGINE`, Cesta `dsi0` votes, and command-DMA line counters while `disable_early_EPT_handling=0`, `num_bl_frames=0`, and retire/EPT debugfs files remain absent. `067` then submitted the vendor-shaped CRTC `frame_data` struct recovered from `msm_drm.ko` disassembly, `{count=1, fb_ids[0]=fb_id, fb_ids[1]=0, fb_ids[2]=0}`; both `TEST_ONLY` and the real commit accepted it, but frame/retire state still did not advance. `068` proved `/sys/kernel/tracing/events/sde` is populated and already emits `sde_evtlog`/perf events during the known-good commit. `069` and `070` then found the real downstream path: `sde_crtc_commit_kickoff`, `_sde_encoder_kickoff_phys`, `dsi_kickoff_msg_tx`, `dsi_ctrl_hw_cmn_kickoff_command`, command-DMA wait/ISR cleanup, `sde_encoder_vblank_callback`, `sde_encoder_phys_vid_vblank_irq`, `sde_crtc_frame_event_work`, `sde_fence_signal`, and `sde_encoder_complete_commit` all occur. `071` adds the sharper root-only CRTC sysfs fact: `retire_frame_event` becomes nonzero after the commit, but `VSYNC`, `measured_fps`, `frame_count`, `num_bl_frames`, and command-DMA frame fields still stay zero. The next useful Silver work is source/stock-Android comparison of the SDE CRTC event path, not another plain KMS property or framebuffer variant.

Runs `072`, `074`, and `075` close three stock-SDM mimic leads. `072` proved a stock-like connector/CRTC pre-null modeset is accepted before the framebuffer commit but still does not produce sustained VSYNC/fps/frame accounting. `074` corrected the userspace fence storage type, requested connector `RETIRE_FENCE` and CRTC `OUT_FENCE_PTR` around both the pre-null and framebuffer commits, and observed signaled fds, but the same `num_bl_frames=0`, dead measured FPS, and absent exact framedone/retire/vsync trace terms persisted. `075` found the connector `DEMURA_PANEL_ID` blob and cloned its bytes, but the property is immutable and including the clone in the null modeset made atomic `TEST_ONLY` fail with `EINVAL`; no framebuffer commit ran. `076` and `078` close the Silver idle-PC and same-fd child-core ambiguity: CRTC `idle_pc_state=2` is accepted and keeps RM `CTRL_ENGINE`/`VIDEO_ENGINE` on, and same-fd child samples prove the framebuffer/plane/core latch persists while frame accounting remains dead. `080` then crossed the vendor MSM/SDE event bridge: the payload registered the downstream CRTC/connector events, observed power/backlight notifications around the null and framebuffer commits, and still ended with a latched DRM state plus dead sustained VSYNC/fps/frame accounting. The user's later note that Silver may have briefly shown a rainbow after the Nothing logo disappeared is a real timing clue, but still weak evidence: record it as transient attended possible scanout, not stable D3. The next useful work is stock Android/SDM comparison and a named MSM display side effect, not another KMS tuple, property variant, or event-registration rerun.

The 2026-04-30 stock-KMI/no-handoff ACM batch gives a cleaner long-duration split. Linux host ACM permissions were fixed via the Expose stage0 udev rule, and Silver now produces live no-handoff ACM output on the Linux build machine without sudo. The corrected foreground atomic repaint path is stable for long holds: run `122b` completed `target-foreground-hold` with `ok=14370`, `failed=0`, `errno=0`, `payload_done failures=0`, and `stage0_payload_exit status=0`. Throughout the hold, DSI stayed connected/enabled, RM `CTRL_ENGINE`/`VIDEO_ENGINE` stayed on, Cesta kept the `dsi0` vote, and CRTC measured-FPS samples continued to report frame counts, while `actual_brightness=0`, `num_bl_frames=0`, and `VSYNC=0` stayed unchanged. This makes the user's transient rainbow report more likely to be a panel emission/backlight latch or vendor side effect than a userspace renderer lifetime issue.

The same batch also bounds DCS brightness. Packet-form DCS pulse run `123` repeatedly wrote `39010000140003513fff` successfully while the foreground repaint loop continued, including at hold tick `6240` with `last_cmd_tx_sts:0x1`, RM engines on, Cesta vote present, and `ok=6210` / `failed=0`. It still left `actual_brightness=0` and `num_bl_frames=0`. After tick `6340`, the phone disappeared from ACM, adb, and fastboot; the host runner timed out with `result=unknown`, and Silver remained invisible on USB. Treat `123` as a useful packet-DCS instability result, not as a clean display success. The raw-DCS pulse artifact `bootimg-d1b-stockkmi-drm-rm69260-repaint-raw-dcs-pulse-acm-nohandoff-124-silver` is built and staged on the Linux host, but it must wait until Silver is physically recovered or re-enumerates.

## Runs

### 027: RM69260 Observe-Wait

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-observe-wait-acm-027-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T135536Z-bootimg-d1b-stockkmi-drm-rm69260-observe-wait-acm-027-silver-manual`
- `boot.img` SHA-256: `73ea14e3cfddf5a32acd73a2fbbbe8268a7e601821f8163bff5765958697eb56`
- Result: `fastboot_boot_status=0`, `linux_acm_monitor_status=0`, `result_status=0`; Android returned.
- Evidence: `/dev/dri/card0` appeared after the longer wait. Atomic `TEST_ONLY` and real nonblocking commit returned `0`; DSI-1 stayed enabled through `s75`; RM `CTRL_ENGINE=ON`, `VIDEO_ENGINE=ON`; DRM latched `fb=71` on plane `86`.
- Blocker: `actual_brightness=0` throughout.

### 028: Connector Brightness

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-brightness-acm-028-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T141639Z-bootimg-d1b-stockkmi-drm-rm69260-brightness-acm-028-silver-manual`
- `boot.img` SHA-256: `5ea75d907345d96c535342652b7dd274735bee94a1f9c9c5acc68519d8a09761`
- Result: `fastboot_boot_status=0`, `linux_acm_monitor_status=0`, `result_status=0`; Android returned.
- Evidence: connector property `brightness` exists as property `78`. Atomic `TEST_ONLY` and real commit with `brightness=16383` both returned `0`; backlight `brightness` latched to `16383`.
- Blocker: `actual_brightness=0` after the accepted brightness commit.

### 029: Post-Commit Discovery Attempt

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-postcommit-discovery-acm-029-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T144015Z-bootimg-d1b-stockkmi-drm-rm69260-postcommit-discovery-acm-029-silver-manual`
- `boot.img` SHA-256: `7373f862385f5acc717c308d6b6a38506d8e06e36c094c3a3b241f5e95e7b063`
- Result: `fastboot_boot_status=0`, `linux_acm_monitor_status=0`, `result_status=0`; Android returned.
- Limitation: the payload used `hold=180`, but `drm-target-smoke` caps hold at `120`; the target command failed before creating `/tmp/expose-control/drm-target.txt`, so discovery ran pre-commit.
- Useful inventory: DSI-1 exposes `tx_cmd`, `rx_cmd`, `num_bl_frames`, `output_bpc`, and `vrr_range`; RM panel debugfs exposes `dsi-ctrl-0`, `dump_info`, `parser`, `cmd_sched_params`, `clk_gating_config`, ULPS controls, and DSI PHY controls. DT says `bl_ctrl_dcs`, min `10`, max `16383`.

### 030: Corrected Post-Commit Discovery

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-postcommit-discovery-acm-030-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T145217Z-bootimg-d1b-stockkmi-drm-rm69260-postcommit-discovery-acm-030-silver-manual`
- `boot.img` SHA-256: `410e3cb73087fc95abecf65ddba0270d7364ce4089ee64f36224c2a6712e3572`
- Replacement kernel SHA-256: `b0ddaa9fc3e97f6e5b992ec53d9b732ba1cf87d979867d2edcbf084ff6c6c1fa`
- Result: `fastboot_boot_status=0`, `linux_acm_monitor_status=0`, `result_status=0`; stage0 payload completed with `lines=67 failures=0`; Android returned to slot `_a`.
- Evidence: target commit returned `0`; DSI-1 became `enabled`; backlight `brightness=16383`; RM `CTRL_ENGINE=ON`, `VIDEO_ENGINE=ON`, `COMMAND_ENGINE=OFF`; RM dump identifies `rm69260 amoled vid mode dsi boe panel with DSC`; Cesta reports `client1:dsi0 en:1`, `vote_state:1`, `aoss_cp_level:4`, core/bandwidth votes present; DRM core state latches connector `62`, CRTC `164`, plane `86`, `fb=71`, box `0,0,1260,2800`.
- Blocker: `actual_brightness=0`, `num_bl_frames=0`, `output_bpc Maximum: 0`, and `vrr_range Min: 0 Max: 0`.

### 031: Packet-Form DCS Brightness

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-dcs-brightness-acm-031-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T150524Z-bootimg-d1b-stockkmi-drm-rm69260-dcs-brightness-acm-031-silver-manual`
- `boot.img` SHA-256: `cb60dc3ff583a6787f05e9f2caa8e7cd0de03e4dc159f0eec4aa6133804577d6`
- Replacement kernel SHA-256: `367003ec6cec4a7a4bebb07ab5591f749922eb3c1e396deb4a5717b3859f27ee`
- Result: `fastboot_boot_status=0`, `linux_acm_monitor_status=0`, `result_status=0`; Android returned to slot `_a`.
- Evidence: the known-good RM69260 atomic target still passed (`TEST_ONLY` and real nonblocking commit returned `0`), DSI-1 became `enabled`, backlight `brightness=16383`, DRM latched `fb=71`, and RM state showed `CTRL_ENGINE=ON`, `VIDEO_ENGINE=ON`.
- DCS/sysfs behavior: `rx_cmd` writes for `01 0a` and `02 52` failed with `errno=22`; post-commit sysfs `brightness=16383` also failed with `errno=22` because the connector brightness path had already latched brightness. The packet-form `tx_cmd` write logged success for `39010000140003513fff`, then the ACM stream ended at the following `sleep_begin`.
- Post-Android note: the phone returned cleanly. Android logcat created a minidump record for the prior abnormal stage0 path, but the specific `qti-testscripts` SIGABRT in logcat is a stock init/SELinux issue and not the stage0 payload failure. The packet-form DCS write remains suspicious because it was the last live payload line.

### 032: Raw DCS Brightness

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-raw-dcs-brightness-acm-032-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T151950Z-bootimg-d1b-stockkmi-drm-rm69260-raw-dcs-brightness-acm-032-silver-manual`
- `boot.img` SHA-256: `c1ff24e6dac60af1ac1e28be65cc86d363c6a380a382cd65eb800d5278001897`
- Replacement kernel SHA-256: `02f95143a4d6fc8e3b71008902cd111d6e1371a8a2779ab23ce3dd79d362f488`
- Payload source SHA-256: `0ed8a12954cb4788b4adc3a58df2b8b48c6ead41890dfceb6f76a41433309596`
- Payload rc SHA-256: `2ba84c287578a8fba537c109db4353a59dd5a0983b56ab38c39a92201c18603d`
- Result: `fastboot_boot_status=0`, `linux_acm_monitor_status=0`, `result_status=0`; manual serial-pinned `fastboot reboot` was needed after the runner skipped its reboot step while Silver sat in fastboot; Android then returned to slot `_a`.
- Evidence: the known-good RM69260 atomic target passed again and completed with `lines=51 failures=0`; DSI-1 stayed `enabled`; Cesta still showed `client1:dsi0 en:1`, `vote_state:1`, `aoss_cp_level:4`, core vote `660000000`, and bandwidth vote `14200000000`.
- Raw DCS behavior: writing `513fff` to `DSI-1/tx_cmd` completed and changed `last_cmd_tx_sts` from `0x0` to `0x1`. Through `s1` and `s6`, `actual_brightness=0`, `num_bl_frames=0`, RM `CTRL_ENGINE=ON`, `VIDEO_ENGINE=ON`, `COMMAND_ENGINE=OFF`, and DRM core state stayed latched at connector `62`, CRTC `164`, plane `86`, `fb=71`.
- Post-Android note: Android returned normally; post-Android logcat reports `reboot not because of kernel panic` and `minidump region header is not set`.

### 033: LCM Debug DCS Brightness

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-lcm-debug-acm-033-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T153518Z-bootimg-d1b-stockkmi-drm-rm69260-lcm-debug-acm-033-silver-manual`
- `boot.img` SHA-256: `e3f6825c954d47f97ec57a405d6a5df8737908614d615b7a46323b6ad70c403f`
- Replacement kernel SHA-256: `5efcbd69bd7205b7574f9bae29334ec57a8424d0f019cab55248d1762677f609`
- Payload source SHA-256: `132e26be6f0ebf5ab0488918d2a32ca5e1fee820077fb7612125366a50fed867`
- Payload rc SHA-256: `15daa5bd74cd3c77e2f0d8b2b45087ceeb3954e3f8c2b2f92bbc45fd9bc37f87`
- Result: `fastboot_boot_status=0`, `linux_acm_monitor_status=0`, `result_status=0`; Android returned to slot `_a`.
- Evidence: the known-good RM69260 atomic target passed again (`TEST_ONLY` and real nonblocking commit returned `0`), DRM core state stayed latched at connector `62`, CRTC `164`, plane `86`, `fb=71`, DSI-1 stayed `enabled`, and RM state stayed `CTRL_ENGINE=ON`, `VIDEO_ENGINE=ON`, `COMMAND_ENGINE=OFF`.
- LCM debug behavior: `/sys/panel_feature/lcm_debug` accepted `w,0x02 0x53 0x2c` and `w,0x03 0x51 0x3f 0xff`. `last_cmd_tx_sts` became `0x1`, but `actual_brightness=0` and `num_bl_frames=0` through the `s6` sample.

### 034: Safe Regulator/Backlight

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-regulator-backlight-safe-acm-034-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T154736Z-bootimg-d1b-stockkmi-drm-rm69260-regulator-backlight-safe-acm-034-silver-manual`
- `boot.img` SHA-256: `d65db767d21ea28702aae7eae53f16878b70faa5caee51d9486dd3a3a73c4ad5`
- Replacement kernel SHA-256: `bed67778096de6fa8a08a35dec23d85d050dea33766493ecdeac949aeb6ba535`
- Payload source SHA-256: `132e26be6f0ebf5ab0488918d2a32ca5e1fee820077fb7612125366a50fed867`
- Payload rc SHA-256: `4b2b041b5a3d050c6d4787d07620b6052ab6caae138fdb790e75e08a95e146f6`
- Result: `fastboot_boot_status=0`, `linux_acm_monitor_status=0`, `result_status=0`; ACM `reboot` command was acknowledged and Android returned to slot `_a`.
- Evidence: the known-good RM69260 atomic target passed again (`TEST_ONLY` and real nonblocking commit returned `0`), DSI-1 stayed `enabled`, RM stayed `CTRL_ENGINE=ON`, `VIDEO_ENGINE=ON`, `COMMAND_ENGINE=OFF`, and DRM core state stayed latched at connector `62`, CRTC `164`, plane `86`, `fb=71`.
- Regulator/backlight behavior: `qcom-amoled-regulator`, `qti_amoled_ecm`, `sgm38120`, `aw37004`, `wl28681`, and `qti-fixed-regulator` modules were absent; `i2c` devices `0-0028` and `0-0035` were absent; the AMOLED platform node existed but had no driver symlink. Sysfs writes to `panel0-backlight/bl_power`, `brightness=8191`, and `brightness=16383` returned `errno=22`, though the `brightness` readback latched to `8191` and then `16383`. `actual_brightness=0` and `num_bl_frames=0` through `s6`.
- Limitation: two list-dir inventory commands used `256`, above `expose-tool`'s `128` entry cap, so the payload reported `failures=7`. The key stat/read/write evidence above was still captured; the RC was corrected for follow-up.

### 035: Full Regulator Module Closure

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-regulator-backlight-fullregs-acm-035-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T155525Z-bootimg-d1b-stockkmi-drm-rm69260-regulator-backlight-fullregs-acm-035-silver-manual`
- `boot.img` SHA-256: `bdd4d7df0b85da8a9e1482985f5b1234ee242b20baac86d9e9be8a789bb8239e`
- Replacement kernel SHA-256: `e4a704a5b0f9a4f30c60e950d0396d55a0f3f6e7abcc7eddbb9a6e23e9f1f354`
- Payload source SHA-256: `132e26be6f0ebf5ab0488918d2a32ca5e1fee820077fb7612125366a50fed867`
- Payload rc SHA-256: `b9ed5f3067719308600466671e51a8d55c33982edc8fc61acc2a3aef692eb768`
- Result: `fastboot_boot_status=0`, `linux_acm_monitor_status=0`, `result_status=0`; ACM `reboot` command was acknowledged and Android returned to slot `_a`.
- Module/binding evidence: `aw37004_regulator`, `sgm38120_regulator`, `wl28681_regulator`, `qti_fixed_regulator`, `qcom_amoled_regulator`, and `qti_amoled_ecm` were all loaded. The AMOLED platform node still existed without a `driver` symlink; `i2c_devices_pre` listed only `i2c-16`; `0-0028` and `0-0035` were still absent.
- Display/backlight evidence: the known-good RM69260 atomic target still passed (`TEST_ONLY` and real nonblocking commit returned `0`) and DRM stayed latched at connector `62`, CRTC `164`, plane `86`, `fb=71`. Sysfs `bl_power` and brightness writes still returned `errno=22`; brightness readback latched to `8191` then `16383`; `actual_brightness=0` and `num_bl_frames=0` through `s6`.
- Post-Android check: stock Android exposes platform drivers `qcom-amoled-regulator` and `qti_amoled_ecm`, and I2C drivers `aw37004`, `sgm38120`, and `wl28681`. The stage0 problem is therefore not missing module files; it is unresolved device binding or missing parent bus/device creation.

### 036: Regulator Binding Diagnostic

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-regulator-binddiag-fullregs-acm-036-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T160536Z-bootimg-d1b-stockkmi-drm-rm69260-regulator-binddiag-fullregs-acm-036-silver-manual`
- `boot.img` SHA-256: `d632fd26acd82a94a39661e02f9dfb1a08f13d7a869dd08138c0d89fe24b729f`
- Replacement kernel SHA-256: `11414e78355d749a61aceded41a2e225402a7ae7228b71b567468f76e247e12b`
- Payload source SHA-256: `132e26be6f0ebf5ab0488918d2a32ca5e1fee820077fb7612125366a50fed867`
- Payload rc SHA-256: `155a22d5a042affc5ff46d546876de6953ce0c8d6a3c76491e1e90679205837d`
- Result: `fastboot_boot_status=0`, `linux_acm_monitor_status=0`, `result_status=0`; ACM `reboot` command was acknowledged and Android returned to slot `_a`.
- Driver evidence: `aw37004_regulator`, `sgm38120_regulator`, `wl28681_regulator`, `qti_fixed_regulator`, `qcom_amoled_regulator`, `qti_amoled_ecm`, `hwmon`, and `panel_event_notifier` were all loaded. I2C drivers `aw37004`, `sgm38120`, and `wl28681` were visible, but I2C devices still listed only `i2c-16`, whose name is `sde_dp_aux`.
- Binding evidence: the AMOLED platform node exists at `/sys/bus/platform/devices/c42d000.qcom,spmi:qcom,pmiv0108@7:qcom,amoled`, has no `driver` symlink, and reports `MODALIAS=of:Nqcom,amoledT(null)Cqcom,amoled-regulator`. Its `uevent` reports `OF_COMPATIBLE_0=qcom,amoled-regulator`, `OF_COMPATIBLE_N=1`, and `driver_override=(null)`.
- Manual bind result: `/sys/bus/platform/drivers/qcom-amoled-regulator/bind` with the exact device name failed with `errno=22`; the node still had no driver. A control bind to `/sys/bus/platform/drivers/qti_amoled_ecm/bind` failed with `errno=19`, which matches the fact that ECM is not the regulator node's compatible. I2C devices and regulator count did not change after the bind attempts.

### 037b: Regulator Kmsg Binding Diagnostic

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-regulator-kmsg-binddiag-fullregs-acm-037b-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T163327Z-bootimg-d1b-stockkmi-drm-rm69260-regulator-kmsg-binddiag-fullregs-acm-037b-silver-manual`
- `boot.img` SHA-256: `601ae8105521c2b6ce737c148c4084894f756319d591dbea57e9e18286d7a035`
- Replacement kernel SHA-256: `e8a930c00f7de43bbff4563e73cefa8ee7c478ab407d6e30311b65dc86a02bdb`
- Payload source SHA-256: `e67ae5371b194052fad1feaf1b430e18f170db31bd85a94b6d9d2fc95c22396d`
- Payload rc SHA-256: `57457473a5bba26f1c00f3da9cd5912ab902070a59cbc9f370223dfca0e0f481`
- Result: `fastboot_boot_status=0`, `linux_acm_monitor_status=0`, `result_status=0`; ACM `reboot` command was acknowledged and Android returned to slot `_a`.
- Kmsg evidence: `AMOLED: amoled_parse_dt: Unknown peripheral type 0x0`; `qcom-amoled-regulator ... Failed to parse DT params rc=-22`; and `qcom-amoled-regulator: probe ... failed with error -22`.
- OF evidence: the live node is `/soc/qcom,spmi@c42d000/qcom,pmiv0108@7/qcom,amoled`, has compatible hex `71636f6d2c616d6f6c65642d726567756c61746f7200` (`qcom,amoled-regulator\0`), status `ok`, and no parent `reg` file. The active stock DTBO index is `49`, whose overlay contains `qcom,pmiv0108@7/qcom,amoled` children `oledb@fa00`, `ab@f900`, and `ibb@f800`.
- Stock cross-check: stock Android also logs the same `qcom-amoled-regulator` parse failure, while it does create `0-0028` and `0-0035` I2C devices and probes `sgm38120 0-0035`/AW37004 before DRM panel bind. Treat `qcom-amoled-regulator` as a likely dead or non-critical stock DT node until the I2C rail path is reproduced.

### 038: GENI/I2C Rail Binding Diagnostic

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-i2cgeni-binddiag-fullregs-acm-038-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T170604Z-bootimg-d1b-stockkmi-drm-rm69260-i2cgeni-binddiag-fullregs-acm-038-silver-manual`
- `boot.img` SHA-256: `e808e8e888c08740b38896c9cc3ef4b95efe7894b31bc7d1e77d768b5db7bd96`
- Replacement kernel SHA-256: `882ff09ed471ab85507080757ef1c77aa1e7f80866dabf106301a3556a1bc89c`
- Payload source SHA-256: `39444b9048c3717d736730ce44b3e0d7f91d127b30445e96999422df84a18bdb`
- Payload rc SHA-256: `451289cf756e4b553992a56c1834fa1c816d99b675326b697512beb189fdeb90`
- Result: `fastboot_boot_rc=0`, `monitor_rc=0`; the host monitor opened `/dev/ttyACM0` as `ccheever`, captured `85224` bytes, accepted `status` and `reboot`, and Android returned (`android_seen=1`, `fastboot_after=0`).
- Build note: Builder 3's unpacked stock module directory was missing `msm_gpi.ko` and `i2c-msm-geni.ko`; I copied the matching stock artifacts from `build-machine` before building this image.
- GENI/I2C evidence: `msm_gpi`, `i2c_msm_geni`, `aw37004_regulator`, `sgm38120_regulator`, `wl28681_regulator`, `qti_fixed_regulator`, `qcom_amoled_regulator`, `qti_amoled_ecm`, `hwmon`, and `panel_event_notifier` loaded. `gpi_dma a00000.qcom,gpi-dma` and `800000.qcom,gpi-dma` appeared in kmsg, and `i2c_devices_pre` listed `i2c-0`, `0-0028`, and `0-0035`.
- AW37004 evidence: `0-0028` exists, has driver link `../../../../../../../bus/i2c/drivers/aw37004`, and its `uevent` reports `DRIVER=aw37004`, `OF_FULLNAME=/soc/qcom,qupv3_1_geni_se@ac0000/i2c@a80000/aw37004@28`, and compatible `awinic,aw37004`. Kmsg logged `aw37004 ET_LDO0 value is 0x64`, `ET_LDO1 value is 0x64`, `ET_LDO2 value is 0x80`, and `ET_LDO3 value is 0x80`.
- SGM38120 blocker: `0-0035` exists, has name `sgm38120`, modalias `of:Nsgm38120T(null)Csunshine,sgm38120`, and `OF_FULLNAME=/soc/qcom,qupv3_1_geni_se@ac0000/i2c@a80000/sgm38120@35`; however `/sys/bus/i2c/devices/0-0035/driver` is absent before and after manual bind. Writing `0-0035` to `/sys/bus/i2c/drivers/sgm38120/bind` failed with `errno=11`; no `SGM_` regulators appeared in regulator debugfs. This is now the first D3 rail issue to solve.
- Payload status: `/expose-rc` reported `lines=71 failures=7`. The useful failures are the expected bind diagnostics: AW bind returns `errno=16` because it is already bound, while SGM bind returns `errno=11`. Other failures were debugfs already mounted (`errno=16`) or protected module `uevent` reads (`errno=13`).

### 039: SGM38120 Probe Diagnostic With PMIC GPIO

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-sgm38120-probediag-fullregs-acm-039-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T172432Z-bootimg-d1b-stockkmi-drm-rm69260-sgm38120-probediag-fullregs-acm-039-silver-manual`
- `boot.img` SHA-256: `d963c47e03817e51d889a6954549c94b464c17769ec2cae3d9aed53130699a24`
- Replacement kernel SHA-256: `114f8c030d9e72f74a99dce983a91418af2d69bbf44116b7d73d96baccbe69f4`
- Payload source SHA-256: `39444b9048c3717d736730ce44b3e0d7f91d127b30445e96999422df84a18bdb`
- Payload rc SHA-256: `a3df8574b29a9a6f65cc8afc6fa863052b19a606ff5d481912f87eb497e6d067`
- Result: `fastboot_boot_rc=0`, `monitor_rc=0`; Android returned (`android_seen=1`, `fastboot_after=0`). ACM captured `9427` bytes before the broad debugfs portion of this first SGM probe hung; the payload was later killed by the stage0 timeout. The RC has since been trimmed to avoid the broad debugfs scan.
- Key dependency result: adding `pinctrl-spmi-gpio.ko` changed SGM from unbound to bound. `/sys/module/pinctrl_spmi_gpio` existed, `/sys/bus/i2c/devices/0-0035/driver` linked to `../../../../../../../bus/i2c/drivers/sgm38120`, and the `uevent` reported `DRIVER=sgm38120`.
- SGM node evidence: `0-0035` kept the expected compatible `sunshine,sgm38120`, `OF_FULLNAME=/soc/qcom,qupv3_1_geni_se@ac0000/i2c@a80000/sgm38120@35`, and gained a `regulator` directory. Its supplier links include `platform:c42d000.qcom,spmi:qcom,pm8550vs@3:pinctrl@8800` and `platform:f000000.pinctrl`.
- DT evidence: `reset-gpios` was `000003ae0000000500000001`; the OF node also has `irq-gpios`, `regulators`, `vin12`, `vin34`, `vin5`, `vin6`, and `vin7`.

### 045: Display Registration Diagnostic, Old Native Init

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-display-registration-diag-acm-045-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T190810Z-bootimg-d1b-stockkmi-drm-rm69260-display-registration-diag-acm-045-silver-manual-fastbootdev`
- `boot.img` SHA-256: `334ce42d24685226ada8e65444a39d1eed153cab0ca62309a39cb623bc2e41ba`
- Payload tool SHA-256: `c9e22834571ebe31282c6e56e95be87402f8e9065b3fadd41d8ed3c24a7ea68f`
- Payload RC SHA-256: `8162ed2577334f6f1ad7c92f8aa828b3850a5d8952cab1639b155cebb4d1a702`
- Result: `fastboot_boot_rc=0`, `monitor_rc=0`, `android_seen=1`, `fastboot_after=0`; ACM opened `/dev/ttyACM0` as the unprivileged build-machine user.
- Useful evidence: the Linux ACM path was fixed, and the rail side was healthy. `drm_display_helper`, `pinctrl_spmi_gpio`, `msm_gpi`, `i2c_msm_geni`, AW37004, and SGM38120 modules were present; `0-0028` linked to `aw37004`; `0-0035` linked to `sgm38120`; the primary MDSS/DSI platform devices existed.
- Limitation: this artifact was built from an older native init without module-option parsing. The expanded module list ended with `msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`, but stage0 tried to open that whole string as a module path. `msm_drm` therefore did not load, `/dev/dri/card0` never appeared, and the MDSS/DSI platform devices had no driver symlink. Treat this as an ACM/rail proof only, not a display-registration negative.

### 046: Display Registration Diagnostic, Corrected Native Init

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-display-registration-diag-acm-046-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T192143Z-bootimg-d1b-stockkmi-drm-rm69260-display-registration-diag-acm-046-silver-manual-adbbootloader`
- `boot.img` SHA-256: `f3bb3dd507aef05e80a14ff6b8542e15bba90c65b128571e3fed8692e94cfbdd`
- Replacement kernel SHA-256: `fc870cd8dce7c31c39eeef15d4d7821a4ddc1c67cd46f2288ce2bcfeea43633c`
- Native init SHA-256: `7c536f5b8a9e984222db8e5df409960f3f70901bc968e4b0762de58a949b1c60`
- Payload tool SHA-256: `bebc75fbdddd775900e80103fb9fc825596397c08dea62f82247c861c13e87c7`
- Payload RC SHA-256: `8162ed2577334f6f1ad7c92f8aa828b3850a5d8952cab1639b155cebb4d1a702`
- Result: `fastboot_boot_rc=0`, `monitor_rc=0`, `android_seen=1`, `fastboot_after=0`; ACM captured `257734` bytes, acknowledged same-boot status/reboot, and Android returned.
- Corrected-init evidence: `/proc/cmdline` carried `msm_drm.dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`, and `/sys/module/msm_drm/parameters/dsi_display0` read back the RM selector. `stage0_module_load_done` completed for the 177-entry expanded module set, with no repeated `msm_drm` open failure.
- Display registration evidence: `/dev/dri/card0`, `/sys/class/drm/card0`, `/sys/class/drm/card0-DSI-1`, `/sys/kernel/debug/dri/0`, and `/sys/kernel/debug/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe` all existed. Kmsg recorded DSI PHY 0/1 probes, DSI controller 0/1 probes, `LCM name = qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`, and successful display-panel bind.
- Rail/platform evidence: AW37004 and SGM38120 were both bound (`DRIVER=aw37004`, `DRIVER=sgm38120`), `ae00000.qcom,mdss_mdp` linked to `msm_drm`, and `soc:qcom,dsi-display-primary` linked to `msm-dsi-display`.
- Interpretation: the Silver display-registration surface is valid again under corrected native init. The next run should retest the visible-frame/brightness payload with this source lineage and the same rail/pinctrl closure.

### 047: I2C/GENI Rails Vid-On, Corrected Native Init

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-i2cgeni-rails-vid-on-fixedinit-acm-047-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T194204Z-bootimg-d1b-stockkmi-drm-rm69260-i2cgeni-rails-vid-on-fixedinit-acm-047-silver-manual-adbbootloader3`
- `boot.img` SHA-256: `aab4d7ef7fe1826a75365078f84f1f0ee466252dddeb784a15a260508c1abe64`
- Replacement kernel SHA-256: `3fd87b72a46a4e09aaa3fa2db35f1cf58fd37548e7f6c500f7c655717b9f7a48`
- Native init SHA-256: `8a1f668aaa9f48eb224408200211e09b9b4692d3149a46743ba4a761508275ac`
- Payload tool SHA-256: `bebc75fbdddd775900e80103fb9fc825596397c08dea62f82247c861c13e87c7`
- Payload RC SHA-256: `5e45c59b0f5f75aea27f55af64c8093717816e698cfa9c1e6926abb966173d98`
- Result: `fastboot_boot_rc=0`, `monitor_rc=0`, `android_seen=1`, `fastboot_after=0`; ACM captured `106095` bytes, acknowledged status and reboot, and Android returned.
- Rail evidence: `msm_gpi`, `i2c_msm_geni`, AW37004, and SGM38120 modules were present; `0-0028` and `0-0035` existed; AW and SGM both had driver links before and after manual bind attempts.
- KMS evidence: the corrected RM target passed atomic `TEST_ONLY` and real nonblocking commit on connector `62`, CRTC `164`, plane `86`, framebuffer `71`, with `ret=0 errno=0`. DSI-1 changed from `disabled` to `enabled`, RM state changed from all engines `OFF` to `CTRL_ENGINE=ON` and `VIDEO_ENGINE=ON`, byte clock `170035200`, pixel clock `226713600`, ESC clock `19200000`.
- Command/backlight evidence: DT sleep-out and display-on writes succeeded, raw `513fff` brightness succeeded, `last_cmd_tx_sts` changed to `0x1`, and command-DMA stats reported successful command lines/frames. Cesta `client1:dsi0 en:1`, `pwr_override:1`, `vote_state:1`, core clock `660000000`, and bandwidth `14200000000` were present.
- Blocker: `brightness=16383` latched, but `actual_brightness=0` and `num_bl_frames=0` stayed unchanged through `s6`.
- Interpretation: Silver now reproduces the Clear dark-panel blocker with corrected native init and bound AW/SGM rails. The next useful Silver probe is tracefs/ftrace or another focused DSI/panel/backlight latch diagnostic, not another KMS candidate or rail-bind variant.

### 048: Tracefs Discovery, Corrected Native Init

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-tracefs-discovery-fixedinit-acm-048-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T200320Z-bootimg-d1b-stockkmi-drm-rm69260-tracefs-discovery-fixedinit-acm-048-silver-manual-adbbootloader`
- `boot.img` SHA-256: `380fdd1c2dd9cc4a72f024a0ae0f9e76e1a6c898b372467a5f9e0277d24dec8a`
- Replacement kernel SHA-256: `980dfc2554d7b8d0543780bd3eaf2d2e0536561b0bd86ded7346aa6ad12ddb46`
- Native init SHA-256: `2013b1b3f096787ccf63644190330eb8038f9eacd58caab6f75a21a508d008b8`
- Payload tool SHA-256: `08a30adbd9213fa6ec1da97b60581b91c951739c75fba5a997ae903380e14747`
- Payload RC SHA-256: `ffa94de2de897a94693c9538a97f9e225d366cda76fae74b20c4b27a0bcecb28`
- Result: `fastboot_boot_rc=0`, `monitor_rc=0`, `android_seen=1`, `fastboot_after=0`; ACM captured `19594` bytes and Android returned.
- Tracefs evidence: `/sys/kernel/tracing` and `/sys/kernel/debug/tracing` mounted, but both exposed only `available_tracers=nop`; `current_tracer=nop`; and `set_ftrace_filter` was absent. Writes targeting `sde_crtc_commit_kickoff` and `dsi_panel_update_backlight` failed with `errno=2`.
- Display baseline: `/dev/dri/card0`, RM panel debugfs, and DSI-1 debugfs existed; before the commit DSI-1 was disabled, `num_bl_frames=0`, `brightness=6553`, and `actual_brightness=0`.
- Interpretation: stock function ftrace is unavailable on this image. Continue with black-box regulator/DSI debugfs probes instead of trying to make ftrace a dependency.

### 049: Regulator Compare, Corrected Native Init

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-regulator-compare-fixedinit-acm-049-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T202229Z-bootimg-d1b-stockkmi-drm-rm69260-regulator-compare-fixedinit-acm-049-silver-manual-fastboot`
- `boot.img` SHA-256: `851d8e58778cdab885e11f738ff071758f8a9a8adf5fff0ac9b17fe44c9907a6`
- Replacement kernel SHA-256: `837bb2b79af5b235a74ebc7c693244de87ce548b6d488489b5470971e3878e42`
- Native init SHA-256: `0f745516919ef481824d8217a1c5afd4f2f5aa4b5d3e4045c5205a30787ae653`
- Payload tool SHA-256: `08a30adbd9213fa6ec1da97b60581b91c951739c75fba5a997ae903380e14747`
- Payload RC SHA-256: `9a71e4dfe9664bfea56465b60935ef51003a8293c10c6962c858f22bbf391668`
- Result: `fastboot_boot_rc=0`, `monitor_rc=0`, `android_seen=1`; ACM captured `126392` bytes, acknowledged `status` and `reboot`, and Android returned. Analysis summary: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T202229Z-bootimg-d1b-stockkmi-drm-rm69260-regulator-compare-fixedinit-acm-049-silver-manual-fastboot/analysis-summary.txt`.
- KMS evidence: the corrected RM target again passed atomic `TEST_ONLY` and real nonblocking commit on connector `62`, CRTC `164`, plane `86`, framebuffer `71`, mode `1260x2800`, `XR24`, with `ret=0 errno=0`. DRM core latched `conn_crtc=164`, `active=1`, `fb=71`, and plane box `0,0,1260,2800`.
- Display power evidence: DSI-1 became `enabled`; RM `CTRL_ENGINE=ON`, `VIDEO_ENGINE=ON`, `BYTE_CLK=170035200`, `PIXEL_CLK=226713600`, and `ESC_CLK=19200000`; command-DMA reported successful command trigger/success lines. Cesta reported `client1:dsi0 en:1`, `pwr_override:1`, `vote_state:1`, `aoss_cp_level:4`, core clock `660000000`, and bandwidth `14200000000`.
- SGM evidence: `0-0035` was bound to `sgm38120` before the commit, with `DRIVER=sgm38120`, reset GPIO `720`, `chip_id 0xd9`, `sgm38120 probe`, `enable sys_en`, and LDO value logs. Writing `debug_en` reported `errno=22` but read back `1`, so debug logging was effectively on.
- New blocker evidence: `regulator_summary` showed `SGM_L1M` through `SGM_L7M` at `use=0`, `open=0`, and `current=0mA` before the commit and at `s0`, `s5`, and `s25`. `num_bl_frames` stayed `0`, while `brightness` stayed `16383`.
- Stock-Android contrast: after the stage0 reboot, Android logcat showed actual SGM regulator operations such as `SGM_L4M` voltage selections/enables and later `SGM_L7M`, `SGM_L2M`, `SGM_L3M`, and `SGM_L1M` enables. Interpretation: stage0 has the SGM chip probed but is not creating or triggering the same regulator consumers that stock Android uses to turn panel rails on.

### 050: SGM Force-Enable Helper, Corrected Native Init

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-sgm-force-fixedinit-acm-050-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T205111Z-bootimg-d1b-stockkmi-drm-rm69260-sgm-force-fixedinit-acm-050-silver-manual-adbbootloader`
- `boot.img` SHA-256: `60bfe8b8227c216680f6337fe0fa5f17d2c4e2dd4cae9c5a9dbf9362b96b6fab`
- Replacement kernel SHA-256: `0c422077e7cd0fc2c0938c1e584d813dc341aff3d959db126a16bc148801ebba`
- Native init SHA-256: `2330529a567bf08cf087415e8c5ad96a381f9e431fc91d2e6afe1aecb0f4ed19`
- Payload tool SHA-256: `32f0fdf530b960148d3aa74944b2a633583d1b5aa68106e86c10258c4937d0eb`
- Payload RC SHA-256: `629f6ac6ec711ff84908d08eeda22502ea08eebea5a6c1588fe1757eb151df4c`
- Result: `fastboot_boot_rc=0`, `monitor_rc=0`, `android_seen=1`; ACM opened `/dev/ttyACM0`, captured `60154` bytes, accepted the same-boot `reboot` command at tick `197`, and Android returned on slot `_a`.
- Helper/rail evidence: load order was `sgm38120-regulator.ko`, `expose_sgm_force_regulators.ko rails=SGM_L4M:SGM_L7M:SGM_L2M:SGM_L3M:SGM_L1M retry_count=50 retry_ms=200 set_voltage=0`, then `msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`. `/sys/module/expose_sgm_force_regulators` existed, SGM stayed bound to `0-0035`, and `regulator_summary` showed `SGM_L1M`, `SGM_L2M`, `SGM_L3M`, `SGM_L4M`, and `SGM_L7M` at `use=1`, `open=1` before the commit and at `s0`/`s8`; `SGM_L5M` and `SGM_L6M` stayed `0/0`.
- KMS/display evidence: the corrected RM target again passed atomic `TEST_ONLY` and real nonblocking commit with `ret=0 errno=0` on connector `62`, CRTC `164`, plane `86`, framebuffer `71`. DSI-1 changed from disabled to enabled; RM reported `CTRL_ENGINE=ON`, `VIDEO_ENGINE=ON`, byte clock `170035200`, pixel clock `226713600`, and ESC clock `19200000`; Cesta still reported `client1:dsi0 en:1`, `pwr_override:1`, `vote_state:1`, `aoss_cp_level:4`, core clock `660000000`, and bandwidth `14200000000`.
- Negative: `num_bl_frames` stayed `0` before the commit and at `s0`/`s8` despite helper-held rails, max brightness, active RM clocks, Cesta votes, and command-DMA success.
- Payload note: the recorded `/expose-rc` failure count came from multi-word kmsg grep needles for `Set enable` and `ldo en`; the source RC now uses single-token `SGM_L` and `ldo` needles. The main rail/KMS/frame evidence is unaffected.
- Interpretation: missing SGM regulator consumer opens were real in `049`, but forcing the display-relevant rails open is not sufficient to produce a visible frame. The next Silver probe should keep the helper-held rail state and capture tighter SDE/DSI debugfs around the accepted commit.

### 051: SGM-Held SDE/DSI Debugfs, First Read-Cap Attempt

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-sgm-sde-debugfs-fixedinit-acm-051-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T211120Z-bootimg-d1b-stockkmi-drm-rm69260-sgm-sde-debugfs-fixedinit-acm-051-silver-manual-adbbootloader`
- `boot.img` SHA-256: `9b0da145bb4852f2629d65eace0f649dfcaaa83ce0b18639c8c590836a240f42`
- Replacement kernel SHA-256: `6834fd43282e2496e6f27ea0f17f84c848a4f142a73a7406a234c5cb9f4e897f`
- Result: `fastboot_boot_rc=0`, `monitor_rc=0`, `android_seen=1`; ACM captured `55465` bytes and Android returned.
- Useful evidence: the SGM-held RM commit still passed atomic `TEST_ONLY` and real commit; DSI-1 enabled; RM video clocks, Cesta votes, command-DMA success, and helper-held SGM rails were still present; `num_bl_frames=0`.
- Limitation: this first SDE debugfs payload requested 4096-byte reads from several files, above `expose-tool`'s 2048-byte cap, so `/expose-rc` reported `failures=8`. Run `052` supersedes it with corrected read caps.

### 052: SGM-Held SDE/DSI Debugfs, Corrected Read Caps

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-sgm-sde-debugfs-fixedinit-acm-052-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T212049Z-bootimg-d1b-stockkmi-drm-rm69260-sgm-sde-debugfs-fixedinit-acm-052-silver-manual-adbbootloader`
- Analysis summary: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T212049Z-bootimg-d1b-stockkmi-drm-rm69260-sgm-sde-debugfs-fixedinit-acm-052-silver-manual-adbbootloader/analysis-summary.txt`
- `boot.img` SHA-256: `5af1fdbe5b90c2f15df636d07540b79de5110cf8d43a836fdbbb9f1c9f97be81`
- Replacement kernel SHA-256: `e1d6f95df73e1226b73c9267a7609d9cca67c9d235a1a85ec92e8ae0c298337b`
- Native init SHA-256: `cba801376fcd2d27c610dee33bda67ac6e9fe83d797e267776599dd18460c757`
- Payload tool SHA-256: `32f0fdf530b960148d3aa74944b2a633583d1b5aa68106e86c10258c4937d0eb`
- Payload RC SHA-256: `86055b11eb6a66fa33b8d913763cf9e6285cc21bfae7321c9ed5678586613bf4`
- Result: `fastboot_boot_rc=0`, `monitor_rc=0`, `android_seen=1`; ACM opened `/dev/ttyACM0`, captured `58062` bytes, acknowledged `status` at tick `1`, acknowledged `reboot` at tick `169`, and Android returned. `/expose-rc` completed with `lines=61 failures=0`.
- KMS/rail evidence: the helper-held SGM rail state remained active for `SGM_L4M`, `SGM_L7M`, `SGM_L2M`, `SGM_L3M`, and `SGM_L1M`. The corrected RM target accepted atomic `TEST_ONLY` and real nonblocking commit on connector `62`, CRTC `164`, primary plane `86`, framebuffer `71`, mode `1260x2800`, format `XR24`, with `ret=0 errno=0`.
- SDE/DSI evidence: DSI-1 enabled; RM `CTRL_ENGINE=ON` and `VIDEO_ENGINE=ON`; Cesta `client1:dsi0 en:1`, `pwr_override:1`, `vote_state:1`, `aoss_cp_level:4`, core clock `660000000`, and bandwidth `14200000000` were present. `rm_status` showed the expected allocated RM resources, while `dsi0_ctrl_reg`, `dsi0_phy_reg`, and `disp_cc_reg` were readable.
- Negative: `num_bl_frames=0` pre-commit and at `s0`/`s2`/`s14`; `evtlog_dump=2`; `hw_fence_status=0`; command-DMA frame fields stayed `0000`; Cesta SCC `frame_region`, `scc_hshake`, `fsm_st`, and `flush_miss_cnt` stayed `0`; the `dsi0_ctrl_reg` window was unchanged between `s0` and `s2`.
- Interpretation: this closes the broad debugfs inventory step with a clean negative. The blocker is downstream of atomic KMS acceptance, SGM rail opens, Cesta votes, RM clocks, and command-DMA success. The next useful Silver probe should test one video-kickoff sequencing variable and hold the proof pattern long enough to catch or reproduce the reported transient rainbow.

### 066: EPT/Debugfs Baseline, Live ACM

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-ept-debugfs-fixedinit-acm-066-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T012702Z-bootimg-d1b-stockkmi-drm-rm69260-ept-debugfs-fixedinit-acm-066-silver-manual-acm/`
- Analysis summary: `analysis-summary.txt` SHA-256 `593732932b7a573c8529f421382772b11e3d55f74c0200035d0c0ab8f7a5df32`
- `boot.img` SHA-256: `a4309048ab7b54a5ee97e2a9ce0ad59d4439a03ddb9c6d1e6cc9cd2b6174e060`
- Payload RC SHA-256: `adf940ca0722d189ccb17339a9dc03ad1e638209c2a46a2604dbcedf02f07b90`
- Result: ACM opened as `/dev/ttyACM0` without sudo, `status` and `reboot` both acked, serial capture SHA-256 `bf0d88040f561ecef400175ed5e0700918823527e5d8e96f34052ecb9b7e0a00`, and Android returned on slot `_a` with `sys.boot_completed=1`.
- Evidence: atomic `TEST_ONLY` and real nonblocking commit both returned `0` and latched connector `62`, CRTC `164`, plane `86`, `MODE_ID=63`, framebuffer `71`, and full-screen 1260x2800 geometry. RM `CTRL_ENGINE=ON` and `VIDEO_ENGINE=ON`, Cesta `dsi0` votes, and command-DMA line counters were live at `p0`/`p6`/`p20`.
- Negative: `num_bl_frames=0`, command-DMA frame fields `0000`, `disable_early_EPT_handling=0`, no `early_ept_timeout` or per-CRTC `retire_frame_event` files, and no bounded `kickoff`/`framedone`/`timeout` hits.
- Interpretation: the live ACM Silver path is now good enough for focused frame/retire diagnostics. The blocker is specifically frame progression after an accepted RM modeset.

### 067: Source-Backed CRTC Frame Data

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-frame-data-ept-fixedinit-acm-067-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T014203Z-bootimg-d1b-stockkmi-drm-rm69260-frame-data-ept-fixedinit-acm-067-silver-manual-acm/`
- Analysis summary: `analysis-summary.txt` SHA-256 `063e20b3079c62e152ef14c15e2b65155a4b0a852b64072fbca70275fc93ee45`
- `boot.img` SHA-256: `b11316107b18977bded720c04a3e3613bf6418190c0cb5b42836201fa6a778e7`
- Payload tool SHA-256: `4d231c4e86bc01a80eee40638a6c79a844236705c8e2de60d96227dbbc171a71`
- Payload RC SHA-256: `95b2a01180b61e833a4babdad3371228099f9102ef5525b4e2ffde7cad65b3e3`
- Result: ACM opened `/dev/ttyACM0`, `status` and `reboot` writes returned `ok`, `/expose-rc` completed with `lines=76 failures=0`, serial capture SHA-256 `5bb13a3704a8360d1b115386050211be0ce5da0dc9b77f3f627b73aa384aef83`, and Android returned on slot `_a` with `sys.boot_completed=1`.
- Evidence: CRTC `164` exposed `frame_data` property `189`; the payload submitted the source-derived 16-byte struct `{count=1, fb_ids[0]=71, fb_ids[1]=0, fb_ids[2]=0}` by userspace pointer. Atomic `TEST_ONLY | ALLOW_MODESET` returned `0`, then the real nonblocking commit returned `0`. The normal RM state latched with DSI-1 enabled, brightness `16383`, RM engines on, Cesta votes, and command-DMA line counters.
- Negative: `num_bl_frames=0` at `p0`/`p6`/`p20`, command-DMA frame fields `0000`, `disable_early_EPT_handling=0`, no retire/EPT debugfs files, and no bounded `kickoff`/`framedone`/`timeout` hits.
- Interpretation: CRTC `frame_data` is present, source-shaped, accepted, and not sufficient. Continue with static SDE trace events around the known-good commit before trying the recovered private early-EPT ioctl.

### 068: Static SDE Trace Events

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-sde-trace-events-fixedinit-acm-068-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T015843Z-bootimg-d1b-stockkmi-drm-rm69260-sde-trace-events-fixedinit-acm-068-silver-manual-acm/`
- Analysis summary: `analysis-summary.txt` SHA-256 `aa7d959d0488e16d8d62cb13d88f146645ec9c7fe7266c8e5fb7fa1f859bb818`
- `boot.img` SHA-256: `5b0176d56df8f3d2b81a10f8b45385ff6b68353f89a13ed15ed82159c1e74417`
- Payload tool SHA-256: `4d231c4e86bc01a80eee40638a6c79a844236705c8e2de60d96227dbbc171a71`
- Payload RC SHA-256: `a69d7ba9ebd2ecb649719e2cc5c838e753834f15905cf735cd7be4eafd0b4d50`
- Result: ACM opened `/dev/ttyACM0`, `status` and `reboot` both returned `ok`, `/expose-rc` completed with `lines=67 failures=0`, serial capture SHA-256 `ce8d8e96a47428000409be64852343d5190f09a05e1ef8a8a5b0b9526110447e`, and Android returned on slot `_a` with `sys.boot_completed=1`.
- Evidence: tracefs mounted and `/sys/kernel/tracing/events/sde` listed 15 events, including `sde_evtlog`, `sde_hw_fence_status`, `sde_perf_crtc_update`, and `sde_perf_uidle_status`. `trace_p0` reported `292/292` entries and `trace_p5` reported `321/321` entries; the emitted head contained `sde_evtlog` lines for `sde_cp_duplicate_state_info`, `sde_encoder_virt_atomic_check`, `sde_rm_reserve`, and `_sde_rm_print_rsvps`.
- KMS state: the same connector `62` / CRTC `164` / plane `86` / `1260x2800` / `XR24` target passed `TEST_ONLY | ALLOW_MODESET` and the real nonblocking commit, then latched `fb=71`, `MODE_ID=63`, DSI-1 enabled, RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`, Cesta `dsi0` votes, and command-DMA line counters.
- Negative: `num_bl_frames=0` at `p0`/`p5`, command-DMA frame fields stayed `0000`, Cesta `frame_region=0` / `scc_hshake=0`, and bounded kmsg found no `kickoff`, `framedone`, or `timeout` hits.
- Interpretation: static SDE trace events are useful on Silver, but the 2048-byte chunk read captures only the trace head. The next payload should grep the trace buffer for `sde_crtc`, `kickoff`, `frame`, `retire`, `flush`, `uidle`, `fence`, and `ept` before trying the recovered private early-EPT ioctl. The operator later reported a possible brief rainbow on Silver after the Nothing logo disappeared; record that as transient attended timing evidence, not stable scanout proof.

### 069: Targeted SDE Trace Grep

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-sde-trace-grep-fixedinit-acm-069-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T021813Z-bootimg-d1b-stockkmi-drm-rm69260-sde-trace-grep-fixedinit-acm-069-silver-manual-acm/`
- Analysis summary: `analysis-summary.txt` SHA-256 `1ee7cc2dd6bbfc2688361f12fed4ab4d8c6699e73d04b57121576b3daa8dd9c6`
- `boot.img` SHA-256: `2f2a4887ed1b953347a37d3472f083749624e146c1d68c1e94303bb2a43adac4`
- Payload tool SHA-256: `aab126f46b9dba5d987902862a5999f9fd9ea0d51b2bc4d4b255dc1fce6385d6`
- Payload RC SHA-256: `5085868d8c6c622064f4d86d4edb4552400780840c0c646bdee2cdf085c42bb1`
- Result: ACM opened `/dev/ttyACM0`, `status` and `reboot` both returned `ok`, `/expose-rc` completed with `lines=75 failures=0`, serial capture SHA-256 `dc2e9f2456a6d078f7e1393e10b3ff15a3d9ac850d3340a8a707878afedbbb50`, and Android returned on slot `_a` with `sys.boot_completed=1`.
- Evidence: trace grep scanned `51516` bytes / `333` lines. It found `sde_crtc_commit_kickoff`, `_sde_encoder_kickoff_phys`, `dsi_kickoff_msg_tx`, `dsi_ctrl_hw_cmn_kickoff_command`, `sde_crtc_frame_event_work`, and `sde_fence_signal`. It also found CRTC blend/ROI setup, trigger flush, uidle setup, and fence wait/signal lines.
- Negative: `trace_grep_retire` had `hits=0`; kmsg still had no `kickoff`, `framedone`, or `timeout`; `num_bl_frames=0` at `p0`/`p5`; command-DMA frame fields stayed `0000`; and Cesta `frame_region=0` / `scc_hshake=0`.
- Interpretation: the accepted RM commit is not stuck before kickoff. It reaches CRTC/encoder/DSI kickoff and frame-event/fence signaling, then fails to produce retire/framedone or panel frame-count progress. The next payload should widen trace greps around `dsi_`, `dsi_ctrl`, `sde_encoder`, `phys`, `frame_event`, `vblank`, `vsync`, `irq`, `wait`, `signal`, `error`, and `underrun` before trying the recovered private early-EPT ioctl.

### 070: Widened SDE/DSI Trace Grep

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-sde-trace-wide-fixedinit-acm-070-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T023350Z-bootimg-d1b-stockkmi-drm-rm69260-sde-trace-wide-fixedinit-acm-070-silver-manual-acm/`
- Analysis summary: `analysis-summary.txt` SHA-256 `252c1a0c60539ad3cb673d997cec9ace1263cf239ea22045ec0e88fdbda26ea6`
- `boot.img` SHA-256: `18eff6e4a213d9b0d8bfc42d16009bd4865635cca9f8606a8527d8c7ca2b031a`
- Replacement kernel SHA-256: `20a80cc97eeb155979d6f1a6dfa1e37f37d932565481aacf3529182fc1758f14`
- Payload tool SHA-256: `aab126f46b9dba5d987902862a5999f9fd9ea0d51b2bc4d4b255dc1fce6385d6`
- Payload RC SHA-256: `b2771755518d56b888dccea27690f7975d40b8fa6463bda8d436e74a1b9fd28f`
- Result: ACM opened `/dev/ttyACM0`, `status` and `reboot` both returned `ok`, `/expose-rc` completed with `lines=87 failures=0`, serial capture SHA-256 `ff2c4e06930b516f3c25d5b206197abb0af4e6b716487a4a7f32528917caa29f`, and Android returned on slot `_a` with `sys.boot_completed=1`.
- Evidence: the same RM tuple accepted `TEST_ONLY` and the real nonblocking commit, latching connector `62`, CRTC `164`, plane `86`, `MODE_ID=63`, framebuffer `71`, and full-screen `1260x2800`. Trace greps now prove DSI display prepare/enable, command DMA kickoff, command-DMA done wait/ISR cleanup, `sde_encoder_vblank_callback`, `sde_encoder_phys_vid_vblank_irq`, `sde_crtc_frame_event_work`, and `sde_fence_signal`.
- Negative: `trace_grep_retire=hits0`, `trace_grep_vsync=hits0`, `trace_grep_error=hits0`, and `trace_grep_underrun=hits0`; `num_bl_frames=0` at `p0`/`p5`; command-DMA frame fields stayed `0000`; and Cesta `frame_region=0` / `scc_hshake=0`.
- Follow-up discovery: stock Android exposes the CRTC event sysfs attributes under `/sys/class/drm/card0-sde-crtc-{0..3}/` (`vsync_event`, `retire_frame_event`, `measured_fps`, `fps_periodicity_ms`). Shell cannot read them because of permissions, but stage0 root can. The next payload should read those attributes with bounded timeouts while repeating the known-good RM commit as a liveness anchor.
- Interpretation: Silver is past generic KMS, rail opens, DSI power, command DMA, and video-mode vblank IRQ arrival. The active gap is retire/vsync/frame accounting after successful kickoff.

### 071: CRTC Retire/Vsync Sysfs And Exact Trace Terms

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-sde-retire-trace-fixedinit-acm-071-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T030622Z-bootimg-d1b-stockkmi-drm-rm69260-sde-retire-trace-fixedinit-acm-071-silver-manual-acm/`
- Analysis summary: `analysis-summary.txt` SHA-256 `ab37ed76b1608c2a19076c7df303912dd17383ad02f64809ffe77fcf3704ef76`
- `boot.img` SHA-256: `71fc1c2b9c768b360a73ea94cc4137435c009f32690d29616be4ad368c502a76`
- Replacement kernel SHA-256: `34a617bf2def16c0bdbdeb210f6467cb2d7145439f38be2aa6ff9988992e47f8`
- Payload tool SHA-256: `9a337e13d6a0f408031b51149530ffe9baf1487f497aaae8d6df4b6a43b3378a`
- Payload RC SHA-256: `4eadd887c609a1ebec6d55fa61f513c2752bcab4410f04e9419e8df8eca0a42b`
- Result: ACM opened `/dev/ttyACM0`, `status` and `reboot` writes returned `ok`, `/expose-rc` completed with `lines=143 failures=0`, serial capture SHA-256 `3b4d9f8c4f2a3c3bf4759e33c76d1cefe35be38948b701fe6f6e61703461a417`, and Android returned on slot `_a` with `sys.boot_completed=1`.
- Evidence: the known-good RM tuple again accepted atomic `TEST_ONLY` and real nonblocking commit on connector `62`, CRTC `164`, plane `86`, framebuffer `71`, and mode `1260x2800`. The CRTC event sysfs files are readable as stage0 root. Before the commit, CRTC0 reported `VSYNC=0 AVR_STATUS=-32` and `RETIRE_FRAME_TIME=0`. After the commit, CRTC0 reported `RETIRE_FRAME_TIME=7197007704` at `p0`, `p5`, `p25`, and `p60`, while `VSYNC=0 AVR_STATUS=-61` and `fps: 0.0 duration:1000000 frame_count:0` stayed unchanged.
- Positive trace evidence: the exact greps again found `sde_encoder_complete_commit`, `sde_crtc_frame_event_work`, `sde_crtc_event_notify`, repeated `sde_encoder_phys_vid_vblank_irq`, repeated `sde_encoder_vblank_callback`, `_sde_encoder_wait_timeout`, `sde_encoder_helper_wait_for_irq`, `_sde_encoder_phys_vid_wait_for_vblank`, `dsi_ctrl_dma_cmd_wait_for_done`, and `dsi_ctrl_isr`.
- Negative: exact `frame_done`, `framedone`, `_sde_encoder_phys_signal_frame_done`, `sde_encoder_frame_done_callback`, `sde_crtc_framedone_event_handler`, `retire_event`, `sde_crtc_vblank`, `tx_done`, `ctl_done`, `post_kickoff`, `error`, and `underrun` trace terms had zero hits. `num_bl_frames=0` before the commit and at `p0`/`p5`/`p25`/`p60`; command-DMA frame fields stayed `0000`; Cesta still had `frame_region=0` / `scc_hshake=0`.
- Interpretation: `071` narrows the blocker again. The driver records one retire timestamp after the accepted RM commit, but it never enters sustained VSYNC/fps/frame accounting and still never reaches the named framedone/retire-event trace paths. The next move should compare stock Android's same CRTC event files and SDE trace terms around SurfaceFlinger/HWC, then mimic one named missing Android-side SDE/private state in stage0.

### 072: Stock-Like Pre-Null Commit Closure

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-pre-null-crtc-event-fixedinit-acm-072-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T034306Z-bootimg-d1b-stockkmi-drm-rm69260-pre-null-crtc-event-fixedinit-acm-072-silver-manual-acm/`
- Analysis summary: `analysis-summary.txt` SHA-256 `4c675ee33d45aff0e1d52094a03ef097332e2e5f1c767f1321082b61637c50fa`
- `boot.img` SHA-256: `fd94c1d6791ad0aee89e537d4ac59b64f4f46e9d7d6727bcd44f41cf27e55f43`
- Replacement kernel SHA-256: `26d63ceedb2601a0a4b8f74bc2fef6b2213eceae5d42d3915f22d4c83f53b4a0`
- Payload tool SHA-256: `6b1b21e5db151225355d7950556061d596659916f407ca2797b54511800043c9`
- Payload RC SHA-256: `f60151af9b5387cf5d7f9ea002a6ff91a53969b5e266361d05399b9849160774`
- Result: built from pushed commit `5d9ed2a2c3b8837b8a160b1226bb0b8d43d0373e` with `repo_dirty=no`; ACM opened `/dev/ttyACM0`, `status` and `reboot` writes returned `ok`, `/expose-rc` completed with `lines=107 failures=0`, serial capture SHA-256 `9ad13e410507f3f9d6776e04169fad1eb9ead83ab87a59aa34a46a454964a3cc`, and Silver returned to Android on slot `_a` with `sys.boot_completed=1`.
- Evidence: the stock-like pre-null connector/CRTC modeset passed both atomic `TEST_ONLY` (`flags=0x500`) and real modeset (`flags=0x400`) on connector `62`, CRTC `164`, plane `86`, and mode `1260x2800`. The follow-up framebuffer commit also passed `TEST_ONLY` and real nonblocking atomic commit, then latched connector `62`, CRTC `164`, plane `86`, framebuffer `256`, `MODE_ID=258`, and full-screen `1260x2800` `XR24` geometry.
- Positive trace evidence: the pre-null path increased the expected accepted-commit activity. Trace greps found `sde_encoder_complete_commit=2`, `sde_crtc_frame_event_work=2`, `sde_crtc_event_notify=2`, `vblank=16`, `dsi_ctrl_dma_cmd_wait_for_done=12`, and `dsi_ctrl_isr=12`; RM still reported `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`, and Cesta kept the `dsi0` vote.
- Negative: CRTC0 `retire_frame_event` again became nonzero, but `VSYNC=0`, `fps: 0.0`, and `frame_count:0` persisted at `p0`/`p2`/`p8`. `num_bl_frames=0`, command-DMA frame fields stayed `0000`, exact `frame_done`, `retire`, `vsync`, `error`, and `underrun` greps stayed at zero hits, and the run did not emit stock Android's `dsi_display_set_power` / `send_refreshrate_cmd` style kernel log terms.
- Interpretation: the simple stock `HWDeviceDRM::NullCommit` mimic is accepted but not sufficient. The remaining gap is below generic KMS and below connector/CRTC null modeset, likely a Qualcomm/MSM display power/refreshrate/frame-event side effect that stock HWC/SDM triggers after NullCommit and before or during the first layer commit.

### 075: DEMURA_PANEL_ID Null-Commit Clone Closure

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-panel-feature-demura-clone-fixedinit-acm-075-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T054229Z-bootimg-d1b-stockkmi-drm-rm69260-panel-feature-demura-clone-fixedinit-acm-075-silver-manual-acm/`
- Runner bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T054244Z-bootimg-d1b-stockkmi-drm-rm69260-panel-feature-demura-clone-fixedinit-acm-075-silver/`
- `boot.img` SHA-256: `437aaa6de8599f097f135276dc924e6c69864a073368d36a2eae4ca2e7b84707`
- Replacement kernel SHA-256: `347e94baa409c7ec6f1f84e39ef96784837be287822085ec5c4750031498da64`
- Payload RC SHA-256: `25311ae04be76ac63c4d22f81c788a29db7f141a6d501663e6f17fae8dadfb8e`
- Result: built from pushed commit `d64362f67c6341bfe4610bf5191b0794c4eac013` with `repo_dirty=no`; ACM opened `/dev/ttyACM0` as user `ccheever`, captured `186152` bytes, accepted `status` and `reboot`, and Silver returned to stock Android on slot `_a` with `sys.boot_completed=1`. The serial capture SHA-256 was `c0dc107933587bce7bc350a6bd713ce9d3549f9da0f4b7f3ddc7c90623bc7cc6`.
- Evidence: connector `62` exposes `DEMURA_PANEL_ID` as property `76`, type blob, flags `0x14`, current blob `79`, length `8`, bytes `0122e70000000471`. The payload cloned blob `79` to blob `70` and attempted to include the clone in the stock-like null modeset.
- Negative: the pre-null atomic `TEST_ONLY | ALLOW_MODESET` failed before any real framebuffer commit: `payload_drm_null_modeset_result req=0 test=1 flags=0x500 ret=-1 errno=22 conn=62 crtc=164 plane=86 mode_blob=260`. Post state stayed inert: DSI disabled, RM `CTRL_ENGINE=OFF` / `VIDEO_ENGINE=OFF` / `COMMAND_ENGINE=OFF`, clocks `0`, `num_bl_frames=0`, CRTC0 `VSYNC=0 AVR_STATUS=-32`, `RETIRE_FRAME_TIME=0`, measured FPS `0.0 frame_count:0`, and trace greps had no framedone/retire/vsync/vblank hits.
- Interpretation: `DEMURA_PANEL_ID` is useful stock/private metadata, but not a writable userspace panel-feature knob for the NullCommit path. The DEMURA clone lead is closed as sufficient cause; do not retry it unless source analysis names a different writable panel-feature mechanism.

### 076: CRTC idle_pc Disable Closure

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-idlepc-disable-fixedinit-acm-076-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T060703Z-bootimg-d1b-stockkmi-drm-rm69260-idlepc-disable-fixedinit-acm-076-silver-manual-acm/`
- Runner bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T060718Z-bootimg-d1b-stockkmi-drm-rm69260-idlepc-disable-fixedinit-acm-076-silver/`
- `boot.img` SHA-256: `8db5e9e02ecdf74a3f41449383c9ed118537d8566ca0c536a62c5c9e0bcfc607`
- Replacement kernel SHA-256: `d19def1c2cc6318d063620738ba4d63c07abe43358066ff6ded8d92314189c82`
- Result: built from commit `44f24c3` with `repo_dirty=no`; ACM opened as user `ccheever`, captured `105881` bytes (`serial-read.txt` SHA-256 `540f104f010eea187d4b7b9422749d4233745a112614e90380b469b2540ef996`), accepted live commands, and Silver returned to Android.
- Evidence: the pre-null `idle_pc_state=2` null modeset passed (`TEST_ONLY ret=0`, real ret=0), and the real AB24 framebuffer atomic commit with brightness `16383` plus idle-PC disable also passed (`TEST_ONLY ret=0`, real ret=0`). DRM core latched connector `62`, CRTC `164`, plane `86`, framebuffer `256`, and full `1260x2800` geometry. RM stayed `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON` at p0 and p3.
- Negative: frame accounting stayed dead: `num_bl_frames=0`, CRTC0 `VSYNC=0 AVR_STATUS=-61`, measured FPS `0.0 frame_count:0`, command-DMA frame fields `0000`, and trace greps still lacked exact `vsync`, `frame_done`, `signal_frame`, `retire`, DSI ISR, and underrun hits.
- Interpretation: plain CRTC idle-PC disable is accepted and improves Silver engine state relative to the Clear `096` p3 artifact, but it is not sufficient for D3.

### 078: idle_pc Same-Fd Child-Core Observation

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-idlepc-child-core-fixedinit-acm-078-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T062140Z-bootimg-d1b-stockkmi-drm-rm69260-idlepc-child-core-fixedinit-acm-078-silver-manual-acm/`
- Runner bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T062156Z-bootimg-d1b-stockkmi-drm-rm69260-idlepc-child-core-fixedinit-acm-078-silver/`
- `boot.img` SHA-256: `8e2ad5f649e49c14ea4e71ae8dcbacfbd55b91661a9229c9a4712eb0a3cab499`
- Replacement kernel SHA-256: `d9bcddf43315c1c430e83eb52eee70d2a71b74d7b77a0cc0d8ac717adc30c461`
- Result: built from pushed commit `5484bba30936c27ab9e29e28ef465347df85e650` with `repo_dirty=no`; ACM opened `/dev/ttyACM0`, captured `107913` bytes (`serial-read.txt` SHA-256 `a95de462f79711619cf43c31e97ac36a1462dacfee3e3bc87f88c153b6247fe1`), sent `status` and `reboot`, and Silver returned to Android with `sys.boot_completed=1`.
- Evidence: the pre-null idle-PC disable path and real AB24 framebuffer commit again passed. Child same-fd samples at 0, 3, and 10 seconds all showed connector `62` on CRTC `164`, `ACTIVE=1`, `MODE_ID=258`, plane `86` on CRTC `164`, `fb=256`, and full-screen geometry. Foreground p3/p15 samples matched the active latch. RM stayed `CTRL_ENGINE=ON`, `VIDEO_ENGINE=ON`, and `COMMAND_ENGINE=OFF` with byte/pixel clocks present.
- Negative: frame accounting still did not advance: `num_bl_frames=0`, CRTC0 `VSYNC=0 AVR_STATUS=-61`, measured FPS `0.0 frame_count:0`, command-DMA frame fields `0000`, and trace greps again had vblank IRQ/callback activity but no exact `vsync`, `frame_done`, `retire`, DSI ISR, or underrun hits.
- Interpretation: same-fd child-core observation is closed on Silver. The active DRM latch persists in the committing process; the remaining blocker is below KMS property/state mechanics, likely in the Qualcomm/MSM event, retire, or video-engine side effect that stock SDM/HWC triggers.

### 079: MSM Event Bridge, Bootloader-Exit Variant

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-msm-event-bridge-fixedinit-acm-079-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T070103Z-bootimg-d1b-stockkmi-drm-rm69260-msm-event-bridge-fixedinit-acm-079-silver-manual-acm`
- `boot.img` SHA-256: `4435740832e56586ecdec4b620901928e74a861300d27eef160dccc7a0c03ee3`
- Replacement kernel SHA-256: `03af792953f347035f08ae40e99b27c45e4497e1b953a61bec7653ebf32e6ee1`
- Result: built from pushed commit `d9bf215cd2d4c0e4ace674ab62daa41bf41edd13` with `repo_dirty=no`; the no-handoff image booted, left fastboot, and returned to bootloader fastboot through its built-in exit path. ACM did not enumerate (`monitor_status=1`, `result=no_device`), and the later manual Android reboot did not retain useful pmsg markers.
- Interpretation: the stage0 image ran and recovered, but bootloader-exit loses the only surviving evidence when ACM is absent. Use auto-Android return for Silver event diagnostics unless the probe is explicitly about USB enumeration.

### 080: MSM Event Bridge, Auto-Android Pmsg Variant

- Artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-rm69260-msm-event-bridge-autoandroid-acm-080-silver/`
- Run: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T071553Z-bootimg-d1b-stockkmi-drm-rm69260-msm-event-bridge-autoandroid-acm-080-silver-manual-acm`
- Runner bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T071557Z-bootimg-d1b-stockkmi-drm-rm69260-msm-event-bridge-autoandroid-acm-080-silver`
- Post-Android evidence: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T072106Z`
- `boot.img` SHA-256: `d000fb85586d24d4ca5765aeecc6b7a9ac146826dcdc95c9570ca6bd6c946f59`
- Replacement kernel SHA-256: `973d700f1e421afc9fd2e51483c30e774469396b1974e5f5ef60cd28ff0a4b6d`
- Result: built from pushed commit `d9bf215cd2d4c0e4ace674ab62daa41bf41edd13` with `repo_dirty=no`; Silver returned to stock Android automatically and `logcat -L` retained 1,134 EXPOSE/pmsg lines. ACM still did not enumerate, but pmsg showed this was phone-side USB state (`udc=0`, `gadgets=0`, repeated `usb_configfs result=busy`), not a host permission failure.
- Event evidence: MSM event registration succeeded for six of seven events on the committing DRM fd: CRTC `crtc_power`, `sde_power`, `idle_notify`, and `histogram`, plus connector `panel_dead` and `sys_backlight`. Connector `ad_backlight` registration failed with `EINVAL`. Drains saw CRTC power and sys_backlight events after the pre-null commit, post-test, target-child pre-commit, and target-child post-commit.
- KMS evidence: the pre-null `idle_pc_state=2` path passed `TEST_ONLY` and real commit, then the target AB24 framebuffer commit on connector `62`, CRTC `164`, plane `86`, and `1260x2800` also passed `TEST_ONLY` and real child nonblocking commit. Child samples at 0, 3, and 10 seconds plus foreground p3/p15 samples showed the connector, active CRTC, framebuffer, plane, and full-screen geometry still latched.
- Positive lower-stack evidence: RM `CTRL_ENGINE=ON` and `VIDEO_ENGINE=ON`, byte clock `170035200`, pixel clock `226713600`, and ESC clock `19200000` persisted after commit. SDE trace greps saw `sde_crtc_event_notify`, `sde_crtc_frame_event_work`, fence signal, video vblank IRQ/callback, and DSI command-DMA wait activity. Command-DMA line counters moved after the exact 120 Hz command.
- Negative: `num_bl_frames=0` at every sample; CRTC0 `VSYNC=0 AVR_STATUS=-61`, measured FPS `0.0`, and frame count `0` persisted; command-DMA frame fields stayed `0000`; and exact `frame_done`, `retire`, `vsync`, and DSI ISR/retire-event evidence still did not appear.
- Interpretation: the downstream MSM/SDE event bridge is real and useful, but event registration alone is not the missing D3 latch. The blocker is now below generic KMS mechanics and below accepted event subscription: stage0 needs a stock Android/SDM side effect that makes accepted video-mode commits advance sustained retire/VSYNC/frame accounting.

## Next Silver Probe

Continue below generic KMS and below the now-proven MSM/SDE event bridge. The next payload should be driven by stock Android/SDM comparison or static `msm_drm.ko` analysis: identify one named missing display-power, refresh, frame-event, or panel-feature side effect, then repeat the known-good AB24/pre-null/idle-PC commit only as a liveness anchor while reporting event drains, `core_irq`, CRTC retire/vsync files, SDE trace terms, and RM command-DMA/frame counters. Keep strict serial pinning. Do not rerun generic KMS tuple variants, SGM force-only checks, transfer-time writes, ROI, CRTC `frame_data`, pre-null/null-commit, static trace chunks, retire/vsync sysfs probes, idle-PC, same-fd child-core, `DEMURA_PANEL_ID` blob-clone attempts, or MSM/SDE event registration as standalone variants unless a stock/source comparison names a specific delta. The possible Silver rainbow observation should be repeated only under stronger evidence, ideally live ACM plus camera or a longer visible hold tied to a named probe.
