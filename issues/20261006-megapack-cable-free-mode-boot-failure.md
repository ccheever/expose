# Megapack cable-free (`EXPOSE_CABLE_FREE=1`) images never reach the launcher

Opened 2026-10-06. Related: [LLP 0169](../llp/0169-n-black-megapack-demo.guide.md).

## What happened

The final5 `*-cold` images were flashed to `boot_a` on N-BLACK, N-BLACK-CASE
and N-SILVER. After a physical power cycle, every phone looped between the
Nothing logo and the bootloader. A temporary `fastboot boot` of the same
images also failed, and those phones fell back to stock Android.

The `*-cold-diag` images from the same build boot every time, either way. They
differ in three places:
- `EXPOSE_CABLE_FREE=0` instead of `1`
- the `expose-tool-cold-diag` binary instead of `expose-tool-cold`
- the lab and stage0 time caps

So the failure is in the cable-free build mode (the cold `expose-tool` and/or
`expose-init`). Flashing is not the cause. No cable-free image had ever been
booted before 2026-10-06: the earlier "cable-free" validation used the
`-cold-diag` variant.

## Workaround used for the demo

Each phone keeps stock `boot_a` and temporary-boots a `-cold-diag`-style image
with `LAB_MAX_SECONDS=0` and `STAGE0_CONTROL_SECONDS=2147480000`
(`final5-nblackcase-backup`, `final5-nsilver-backup`), or the tethered
`final5-nblack`. Once the launcher is up, the phone keeps running with the
USB cable removed (checked by hand on N-BLACK). The backup flavours came from
an uncommitted copy of the finalimg build script,
`scripts/build-final5-backup-tmp.sh`, on Builders 2 and 3, with their
expose-init pins updated.

## Next steps

- Temporary-boot `final5-nblack-cold` with a USB console added back, but
  keep `EXPOSE_CABLE_FREE=1`, and find where init or the payload exits.
- Before trusting a flashed image, prove it with a physical power cycle on
  the exact flashed image. A sibling diagnostic variant is not enough.
