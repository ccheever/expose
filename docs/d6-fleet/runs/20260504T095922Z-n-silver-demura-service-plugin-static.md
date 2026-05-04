# 20260504T095922Z N-SILVER Demura Service/Plugin Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/static plus retained evidence only
Classification: display blocker refinement / no phone run

## Purpose

Close or reopen the remaining stock demura-service branch after the earlier SDM
decode showed `SetPanelBrightness()` and `PostCommit()` can tail-call
`HandleDemuraScreenRefresh()`.

This pass did not run any phone command. It used extracted vendor demura
artifacts plus retained Clear run evidence. Silver remains on source-only work
with passive inventory current.

## Inputs

- Extracted demura vendor bundle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/demura-vendorimg-extract-20260430T0701Z`
- `libfilefinder.so` SHA-256:
  `273e11b748782c1c6e7391a46f6c126bc8de1cfa77efb85ef65145eb360544bb`
- `libdemura_oem_plugin.so` SHA-256:
  `337abaaf5400aaa390494887ee58534b492f57fc9a626433e3dbf295fcb4a69d`
- `vendor.qti.hardware.display.demura-service` SHA-256:
  `ead23afd4b33a8448cfef5f94238846683c4d699ec292dee664a8ce57993a607`
- `vendor.qti.hardware.display.demura-V1-ndk.so` SHA-256:
  `69150ed6bdd00204127f1cb36f4f25871f6e70a03908b97be3c29dba98292ac9`
- Retained Clear persist probe:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T072016Z-d6-clear-drm-rm69260-demura-persist-read-hid-100`
- Retained Clear demura/backlight foreground probe:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T092413Z-d6-clear-drm-rm69260-demura-backlight-crtc-hid-107`
- Recovered Clear `154` live DRM report analysis:
  `docs/d6-fleet/runs/20260504T015926Z-n-clear-aiqe-rmclosure-report-analysis.md`

## Static Surface

The demura service is only an AIDL file-finder service:

```text
interface aidl vendor.qti.hardware.display.demura.IDemuraFileFinder/default
```

Its init rc is `oneshot`, `disabled`, and runs as `system:graphics`. Retained
Android logs from Clear `100` and `107` only show init parsing the rc file; no
service start or file-path response was found in those logs.

`libfilefinder.so` exports:

```text
GetFileFinderIntf
DestroyFileFinderIntf
sdm::FileFinderOemExtn::FindFileData(...)
sdm::FileFinderOemExtn::getSrcFilePaths(...)
sdm::FileFinderOemExtn::getFileOTA(...)
```

Its string and disassembly surface resolves demura input files from
`/mnt/vendor/persist/display/` with the names:

```text
demura_config_
demura_signature_
demura_publickey_
```

The service copies three paths back to callers and logs them as config file,
signature file, and public key file. The static path opens those files and
falls back to an OTA lookup only after local open failure. No string names
RM69260, FroggerPro, A069P, DSI, DRM, CRTC, connector, or a selected-panel
payload. The filename suffix is caller input, matching the live `DEMURA_PANEL_ID`
blob value path used by older probes.

`libdemura_oem_plugin.so` exports only OEM demura operations:

```text
DemuraQcPlugIn::SetDemuraHwCaps(...)
DemuraQcPlugIn::SetDemuraConfig(...)
DemuraQcPlugIn::SetDemuraBrightHeadroomRatio(...)
DemuraQcPlugIn::GetTemperatureAllow(...)
DemuraQcPlugIn::ProcessDemuraGainOps(...)
DemuraQcPlugIn::ProcessGlobalGain(...)
DemuraQcPlugIn::ProcessPerCompGain(...)
DemuraQcPlugIn::ProcessGainNullImpl(...)
```

Its strings refer to `/data/vendor/display/`, `demura_`, `_gains`,
`bright_headroom_ratio`, `bright_adj`, `gains[%d]`, and `shadow[%d]`. It does
not import DRM, binder, SDM DAL, or kernel-ioctl symbols. Its role is gain/config
processing after demura files are available, not direct atomic submission.

## Retained Evidence

Clear `100` mounted the persistent partition read-only and listed the live
`persist` root. The `display` directory existed but was empty:

```text
event=payload_list_dir label=persist_display entries=0 observed=0
event=payload_find_path_name label=demura_names hits=0 nodes=296 truncated=0
```

The same run attempted both byte orders of the live panel id seen later in the
DRM inventory. All named config, signature, and public-key files were missing:

```text
demura_config_0122e70000000471
demura_signature_0122e70000000471
demura_publickey_0122e70000000471
demura_config_7104000000e72201
demura_signature_7104000000e72201
demura_publickey_7104000000e72201
```

Clear `154` recovered the live DRM surface with `DEMURA_PANEL_ID` blob
`0122e70000000471`, but reported missing zero blobs for the write-relevant
demura properties:

```text
SDE_DEMURA_INIT_CFG_V3
SDE_DEMURA_CFG0_PARAM2
```

Clear `107` covered the demura/backlight-shaped foreground path with stock
pre-null brightness, stock fence waits, and foreground brightness. The commits
accepted, DSI and Cesta state were live, but the lower display-start signals
remained negative: `num_bl_frames` stayed `0`, userspace `VSYNC=0`, command-DMA
frame fields did not advance, and `actual_brightness=0`.

## Interpretation

The demura file-finder branch is a calibration-file discovery path, not a hidden
selected-RM display-start primitive. On the retained Nothing RM69260 hardware
state, the expected persistent files were absent, the live DEMURA write blobs
were missing/zero, and the OEM plugin surface only computes gain/headroom output
from caller-provided config.

This closes unqualified demura-service, demura-file, demura-gain, and
demura-OEM-plugin probes for the Silver stock-equivalence lane. A future demura
candidate would need a real stock-generated config/signature/public-key file or
a generated `SDE_DEMURA_*` payload, plus proof that it acts below the already
crossed KMS/DSI/vblank/CRTC-frame-event path. Property names, service presence,
or plugin symbols alone are not enough to spend Silver transport.

## Result

No D6 phone gate advanced. N-SILVER remains source-only with no current display
run queued.
