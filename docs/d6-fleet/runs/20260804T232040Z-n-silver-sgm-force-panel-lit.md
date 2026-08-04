# N-SILVER: the panel lights — SGM rail enablement is the D3 blocker

**Date:** 2026-08-04T23:20:40Z
**Lane:** N-SILVER (`00339362A000940`), build `2601281407`, slot `_a`
**Image:** `bootimg-d6-silver-drm-rm69260-sgm-force-vblank-90s-acm-161`
SHA-256 `ee33ffaf07e8a59049122a511c81ebe7263fc3c7bd867e0d3bb07b97cdf1cf5f`
**Mechanism:** `fastboot boot` (temporary). No partition written. Silver
returned to stock Android on the same fingerprint and slot.

## Result

**The panel lit.** With the five SGM38120 rails force-enabled during an
accepted RM69260 commit, the owner observed **colored stripes and
`EXPOSE D3 DRM` text on Silver's built-in panel**, sustained through the hold
and going black at teardown when the foreground DRM fd closed.

This reproduces on N-SILVER what was previously seen only once, on Pink, via
the `060c` SGM force image — and identifies the cause.

### The controlled comparison

| Run | SGM rails | Panel |
|---|---|---|
| ~150 prior D3 runs, and `…-158` yesterday | `use=0, open=0`, 0 mA | **dark** |
| `…-161` (this run) | `use=1, open=1`, `is_enabled=1` | **lit, Expose output visible** |

Rails enabled at their programmed voltages: `SGM_L1M` 1000 mV, `SGM_L2M`
1200 mV, `SGM_L4M` 1792 mV, `SGM_L3M` 2192 mV, `SGM_L7M` 2792 mV, in the
stock-observed order. Commit accepted on connector `62`, CRTC `164`, plane
`86`, `fb=71`, both `TEST_ONLY` and real returning `ret=0`.

The panel is a **Flexible AMOLED**. It has no backlight; pixels are
self-emissive off the bias rails. With those rails closed the panel cannot
emit regardless of what video is delivered — which is exactly what every prior
run demonstrated without recognising it.

## Two findings that change how this workstream should be run

### 1. `num_bl_frames` is not an emission proxy — it was a red herring

**`num_bl_frames` read `0` while the owner was looking at a lit panel.**

That counter has been the headline failure signal across roughly 150
experiments. It does not track emission on this panel. Any past run dismissed
because `num_bl_frames=0` was dismissed on a measurement that cannot answer the
question, and future runs must not use it as the display-up gate.

This also retro-explains yesterday's result
(`20260804T205802Z-n-silver-vblank-discriminator-158.md`): the SDE timing
generator was running at 120.3 Hz because the pipeline was genuinely healthy.
Only panel power was missing.

### 2. Stage0 never had the SGM regulators at all — one module below where anyone looked

Attempt `…-160` showed `expose_sgm_force` failing all five rails with
`err=-19` (`-ENODEV`), and `SGM_L` absent from `regulator_summary` entirely.
Root cause: **`i2c-msm-geni.ko` was not loaded**, so i2c bus 0 never existed,
so `/sys/bus/i2c/devices/0-0035` never appeared, so the `sgm38120` driver
never bound and no SGM regulators were ever registered.

Adding the chain — `pinctrl-msm`, `pinctrl-sun`, `spmi-pmic-arb`,
`qcom-spmi-pmic`, `pinctrl-spmi-gpio`, `nvmem_qcom-spmi-sdam`,
`i2c-msm-geni`, `sgm38120-regulator` — made the device appear and bind
(`DRIVER=sgm38120`, chip reads `SGM_LDO1 value is 0x3e`).

All eight modules were already in the vendor archive. This was a stage0
configuration gap, not a missing artifact.

**Consequence for the historical record:** earlier stage0 observations of
"SGM rails at `use=0, open=0, current=0mA`" may have been reading a device
that was never bound. They are not evidence that stock leaves the rails
closed.

## Limitations

- The visible content is drawn by `expose-tool.c`, the C stage0 payload. This
  is **not** the Rust DRM stack and **not** Exact.
- Owner observation; no photograph was captured this run.
- N-SILVER, not the N-CLEAR credited lane.
- Module archive is `2603231635` against an installed `2601281407`, matching
  the historical probe configuration. Item 12's necessity audit remains
  unsatisfied.
- Force-enabling rails from a helper module is a diagnostic, not the stock
  sequence. What stock does to open them, and when, is still unknown and is
  the next thing to establish.

## Next

The two halves now both work independently: this recipe lights the panel, and
`Exact -> exact-adapter -> scene -> backend-drm -> DrmSession ->
LinuxKernelDrm` produces byte-verified frames on vkms and a visually confirmed
frame on amdgpu. Combining them is bounded integration work rather than open
investigation.

## Evidence

`ccheever@100.126.225.7:~/vblank-run/sgm161-visual-20260804T232040Z-preserved/`
