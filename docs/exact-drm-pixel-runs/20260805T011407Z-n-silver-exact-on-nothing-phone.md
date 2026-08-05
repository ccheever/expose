# Exact runs on the Nothing Phone — no Android userspace

**Date:** 2026-08-05T01:14:07Z
**Lane:** N-SILVER (`00339362A000940`), build `2601281407`, slot `_a`
**Image:** `bootimg-exactphone-n-silver-rust-drm-sgm-force-45s-acm-163`
SHA-256 `0331cc6c5fd7f63917131ab1ea5e77405152ecbb569cd15295b2b947f88477ee`
**Mechanism:** `fastboot boot` (temporary). No partition written.

## Result

**Exact rendered on the Nothing Phone (4a) Pro's built-in panel, through Linux
DRM/KMS, with no Android userspace in the pixel path.** The owner observed and
**photographed** `Count: 0` and then `Count: 1` on the physical display.

Instrument record, complete and without failures:

```text
EXACTPHONE execution=stage0-noncredit identity=procfs-same-binary
           llp_0147_developer_pixel_proof=false llp_0151_credit=false
           drm_contract=strict
EXACTPHONE frame=count-0 atomic_submit=begin viewport=320x240 offset=470,1280
EXACTPHONE frame=count-0 atomic_submit=accepted completion=out-fence hold_seconds=45
EXACTPHONE frame=count-0 hold=complete hold_seconds=45
EXACTPHONE frame=count-1 atomic_submit=begin viewport=320x240 offset=470,1280
EXACTPHONE frame=count-1 atomic_submit=accepted completion=out-fence hold_seconds=45
EXACTPHONE frame=count-1 hold=complete hold_seconds=45
EXACTPHONE execution=stage0-noncredit result=passed
payload_exact_drm_done result=ok timed_out=0 status=0 signal=0
payload_done script=/expose-rc lines=72 failures=0
```

Live profile read from the device by the Rust probe, not reconstructed:

```text
payload_drm_probe_done result=ok connector=62 crtc=164 plane=86
                       mode=1260x2800 format=XR24
```

## The chain

```
Exact kernel/worker
  -> product/exact-adapter
  -> product/scene
  -> product/backend-headless      (software rasterizer, RGBA8)
  -> product/backend-drm           (RGBA8 -> XR24)
  -> product/backend-drm-linux     (DrmSession)
  -> product/backend-drm-linux-sys (LinuxKernelDrm, raw ioctls)
  -> msm / RM69260 AMOLED, 1260x2800
```

Static `aarch64-unknown-linux-musl`, no `PT_INTERP`, running as a stage0
payload under Expose-owned PID 1. No SurfaceFlinger, no HWC, no Android
framework, no vendor display HAL.

## What made it possible, both found the same day

**1. The panel needed power, not different DRM.** The RM69260 is a Flexible
AMOLED with no backlight — pixels are self-emissive off the SGM38120 bias
rails. Roughly 150 experiments accepted commits into a panel whose emission
supplies were closed. Forcing the five rails open lights it
(`20260804T232040Z-n-silver-sgm-force-panel-lit.md`).

**2. Stage0 never had the rails at all.** `i2c-msm-geni.ko` was not loaded, so
i2c bus 0 did not exist, so `/sys/bus/i2c/devices/0-0035` never appeared and
`sgm38120` never bound. Historical "rails at 0 mA" observations were reading
an unbound device.

Also load-bearing: `num_bl_frames` is not an emission proxy on this panel. It
read `0` while the panel was visibly lit. It was the workstream's headline
failure signal and it was measuring the wrong thing.

## The strict DRM contract held against a downstream vendor driver

`LinuxKernelDrm` had only ever run against `vkms` and `amdgpu`, both upstream.
Its contract is deliberately unforgiving: exactly one un-retried atomic submit
per frame, strict out-fence completion, fatal on ambiguous poll results.

It was **not relaxed** for this run, and `msm` accepted both commits with
out-fence completion. That is a meaningful result on its own — the contract is
implementable against a Qualcomm downstream driver, not just upstream ones.

## Claim boundary

This is **assembled developer integration, not credit**, and the payload says
so in its own telemetry.

- **Not LLP 0151 credited pixels.** That requires the N-CLEAR lane; this is
  N-SILVER.
- **Not LLP 0147 `DeveloperPixelProof`.** Stage0 cannot satisfy its systemd
  transient-unit evidence binding, and the stage0 identity path explicitly
  declares `llp_0147_developer_pixel_proof=false`.
- **Not item-12 qualification.** The module archive is `2603231635` against an
  installed `2601281407`; the necessity audit is unsatisfied and `super` is
  still unread.
- **Rail forcing is a diagnostic, not the stock sequence.** What stock does to
  open these rails, and when, remains unknown. A real system needs that
  sequence, not a helper module holding them open.
- **Photographed.** The owner captured both states on the built-in panel:
  `COUNT: 0` and `COUNT: 1`, each showing the `INCREMENT` button, with the
  320x240 viewport visible in the lower-left region of the 1260x2800 display
  consistent with the composited offset (470,1280). Photographic evidence plus
  owner observation plus the instrument record all agree.

## Honest notes

The Ubuntu host `DeveloperPixelProof` path was left exactly as it was —
transient-unit environment, canonical name, single-cgroup suffix — so LLP 0147
evidence is intact. Only the stage0 mode binds identity from procfs instead.

An earlier attempt (`acm-162`) failed with `process cgroup path is absent`,
which was a host evidence contract leaking into the device path rather than a
graphics problem. Its probe against `msm` had already succeeded.

## Evidence

`ccheever@100.126.225.7:~/vblank-run/exactphone163-20260805T011407Z-preserved/`
