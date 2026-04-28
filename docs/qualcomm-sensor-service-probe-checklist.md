# Qualcomm Sensor Service Probe Checklist

This checklist turns the Nothing Phone sensor-driver question into a concrete boot probe. It follows [LLP 0118](../llp/0118-ai-assisted-vendor-blob-reverse-engineering.research.md#9-immediate-driver-study-workstream) and the conclusion in [Nothing Phone Sensor Driver Map](./nothing-sensor-driver-map.md): first prove or disprove the Qualcomm sensor-service path before writing direct IIO chip drivers.

The goal is narrow: determine whether a native Linux boot can see the Qualcomm remote processor and QRTR/QMI services needed to reach the physical sensors reported by stock Android.

## Capture Contract

The probe may collect:

- kernel logs and filtered service logs
- QRTR service inventory
- remoteproc, rpmsg, IIO, I2C, SPI, and platform-device listings
- process names and command lines
- file names, sizes, timestamps, and SHA-256 hashes for sensor registry or calibration artifacts

The probe must not collect:

- vendor HAL binaries
- firmware contents
- sensor registry/config/calibration contents
- camera tuning data
- decompiler output

Hashes are acceptable for provenance. File contents are not.

The companion collector is [scripts/collect-qualcomm-sensor-service-evidence.sh](../scripts/collect-qualcomm-sensor-service-evidence.sh). It uses adb as the transport, so it can run against stock Android for comparison or against a native Linux boot once that image exposes an adb shell. Set `ANDROID_SERIAL` when more than one device is attached, and set `EXPECTED_ADB_PRODUCT=FroggerPro` when intentionally capturing stock Nothing Android.

Analyze a bundle with [scripts/analyze-qualcomm-sensor-service-evidence.sh](../scripts/analyze-qualcomm-sensor-service-evidence.sh):

```bash
./scripts/analyze-qualcomm-sensor-service-evidence.sh \
  ~/expose-build/firmware/nothing-4a-pro/sensor-service-probe/latest
```

## Stock Android Baseline

The clean Nothing stock-state bundle already shows:

- `vendor.sensors-hal-multihal` and `vendor.sensor_extension-default`
- `sensors-hal` requests flowing through `qsh_conn_*`
- SUID-style requests for `accel`, `proximity`, `ambient_light`, `ambient_light_scene`, `noth_pocket_mode`, `horizon_motion_detect`, and related data types
- `ro.boot.vendor.qspa.sensors=enabled`
- readable device-tree names that include `qmi_sensor`, but no obvious AP-side `icm536xx`, `och191x`, or `stk_stk6b1x` nodes

That baseline means an Expose Linux probe should treat direct I2C/SPI discovery as a fallback, not the primary expected path.

## First Valid Stock Baseline

Bundle:

`/Users/ccheever/expose-build/firmware/nothing-4a-pro/sensor-service-probe/20260428T233625Z`

The analyzer result is:

- Android sensor API: present
- physical sensors: `icm536xx`, `och191x`, and `stk_stk6b1x` all present in `dumpsys sensorservice`
- sensor/SSC daemons: present, including `sscrpcd sensorspd adsp`, `android.hardware.sensors-service.multihal`, `vendor.noth.hardware.sensor.sensor_extension-service`, `qsap_sensors`, and `sensors.qti`
- init/logcat evidence: present for `android.hardware.sensors-service-multihal.rc`, `init.vendor.sensors.rc`, `vendor.qsap.sensors.rc`, and `vendor.noth.hardware.sensor.sensor_extension-service.rc`
- transport surface: present in process and platform-device evidence, including QRTR, GLINK, FastRPC, ADSP remoteproc, and QMI-like platform names
- QRTR service inventory: not readable from stock Android through the current adb permissions; `ss` reports netlink permission denial, `/proc/net/qrtr` is absent, and transport nodes such as `/dev/qrtr-tun` / GLINK packet devices are not shell-readable
- direct buses: visible I2C/SPI client entries exist, but without names or chip IDs and therefore do not justify direct driver work yet

The most useful new evidence is registry/config metadata for the three physical sensors:

| File | Size | SHA-256 |
|------|------|---------|
| `/vendor/etc/sensors/config/qrd_icm536xx_0.json` | 7401 | `0fb00b2a853fd15e41192ac805c52eec9d7bc5498f00fc8b7e105f34b85f6877` |
| `/vendor/etc/sensors/config/qrd_och191x_0.json` | 7597 | `5a2822e7b6f8ef6ade866b44f9d97f328bcce7f7916d5e9f645fc8c94bb9d249` |
| `/vendor/etc/sensors/config/qrd_stk6b1x_0.json` | 8529 | `797bec2b937529963b83449d33e7852559dc677f4633f85f031660cafa4aa0c7` |
| `/vendor/etc/sensors/sns_reg_config` | 271 | `577bae86c5cc0521c41514459c0a6b81655c911f1225fdf32165ad145d96f2ee` |
| `/vendor/etc/sensors/hals.conf` | 45 | `bc557b49cb701087efcf16281e9e394c80a11e49693f144e84fed8e74b2f4f9b` |

This does not make these files source material for Expose. It gives us names, sizes, and hashes for local provenance and for comparing native Linux failures against stock Android.

The stock permission result matters: the next QRTR step needs a native Linux shell/control surface, not another ordinary production-Android adb capture.

## Layer 1: Remote Processors

Question: did the processors that usually host Qualcomm sensor services boot far enough?

Capture:

- `dmesg`
- `/sys/class/remoteproc`
- `/sys/bus/rpmsg/devices`
- filtered lines matching `remoteproc|adsp|slpi|ssc|sns|sensor|fastrpc|pil|pas`

Useful positive evidence:

- ADSP or sensor-related remoteproc devices transition to `running`
- firmware load attempts name the expected Qualcomm remote processor images
- rpmsg or GLINK endpoints appear after remoteproc start
- `fastrpc` initializes if user-space DSP clients are needed

Useful failure evidence:

- firmware request failures
- authentication or memory carveout failures
- remoteproc starts and then crashes
- rpmsg/GLINK never appears after a processor reports `running`

Do not infer success from one generic `remoteproc` line. The sensor path needs a running remote processor plus a transport endpoint.

## Layer 2: QRTR/QMI Transport

Question: is the QMI service transport visible from Linux?

Capture:

- `qrtr-lookup`, if available
- `/proc/net/qrtr`, if available
- `/sys/kernel/debug/qrtr`, if mounted and readable
- filtered logs matching `qrtr|qmi|qcom_smd|glink|rpmsg`

Record QRTR service name, service id, version, instance, node, and port exactly as reported. Do not hard-code the numeric values in docs or scripts; they are evidence from a boot, not design constants.

Useful positive evidence:

- QRTR sockets or service entries appear after remoteproc startup
- service inventory changes when ADSP/SLPI/SSC comes up
- sensor-related QMI services, registry services, or sensor-manager-like services appear

Useful failure evidence:

- QRTR kernel support missing
- QRTR present but no remote nodes
- remote nodes present but no sensor-related services
- service appears only after a registry/config dependency is satisfied

## Layer 3: Sensor Registry And Calibration

Question: is the sensor service blocked on registry/config/calibration inputs?

Capture metadata only:

- file names under likely sensor registry/config paths
- file sizes, mtimes, modes, owners, and SHA-256 hashes where readable
- log lines matching `registry|calibration|calib|sns.reg|sensor.*config|persist.*sensor`

Likely Android-side metadata paths to compare by name and hash:

- `/vendor/etc/sensors`
- `/vendor/etc/sns`
- `/odm/etc/sensors`
- `/odm/etc/sns`
- `/mnt/vendor/persist/sensors`
- `/persist/sensors`

Do not copy the contents of these files into the repo. If Expose needs runtime registry data, the later design should treat it as a user/device-local artifact, not as source.

Useful positive evidence:

- Linux logs explicitly request a sensor registry service
- the sensor service appears only after registry data is available
- stock Android has registry-like files whose hashes can be tracked for local provenance

Useful failure evidence:

- sensor service never appears and logs mention missing registry/config/calibration
- a physical sensor appears but has no usable scale, mount matrix, threshold, or bias data

## Layer 4: Sensor Service

Question: is there a Qualcomm sensor service that can enumerate physical sensors?

Capture:

- QRTR service inventory
- logs matching `sensor|sensors|sns|ssc|smgr|suid|registry|qsh`
- any user-space sensor-manager probe output, if a clean probe exists later

Expected names are not stable enough to encode as requirements. Look for the shape:

- a registry service or dependency
- a sensor manager or SSC-style service
- SUID/data-type enumeration
- request/response traffic for accel, gyro, magnetometer, proximity, and ambient light

Useful positive evidence:

- the service enumerates `icm536xx`, `och191x`, or `stk_stk6b1x`
- the service enumerates physical data types that map to accel, gyro, magnetometer, proximity, or ambient light
- the service can stream at least one physical sensor without Android HAL code

Useful failure evidence:

- only Android Binder/HIDL/AIDL sensor services exist
- no QMI/QRTR sensor service appears even though remote processors are running
- service appears but refuses requests due to registry or calibration state

## Layer 5: Native Linux Exposure

Question: can Expose surface the discovered sensors through a normal Linux API?

Capture:

- `/sys/bus/iio/devices`
- `iio_info`, if installed
- `monitor-sensor`, if installed
- logs matching `iio|industrialio|input|accelerometer|gyroscope|magnetometer|proximity|ambient`

Positive path:

- sensor service is reachable
- a clean Linux driver or userspace prototype enumerates physical sensors
- IIO devices appear with stable names, scale values, sample frequencies, and channel layouts

Fallback path:

- if no sensor service is reachable, check direct AP buses
- if direct I2C/SPI devices exist, only then decide whether `icm536xx`, `och191x`, or `stk6b1x` should become chip-driver work

## Layer 6: Direct Bus Fallback

Question: are the physical chips reachable directly from the application processor?

Capture:

- `/sys/bus/i2c/devices`
- `/sys/bus/spi/devices`
- filtered logs matching `icm|invensense|stk|sensortek|och|magnet|gyro|acceler|proximity|light|irq|regulator`
- device-tree names if readable from the Linux boot

Required before writing a direct chip driver:

- bus type and address
- chip ID or WHOAMI value
- interrupt line
- supplies and reset GPIOs
- mount matrix
- calibration/proximity threshold provenance

Without these facts, a direct IIO driver plan is guesswork.

## Decision Matrix

| Evidence | Next action |
|----------|-------------|
| Remoteproc fails before QRTR exists | Work on firmware loading, memory carveouts, and remoteproc boot first. |
| Remoteproc runs but QRTR has no remote node | Work on GLINK/rpmsg/QRTR transport. |
| QRTR services exist but no sensor-like service appears | Compare service inventory with stock Android logs and sensor registry dependencies. |
| Sensor registry/config is missing | Design a local, clean registry provisioning story without committing vendor contents. |
| Sensor service enumerates physical sensors | Start an IIO-facing Qualcomm sensor-service prototype. |
| No sensor service exists but direct AP buses expose chips | Start direct chip-ID collection and compare with upstream IIO drivers. |
| Neither service nor direct buses expose sensors | Revisit remoteproc/firmware partition mounting and device-tree completeness. |

## First Bundle Review

For the first usable Linux sensor-service bundle, answer these questions in order:

1. Which remote processors are present and running?
2. Did QRTR show any remote node?
3. Which QMI services appeared, including service id, version, instance, node, and port?
4. Did any service or log line mention sensor registry, sensor manager, SSC, SMGR, SUID, or `sns`?
5. Did `/sys/bus/iio/devices` contain anything sensor-related?
6. Did `/sys/bus/i2c/devices` or `/sys/bus/spi/devices` expose plausible physical sensor chips?
7. Did the bundle record only metadata/hashes for calibration artifacts?

If answers 1-4 are positive, continue with the Qualcomm sensor-service path. If 1-4 are negative but 6 is positive, switch to direct IIO chip-driver mapping. If both are negative, the blocker is earlier platform bring-up.

Use the analyzer output as the first pass. Manual review should focus on any `WARN` or `MISS` gate and on whether QRTR service inventory is finally readable.

## Sources

- Linux remoteproc documentation: <https://docs.kernel.org/staging/remoteproc.html>
- Linux QRTR Kconfig: <https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/plain/net/qrtr/Kconfig>
- Linux QRTR socket implementation: <https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/plain/net/qrtr/af_qrtr.c>
- Linux Qualcomm Q6V5 PAS remoteproc driver: <https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/plain/drivers/remoteproc/qcom_q6v5_pas.c>
- Qualcomm Sensor Manager IIO patch series: <https://www.spinics.net/lists/linux-iio/msg104520.html>
