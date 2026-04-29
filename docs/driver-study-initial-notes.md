# Driver Study Initial Notes

Working notes for the near-term native-driver study described in [LLP 0118](../llp/0118-ai-assisted-vendor-blob-reverse-engineering.research.md#9-immediate-driver-study-workstream).

These notes deliberately avoid vendor HAL reverse engineering. They use public upstream documentation and source-tree paths to identify what we should learn and what clean evidence to collect from the Nothing Phone (4a) Pro and Pixel 10 Pro XL.

## 1. Sensors / IIO

### Subsystem model

Linux routes most phone-class non-input sensors through IIO: accelerometers, gyroscopes, IMUs, light/color sensors, magnetometers, proximity sensors, pressure sensors, and similar devices. The kernel documentation frames IIO as the layer between `hwmon` and `input`; these devices are usually I2C or SPI.

### Upstream paths to read

- Linux docs: `Documentation/driver-api/iio/`
- Linux docs: `Documentation/iio/`
- Linux source: `drivers/iio/`
- IMU examples:
  - `drivers/iio/imu/st_lsm6dsx/`
  - `drivers/iio/imu/inv_icm42600/`
  - `drivers/iio/imu/bno055/`
- Light/proximity examples:
  - `drivers/iio/light/`
  - `drivers/iio/proximity/`

### Probe path to understand

Most useful questions:

- Which devices bind by devicetree `compatible` string?
- Which need firmware or calibration blobs?
- Which expose triggered buffers vs. only sysfs attributes?
- Which sensors are better modeled as `input` devices instead of IIO?

### Clean device evidence to collect

From stock Android:

- `dumpsys sensorservice`
- sensor-related `getprop` keys
- sensor and input sections from `logcat`
- readable `/proc/device-tree` sensor nodes
- relevant GPIO/IRQ/regulator names if exposed

From Linux, once available:

- `/sys/bus/iio/devices/*`
- `/sys/class/input/*`
- `dmesg` lines containing sensor model names, `iio`, `input`, `i2c`, `spi`, `regulator`, or `irq`

### Expose implication

This is the best first target for clean native implementation work. The near-term deliverable is a sensor inventory mapping observed hardware to likely upstream driver families. Only after that should we decide whether any sensor actually needs protocol RE.

## 2. Qualcomm Modem Host Plumbing

### Subsystem model

The Qualcomm path is not "replace the modem." The host side is:

```text
remoteproc loads modem firmware
  -> rmtfs supplies modem file-system regions
  -> QRTR exposes services from remote processors
  -> QMI messages flow over QRTR
  -> libqmi / ModemManager provide userspace control
```

LLP 0019 makes this the practical telephony path for the Nothing Phone family.

### Upstream paths to read

- Linux source:
  - `drivers/remoteproc/qcom_q6v5_mss.c`
  - `drivers/remoteproc/qcom_common.c`
  - `drivers/soc/qcom/rmtfs_mem.c`
  - `net/qrtr/`
  - `drivers/net/wwan/`
- Userspace:
  - `libqrtr-glib`
  - `libqmi`
  - ModemManager QMI / Qualcomm plugin paths

### Probe path to understand

Most useful questions:

- Which firmware filenames does `qcom_q6v5_mss` request?
- Which devicetree nodes provide modem memory regions, power domains, interrupts, and clocks?
- When does QRTR become available?
- Which QMI services appear first?
- Which failures mean "firmware did not load" vs. "QRTR not up" vs. "ModemManager cannot talk QMI"?

### Clean device evidence to collect

From stock Android:

- baseband version and modem-related `getprop`
- modem, QRTR, QMI, rmtfs, pil, and remoteproc log snippets
- partition / firmware filename inventory by path and hash only

From Linux, once available:

- `dmesg | rg -i 'remoteproc|q6v5|mss|modem|rmtfs|qrtr|qmi|firmware'`
- `/sys/class/remoteproc/`
- QRTR node/service inventory
- ModemManager debug logs

### Expose implication

This is P0 because it gives us a bring-up checklist for real phone viability without touching modem firmware. If this path fails on Nothing, the issue is likely firmware loading, memory/filesystem plumbing, QRTR, or ModemManager integration, not "AI-RE the modem."

## 3. Adreno / MSM DRM / Turnip

### Subsystem model

The open Qualcomm graphics path is:

```text
Linux DRM/MSM kernel driver
  -> Mesa Freedreno common code
  -> Turnip Vulkan driver
  -> Vulkan / EGL / GBM userspace
  -> Expose compositor
```

Mesa documents Freedreno as the OpenGL/GLES Adreno driver and Turnip as the Vulkan driver. Freedreno and Turnip share shader compiler, image layout, register, and command-stream definitions.

### Upstream paths to read

- Linux source:
  - `drivers/gpu/drm/msm/`
- Mesa source:
  - `src/freedreno/`
  - `src/freedreno/common/freedreno_devices.py`
  - `src/freedreno/vulkan/`
  - `src/freedreno/ir3/`

### Probe path to understand

Most useful questions:

- Which Adreno generation is the Nothing Phone GPU?
- Does Mesa know the exact chip ID?
- Which firmware files are required for the GPU microcontroller?
- Which kernel interface is expected: DRM/MSM vs. Android KGSL?
- What minimum Vulkan path is available without Adreno-specific assumptions?

### Clean device evidence to collect

From stock Android:

- `ro.hardware.egl`
- `ro.hardware.vulkan`
- GPU-related `getprop`
- SurfaceFlinger / HWUI / Vulkan log snippets
- GPU firmware filenames by hash only
- devicetree GPU node if readable

From Linux, once available:

- DRM device nodes
- `dmesg | rg -i 'msm|adreno|gpu|drm|firmware|zap|gmu'`
- Mesa device enumeration
- `vulkaninfo` once userspace exists

### Expose implication

This should stay ahead of PowerVR. If Nothing clears DRM/MSM plus Turnip, Expose has the credible native graphics path its reference device needs.

## 4. libcamera Pipeline Model

### Subsystem model

libcamera's pipeline handler is the device-specific layer that talks to V4L2 and Media Controller devices and exposes a camera abstraction to applications. The pipeline handler owns stream configuration, control mapping, buffer preparation, start/stop, and request scheduling.

The immediate task is to understand the shape of a native camera backend, not to bridge Android Camera HAL blobs.

### Upstream paths to read

- libcamera source:
  - `src/libcamera/pipeline/simple/`
  - `src/libcamera/pipeline/rkisp1/`
  - `src/libcamera/pipeline/ipu3/`
  - `src/libcamera/pipeline/rpi/`
- Linux source:
  - `drivers/media/platform/qcom/camss/`
  - `drivers/media/i2c/`

### Probe path to understand

Most useful questions:

- Which sensor drivers exist upstream for the phone's camera modules?
- Does the kernel expose a media graph?
- Which parts are V4L2 subdevices vs. ISP-specific blocks?
- Which controls need image-processing algorithms instead of direct hardware controls?
- Which tuning data is required, and where can it legally live?

### Clean device evidence to collect

From stock Android:

- `dumpsys media.camera`
- camera sensor IDs and module names
- camera-related `getprop`
- log tags for camera provider / HAL / ISP
- camera-related devicetree nodes if readable
- tuning filenames and hashes only, not contents

From Linux, once available:

- `/dev/media*`
- `/dev/video*`
- `media-ctl -p`
- `v4l2-ctl --list-devices`
- kernel camera driver logs

### Expose implication

The first deliverable is a camera inventory, not a camera implementation. A backend becomes realistic only after we know the sensors, media graph, available kernel blocks, and tuning-data path.

## 5. Wi-Fi / Bluetooth Host Drivers

### Subsystem model

Wi-Fi and Bluetooth firmware usually remain vendor-supplied. The clean Expose work is host-driver bring-up, firmware inventory, board file matching, regulatory behavior, suspend/resume behavior, and diagnostics.

### Upstream paths to read

- Linux wireless:
  - `drivers/net/wireless/ath/ath11k/`
  - `drivers/net/wireless/ath/ath12k/`
  - `net/mac80211/`
  - `net/wireless/`

### Probe path to understand

Most useful questions:

- Is the target WCN generation ath11k or ath12k?
- Which firmware and board files are requested?
- Is the device PCIe, platform, or another bus path?
- Which failures are firmware/board-file mismatches vs. regulatory vs. power sequencing?

### Clean device evidence to collect

From stock Android:

- Wi-Fi/BT chip identity
- firmware and board file names by hash only
- regulatory-domain facts
- `logcat` snippets for WLAN, CNSS, Bluetooth, firmware, board data

From Linux, once available:

- `dmesg | rg -i 'ath11k|ath12k|wcn|wifi|bluetooth|firmware|board|regulatory'`
- network interface inventory
- firmware request paths

### Expose implication

This is important for daily-driver bring-up but probably not where AI-RE earns the most. Treat it as firmware-backed host-driver debugging unless evidence says otherwise.

## 6. PowerVR / Pixel Graphics

### Subsystem model

The Pixel path should start with the open Mesa/Linux PowerVR stack:

```text
Linux DRM imagination driver
  -> Mesa src/imagination
  -> PowerVR Vulkan driver
  -> optional drm-shim for offline compiler/control-stream work
```

Mesa's PowerVR docs say the driver is open-source Vulkan, currently conformant on specific listed hardware, and includes a `drm-shim` for offline compiler testing and control-stream dumping. LLP 0124 records that the Pixel's DXT-48-1536 path is not an obvious drop-in match.

### Upstream paths to read

- Linux source:
  - `drivers/gpu/drm/imagination/`
- Mesa source:
  - `src/imagination/`
  - `src/imagination/common/device_info/`
  - `src/imagination/vulkan/`
  - `src/imagination/drm-shim/`

### Probe path to understand

Most useful questions:

- What product/BVNC identity does the Pixel expose?
- Does Mesa have a matching `pvr_device_ident`?
- Which features and quirks would be required for that BVNC?
- Can `drm-shim` model enough of the target to do compiler/control-stream work before hardware works?

### Clean device evidence to collect

From stock Android:

- already captured: `ro.hardware.egl=powervr`, `ro.hardware.vulkan=powervr`
- GPU product/BVNC if exposed by logs or devicetree
- firmware filenames by hash only
- Vulkan driver properties from stock if obtainable without tainted extraction

From Linux, once available:

- DRM imagination probe logs
- device identity logs
- Mesa enumeration
- `drm-shim` experiments against matching or nearest BVNC

### Expose implication

This remains a research track. Do not try stock Pixel PowerVR userspace outside Android until the bounded-probe plan in LLP 0124 is specific enough to define success, failure, and cleanup.

## 7. Near-Term Deliverables

The next useful artifacts are:

1. A sensor inventory note for Nothing and Pixel from existing read-only device captures. The Nothing first pass is [Nothing Phone Sensor Driver Map](./nothing-sensor-driver-map.md), and the first Linux-side probe is [Qualcomm Sensor Service Probe Checklist](./qualcomm-sensor-service-probe-checklist.md).
2. A Qualcomm modem host-plumbing checklist: remoteproc -> rmtfs -> QRTR -> QMI -> ModemManager.
3. An Adreno/Turnip identity checklist for Nothing.
4. A camera inventory template covering sensor IDs, media graph, V4L2 nodes, and tuning provenance.
5. A Pixel PowerVR open-stack note limited to Mesa/Linux source paths and BVNC evidence.

Each deliverable should answer one question: "What public driver path would own this hardware if Expose stays native-first?"

## 8. First Nothing Phone Capture

Capture bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T224600Z`

This was collected over authorized ADB from stock Android on 2026-04-28. It is read-only evidence: properties, service lists, `dumpsys`, input inventory, readable device-tree names, and filtered logs. It does not add vendor binaries, firmware, camera tuning files, or decompiler output to the repo.

### Device identity

- Product/device: `FroggerPro`
- Model: `A069P`
- Hardware/platform: `qcom` / `sun`
- SoC model property: `SM7750`
- GPU properties: `ro.hardware.egl=adreno`, `ro.hardware.vulkan=adreno`
- Bootloader state: `unlocked`
- Baseband: `MPSS.DE.7.0.c12-00059-PAKALA_GEN_PACK-2.141266.3.143252.6`

The capture script still records failures for `proc-cmdline`, DRM display modes, and recursive `/proc/device-tree` listing. The individual output files are still useful where Android permissions allow partial reads.

### Sensors

`dumpsys sensorservice` gives a clean first physical-sensor inventory:

| Observed Android sensor | Vendor string | Likely native Linux area |
|-------------------------|---------------|--------------------------|
| `icm536xx` accelerometer, gyroscope, uncalibrated accel/gyro | TDK-Invensense | IIO IMU driver family; compare InvenSense upstream drivers first |
| `och191x` magnetometer, uncalibrated magnetometer | `ocs` | IIO magnetometer; identify compatible/public datasheet before writing code |
| `stk_stk6b1x` ambient light and proximity | Sensortek | IIO light/proximity |
| QTI gravity, rotation vector, step, tilt, stationary/motion detect | QTI | Sensor-fusion output from Qualcomm sensor stack, not first native-driver target |
| Nothing `Device Orientation`, `Pocket Mode`, `HorizonMotionDetect`, `FingerDisplayDetect`, `DevicePostureDetect`, `GlyphPocketMode`, `screen_upward`, `ambient_light_scene` | Nothing | Product behavior layered above physical sensors; document semantics after physical sensors are understood |

This makes sensors the right first driver-study target. The first pass is [Nothing Phone Sensor Driver Map](./nothing-sensor-driver-map.md); it maps `icm536xx`, `och191x`, and `stk_stk6b1x` to upstream support status, likely Qualcomm sensor-service ownership, missing bus/IRQ/regulator facts, and calibration provenance. The Linux-side decision probe is [Qualcomm Sensor Service Probe Checklist](./qualcomm-sensor-service-probe-checklist.md), backed by [collect-qualcomm-sensor-service-evidence.sh](../scripts/collect-qualcomm-sensor-service-evidence.sh) and [analyze-qualcomm-sensor-service-evidence.sh](../scripts/analyze-qualcomm-sensor-service-evidence.sh).

The first valid stock sensor-service baseline is `/Users/ccheever/expose-build/firmware/nothing-4a-pro/sensor-service-probe/20260428T233625Z`. It strongly supports Qualcomm/SSC ownership: `sscrpcd sensorspd adsp`, `qsap_sensors`, and `sensors.qti` are running, init/logcat names the sensor services, and metadata-only capture found exact physical-sensor config files for `qrd_icm536xx_0.json`, `qrd_och191x_0.json`, and `qrd_stk6b1x_0.json`. It also confirms the ordinary stock Android shell is the wrong QRTR inventory path: `ss` hits netlink permission denial, `/proc/net/qrtr` is absent, and transport nodes are not shell-readable.

### Qualcomm host plumbing

The filtered logs show the expected host-side modem/DSP shape:

- `qrtr.ko` and `qrtr-gunyah.ko` load early.
- `msm_sharedmem_probe` creates the `rmtfs` client.
- QMI endpoints initialize for `turing-qmi`, `wpss-qmi`, `modem0-qmi`, `modem2-qmi`, and `audio-qmi`.
- Android mounts `modem_a` at `/vendor/firmware_mnt` and `bluetooth_a` at `/vendor/bt_firmware`.
- Remote processors appear for ADSP, CDSP, MSS, and WPSS: `remoteproc-adsp`, `remoteproc-cdsp`, `remoteproc-mss`, and `remoteproc-wpss`.
- Direct firmware loads for `adsp.mdt` and `cdsp.mdt` fall back to sysfs on stock Android, which is useful when writing the Linux bring-up checklist.

This is the concrete path to understand before any modem-related RE: firmware loading, reserved memory, rmtfs, QRTR service discovery, QMI userspace, then ModemManager.

### Graphics

Stock Android is using Qualcomm's Android graphics path:

- properties report Adreno for EGL and Vulkan
- logs show `kgsl-iommu`, `adreno-gen7-gmu`, and `kgsl-3d`
- GPU clock-controller logs mention `gpu_cc-kera`
- readable device-tree names include `gmu`, `kgsl_msm_iommu`, `kgsl_smmu`, `msm_gpu`, and `gpu_microcode_region`

For Expose, this does not make KGSL the target. It gives the identity and firmware/probe evidence needed to compare against Linux DRM/MSM plus Mesa Freedreno/Turnip.

### Camera

`dumpsys media.camera` reports 5 QTI-provider camera devices, with 2 normal/public camera devices visible to API1. The static metadata exposes useful module names:

| Camera ID | Facing | Orientation | Module string | Notes |
|-----------|--------|-------------|---------------|-------|
| `0` | Back | 90 | `FroggerPro_shinetech_imx896_wide` | Logical multi-camera; physical IDs `2`, `4`, `3`; QCFA; max stream list includes `8192x6144` |
| `1` | Front | 270 | `FroggerPro_qtech_s5kkd1_front` | Front camera; max stream list includes `6560x4928` |
| `2` | Back | 90 | `FroggerPro_qtech_imx355_uw` | Ultra-wide candidate; public metadata stream list currently shows `1920x1080` |
| `3` | Back | 90 | `FroggerPro_qtech_s5kjn5_tele` | Tele candidate; max stream list includes `8192x6144` |
| `4` | Back | 90 | `FroggerPro_shinetech_imx896_wide` | Physical wide camera entry |

Camera logs show Qualcomm camera components (`cam_req_mgr`, `cam_smmu`, `cam-cpas`, `cam-cdm`, CSID/CSIPHY-style nodes) and Nothing/QTI services (`vendor.noth.hardware.camera.INtCamService`, `vendor.qti.hardware.camera.aon.IAONService`, `vendor.qti.hardware.camera.offlinecamera.IOfflineCameraService`, `com.nothing.camera.postproc.IPostProcService`). This confirms camera should remain an inventory/libcamera study for now, not a HAL-bridging task.

### Wi-Fi, Bluetooth, Input

Wi-Fi/BT evidence:

- logs include `qcom,wcn6750`, `qca_cld3_qca6750`, `qca_cld3_wcn7750`, and `qca6750`
- CNSS/QMI starts early, and Android mounts the Bluetooth firmware partition
- services include Android Wi-Fi/Bluetooth plus QTI vendor Wi-Fi/data services

Input side observations:

- `getevent -lp` exposes a touchscreen input device named `fts_ts` with a `1260x2800` multitouch range.
- logs include FocalTech `fts_ts` probe/suspend messages.
- services/logs also show Goodix fingerprint and Goodix touch-driver initialization messages; split fingerprint from touch evidence before treating either as a driver target.

### Next Concrete Driver Notes

The useful immediate notes are now specific:

1. Nothing sensor mapping: `icm536xx`, `och191x`, `stk_stk6b1x` -> upstream driver status, bus/IRQ/regulator facts needed, and Expose ownership. First pass: [Nothing Phone Sensor Driver Map](./nothing-sensor-driver-map.md); first Linux probe: [Qualcomm Sensor Service Probe Checklist](./qualcomm-sensor-service-probe-checklist.md); analyzer: [analyze-qualcomm-sensor-service-evidence.sh](../scripts/analyze-qualcomm-sensor-service-evidence.sh).
2. Qualcomm host-plumbing checklist: expected boot order from `remoteproc` to `rmtfs` to QRTR to QMI to ModemManager, with failure signatures.
3. Adreno identity note: reconcile stock KGSL/GMU evidence with Linux DRM/MSM and Mesa device IDs for the `SM7750` platform.
4. Camera inventory template: convert the five camera IDs and module strings into the minimum data needed for a future libcamera/backend decision.
5. Wi-Fi/BT note: determine whether the `wcn6750` / `qca6750` evidence maps to upstream `ath11k`, `ath12k`, or a downstream-only host path.

## Sources

- LLP 0118: [AI-Assisted Reverse Engineering of Vendor Binary Blobs](../llp/0118-ai-assisted-vendor-blob-reverse-engineering.research.md)
- Linux IIO docs: <https://docs.kernel.org/driver-api/iio/intro.html>
- Linux remoteproc docs: <https://docs.kernel.org/staging/remoteproc.html>
- Linux Wireless ath12k docs: <https://wireless.docs.kernel.org/en/latest/en/users/drivers/ath12k.html>
- Mesa Freedreno docs: <https://docs.mesa3d.org/drivers/freedreno.html>
- Mesa PowerVR docs: <https://docs.mesa3d.org/drivers/powervr.html>
- libcamera pipeline handler guide: <https://libcamera.org/guides/pipeline-handler.html>
- ModemManager libqmi docs: <https://modemmanager.org/docs/libqmi/api-reference/>
