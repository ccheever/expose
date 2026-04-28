# Nothing Phone Sensor Driver Map

This note maps the clean stock Android evidence from the Nothing Phone (4a) Pro capture to plausible native Linux ownership. It follows the immediate driver-study workstream in [LLP 0118](../llp/0118-ai-assisted-vendor-blob-reverse-engineering.research.md#9-immediate-driver-study-workstream) and extends the summary in [Driver Study Initial Notes](./driver-study-initial-notes.md#8-first-nothing-phone-capture).

Evidence bundle:

`/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T224600Z`

This is still a clean study artifact: no vendor HAL binaries, firmware, camera tuning files, or decompiler output.

## Summary

The first practical result is that "write three IIO chip drivers" is probably not the whole sensor plan.

The physical sensors are visible in Android as:

- TDK-InvenSense `icm536xx` IMU: accelerometer and gyroscope
- `och191x` magnetometer, vendor string `ocs`
- Sensortek `stk_stk6b1x`: ambient light and proximity

But the logs show Qualcomm sensor-hub behavior: `vendor.sensors-hal-multihal`, `vendor.sensor_extension-default`, `sensors-hal`, `SENSOR_EXTENSION`, `qsh_conn_*`, SUID requests, and QMI callback threads. That points to a Qualcomm sensor subsystem path where the application processor may not own the physical I2C/SPI devices directly. The first native milestone should therefore be:

1. prove whether Linux can access a Qualcomm sensor service over QRTR/QMI
2. expose the physical sensors through an IIO-shaped API
3. only write direct chip drivers if the sensors are actually reachable from the AP or if the sensor-hub path is not viable

## Observed Sensors

`dumpsys sensorservice` reports 35 hardware sensors. The physical-device candidates are:

| Android sensor string | Android type | Vendor | Rates / mode | Initial native owner |
|-----------------------|--------------|--------|--------------|----------------------|
| `icm536xx Accelerometer Non-wakeup` | accelerometer | TDK-InvenSense | continuous, 1-400 Hz, FIFO | Qualcomm sensor service first; direct IIO IMU only if AP bus access is proven |
| `icm536xx Gyroscope Non-wakeup` | gyroscope | TDK-InvenSense | continuous, 1-400 Hz, FIFO, additional-info | Same as above |
| `icm536xx Accelerometer-Uncalibrated` | accelerometer_uncalibrated | TDK-InvenSense | continuous, 1-400 Hz, FIFO | Same as above |
| `icm536xx Gyroscope-Uncalibrated` | gyroscope_uncalibrated | TDK-InvenSense | continuous, 1-400 Hz, FIFO | Same as above |
| `och191x Magnetometer Non-wakeup` | magnetic_field | `ocs` | continuous, 1-100 Hz, FIFO | Unknown magnetometer behind sensor service |
| `och191x Magnetometer-Uncalibrated` | magnetic_field_uncalibrated | `ocs` | continuous, 1-100 Hz, FIFO | Same as above |
| `stk_stk6b1x Ambient Light Sensor Non-wakeup` | light | Sensortek | on-change | Qualcomm sensor service first; compare with `stk3310` IIO only after ID confirmation |
| `stk_stk6b1x Proximity Sensor Non-wakeup/Wakeup` | proximity | Sensortek | on-change, wake and non-wake variants | Same as above |

Stock Android also exposes QTI or Nothing-derived sensors:

- QTI: orientation, gravity, linear acceleration, rotation vector, game rotation vector, geomagnetic rotation vector, significant motion, step detect/counter, tilt, tilt-to-wake, stationary detect, motion detect
- Nothing: device orientation, ambient light scene, screen upward, pocket mode, horizon motion detect, finger display detect, device posture detect, glyph pocket mode
- AOSP synthetic/fallback: corrected gyroscope, game rotation vector, gyro bias, geomagnetic rotation vector, gravity, linear acceleration, rotation vector, orientation

Those are not first-pass chip-driver targets. Treat them as sensor-fusion or product-policy outputs that can be rebuilt on top of physical sensor streams later.

## Android Path Evidence

The capture has three useful sensor-path clues:

1. `getprop` has `ro.boot.vendor.qspa.sensors=enabled`, `persist.sys.sensorhub.timeout_reset_threshold=20`, `persist.sys.debug.prox_data=1497`, and `ro.vendor.sensor.udlight_sensor_*` keys.
2. `logcat-hardware-snippets.txt` shows `vendor.sensors-hal-multihal` and `vendor.sensor_extension-default` starting, then `sensors-hal` issuing requests through `qsh_conn_*`.
3. Runtime logs show SUID-based requests for `accel`, `proximity`, `ambient_light`, `ambient_light_scene`, `noth_pocket_mode`, `horizon_motion_detect`, `noth_glyph_pocket_mode`, and related data types.

The readable device-tree listing does not expose named nodes for `icm536xx`, `och191x`, or `stk_stk6b1x`. It does show `qmi_sensor` and many Qualcomm `qupv3_*_i2c` / `qupv3_*_spi` controller names, but not enough to bind any physical sensor to an AP-visible bus.

A later stock sensor-service probe adds stronger evidence for the sensor-service path: Android runs `sscrpcd sensorspd adsp`, `qsap_sensors`, and `sensors.qti`; `/vendor/etc/sensors/config/` contains `qrd_icm536xx_0.json`, `qrd_och191x_0.json`, and `qrd_stk6b1x_0.json`; and platform-device names include ADSP remoteproc, GLINK/FastRPC, QRTR, and QMI surfaces. The exact metadata is tracked in [Qualcomm Sensor Service Probe Checklist](./qualcomm-sensor-service-probe-checklist.md#first-valid-stock-baseline).

## Driver Support Map

### TDK-InvenSense `icm536xx`

Observed behavior:

- Android reports accel, gyro, uncalibrated accel, and uncalibrated gyro.
- Android caps the exposed streams at 400 Hz, even though the underlying family is positioned for high-performance phone camera/motion work.
- Logs route requests through the Qualcomm sensor HAL rather than an obvious AP-side I2C/SPI driver.

Upstream Linux state:

- Mainline has `drivers/iio/imu/inv_icm42600/`, with bindings for `invensense,icm42600`, `icm42602`, `icm42605`, `icm42622`, `icm42631`, `icm42686`, and `icm42688`.
- Mainline also has `drivers/iio/imu/inv_icm45600/`, with bindings for `invensense,icm45605`, `icm45606`, `icm45608`, `icm45634`, `icm45686`, `icm45687`, `icm45688p`, and `icm45689`.
- Neither upstream binding advertises an `icm536xx` compatible in the files checked.
- TDK describes ICM-536xx as a newer SmartMotion 6-axis IMU family aimed at phone OIS use cases and available to select customers, which suggests exact public register documentation may be limited.

Assessment:

`icm536xx` should be treated as **not directly supported by an upstream chip driver yet**. It may be register-compatible with an existing InvenSense family, but that is unproven. Do not assume `inv_icm45600` or `inv_icm42600` can bind until we have at least a WHOAMI value, bus path, and interrupt/power wiring.

What to collect next:

- Linux boot logs for `qmi_sensor`, QRTR sensor services, `ssc`, `slpi`, `adsp`, `sns`, and `fastrpc`.
- If AP-visible buses appear under Linux, I2C/SPI address, WHOAMI register value, IRQ, `vdd` / `vddio`, reset GPIO, and mount matrix.
- If only sensor-hub access appears, QRTR service inventory and sensor registry requirements.
- A clean note on whether Android's 400 Hz streams are sensor-hub policy or physical chip limits.

Expose path:

Start with Qualcomm sensor service access. A direct IIO IMU driver is a second path only after hardware reachability is proven.

### `och191x` Magnetometer

Observed behavior:

- Android reports calibrated and uncalibrated magnetometer streams.
- Vendor string is `ocs`.
- Exposed rate range is 1-100 Hz.

Upstream Linux state:

- The current upstream magnetometer directory includes drivers and bindings for families such as Voltafield AF8133J, AKM AK897x/AK09911, Allegro ALS31300, Bosch BMC150, Freescale MAG3110, MEMSIC MMC35240/MMC5633, ST magnetometers, Honeywell HMC58xx, PNI RM3100, Silicon Labs SI7210, TI TMAG5273, and Yamaha YAS530.
- No `och191x`, `och191`, or obvious `ocs` magnetometer binding was found in the upstream magnetometer files checked.
- Public web search did not identify a reliable datasheet or vendor page for `och191x`.

Assessment:

This is the highest-uncertainty physical sensor. It is **unknown upstream** by the Android-facing name. The name may be a downstream HAL alias rather than the chip's marketing part number.

What to collect next:

- Sensor registry entry naming the magnetometer driver/data type, if available.
- Linux logs from a sensor-manager probe listing available sensors.
- If direct AP bus access is found, I2C/SPI address, chip ID registers, IRQ, regulators, and mount matrix.
- Public datasheet or vendor identification before any protocol work.

Expose path:

Do not start direct magnetometer driver work yet. First identify the real part and whether it is reachable through Qualcomm Sensor Manager.

### Sensortek `stk_stk6b1x` ALS/Proximity

Observed behavior:

- Android reports ambient light plus proximity, with wakeup and non-wakeup proximity variants.
- Logs show proximity raw ADC values, near/far state, factory value, and a `distance 5.000000` style Android event.
- Android properties include display brightness/lux curves and under-display light sensor keys.

Upstream Linux state:

- Mainline has `drivers/iio/light/stk3310.c` for Sensortek STK3310/STK3311-style ambient light and proximity devices.
- The upstream driver checks IDs for `STK3013`, `STK3310`, `STK3311`, `STK3311A`, `STK3311S34`, `STK3311X`, and `STK3335`.
- Its devicetree binding supports `sensortek,stk3013`, `sensortek,stk3310`, `sensortek,stk3311`, and `sensortek,stk3335`.
- No upstream binding checked advertises `stk6b1x`.

Assessment:

This is the most promising chip-family lead, because it is clearly Sensortek ALS/proximity and upstream already has a nearby driver shape. It is still **not confirmed supported**: `stk_stk6b1x` may need a new compatible and chip ID entry, or it may be sufficiently different to require a variant-specific driver.

What to collect next:

- Exact chip ID from any accessible register read or downstream log.
- I2C address, IRQ, `proximity-near-level`, power supplies, and whether the under-display light sensor path is the same device or a product-specific calibration layer.
- Sensor registry/calibration values needed for proximity thresholds and ALS correction.
- Whether Android's `factory_val` and `prox_data` map to persistent calibration that Expose must preserve locally but not commit.

Expose path:

First try to understand the Qualcomm sensor service path. In parallel, compare `stk6b1x` register behavior against `stk3310.c` only after obtaining a chip ID or datasheet.

## Qualcomm Sensor Service Question

The stock evidence is close to the Qualcomm Sensor Manager/SSC prior art in mobile Linux:

```text
physical sensor chips
  -> Qualcomm sensor subsystem / DSP firmware
  -> QMI/QRTR service
  -> Android sensors HAL
  -> Android SensorService
```

A 2025 Linux IIO patch series proposed QRTR bus support plus Qualcomm Sensor Manager IIO drivers. That series describes Sensor Manager as a QMI service exposing sensors and mentions a required Sensor Registry service before Sensor Manager becomes available. The current torvalds tree checked here does not show `drivers/iio/common/qcom_smgr/`, so treat this as upstream-in-flight prior art rather than available mainline support.

This matters for Expose because a sensor-hub path would still be native enough if it exposes IIO devices without Android HAL blobs. It is a firmware-backed host path, closer to modem QRTR/QMI work than to simple AP-side I2C chip drivers.

## Bring-Up Checklist

On the first Linux boot that gets far enough:

1. Check remote processors and QRTR:
   - `dmesg | rg -i 'remoteproc|adsp|slpi|ssc|sns|sensor|qrtr|qmi|fastrpc'`
   - `qrtr-lookup` or equivalent service inventory
2. Check for sensor services:
   - Sensor Registry service
   - Sensor Manager or newer SSC service
   - failures that mention missing registry/config/calibration
3. Check whether direct buses expose sensor nodes:
   - `dmesg | rg -i 'icm|invensense|stk|sensortek|och|magnet|acceler|gyro|proximity|light'`
   - `/sys/bus/i2c/devices`
   - `/sys/bus/spi/devices`
4. Check user-visible sensor API:
   - `/sys/bus/iio/devices`
   - `iio_info` if available
   - `monitor-sensor` / `iio-sensor-proxy` later, after IIO devices exist
5. Preserve calibration provenance:
   - record file names and hashes only for any sensor registry/calibration artifacts
   - do not commit `sns.reg`, vendor sensor configs, or device-unique calibration blobs

The expanded probe contract is [Qualcomm Sensor Service Probe Checklist](./qualcomm-sensor-service-probe-checklist.md). Use [collect-qualcomm-sensor-service-evidence.sh](../scripts/collect-qualcomm-sensor-service-evidence.sh) to capture the first comparable bundle.

## Decision Points

| Question | If yes | If no |
|----------|--------|-------|
| Does Linux see a Qualcomm sensor service over QRTR/QMI? | Study Qualcomm Sensor Manager/SSC and expose IIO through that path. | Look for direct AP I2C/SPI devices or missing remoteproc/registry setup. |
| Does a sensor registry requirement appear? | Build a clean registry provisioning plan with user-supplied/generated local artifacts. | Continue with service enumeration and physical sensor IDs. |
| Is `icm536xx` AP-visible and register-compatible with an upstream InvenSense driver? | Add a compatible/chip-info patch if cleanly justified. | Keep it behind sensor service or start a separate clean protocol study. |
| Is `stk6b1x` chip-ID-compatible with `stk3310.c`? | Add a new compatible/ID and threshold calibration handling. | Treat as a Sensortek variant needing separate documentation. |
| Can `och191x` be identified publicly? | Map to the nearest upstream magnetometer driver or create a small IIO driver plan. | Do not implement; gather more evidence. |

## Immediate Next Task

Run the Qualcomm sensor-service collector against the next Linux boot that exposes an adb shell, then review the bundle against [Qualcomm Sensor Service Probe Checklist](./qualcomm-sensor-service-probe-checklist.md). The decision to make afterward is whether sensors are reachable through QRTR/QMI service discovery, through direct AP I2C/SPI buses, or still blocked by earlier remoteproc/firmware bring-up.

Use [analyze-qualcomm-sensor-service-evidence.sh](../scripts/analyze-qualcomm-sensor-service-evidence.sh) to classify the bundle before manual review.

## Sources

- Linux IIO introduction: <https://docs.kernel.org/driver-api/iio/intro.html>
- Linux `invensense,icm42600` binding: <https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/plain/Documentation/devicetree/bindings/iio/imu/invensense,icm42600.yaml>
- Linux `inv_icm42600` I2C driver: <https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/plain/drivers/iio/imu/inv_icm42600/inv_icm42600_i2c.c>
- Linux `invensense,icm45600` binding: <https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/plain/Documentation/devicetree/bindings/iio/imu/invensense,icm45600.yaml>
- Linux `inv_icm45600` I2C driver: <https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/plain/drivers/iio/imu/inv_icm45600/inv_icm45600_i2c.c>
- Linux `stk3310` IIO driver: <https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/plain/drivers/iio/light/stk3310.c>
- Linux `stk33xx` binding: <https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/plain/Documentation/devicetree/bindings/iio/light/stk33xx.yaml>
- Linux magnetometer driver Kconfig: <https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/plain/drivers/iio/magnetometer/Kconfig>
- TDK ICM-536xx announcement: <https://invensense.tdk.com/news-media/tdk-announces-high-performance-IMU-to-accelerate-optical-image-stabilization-adoption>
- Qualcomm Sensor Manager IIO patch series: <https://www.spinics.net/lists/linux-iio/msg104520.html>
