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

## Next Silver Probe

Run a tracefs/ftrace or equivalently focused DSI/panel/backlight latch diagnostic on the corrected-init Silver lane. The target should keep the same fixed module-option and AW/SGM load set, then trace or sample the downstream backlight functions around the accepted RM KMS commit, DT sleep-out/display-on, and brightness writes.
