# Exact on the Nothing Phone reproduces on a second unit and a different build

**Date:** 2026-08-06
**Unit:** N-PINK (`003163628001520`), build **`2602042215`**, `orange`
**Host:** Minisforum (`100.126.225.7`)
**Image:** `bootimg-exactphone-n-silver-rust-drm-sgm-force-45s-acm-163`
SHA-256 `0331cc6c5fd7f63917131ab1ea5e77405152ecbb569cd15295b2b947f88477ee`
— the *same image* that ran on N-SILVER, unmodified.
**Mechanism:** `fastboot boot` (temporary). No partition written.

## Result

The 2026-08-05 N-SILVER result reproduces on a **different unit running a
different firmware build**, with an identical instrument record:

```text
EXACTPHONE execution=stage0-noncredit identity=procfs-same-binary
           llp_0147_developer_pixel_proof=false llp_0151_credit=false
           drm_contract=strict
EXACTPHONE frame=count-0 atomic_submit=accepted completion=out-fence hold_seconds=45
EXACTPHONE frame=count-0 hold=complete hold_seconds=45
EXACTPHONE frame=count-1 atomic_submit=accepted completion=out-fence hold_seconds=45
EXACTPHONE frame=count-1 hold=complete hold_seconds=45
EXACTPHONE execution=stage0-noncredit result=passed
payload_exact_drm_done result=ok timed_out=0 status=0 signal=0
```

Supporting state, matching Silver exactly:

- SGM rails force-enabled, `expose_sgm_force: enabled SGM_L1M is_enabled=1
  voltage=1000000` (and the other four).
- Live probe of the downstream `msm` driver returned the **same tuple**:
  `connector=62 crtc=164 plane=86 mode=1260x2800 format=XR24`.

## Why this matters

The Silver run could have been explained away three ways. This removes two of
them.

- **Not unit-specific.** Two different physical phones.
- **Not build-specific.** Silver runs `2601281407`; Pink runs `2602042215`.
  The same boot image, byte-identical, works on both.
- The DRM tuple being identical across builds is itself useful: connector 62 /
  CRTC 164 / plane 86 is stable, not a per-build accident.

It also means the SGM bias-rail mechanism is a property of the **hardware**,
not of one firmware build — consistent with the RM69260 being a Flexible
AMOLED whose emission depends on those rails regardless of what software is
above them.

## Limits

- **No visual observation.** Nobody was at the phone; this is the instrument
  record only. The Silver run of the same image was owner-observed and
  photographed, which is what licenses reading these markers as "pixels on the
  panel" — but that inference is inherited, not independently established
  here.
- Still `stage0-noncredit`: not LLP 0151 credit (that requires N-CLEAR), not
  LLP 0147 `DeveloperPixelProof`, and item 12 remains unsatisfied.
- Pink is on the wrong build for item-12 purposes and is unsuitable as an
  artifact source; it is useful precisely because it is the sacrificial unit.
