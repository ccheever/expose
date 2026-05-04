# 20260504T084145Z N-SILVER Panel-Feature Reset Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained cross-lane evidence
Classification: display blocker refinement; no phone run

## Purpose

Close the stale Silver branch for another `ResetPanelFeatures` or
panel-feature null-commit run. The tempting stock evidence is the repeated
`DRMPanelFeatureMgr::MarkForNullCommit` log surface and the CRTC panel-feature
properties exposed on connector `62` / CRTC `164`.

## Inputs

- `docs/nothing-phone-4a-pro-display-path-decision.md`
- `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`
- Retained Clear reset-family evidence:
  - `20260430T100557Z-d6-clear-drm-rm69260-panel-feature-reset-crtc-hid-108`
  - `20260430T101040Z-d6-clear-drm-rm69260-panel-feature-reset-in-null-hid-111`
  - `20260430T102111Z-d6-clear-drm-rm69260-panel-feature-reset-in-null-sweep-hid-112`
  - `20260430T103253Z-d6-clear-drm-rm69260-panel-feature-reset-in-null-subset-hid-113`
  - `20260430T104906Z-d6-clear-drm-rm69260-panel-feature-reset-in-null-stock-min-fences-hid-114`
- Stock Android oracle logs:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle/20260430T035523Z-clear-stock-display-on-oracle-087/logcat-d.txt`
- Static `libsdedrm.so` decode:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/analysis-debugdata/libsdedrm-panel-feature.disasm.txt`

No phone command was run.

## Findings

The live panel-feature inventory is already known. CRTC `164` exposes the SPR,
DEMURA, RC, boot-plane, and demura-backlight feature properties, and earlier
stock Android logs repeatedly show `DRMPanelFeatureMgr::MarkForNullCommit`
marking feature ids including `8` and `20`.

That evidence does not leave a fresh Silver phone variable. Clear run `108`
tried the individual ResetPanelFeatures-style CRTC writes for seven exposed
properties; every standalone `TEST_ONLY` failed with `EINVAL`, while the
foreground AB24/all-plane anchor still accepted and Android recovered.

Clear run `111` then folded all seven reset properties into the null commit and
failed pre-null `TEST_ONLY`. Run `112` isolated the invalid member to
`SDE_DEMURA_BOOT_PLANE_V1`; the other reset properties accepted in the null
`TEST_ONLY` shape. Run `113` removed the boot-plane member, accepted both the
pre-null null commits and the foreground AB24 target commit, and still left
`num_bl_frames=0`, no bounded `framedone`, and RM state returning with
`CTRL_ENGINE = OFF`.

Static `libsdedrm.so` decode then narrowed the stock ResetPanelFeatures path
for this panel to the SPR init and DEMURA init pair. Clear run `114` used that
stock-mapped pair inside the null commit, added stock retire/out-fence requests
around both null and target commits, and all four atomic steps returned `0`.
The returned fence fds signaled and Android returned with
`sys_boot_completed=1`, but the display-start signals stayed dark:
`VSYNC=0`, measured frame count zero, `num_bl_frames=0`, no bounded
`framedone`, and post-RM `CTRL_ENGINE = OFF` / `VIDEO_ENGINE = OFF`.

The stock `MarkForNullCommit` log lines are therefore not a new payload by
themselves. They are either covered by the reset-family masks above or still
need a concrete generated dirty-feature payload, not another mask sweep or
zero/null property write.

## Decision

Close N-SILVER panel-feature reset/null-commit probes as a D6 display-start
candidate. Do not build another Silver run whose only new input is
`ResetPanelFeatures`, individual CRTC panel-feature zero writes,
all-property reset-in-null, no-boot-plane reset-in-null, the stock SPR/DEMURA
reset pair, stock fences around that pair, or stock `MarkForNullCommit` log
presence.

Reopen only if source or retained stock evidence names a generated
panel-feature payload/value that differs from the already-tested reset masks
and explains the missing vendor frame-accounting path.

## Next

N-SILVER remains source-only. The next useful Silver work should continue below
the already-crossed KMS/DSI/vblank/CRTC-event path and name a stock side effect
that can plausibly arm frame-done, retire, or `num_bl_frames` progression.
