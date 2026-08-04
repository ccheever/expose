# N-CLEAR reserved-memory analysis for the item-12 second sink

**Date:** 2026-08-04
**Authority:** Gate A-0 signed 2026-08-04T14:37:47Z
(`20260804T113940Z-…-v2-device-sourced.md`, `determination: affirmative`)
**Precondition addressed:** #1, "no N-CLEAR physical memory range proven safe"
**Type:** host/static analysis only. No device was contacted.

## Source

Build-identical bytes from N-SILVER (`00339362A000940`), per the owner's
2026-08-04 item-12 determination. Analysed:
`roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-silver-20260414/ReadBack_COM3_-0x7085ea1d_vendor_boot_a_vendor_boot.img`.

Header facts: `VNDRBOOT` v4, page size 4096, `dtb_size` 8,375,491 at image
offset 9,056,256, containing **19 concatenated FDT blobs**. Analysis uses
**index 2**, matching the retained `ro.boot.dtb_idx=2` observation.

## Findings

### 1. Forty-three fixed reserved-memory regions, all below 4 GiB

The lowest is `gunyah_hyp_region` at `0x80000000`; the highest ends at
`0xff980000` (`llcc_lpi_region`). Full map captured in the analysis run.

### 2. Ramoops has no fixed address — this is the load-bearing finding

`/reserved-memory/ramoops-region` carries **no `reg`**. It has:

```
size        = 4096K
no-map      = yes
alloc-ranges = 0x0000000100000000 .. (unbounded)
```

So the 4 MiB ramoops region is **dynamically allocated at boot, from above
4 GiB**. Its address cannot be known statically and may move between boots.

`/soc/qcom_ramoops` sets `console-size = 2048K`, `pmsg-size = 2048K`,
`mem-type = 2`. Sink 0 (`/dev/pmsg0`) is therefore a 2 MiB area inside that
dynamically-placed region.

Two consequences:

- **A fixed sink-1 carve-out below 4 GiB cannot collide with ramoops**, since
  ramoops is constrained to `0x100000000` and above. That is a real
  simplification.
- **A fixed carve-out above 4 GiB would risk collision** with the dynamic
  allocation and should be avoided unless ramoops is also pinned.

### 3. No `/memory` node in the DTB

DRAM bank base and size are supplied by the bootloader at runtime, so total
DRAM cannot be derived from this DTB. Any candidate must still be confirmed to
lie inside populated DRAM on the target.

### 4. Twelve candidate gaps

Gaps between fixed reserved regions, ≥128 KiB (the contract requires a
64 KiB-aligned region of 64 KiB–1 MiB):

| Gap start | Gap end | Size | Between |
|---|---|---:|---|
| `0x81300000` | `0x81a00000` | 7,168K | cpucp / xbl_dtlog |
| `0x81a40000` | `0x81c00000` | 1,792K | xbl_dtlog / aop_image |
| `0x81f00000` | `0x82200000` | 3,072K | smem / cpucp_scandump |
| `0x82460000` | `0x824a0000` | 256K | pmic_minii_dump / pvm_fw |
| `0x84800000` | `0x84a00000` | 2,048K | qdss_apps / dsm_partition_1 |
| `0x94ea0000` | `0x94f00000` | 400K | gpu_microcode / camera |
| `0x96880000` | `0x97000000` | 7,680K | soccp / wpss |
| `0x9e800000` | `0xa6400000` | 126,976K | adspslpi / wlan_msa |
| `0xa7000000` | `0xb8000000` | 278,528K | wlan_msa / xbl_ramdump |
| `0xb81c0000` | `0xd8000000` | 522,496K | xbl_ramdump / tz_merged |
| `0xd8600000` | `0xf3800000` | 444,416K | tz_merged / trust_ui_vm |
| `0xfc800000` | `0xff800000` | 49,152K | oem_vm / llcc_lpi |

## Recommendation, and its limits

**Prefer a large gap well away from the firmware band.** The gaps below
`0x82800000` sit among XBL, AOP, TZ, and SMEM carve-outs — the region most
actively used by the boot chain, and therefore the likeliest to be written
during a warm reset. The gaps at `0xa7000000`, `0xb81c0000`, and `0xd8600000`
offer hundreds of megabytes of margin and are far from firmware structures.

Leading candidate: **`0xb81c0000`**, 64 KiB-aligned, in a 522 MiB gap, with
`xbl_ramdump_region` immediately below it as a natural boundary marker.

**These gaps are ordinary Linux RAM today.** They are unreserved, so the
kernel allocates from them. Using one means adding a `no-map` reserved-memory
carve-out, which is exactly what the emergency-record driver does.

### What this analysis does and does not establish

**Does:** non-overlap with every fixed reserved region in the selected DTB,
and non-collision with ramoops.

**Does not:** prove the bootloader will not write the range, and does not
prove warm-reset retention. Both were already named as underivable from DT
(`docs/d6-fleet/stock-kmi-item-12-host-preflight.md:94-97`). They remain
bench questions and are precondition #3.

### Gaps in this analysis

- **DTBO entry 49 was not parsed.** The selected overlay may add or modify
  reserved regions. Any candidate must be re-checked against the merged
  base+overlay tree before it is committed to a build.
- Kernel command line may add further carve-outs at runtime.
- Only DTB index 2 was examined; the other 18 blobs were not compared.

## Next step

Parse DTBO entry 49, merge with base DTB index 2, re-check the leading
candidate against the merged tree, then supply
`STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR` and
`STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE` to a build. Note LLP 0153 may make
this moot: a storage-backed sink would retire this precondition entirely.
