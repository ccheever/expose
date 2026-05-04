# 20260504T030822Z P-LAVENDER Rootfs Source/Doc Pin

Lane: `P-LAVENDER`
Attention: unattended
Status: host artifact refreshed; D6 still incomplete
Classification: host-side rootfs artifact / no phone payload

## Purpose

Refresh the P-LAVENDER metadata-rootfs bundle so its marker and manifest point
at the Pixel 10a rootfs target decision and the exact repo source revision used
to build the bundle. This does not call `adb`, `fastboot`, reboot, flash, or
write to any phone storage.

## Artifact

- Bundle:
  `/home/ccheever/expose-build/firmware/pixel-10a/d6-rootfs-bundles/20260504T030822Z-p-lavender-d6-metadata-rootfs-source-doc-pin-001`
- Label:
  `p-lavender-d6-metadata-rootfs-source-doc-pin-001`
- Source ref:
  `601d934caedf0c7d55796c519715fc37c4cd5dc5`
- Rootfs decision doc:
  `docs/pixel-10a-rootfs-target-decision.md`
- Target lane/serial/product:
  `P-LAVENDER` / `5B281JEA315841` / `stallion`
- Target directory:
  `/expose-metadata/d6`
- Payload bytes:
  `2369147`
- BusyBox SHA-256:
  `78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9`
- Tarball SHA-256:
  `9153731257679f9964c6de2c4ef9ecd6507300ca7ea484aa5825765a567903d5`
- Manifest SHA-256:
  `35592aee3eb3b92ab40517c8e3b14bb4e503332835cd54e9da4fde9196aab0da`
- `SHA256SUMS` SHA-256:
  `535c9044fa83a5dc757728b5624ef186f0a44d0ce053b70be8da25b87cd18e70`
- Review log SHA-256:
  `f247fcaa820a2ca077a66ebc6ba3bb3207bf245ba1940316224c1a7c260ee490`

## Commands

Build and review:

```sh
cd /tmp/expose-p-lavender-watch
SOURCE_REF=$(git rev-parse HEAD)
OUT=/home/ccheever/expose-build/firmware/pixel-10a/d6-rootfs-bundles/20260504T030822Z-p-lavender-d6-metadata-rootfs-source-doc-pin-001

EXPOSE_BUILD_ROOT=/home/ccheever/expose-build \
TARGET_LANE=P-LAVENDER \
TARGET_SERIAL=5B281JEA315841 \
TARGET_PRODUCT=stallion \
BUNDLE_LABEL=p-lavender-d6-metadata-rootfs-source-doc-pin-001 \
SOURCE_REF=$SOURCE_REF \
ROOTFS_DOC_PATH=docs/pixel-10a-rootfs-target-decision.md \
OUTPUT_DIR=$OUT \
scripts/build-pixel-d6-metadata-rootfs-bundle.sh

EXPECTED_LANE=P-LAVENDER \
EXPECTED_SERIAL=5B281JEA315841 \
EXPECTED_PRODUCT=stallion \
EXPECTED_SOURCE_REF=$SOURCE_REF \
EXPECTED_ROOTFS_DOC_PATH=docs/pixel-10a-rootfs-target-decision.md \
scripts/review-pixel-d6-metadata-rootfs-bundle.sh "$OUT"
```

D6 audit with the refreshed bundle:

```sh
scripts/audit-p-lavender-d6-completion.sh \
  --manifest docs/d6-fleet/templates/p-lavender-d6-claimed-run.manifest.template \
  --rootfs-bundle "$OUT"
```

## Result

Rootfs bundle review:

```text
pass_count=42
gap_count=0
result=PASS
```

D6 audit:

```text
pass_count=6
gap_count=25
audit_result=FAIL_D6_INCOMPLETE
```

## Conclusion

The host-side rootfs bundle is now more specific to P-LAVENDER: it is tied to
the current repo source revision and the Pixel 10a rootfs target decision. This
does not close any on-phone D6 gate. Lavender remains blocked on post-restore
ADB authorization or bootloader transport before recapture, qualification, or
any storage write can run.
