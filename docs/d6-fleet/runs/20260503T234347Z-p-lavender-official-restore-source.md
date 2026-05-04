# 20260503T234347Z P-LAVENDER Official Restore Source

Lane: `P-LAVENDER`
Attention: unattended
Status: positive official source discovery, checksum staging, and factory unpack

## Capsule

- `lane_id`: `P-LAVENDER`
- `label`: `p-lavender-official-restore-source-001`
- `device`: Pixel 10a Lavender, serial `5B281JEA315841`, stock Android product `stallion`
- `host`: `this-mac` for source discovery; `build-machine` for restore-image manifest and partial staging
- `topology`: no phone transport used; no reboot, cable move, screen prompt, fastboot, ADB, flashing, or storage write
- `artifact`: official Google Pixel 10a factory/OTA source URLs, SHA-256 values, and current-build verified restore zips
- `writes`: build-machine manifest files under `/home/ccheever/expose-build/firmware/pixel-10a/restore-images/`; no repo or phone binary payload write
- `restore`: not exercised in this run
- `board_claims`: none; this run does not use phone, ADB, fastboot, USB, operator, or destructive-write resources
- `serial_pinning`: not applicable because no phone command was run
- `stop_conditions`: stop before any bootloader cycle, unlock, flash, sideload, or ambiguous non-official restore source

## Official Source Method

The public DevSite HTML only shows the terms acknowledgement until the
acknowledgement cookie is set. Fetching the official pages with the documented
wall-ack cookies exposed the Pixel 10a `stallion` tables:

```sh
curl -Ls --cookie 'devsite_wall_acks=nexus-image-tos' https://developers.google.com/android/images
curl -Ls --cookie 'devsite_wall_acks=nexus-ota-tos' https://developers.google.com/android/ota
```

Official pages:

- <https://developers.google.com/android/images#stallion>
- <https://developers.google.com/android/ota#stallion>

## Current Stock Build

P-LAVENDER currently reports stock build `BD6A.251031.001.A4`. Official Google
rows for that exact build:

| Kind | URL | SHA-256 |
| --- | --- | --- |
| Factory | <https://dl.google.com/dl/android/aosp/stallion-bd6a.251031.001.a4-factory-7420a527.zip> | `7420a527d57c9f52192c4d54e0add37ae41c87b3f0f5c468b3c467cfc9c33182` |
| Full OTA | <https://dl.google.com/dl/android/aosp/stallion-ota-bd6a.251031.001.a4-babc6d73.zip> | `babc6d7386f898f76a3502ed0818b5ea607e813d5b088208d4efa637047bcadd` |

HTTP metadata from the official downloads:

| Kind | Status | Size | Last-Modified |
| --- | --- | --- | --- |
| Factory | `HTTP/2 200` | `4090324832` bytes | `Thu, 26 Feb 2026 22:18:42 GMT` |
| Full OTA | `HTTP/2 200` | `3228665701` bytes | `Thu, 26 Feb 2026 22:18:42 GMT` |

## Other Official Pixel 10a Builds

| Build | Factory URL | Factory SHA-256 | OTA URL | OTA SHA-256 |
| --- | --- | --- | --- | --- |
| `CP1A.260305.018` | <https://dl.google.com/dl/android/aosp/stallion-cp1a.260305.018-factory-0967f30d.zip> | `0967f30d6b1ff3a52b42b13eec6ee437f2ae56a039c47a35cace341a16e6d205` | <https://dl.google.com/dl/android/aosp/stallion-ota-cp1a.260305.018-c157843a.zip> | `c157843ae2a6d5031008efdafed278ceb4662e38c2827751b900f8e1127951ea` |
| `CP1A.260405.005` | <https://dl.google.com/dl/android/aosp/stallion-cp1a.260405.005-factory-3ad1a9c1.zip> | `3ad1a9c15f8aaaffa69c985b43858ebdf94198ed04caa8ec99d0047ea9c2bc07` | <https://dl.google.com/dl/android/aosp/stallion-ota-cp1a.260405.005-0a525a41.zip> | `0a525a41af41cd1b245f67d6a4c1f2180ac3fdfdbba0a6180f5357a9d987e8ea` |

## Build-Machine Staging

Manifest and expected checksums were written to:

```text
/home/ccheever/expose-build/firmware/pixel-10a/restore-images/20260503T234154Z-official-stallion-bd6a.251031.001.a4/
```

Files present after this run:

```text
manifest.txt
SHA256SUMS.expected
SHA256SUMS.bundle
SHA256SUMS.verify
stallion-bd6a.251031.001.a4-factory-7420a527.zip
stallion-ota-bd6a.251031.001.a4-babc6d73.zip
```

The first single-stream factory transfer was stopped after about 128 MB because
`curl` from `build-machine` was estimating roughly 40 minutes for the first
4.09 GB zip. The partial file was renamed with `.partial` while incomplete,
then superseded by ranged parallel downloads. After final verification, the
partial file was removed.

Final checksum evidence:

```text
stallion-bd6a.251031.001.a4-factory-7420a527.zip: OK
stallion-ota-bd6a.251031.001.a4-babc6d73.zip: OK
```

Verified files:

```text
stallion-bd6a.251031.001.a4-factory-7420a527.zip 4090324832 bytes
stallion-ota-bd6a.251031.001.a4-babc6d73.zip 3228665701 bytes
```

The verified factory zip was then staged into the standard Pixel factory-image
layout:

```text
/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-bd6a.251031.001.a4-factory-7420a527/
```

Staging metadata:

```text
checksum_status=verified
checksum_source=full-sha256
found_image_count=18
flash_all_count=2
```

Factory `android-info.txt` requirements:

```text
require version-baseband=g5400i-250922-251029-B-14352203
require board=stallion
require version-bootloader=stallion-16.4-14387552
```

Boot image checksums from the staged factory layout:

```text
09bc564f9f01937a41debbfff0c960b6c899af2b547fce86d82b5e30934f2b26  images/init_boot.img
8a85344a093154b74f68b4a5e587c87fe023c65403745c2e3e77e2cdc8b0c973  images/boot.img
```

## Result

Official restore-source discovery, current-build checksum staging, and factory
unpack are complete for Pixel 10a `stallion`. P-LAVENDER remains blocked from
D6 probes and flashing because there is still no bootloader-side baseline, no
unlock transition record, and no physical-unit restore proof.
