# 20260504T015626Z N-SILVER AIQE Selected-DT Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Close the remaining AIQE uncertainty from the runtime-name correction: whether
the stock boot path selected by this hardware actually merges an MDP catalog
with AI-scaler enabled.

No phone command was run. This pass used retained stock boot-chain readbacks,
retained Android `getprop` / `/proc/bootconfig` evidence, and read-only DTB/DTBO
parsing.

## Inputs

- Stock vendor_boot readback:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_vendor_boot_a_vendor_boot.img`
- `vendor_boot_a` SHA-256:
  `7a6b16e71ccfa4c5c071cd74a43d0beeccbf0c2bf0f177c4459f933ba47b0f36`
- Stock DTBO readback:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_dtbo_a_dtbo.img`
- `dtbo_a` SHA-256:
  `3dd46f9a9b85f84d00ed224f69552ac91115cb1f224241e5dd361d7a2d346ce2`
- Retained boot selector evidence:
  multiple stock Android captures report `ro.boot.dtb_idx = 2` and
  `ro.boot.dtbo_idx = 49`; retained `/proc/bootconfig` chunks also show
  `androidboot.dtbo_idx = "49"` and `androidboot.dtb_idx = "2"`.

## Vendor Boot DTB Parse

The stock `vendor_boot_a` image is vendor_boot header version `4`, page size
`4096`, with vendor ramdisk size `9048545`, DTB section offset `0x8a3000`, and
DTB section size `8375435`. The DTB section contains 19 FDT blobs.

The retained boot selector names DTB index `2`. Parsed vendor_boot DTB index
`2` is:

- model: `Qualcomm Technologies, Inc. Kera SoC`
- compatible: `qcom,kera`
- AIQE / AI-scaler property count: `0`

A scan of all 19 vendor_boot DTBs also found no property names containing
`aiqe` or `aiscaler`.

## DTBO Parse

The stock `dtbo_a` image is an Android DT table with magic `0xd7b7ab1e`, entry
size `32`, entry count `128`, and page size `4096`.

The retained boot selector names DTBO entry `49`. Parsed DTBO entry `49` is the
same selected RM69260 panel overlay already used by the Silver lane:

- offset: `0x738921`
- size: `243370`
- parsed properties: `6866`
- RM69260 hits: `111`
- AIQE / AI-scaler property count: `0`
- selected panel symbol:
  `/fragment@92/__overlay__/qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`

The raw DTBO table does contain AIQE catalog fragments, but they are not in the
selected entry. AIQE / AI-scaler properties appear in 45 entries, with entry
numbers `70..114`. Those entries include MDP fragments such as:

- `qcom,sde-aiqe-has-feature-aiscaler`
- `qcom,sde-dspp-aiqe-aiscaler-version = <0x10000>`
- `qcom,sde-dspp-aiqe-aiscaler-size = <0x7d0>`
- `qcom,sde-dspp-aiqe-aiscaler-off = <0x30000 0xffffffff>`

## Interpretation

The runtime-name correction remains true: if the kernel parses an AI-scaler DT
version of `1`, it can dynamically install `SDE_DSPP_AIQE_AI_SCALER_V1`.

The selected stock boot path does not currently provide that DT catalog. The
selected vendor_boot DTB index `2` has no AIQE properties, and the selected
DTBO entry `49` has no AIQE properties. The AIQE catalog fragments are present
in the raw DTBO image, but only in non-selected entries `70..114`.

## Next Action

Treat AI-scaler as closed for the selected stock `dtb_idx=2` / `dtbo_idx=49`
boot path. Do not spend Silver or Clear transport on an AI-scaler blob write
unless a current live `/proc/device-tree` capture contradicts this static parse
or the board deliberately changes the boot-chain selector. Continue source work
on a different RM69260 panel/video accounting side effect.
