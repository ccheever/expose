# LLP 0156: Which Subsystems Are Actually Island-Shaped

**Type:** Research
**Status:** Draft
**Systems:** Architecture, Android Compatibility, Sensors, Biometrics, Audio, Haptics, Wi-Fi, Bluetooth, Device Support
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-04
**Related:** LLP 0012, LLP 0018, LLP 0019, LLP 0059, LLP 0089, LLP 0104, LLP 0118, LLP 0132, LLP 0133, LLP 0137, LLP 0142, LLP 0155, docs/nothing-sensor-driver-map.md, docs/qualcomm-sensor-service-probe-checklist.md, docs/driver-study-initial-notes.md

## Summary

LLP 0137 authorizes a sandboxed vendor-compatibility island (Tier 4) as a
bounded escape hatch for a blocked subsystem, and LLP 0142 gives it a
containment architecture. The natural next question is which subsystem should
ever use it. This document works that question and reaches three findings,
each of which cuts against the intuitive answer.

1. **Most subsystems people nominate for an island are not island-shaped.**
   Sensors, fingerprint, Wi-Fi, Bluetooth, and NFC each turn out to depend on
   firmware, a kernel driver, or a wire protocol to a coprocessor — not on
   running vendor userspace. Only the last of those four dependency shapes is
   what Tier 4 exists to contain.
2. **On a Reference or Supported device, Tier 4 is outside the eligibility
   ceiling entirely.** This is stated in LLP 0137's posture table and is easy
   to forget: the island is available to development/research images and to
   Community/Basic-tier devices, not to the phone Expose is trying to ship.
   Combined with LLP 0104's native-only rule for the Bar A display/GPU path
   and Bar B telephony, power, and camera, the set of subsystems that are both
   island-shaped and island-eligible on the reference phone is very small.
3. **The island's highest-value use is as an instrument, not a backend.**
   Running vendor userspace once inside LLP 0142's default-deny broker with
   full logging produces exactly what LLP 0132's trace oracle wants — the
   dance, recorded, with enforcement rather than observation. Then you build
   the native thing and delete the island. LLP 0142's escape levels already
   encode this expectation; this document argues it is the primary use, not
   the fallback.

The practical consequence: when a subsystem blocks, classify its dependency
shape **before** reaching for the island, because three of the four shapes
have cheaper and more durable answers.

## Why "gyroscope" is the wrong instinct, worked through

A gyroscope is an appealing island candidate on its face. It is not a critical
backend, the interface is narrow, and losing it degrades gracefully. But the
device evidence says the vendor userspace is not where the difficulty lives.

From `docs/nothing-sensor-driver-map.md` and the stock sensor-service probe
baseline (`20260428T233625Z`), on the Nothing Phone (4a) Pro:

- the physical parts are a TDK-InvenSense `icm536xx` IMU, an `och191x`
  magnetometer, and a Sensortek `stk_stk6b1x` ALS/proximity part;
- the readable device tree exposes `qmi_sensor` and Qualcomm `qupv3_*_i2c` /
  `qupv3_*_spi` controllers, but **no named nodes for any of the three
  sensors**, so the application processor is probably not on the bus at all;
- stock runs `sscrpcd sensorspd adsp`, `qsap_sensors`, and `sensors.qti`, with
  `sensors-hal` issuing requests through `qsh_conn_*` and SUID data types.

That is the Snapdragon Sensor Core (SSC/SLPI) topology: the sensors hang off a
DSP, and the Android sensors HAL is a **QMI client over QRTR**. So the vendor
userspace piece is a protocol client, not a policy engine. Putting it in a
sandbox buys nothing that reimplementing the protocol would not buy more
durably — and upstream is already moving that way. A QRTR-bus plus Qualcomm
Sensor Manager IIO series was posted in mid-2025 and covered by LWN; as of the
last check it was in review rather than merged, and `drivers/iio/common/qcom_smgr/`
is not in the tree the sensor map checked.

So the gyroscope is a **shape 3** problem (wire protocol to a coprocessor).
The correct plan is the one the sensor map already states: prove QRTR/QMI
service reachability from Linux, expose IIO through it, and write direct chip
drivers only if the parts turn out to be AP-reachable. No island.

The same evidence also warns against the opposite error. Because the AP may
not own the bus, "just use the mainline IIO driver" is not available either —
and none of the three parts has a confirmed upstream binding (`icm536xx` is
not in `inv_icm42600` or `inv_icm45600`; `stk6b1x` is not in `stk3310.c`;
`och191x` is unidentified publicly). Sensors are neither an island problem nor
a free problem.

## The four dependency shapes

This is the classification the rest of the document uses. It is a refinement
of LLP 0137's observation that "firmware plus an open kernel/userspace driver
is a different and less invasive dependency than a running vendor HAL," and it
exists so that "we're blocked, use an island" stops being reflexive.

| Shape | What you depend on | Tier | Cost profile |
| --- | --- | --- | --- |
| 1. Firmware image | A signed blob loaded by an open driver | 2 | Lowest. Redistribution rights are the main question, not architecture. |
| 2. Kernel driver | Vendor `.ko` with no open equivalent | 3 | Kernel trust boundary, no sandbox possible, pinned to a KMI. LLP 0142 redline 8. |
| 3. Wire protocol | QMI/QRTR to a DSP, TEE object calls, PMIC GLINK | 2–3 | Expensive once, then generalizable. Reimplementable natively; this is where "learning the dance" actually pays. |
| 4. Running vendor userspace | A daemon whose *policy* you cannot see | 4 | The only true island shape. Imports an Android-shaped runtime; see LLP 0133. |

Shapes 1 and 3 are the good news of this document: they look like vendor
lock-in and are not. A firmware blob is a dependency Expose can carry
indefinitely without architectural entanglement. A wire protocol is a bounded
reverse-engineering problem with a durable payoff, because the protocol tends
to be stable across devices in a way a HAL binary is not.

Shape 4 is the only one where the vendor's *decisions* — ordering, timing,
conditional reads, tuning — are the thing you lack, which is precisely LLP
0133's "dance."

## Candidate ledger

Subsystems assessed against shape, eligibility, and whether an island is the
right answer. Reference-phone eligibility is per LLP 0137's posture table and
LLP 0104's authority note.

| Subsystem | Shape | Island-eligible on reference device? | Assessment |
| --- | --- | --- | --- |
| Display / composer (SDM) | 4 | **No** — Bar A native-only | Genuinely island-shaped, categorically excluded. The 2026-08-04 D3 result also suggests it may not be needed: the panel was won with kernel modules plus a power rail, no SDM. |
| Camera 3A / ISP tuning | 4 | **No** — Bar B native-only | The strongest technical case for an island anywhere on the phone, and explicitly forbidden. See "Tensions" below. |
| Modem / RIL | 3 and 4 | **No** — Bar B native-only | QMI is shape 3 and reimplementable; the surrounding policy stack is shape 4. The exclusion is load-bearing and unresolved. See LLP 0019. |
| Sensors / IMU | 3 | Yes, but unnecessary | SSC/SLPI behind QMI/QRTR. Upstream IIO work in flight. Worked above. |
| Fingerprint / UDFPS | 1 + 3 | Yes, but unnecessary | Matching runs in the TEE, not the HAL. Worked below. |
| Wi-Fi | 1 + 2 | N/A | CNSS + `qca_cld3` observed on stock; `ath11k`/`ath12k` mapping is an open question in `driver-study-initial-notes.md`. Firmware plus a kernel driver — Tier 4 is a category error here. |
| Bluetooth | 1 + 2 | N/A | `bluetooth.ko`, `btqca.ko`, firmware at `/vendor/bt_firmware`. Mainline `hci_qca` is the likely native path. Same category error. |
| NFC | 2 | N/A | Kernel driver; mainline has NXP NCI support. Not yet inventoried on this device. |
| Audio usecase/topology + effects | mixed 1/4 | **Yes** | Calibration data is shape 1; the usecase-to-topology policy is shape 4. Basic PCM should be native via ASoC. Best real candidate. |
| Haptics waveform/effect policy | mixed 1/4 | **Yes** | Proprietary LRA waveform library and closed-loop tuning. Narrow interface, graceful degradation, not Bar A/B critical. Best real candidate. |

The two entries in the last rows are the honest answer to "what would an
island actually be for on this phone": **haptics and the tuned parts of
audio.** Both are narrow, both degrade to something usable rather than
nothing, neither is a critical backend, and in both cases the vendor's value
really is opaque tuning policy rather than a protocol.

That is a much shorter list than the mechanism's prominence in LLP 0137 and
0142 would suggest, and worth saying plainly.

## Fingerprint: the case that looked cleanest and wasn't

Fingerprint reads as the textbook island: a proprietary matcher, a narrow
enroll/match interface, and a failure mode where you type your PIN. That
analysis is wrong about where the vendor code runs.

Android's CDD requires fingerprint matching to happen inside a TEE or on a
chip with a secure channel to one, and requires that identifiable fingerprint
data never be readable outside it. So the matcher is a **trustlet in the
secure world**, and the userspace HAL is a comparatively thin client. Per LLP
0012, Qualcomm's secure world is QTEE — proprietary, reached from Linux
through the generic TEE ioctl layer and `/dev/tee*`, with an object-based
protocol riding SCM/SMC calls, and with signature enforcement on secure-world
firmware that makes replacement a research path rather than a plan.

Two consequences:

1. **A Tier 4 sandbox does not contain the interesting part.** The trustlet is
   outside any userspace boundary, exactly as a Tier 3 kernel module is —
   the reasoning behind LLP 0142 redline 8 applies to the secure world too.
   An island around the fingerprint HAL would produce a containment claim
   that is not true.
2. **The dependency is shapes 1 and 3, not 4** — a signed trustlet plus the
   QTEE object protocol. The native path is host-stack work over `qcomtee`,
   which LLP 0012 already identifies as open question 3 ("what is the minimum
   viable Qualcomm host stack?").

Fingerprint on this device (`goodix_fp.ko`, with `ro.vendor.sensor.udlight_sensor_support=true`)
also has a kernel-module half and a display-coupled illumination half, the
latter sitting inside the Bar A display path. It is a three-boundary problem,
and the island addresses none of the three.

## What the island is actually good for

If Tier 4 is outside the reference-device ceiling and the eligible list is two
comfort features, the mechanism looks over-specified. It is not — it is
mis-framed as a backend.

**As an instrument it is the best tool in the repo for the hardest problem we
have.** LLP 0132 proposes a trace oracle: boot stock with maximum tracing,
watch the HAL do the dance, decode an ordered action list, replay the
deterministic part. LLP 0142's Tier 4 execution floor already specifies a
strictly better version of that: a dedicated unprivileged UID with all
capabilities dropped, `no_new_privs`, mount/PID/network namespaces, a seccomp
allowlist, a device-node and sysfs allowlist enforced by cgroup-v2 BPF, and a
broker that records every library load, IPC use, property, file, device, and
operation while failing closed on anything undeclared.

Run the vendor daemon in that and you do not get a backend — you get the dance
with a default-deny boundary around it, where LLP 0132 would only get
observation. LLP 0142 says this directly: "observation is not enforcement …
a permissive broker may discover behavior during authorized reconnaissance,
but promotion requires a default-deny boundary that rejects it." The
reconnaissance posture is the valuable one.

The D3 history is the argument. Roughly 150 experiments were spent partly
because nobody could see which preconditions stock satisfied, and the two
findings that ended it — an unloaded `i2c-msm-geni.ko` and an emission
counter that measured the wrong thing — are exactly the class of fact a
broker log surfaces immediately. Under LLP 0155, where bring-up speed is now
a product requirement rather than a preference, an instrument that shortens
that loop is worth more than a backend that ships on a Community-tier device.

**As a product mechanism its only real home is Community/Basic tier** — a
device Expose supports but does not hold to the reference bar, where an
islanded backend and a documented limitation beat no support at all.

## Tensions this document does not resolve

- **The exclusions land on exactly the high-value cases.** Camera 3A and the
  modem are where an island would buy the most and are both forbidden by LLP
  0104's authority note. That is a defensible quality stance, but it means the
  native-only rule, not the island, is what decides whether Expose gets a
  competitive camera and a working phone. LLP 0089's "native-only for critical
  subsystems" deserves re-examination on its merits at some point, with the
  cost stated rather than assumed.
- **Reference-tier Tier 4 has no path short of a Decision that revises the
  ceiling.** LLP 0137's table says so explicitly. If a reference-phone
  subsystem ever genuinely needs an island, the honest move is to change the
  ceiling deliberately, not to reclassify the subsystem.
- **Shape 3 is unpriced.** Reimplementing QMI/QRTR sensor access, the QTEE
  object protocol, and eventually modem QMI is the load-bearing bet of this
  whole analysis, and no LLP prices it. Under LLP 0155's cadence commitment
  that price matters a lot, because shape-3 work is the kind that generalizes
  across devices and shape-2 work is the kind that does not.

## Open questions

1. Does Linux see a Qualcomm sensor service over QRTR/QMI on this device? The
   collector and checklist exist; the probe has not run on a Linux boot.
   (Carried from `docs/nothing-sensor-driver-map.md`.)
2. Has the QRTR-bus / Sensor Manager IIO series merged since the last check,
   and does it cover SSC generations this recent?
3. What is the minimum viable `qcomtee` host stack, and does it get far enough
   to reach a vendor biometric trustlet at all? (LLP 0012 open question 3.)
4. Does the Nothing WLAN path map to `ath11k`, `ath12k`, or a downstream-only
   host driver? (Carried from `docs/driver-study-initial-notes.md`.)
5. Is the audio split as clean as assumed — does native ASoC give usable PCM
   without vendor ACDB data, or is the calibration load-bearing for basic
   output?
6. What haptics part does the Nothing 4a Pro use, and is its waveform library
   data (shape 1) or policy (shape 4)? Only a vendor `bootargs` echo has been
   observed so far.

## Sources

- LLP 0137 permitted substrate tiers, vendor-compatibility island definition,
  and posture eligibility table.
- LLP 0142 hard redlines, Tier 4 execution containment floor, and escape levels.
- LLP 0104 authority note (2026-07-25) on native-only critical backends.
- `docs/nothing-sensor-driver-map.md`; stock sensor-service baseline
  `20260428T233625Z`; `docs/driver-study-initial-notes.md` §1, §5, §8.
- LLP 0012 §4.1 (QTEE and the mainline Linux path), §4.4, open question 3.
- Android CDD biometric requirements: <https://source.android.com/docs/security/features/biometric>
- QRTR bus and Qualcomm Sensor Manager IIO drivers (LWN): <https://lwn.net/Articles/1016590/>
- Sensor Manager IIO patch series v2: <https://lkml.org/lkml/2025/7/10/453>
