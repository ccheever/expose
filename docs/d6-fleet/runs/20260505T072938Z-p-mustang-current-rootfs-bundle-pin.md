# 20260505T072938Z P-MUSTANG Current Rootfs Bundle Pin

Lane: `P-MUSTANG`
Attention: unattended
Status: blocked, host artifact refreshed
Classification: host-side rootfs artifact prep; no phone payload

## Purpose

Refresh Porcelain's reviewed Pixel D6 metadata-rootfs staging bundle to the
current P-MUSTANG source ref after the 018 DP-altmode t+28 and payload-retention
guard commits.

This does not authorize a Pixel metadata write. No `adb`, `fastboot`, flash,
boot, reboot, board edit, lock mutation, `say`, or phone-side write was run.

## Bundle

Local path:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260505T072938Z-p-mustang-d6-metadata-rootfs-current-source
```

Build-machine path:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260505T072938Z-p-mustang-d6-metadata-rootfs-current-source
```

Manifest highlights:

```text
label=p-mustang-d6-metadata-rootfs-current-source
target_lane=P-MUSTANG
target_serial=58160DLCQ001ZL
target_product=mustang
target_dir=/expose-metadata/d6
payload_bytes=2369136
busybox_sha256=78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9
source_ref=ab5a58e7b91fabba75f95ec72bf9e69a8b341dce
rootfs_doc_path=docs/pixel-rootfs-target-decision.md
```

Local hashes:

```text
78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9  d6/bin/busybox
7fd0b6f3481f876d1a65e40a46bf15134f1c4a9c622efa5737398e0de19b77fa  d6/evidence/README.txt
aee49e9bc1f77630787d7e6507bc77f537b067df4ea11afb033ebf25f40458ac  d6/init
dc6bd16f6198212c572bc5f3db1897bcb36c44a9ed5ecf7881bf8158174026fb  d6/marker.txt
c105711933c615cde60d82ea7a45dbb13db8e729223fa2bd1665f4f1e20c63ff  p-mustang-d6-metadata-rootfs-current-source.tar
```

Build-machine hashes differ only for marker/tarball path and timestamp fields;
the staged BusyBox, README, and init payload hashes match:

```text
78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9  d6/bin/busybox
7fd0b6f3481f876d1a65e40a46bf15134f1c4a9c622efa5737398e0de19b77fa  d6/evidence/README.txt
aee49e9bc1f77630787d7e6507bc77f537b067df4ea11afb033ebf25f40458ac  d6/init
8f02d6e8ee0ebe21e0f1fdf7aae7af9a6b1f84155da2ce8c631a0cdf56866ffc  d6/marker.txt
0a7562b1846240477a30e3d5c8539434b4c492191170c7e2d2753b1b1bc48449  p-mustang-d6-metadata-rootfs-current-source.tar
```

## Review

Local and build-machine review both passed:

```text
pass_count=42
gap_count=0
result=PASS
```

The P-MUSTANG intake default now points at this bundle and expects:

```text
rootfs_expected_source_ref=ab5a58e7b91fabba75f95ec72bf9e69a8b341dce
rootfs_expected_doc_path=docs/pixel-rootfs-target-decision.md
```

## Result

Porcelain is still not D6-complete. The rootfs staging bundle is current-source,
reviewed, mirrored on build-machine, and ready for a future explicitly approved
Pixel metadata write after keyboard/display proof. The minimum next P-MUSTANG
step remains the attended 018 module/bind audit before any rootfs persistence
claim.
