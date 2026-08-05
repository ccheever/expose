# Rung 1 D3 Module Contract — Proposal for Review

**Status:** proposal awaiting owner review. Not a reviewed contract.
**Date:** 2026-08-05

The rung-1 build blocked on three artifacts the noncredit assembler refuses to
derive: the D3 module list, its closure, and the auxiliary-input plan. That
refusal is correct — see `docs/nothing-rung1-n-silver-build-manifest.md`.

This records what was **recovered** rather than authored, and the narrow delta
that still needs a human decision.

## The contract was recovered, not reconstructed

The golden image `~/vblank-run/exactphone163.img` on `build-machine`
(sha256 `0331cc6c…77ee`, byte-verified against the D3 record) carries its
initramfs compiled into the kernel. Extracting it yields the **actual files
used by the run that put Exact on the panel**, not an inference from them:

| Recovered | Size | Note |
| --- | ---: | --- |
| `/expose-modules.load` | 2,816 B | The real D3 load order, 171 entries |
| `/expose-rc` | 6,491 B | The real D3 payload script |
| `/expose-init` | 597,976 B | Stage0 init as run |
| `/expose-tool` | 991,192 B | Payload tool as run |
| `/expose-drm-presenter` | 12,003,224 B | |
| `/drm-probe` | 654,128 B | |
| module closure | 172 files | Includes `/expose-extra-modules/expose_sgm_force_regulators.ko` |

Extraction command, which labels its own output as artifact-derived and cannot
be silently consumed by `validate`:

```sh
python3 tools/noncredit-boot-assembler/noncredit_boot_assembler.py \
    propose-d3-inputs --image ~/vblank-run/exactphone163.img \
    --output-dir ~/n-silver-rung1/d3-proposal
```

## What the recovered order tells us

Load order positions of interest, out of 171:

| # | Module | Why it matters |
| ---: | --- | --- |
| 14 | `bootinfo.ko` | An `ft3683g` dependency, already present |
| 123 | `i2c-msm-geni.ko` | The module whose absence cost ~150 D3 experiments |
| 124 | `sgm38120-regulator.ko` | The panel bias rails |
| 147 | `hapticdrv.ko` | **Already loaded by D3** |
| 170 | `panel_event_notifier.ko` | The other `ft3683g` dependency, already present |
| 171 | `msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:` | Panel comes up last |

Two things follow. `hapticdrv.ko` is already in the image, so rung 1b needs no
new module — only a control backend, consistent with
`docs/nothing-haptics-glyph-driver-findings.md`. And because `msm_drm` is last,
appending touch after it **automatically satisfies** the ordering requirement
from `docs/nothing-focaltech-touch-driver-findings.md`: the DRM panel must
exist before `ft3683g` probes, or the driver binds and its IRQ stays silent.

## The proposed delta — the actual decision

Three modules appended after position 171. Nothing removed, nothing reordered.

| Order | Module | Rationale |
| ---: | --- | --- |
| 172 | `spi-msm-geni.ko` | Touch is on SPI (QUPv3 SE8, 12 MHz). Absent from the D3 list — D3 needed no SPI bus. |
| 173 | `touchpanel_event_notify.ko` | Declared `ft3683g` dependency; absent from D3. |
| 174 | `ft3683g.ko` | The FocalTech driver. Its other two dependencies, `bootinfo` and `panel_event_notifier`, are already at 14 and 170. |

All three are available on `build-machine` at
`~/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/selected-extract/vendor_dlkm/lib/modules/`.

**KMI:** all three report `vermagic=6.6.92-android15-8-maybe-dirty-4k`,
identical to the 171 modules already loading successfully in the D3 image. The
touch delta therefore carries the same KMI risk as what already works, not an
additional one. That risk is real but precedented; a refusal must be recorded
with module and errno, never overridden.

## What is still a human decision

1. **Is the recovered archive order the intended loader order?** For the 171 it
   is the file the successful run used, which is strong. For the appended three
   it is this document's proposal.
2. **Are all 172 recovered modules the D3 closure**, or does the artifact
   contain unrelated contents that should not be re-declared?
3. **Which recovered auxiliary files are genuine necessities.** Several are
   runtime binaries the new build replaces — `expose-init`, `expose-tool`,
   `drm-probe` — and must come from the new build, not the artifact.
4. **Whether appending is sufficient**, or whether touch needs a pinctrl or
   regulator supplier not implied by the three modules above.
5. Any LLP 0137 necessity or dependency audit. The proposal makes **no**
   qualification claim.

## Limits

Provenance is build `2603231635` against an installed `2601281407`; the same
transfer assumption recorded in the FocalTech and haptics findings applies.
Recovery proves what the D3 run contained. It does not prove that the same set
plus three modules produces a working touch path — that is what the attended
run tests.
