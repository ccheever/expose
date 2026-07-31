# N-CLEAR DRM profile static reconstruction

**Date:** 2026-07-31 UTC

**Scope:** read-only local evidence and stock-DTBO analysis

**Device activity:** none
**Credit:** static input evidence only; no item-12 or physical-pixel credit

## Outcome

The retained evidence is sufficient to pin the N-CLEAR connector, CRTC, plane,
core atomic properties, CRTC out-fence property, format, and the semantic
`1260x2800x120vid` timing tuple for the selected stock DTBO. It does **not**
contain a directly captured 68-byte `drm_mode_modeinfo` artifact. The canonical
bytes below are therefore a deterministic reconstruction, not an attested
kernel readback.

This distinction is binding for the Linux DRM transport: the reconstructed
bytes may be used in host fixtures and to prepare a later reviewed profile, but
must not be represented as a captured N-CLEAR mode blob or enabled as a
production device binding until the exact stock build/kernel/DTBO/slot identity
and the whole profile are admitted.

## Directly observed route and properties

The retained N-CLEAR serial evidence at
`/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T143323Z-d6-clear-drm-rm69260-mode120-fence-offsets-acm-134-orchestrator/host-serial-console/serial-read.txt`
(SHA-256
`9ed275563d27e692eeb86dc071601529fde805ca5d0afa3a320b36cee487f4da`)
records:

- connector `62`;
- CRTC `164`;
- primary plane `86`;
- mode name `1260x2800x120vid`;
- clock `524275`, visible area `1260x2800`, refresh `120`, flags `0`, and
  type `8`; and
- `XR24` support on plane `86`.

Linear-modifier support is independently decoded in
`/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T232823Z-d6-clear-drm-rm69260-sgm-mode60-hid-068/logcat-last-all.txt`
(SHA-256
`a94aa6d5d6d794aed43572edfa1f615559817e6762300fdd56a7df2b61367dc8`):
its `IN_FORMATS` record for plane `86` lists `XR24` and exactly one modifier,
`mod=0x0`, with the all-formats mask.

The successful `TEST_ONLY` plus real nonblocking atomic transaction retained at
`/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T105053Z-d6-clear-drm-rm69260-panel-feature-reset-in-null-stock-min-fences-hid-114/logcat-last-all.txt`
(SHA-256
`d41e44a748e035c45c0511886729ab5b0e2f649fe5a30e5b1ecf27457ccdbb59`)
records the exact standard property IDs:

| Object | Property | ID |
| --- | --- | ---: |
| connector | `CRTC_ID` | 20 |
| CRTC | `MODE_ID` | 23 |
| CRTC | `ACTIVE` | 22 |
| CRTC | `OUT_FENCE_PTR` | 19 |
| plane | `FB_ID` | 17 |
| plane | `CRTC_ID` | 20 |
| plane | `SRC_X`, `SRC_Y`, `SRC_W`, `SRC_H` | 9, 10, 11, 12 |
| plane | `CRTC_X`, `CRTC_Y`, `CRTC_W`, `CRTC_H` | 13, 14, 15, 16 |

Property ID `20` is legitimately reused on two different DRM objects. The
same run records a successful real atomic return and a signaled CRTC out-fence
(`fd=9`, `ret=1`, `revents=0x1`). This supports a typed, bounded
`OUT_FENCE_PTR` completion policy; it does not prove physical scanout.
That success occurred in a larger stock-min-fence transaction carrying
additional connector/CRTC properties and an `AB24` framebuffer. It does not
prove that the proposed reduced, linear-`XR24`, standard-property host profile
alone will complete or scan out.

## Stock-DTBO timing derivation

The stock `dtbo_a` readback is:

- path:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_dtbo_a_dtbo.img`;
- SHA-256:
  `3dd46f9a9b85f84d00ed224f69552ac91115cb1f224241e5dd361d7a2d346ce2`;
- retained selector: `androidboot.dtbo_idx=49`.

Extracted entry `49` is 243,370 bytes with SHA-256
`7d2757c94259210d877d02ff22a0cbc6905d6e9dd61b766be5dd0223562340f2`.
Its selected RM69260 `timing@0` supplies:

- horizontal visible/front/pulse/back/skew: `1260/204/4/12/0`;
- vertical visible/front/pulse/back: `2800/88/2/62`;
- refresh: `120`.

Combining those reviewed DT values with the live clock/name/flags/type gives:

| Field | Value |
| --- | ---: |
| `clock` | 524275 |
| `hdisplay`, `hsync_start`, `hsync_end`, `htotal`, `hskew` | 1260, 1464, 1468, 1480, 0 |
| `vdisplay`, `vsync_start`, `vsync_end`, `vtotal`, `vscan` | 2800, 2888, 2890, 2952, 0 |
| `vrefresh`, `flags`, `type` | 120, 0, 8 |
| `name` | `1260x2800x120vid` |

The reconstructed 68-byte little-endian Linux-UAPI value is:

```text
f3ff0700ec04b805bc05c8050000f00a480b4a0b880b00007800000000000000080000003132363078323830307831323076696400000000000000000000000000000000
```

Its SHA-256 is
`de4fc14b20e4357eb4a7ad2b2a3249ed670c2b57b0823d7fe88565ca95fc110a`.
Both the bytes and this hash are **derived evidence**.

## Admission boundary

Numeric DRM object and property IDs are registration-order and build-specific
ABI facts. A later N-CLEAR binding must:

1. bind this profile to the exact admitted stock build, kernel, DTBO, slot, and
   item-12 module/firmware identity;
2. compare the kernel's complete 68-byte mode and every named property at the
   pinned IDs, without runtime discovery or substitution;
3. admit an exact full connector/CRTC/plane request before device use; the
   current reduced standard-property vector is a proposed host profile, not a
   directly observed successful union, while existing evidence rejects the
   plane-only and no-`ALLOW_MODESET` alternatives;
4. use one real nonblocking atomic submission and the bounded out-fence
   completion path, with no retry or fallback; and
5. keep this record classified as static provenance until an attended run
   supplies physical-pixel evidence.
