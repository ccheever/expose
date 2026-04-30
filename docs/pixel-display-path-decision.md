# Pixel 10 Pro XL Display Path Decision

Status: Draft
Date: 2026-04-29
Related: LLP 0120, LLP 0108, LLP 0124, docs/pixel-s0p-platform-device-diagnostic.md

## Decision

Current classification: **Path B for display-driver locality; Pixel has a human-observed D3 visible DRM/KMS path, but is not D6-complete**.

Under LLP 0120's D1 display categories, Pixel 10 Pro XL is not a Path A/fbcon lucky case on current evidence. The stock display stack is a vendor-module DRM/KMS path: Verisilicon display DRM on `card0`, Google panel/connector helpers, MIPI DSI/CDPHY helpers, a G2D DRM node on `card1`, and a PowerVR GPU node on `card2` / `renderD128`.

The console substrate is also not a framebuffer-console path today. Stock Android exposes `/sys/class/drm` and `/dev/dri`, while `/sys/class/graphics`, `/dev/fb0`, `/dev/tty0`, and `/dev/tty1` are absent. Pixel D3-facing work should therefore target a bounded DRM/KMS text renderer and explicit visibility/control evidence, not fbdev/VT.

This is a D1a stock-artifact and stock-Android decision plus D1b retained-marker evidence. The no-handoff probes proved recoverability, and the later handoff-marker probes proved Expose-owned PID 1 can load the bounded Pixel storage/display module list before stock init. The DA9188 GPIO, SLG/BMEA, and payload-dispatch follow-ups then produced `/sys/class/drm/card0`, `/dev/dri/card0`, the panel links, and a successful atomic nonblocking target commit before stock init in the handoff-marker lane. The attended no-handoff visible-hold run then showed `Expose D3 DRM` and color bars on the built-in Pixel display.

This is a major Pixel promotion for D3 display. It is still not a D6 promotion: Pixel has not yet shown USB keyboard input, an on-screen interactive shell, or persistent rootfs writes, and the no-handoff run still relies on human visual observation rather than a live host control channel.

## LLP 0120 vs LLP 0124 Name Mapping

This document uses two separate path namespaces:

- **LLP 0120 D1 Path B:** Pixel display bring-up depends on stock/vendor display modules, module order, firmware/init resources, or stock-compatible KMI. This is the display-driver locality verdict in this document.
- **LLP 0124 PowerVR Path B:** a proprietary PowerVR userspace blob on Linux as a bounded research probe. This is not proven or approved here.

For D6, Pixel may be able to draw text through the display DRM device without solving the full PowerVR acceleration problem. For a real Expose graphics stack, LLP 0124 still applies: a maintainable Pixel answer would need an open Linux-first PowerVR stack if one exists, while proprietary PowerVR userspace remains only a bounded research path.

Do not treat "stock Android graphics works" as an Expose graphics decision.

## Evidence

Pinned stock inventory bundle:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/display-input-inventory/20260429T053127Z-d1a-stock-display-input/
```

Stock facts from that bundle:

- device: `mustang`
- build: `CP1A.260405.005`
- `ro.hardware.egl=powervr`
- `ro.hardware.vulkan=powervr`
- physical display: `1080x2404`, density `390`
- SurfaceFlinger active mode: `1080x2404 @ 120 Hz`
- higher-resolution mode also exposed: `1344x2992 @ 120 Hz`
- display model: `BMEA-A0D-00`
- drm_hwcomposer display name: `google-mtea`
- RenderEngine: GLES/Ganesh, with `PowerVR D-Series DXT-48-1536`
- `vulkan_renderengine: false`
- HWC devices: `vs-drm` on `card0`, `drm_g2d` on `card1`

Stock DRM nodes:

```text
/sys/class/drm/card0 -> .../sswrp_dpu@ec00000:display-subsystem/drm/card0
/sys/class/drm/card0-DSI-1
/sys/class/drm/card0-DP-1
/sys/class/drm/card0-Writeback-1
/sys/class/drm/card0-Writeback-2
/sys/class/drm/card0-Writeback-3
/sys/class/drm/card1 -> .../sswrp_g2d@3f200000/3f350000.g2d_core/drm/card1
/sys/class/drm/card1-Writeback-4
/sys/class/drm/card2 -> .../34f00000.gpu0/drm/card2
/sys/class/drm/renderD128 -> .../34f00000.gpu0/drm/renderD128
```

Stock device nodes:

```text
/dev/dri/card0
/dev/dri/card1
/dev/dri/card2
/dev/dri/renderD128
```

`/sys/class/graphics`, `/dev/fb0`, `/dev/tty0`, and `/dev/tty1` are absent in the stock capture.

## Module Inventory

The vendor-kernel-boot ramdisk inventory is:

```text
/home/ccheever/expose-build/images/pixel-vendor-kernel-boot-inventory-manual-20260429T014627Z/ramdisk/lib/modules/
```

Relevant `modules.load` entries there include:

```text
3    drm_display_helper.ko
146  gs-drm-connector.ko
147  gs-panel.ko
148  panel-gs-simple.ko
149  mipi-dsi2h.ko
151  mipi-cdphy.ko
152  vs_drm.ko
182  goog_touch_interface.ko
184  touch_bus_negotiator.ko
185  touch_offload.ko
195  panel-gs-cm4.ko
196  panel-gs-km4.ko
197  panel-gs-tk4b.ko
198  panel-gs-tk4c.ko
199  panel-gs-bmea.ko
200  panel-gs-flea.ko
201  panel-gs-fleb.ko
202  panel-gs-tg4c.ko
```

Important aliases:

```text
google,gs-mtea -> panel_gs_bmea
google,gs-bzea -> panel_gs_bmea
verisilicon,display-subsystem -> vs_drm
verisilicon,dsi-encoder -> vs_drm
verisilicon,dc9x00-mipi-dsi2h -> vs_drm
google,drm_connector -> gs_drm_connector
synopsys,dw-mipi-cdphy -> mipi_cdphy
dw-mipi-dsi2h -> mipi_dsi2h
```

Additional live stock modules are in `vendor_dlkm.img`:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/vendor_dlkm.img
```

Relevant `vendor_dlkm` load-order entries:

```text
71   panel-gs-s6e3hc4.ko
72   drm_g2d.ko
86   pvrsrvkm.ko
95   cl_dsp-core.ko
96   cs40l26-core.ko
97   cs40l26-i2c.ko
98   snd-soc-cs40l26.ko
109  syna_touch.ko
```

Relevant `modinfo` facts:

- `vs_drm.ko`: VeriSilicon DRM driver; depends on `gs-drm-connector`, `google_icc`, `google_pm_qos`, `tzprot`, `mipi-dsi2h`, and `drm_display_helper`.
- `panel-gs-bmea.ko`: Google BMEA panel driver; aliases `google,gs-mtea` and `google,gs-bzea`; depends on `gs-panel`.
- `mipi-dsi2h.ko`: DW MIPI DSI2 host controller; depends on `gs-drm-connector`.
- `mipi-cdphy.ko`: DW MIPI CDPHY; depends on `gs-drm-connector`.
- `drm_g2d.ko`: G2D DRM driver; aliases `google,g2d-drm-device`; depends on `google_icc`, `google_pm_qos`, and `gs-drm-connector`.
- `pvrsrvkm.ko`: Pixel PowerVR GPU driver; aliases `google,lga-gpu` and `platform:rgx`; depends on `iif`, `slc_pt`, Trusty/GTC/DVFS/stat helpers, and related Pixel support modules.

The first bounded display module list is:

```text
scripts/pixel-10-pro-xl-stage0-display-drm-core.modules.load
```

It intentionally uses the proven S0.P UFS closure plus the vendor-kernel-boot DRM/display controller and active BMEA panel modules. It does not include `vendor_dlkm` modules such as `pvrsrvkm.ko`, `drm_g2d.ko`, `panel-gs-s6e3hc4.ko`, or `syna_touch.ko`, because the current Pixel `init_boot` wrapper module loader reads from `/lib/modules` in the early ramdisk and does not yet mount `vendor_dlkm` read-only.

Prepared handoff-only packaging artifact:

```text
/home/ccheever/expose-build/images/pixel-d1a-display-drm-core-handoff-001/init_boot.img
sha256=76f78ab7bda282cc2db5d8de0a8777183590cc24426762e605e6051338eb7c3b
```

This artifact is useful for build/package validation and a bounded handoff module-load smoke. It is **not** a D1b no-handoff display proof. An attempted pre-keyboard-status build against the current Pixel poll-handoff wrapper correctly failed because `EXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS` requires `POLL_NO_HANDOFF`, USB control, and USB control bind. That is now the wrapper gap to close before a true D1b Pixel phone probe.

Prepared no-handoff/pre-keyboard D1b artifact:

```text
/home/ccheever/expose-build/images/pixel-d1b-display-drm-core-prekbd-nohandoff-001/init_boot.img
sha256=047c2de0722c3d98f08a8fcfe931773d73bc5bb3ce37c0d57daeb954605bc552
build_log=/home/ccheever/expose-build/images/pixel-d1b-display-drm-core-prekbd-nohandoff-001/build.log
```

This artifact packages `WRAPPER_MODE=expose-init-poll-no-handoff-with-build-prop`
with a 45-second poll window, pmsg evidence, explicit `/dev`, by-name inspection,
the display DRM core module list above, UFS driver diagnostics, read-only
storage/control, bootloader exit, HID gadget control/status, and
`EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS=1`. Ramdisk verification confirms these
entries are present:

```text
init
init.expose-stock
expose-tool
expose-rc
expose-modules.load
```

`/init` and `/expose-tool` are static AArch64 ELFs. The payload rc is
`scripts/pixel-10-pro-xl-stage0-d1b-prekeyboard.rc`; it is inventory-only and
does not run the DRM smoke renderer.

First D1b phone run, 2026-04-29 UTC:

```text
runner_summary=/home/ccheever/expose-build/images/pixel-d1b-prekeyboard-20260429T060721Z.summary.txt
postrestore_evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T061414Z
probe_init_boot_sha256=047c2de0722c3d98f08a8fcfe931773d73bc5bb3ce37c0d57daeb954605bc552
probe_boot_sha256=38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3
active_slot=b
```

The runner flashed `init_boot_b`, booted the source-built common/GKI `boot.img`
with `fastboot boot`, and waited 180 seconds for the no-handoff probe to return
to fastboot. That wait timed out, but a later host poll saw Pixel serial
`58160DLCQ001ZL` in fastboot as `Mass Storage` with USB ID `18d1:4ee0` and
product `Pixel 10 Pro XL`. Stock `init_boot_b` was then restored manually and
Android returned to `sys.boot_completed=1` with `ro.bootimage.build.id=CP1A.260405.005`.

The run therefore proves a recoverable Pixel no-handoff attempt, not D1b display
success. The post-restore capture did not retain useful `EXPOSE-STAGE0`,
pre-keyboard, pmsg, pstore, dmesg, or previous-boot logcat evidence, and the
Linux build host cannot currently read the expected HID/input endpoints without
privilege. D1b.P remains pending until the next Pixel run has a reliable same-boot
or retained evidence channel.

Prepared Linux-ACM D1b artifact, 2026-04-29 UTC:

```text
/home/ccheever/expose-build/images/pixel-d1b-display-drm-core-prekbd-acm-nohandoff-001/init_boot.img
sha256=34f398d65e89b38ca2a21399e9dbeca5d273da6983a6d36d190e0e5e29544e32
build_log=/home/ccheever/expose-build/images/pixel-d1b-display-drm-core-prekbd-acm-nohandoff-001/build.log
```

This is the same bounded D1b inventory payload and S0.P/display module list, but
it binds CDC ACM (`Expose Stage0 Console`, `1d6b:0104`) instead of vendor HID.
That is a better fit for `build-machine` once Linux udev permissions are fixed,
because the host can use `scripts/monitor-linux-usb-serial-console.sh` to send
`status` and capture the returned pre-keyboard display lines. The Pixel D1b
runner now also has `ENABLE_LINUX_ACM_MONITOR=1` to start that monitor during
the no-handoff wait and record the monitor paths in the run summary.

The permission setup/audit script is:

```text
scripts/setup-expose-stage0-linux-usb-permissions.sh
```

The pre-install build-machine audit showed `rules_present=0` and Expose-like
`hidraw` nodes as `root:root 0600`; `ccheever` was already in `plugdev`, so the
intended fix was to install the staged udev rules with sudo before the next
Pixel D1b run.

ACM/role-force follow-up, 2026-04-29 UTC:

```text
udev_audit=rules_present=1
plain_acm_summary=/home/ccheever/expose-build/images/pixel-d1b-prekeyboard-20260429T065306Z.summary.txt
plain_acm_monitor=/home/ccheever/expose-build/images/pixel-d1b-prekeyboard-20260429T065306Z.acm-monitor/summary.txt
plain_acm_result=no_handoff_fastboot_return=1, fastboot_return_product=mustang, fastboot_return_slot=b, acm_result=no_device
roleforce_artifact=/home/ccheever/expose-build/images/pixel-d1b-display-usb-drm-core-prekbd-acm-roleforce-nohandoff-001/init_boot.img
roleforce_sha256=ee49052aedc8225acf5b48a67f7a06685d9643ef321c1057de2a11f26e6e7920
roleforce_build_log=/home/ccheever/expose-build/images/pixel-d1b-display-usb-drm-core-prekbd-acm-roleforce-nohandoff-001/build.log
roleforce_summary=/home/ccheever/expose-build/images/pixel-d1b-prekeyboard-20260429T072319Z.summary.txt
roleforce_postrestore=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T072939Z
```

The role-force artifact was built on Hetzner Builder 1
(`expose-builder-pixel-a`) and copied back to the Linux build machine for the
phone run. It adds `scripts/pixel-10-pro-xl-stage0-display-usb-drm-core.modules.load`,
which extends the proven UFS/display module list with the stock Pixel USB role,
TCPC, eUSB2, and `dwc3-google` module closure from `vendor_kernel_boot`, and it
enables USB role-force/driver diagnostics with Pixel paths
`c450000.usb3`, `c400000.dwc3`, `c410000.usb_phy`, and `goog_usb_role_sw`.

Both ACM attempts were recoverable but did not produce same-boot evidence:

- plain ACM returned to Pixel fastboot after 266 seconds, restored stock
  `init_boot_b`, and returned Android to `sys.boot_completed=1`, but
  `/dev/ttyACM*` never appeared and post-restore logs retained no
  `EXPOSE-STAGE0` or pre-keyboard markers.
- role-force ACM returned to Pixel fastboot after 335 seconds, restored stock
  `init_boot_b`, and returned Android to `sys.boot_completed=1`, but
  `/dev/ttyACM*` again never appeared. The poll log saw Pixel as
  `18d1:4ee0` at fastboot return with serial `58160DLCQ001ZL`, while the ACM
  monitor ended `result=no_device`.

This consumes the planned Pixel evidence-channel fix. The named blocker is now
the Pixel same-boot evidence/control route, not storage or stock display
classification: CDC ACM did not enumerate even after Linux udev, Tensor USB
module loading, and Pixel USB role-force diagnostics. D1b.P still has no
authoritative no-handoff display inventory.

## Input Inventory

Stock input facts from the pinned inventory:

- touchscreen: `synaptics_tcm_touch`
- path: `/dev/input/event1`
- sysfs path: `/sys/devices/platform/db33000.spi/spi_master/spi20/spi20.0`
- location: `synaptics_tcm/touch_input`
- unique ID: `google_touchscreen`
- video device: `/dev/v4l-touch0`
- Android viewport: `1080x2404`, density `390`
- hardware keys: `gpio_keys` at `/dev/input/event0`

The touch stack is also vendor-module based:

- `syna_touch.ko` lives in `vendor_dlkm.img`, aliases `synaptics,tcm-spi`, and depends on `goog_touch_interface`.
- `goog_touch_interface.ko`, `touch_bus_negotiator.ko`, and `touch_offload.ko` live in the vendor-kernel-boot ramdisk module set.

Touch is not required for D6, but this inventory matters for later Pixel interaction work.

## Interpretation

Pixel's stock display surface is DRM/KMS-oriented, not fbdev/VT-oriented:

- `card0` is the primary display controller path (`vs-drm`).
- `card1` is G2D.
- `card2` / `renderD128` is the PowerVR GPU.
- The active panel identity is consistent with `google-mtea` / `BMEA-A0D-00`, which maps to the `panel-gs-bmea.ko` alias set.
- The stock pipeline uses Android HWC and PowerVR userspace, but D6 only needs text on the built-in panel, not GPU acceleration.

That question is now answered in the handoff-marker lane: Expose's `init_boot`
wrapper can load enough of the stock display path before stock init to expose
`/sys/class/drm/card0`, `/dev/dri/card0`, and the primary DSI/panel links. The
remaining Pixel display question is whether that KMS success can be converted
into physically visible text under no-handoff with a reliable evidence/control
channel.

## Handoff Marker Result

An aggressive follow-up used the proven Pixel `init_boot` wrapper lane instead
of the failed no-handoff USB evidence route. Builder 1 produced two
poll-handoff artifacts with boot-property retained pre-keyboard markers:

```text
/home/ccheever/expose-build/images/pixel-d1b-display-usb-drm-core-prekbd-handoff-props-001/init_boot.img
sha256=f007f12692699e757306ed13af58ff910a29c30efedba8c0517e3422b3eb7e1e

/home/ccheever/expose-build/images/pixel-d1b-display-usb-drm-core-prekbd-handoff-props-final-001/init_boot.img
sha256=11d2f4dc5c6801136de48edd649720f2383c34e6dc5b28de1388026728fe94d5
```

Both runs flashed `init_boot_b`, temporarily booted the common/GKI probe
`boot.img`, captured Android-visible `ro.bootimage.expose.*` markers, restored
stock `init_boot_b`, and returned to Android. The final-sample run retained the
tick-20 pre-handoff state:

```text
summary=/home/ccheever/expose-build/images/pixel-d1b-display-usb-drm-core-prekbd-handoff-props-final-001/run-20260429T-prekbd-handoff-final.summary.txt
early_evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T085103Z
late_evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T085123Z
ro.bootimage.expose.modload=43
ro.bootimage.expose.modfail=0
ro.bootimage.expose.prekbdtick=20
ro.bootimage.expose.prekbddrm=1
ro.bootimage.expose.prekbddrmsample=version
ro.bootimage.expose.prekbdc0s=0
ro.bootimage.expose.prekbdc0d=0
ro.bootimage.expose.prekbddri=0
ro.bootimage.expose.prekbdfb0s=0
ro.bootimage.expose.prekbdfb0d=0
```

Interpretation: Pixel storage/UFS is strong in this lane, but the stock-KMI
display module closure still does not produce `/sys/class/drm/card0`,
`/dev/dri/card0`, fbdev, or VT console before stock init. The named blocker is
now display bind/probe completion, not just evidence retention.

## Display Driver Diagnostic Result

The next handoff-marker run added a targeted platform-device/driver-bind
diagnostic for the display stack and kept the same automatic stock restore
discipline:

```text
/home/ccheever/expose-build/images/pixel-d1b-display-driver-diag-handoff-props-001/init_boot.img
sha256=55ef38580ae938f8cd6ad17437d0e065ecfe6e5bb66db70ef13963d8f7c3bcd2
summary=/home/ccheever/expose-build/images/pixel-d1b-display-driver-diag-handoff-props-001/run-20260429T-display-driver-diag.summary.txt
early_evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T090749Z
late_evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T090810Z
```

The run loaded 43 modules with zero failures, kept UFS/by-name/storage healthy,
restored stock `init_boot_b`, and returned Android to `sys.boot_completed=1`.
The retained display facts were:

```text
ro.bootimage.build.uuid=expose-v7-by88-ml43-mf0-ufsb1-dc0-dd0-dp1-ds1-pc0
ro.bootimage.expose.dispdiag=1
ro.bootimage.expose.dispdrv=1
ro.bootimage.expose.dispdrvsample=vs-drm
ro.bootimage.expose.dispsub=1
ro.bootimage.expose.dispsubb=1
ro.bootimage.expose.dispdsi=0
ro.bootimage.expose.dispdsib=0
ro.bootimage.expose.disppanel=0
ro.bootimage.expose.disppanelb=0
ro.bootimage.expose.dispcard0=0
ro.bootimage.expose.dispcard0dev=0
ro.bootimage.expose.dispdefdp=1
ro.bootimage.expose.dispdefdsi=1
ro.bootimage.expose.dispdefec=1
ro.bootimage.expose.dispdefsample=dp-encoder__icc_gsw__ee00000.dc9x00_platform:_supplier_icc_gmc_not_ready_debug_kinfo__efd8000.d
```

Interpretation: `vs-drm` is registered, the display subsystem exists and is
bound, and the missing `card0` path is now tied to a concrete supplier chain:
`dp-encoder` / `icc_gsw` is waiting on `icc_gmc` for the `ee00000.dc9x00`
platform path. This is not a missing-`google_icc.ko` finding; stock module
inventory shows `google_icc.ko` aliases both `google,icc-gmc` and
`google,icc-gsw`, and the current module list already loads `google_icc.ko`.

A stock Android platform-device inventory after restore names the next exact
probe targets:

```text
icc_gmc
icc_gsw
ee00000.dc9x00
efd8000.dsi2host
sswrp_dpu@ec00000:display-subsystem
sswrp_dpu@ec00000:dp-encoder
sswrp_dpu@ec00000:gs-dsi0-connector
sswrp_dpu@ec00000:gs-dsi1-connector
```

## Aggressive Supplier Bind Results

The follow-up work used the same handoff-marker lane, built on Builder 1 and
run on `build-machine` with automatic stock `init_boot_b` restore. The probe
series materially advanced the Pixel display stack, but still did not produce
`/sys/class/drm/card0` before stock init:

```text
pixel-d1b-display-icc-bind-handoff-props-001
sha256=5766f076e0566675053defa5a243c2238387f13d74f4bd84f56964a1b1f3fe9a
result=manual bind attempted; icc_gmc/icc_gsw and ee00000.dc9x00 still unbound

pixel-d1b-display-icc-irm-handoff-props-001
sha256=7396aa97fa5a9fb3e7f1e47c2c356164b48e339013efb5794bc72dfb9dae7458
result=icc_gmc and icc_gsw bound to google-icc; ee00000.dc9x00 remained blocked

pixel-d1b-display-dc9-suppliers-handoff-props-001
sha256=8eb7cc077ecdea9cc1f196df347e99a5e8acb7af2aae1b65dad937c7f0bea05a
result=ee00000.dc9x00 bound to vs-dc; next blocker was dsi2host.0 / s2dos07x02@0x60

pixel-d1b-display-dsi-i2c-handoff-props-001
sha256=dbb3ca879bdf06553838ee12b346881a00f331f2a24066d98bd989e1152cfd5c
result=I2C/regulator additions kept dsi2host bound but still produced no card0

pixel-d1b-display-mipi-panel-bind-handoff-props-001
sha256=59ca13e6df4f59a9a8102964f3dd033640a510a6f26dbc2d1d0df4967222bbca
result=MIPI child existed but did not bind to panel-gs-bmea; still no card0

pixel-d1b-display-dpu-block-bind-handoff-props-001
sha256=5d3351f782f1b07def9546196d9cd422ace7cbb689f09de122361db618f79680
result=both CDPHY nodes and all four DPU FE/BE/WB blocks bound; vs_dp/dp-encoder remained unbound
```

The latest retained markers are the current Pixel display baseline:

```text
ro.bootimage.build.uuid=expose-v10-by88-ml54-mf0-ufsb1-dc0-dd0-dp1-ds1-ib1-md0-x2-y4-pc0
ro.bootimage.expose.dispcard0=0
ro.bootimage.expose.dispcard0dev=0
ro.bootimage.expose.dispiccgmcb=1
ro.bootimage.expose.dispiccgswb=1
ro.bootimage.expose.dispdc9b=1
ro.bootimage.expose.dispd2hb=1
ro.bootimage.expose.dispcdphyb=2
ro.bootimage.expose.dispdpub=4
ro.bootimage.expose.dispdp=1
ro.bootimage.expose.dispdpb=0
ro.bootimage.expose.dispmdsi=1
ro.bootimage.expose.dispmdsib=0
ro.bootimage.expose.dispexact=g=google-icc_s=google-icc_c=vs-dc_h=dw-mipi-dsi2h-vs_p=-_m=-_x=2_y=4
ro.bootimage.expose.dispdefsample=dsi2host.0_
```

Interpretation at this point in the sequence: the earlier ICC/DC blocker was
cleared, and the remaining named blocker had narrowed to
`sswrp_dpu@ec00000:dp-encoder` failing to bind to `vs_dp` before stock init.
The next section supersedes that blocker.

## DA9188/BMEA Card0 Result

The next display-substrate follow-up added the missing DA9188 GPIO and
SLG/BMEA-related closure. That cleared the remaining pre-stock-init display
bind path in the handoff-marker lane:

```text
artifact=/home/ccheever/expose-build/images/pixel-d1b-display-da9188-gpio-bmea-slg-handoff-props-001/init_boot.img
sha256=9a51407d81bebf1cea3807ed7be52752f3d538c527e96d92ccf589be232502a1
summary=/home/ccheever/expose-build/images/pixel-d1b-display-da9188-gpio-bmea-slg-handoff-props-001/run-20260429T-display-da9188-gpio-bmea-slg.summary.txt
evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T134020Z
evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T134030Z
```

Retained facts:

```text
/sys/class/drm/card0=1
/dev/dri/card0=1
driver=vs-drm registered/bound
dsi2host=bound
panel=panel-gs-bmea
panel_compatible=google_gs-mtea
primary_panel_link=present
dsi0_panel_link=present
da9188_gpio=bound
slg_core_regulator_gpio=bound
module_failures=0
```

Interpretation: the old `icc_gmc` / `icc_gsw` / `vs_dp` / panel supplier path is
no longer the current Pixel display blocker. Pixel now has a real pre-stock-init
primary KMS surface in the handoff-marker lane.

## Card0 KMS Payload Results

The first payload run used the fixed payload dispatch path to inventory the
primary KMS target while still handing off to stock init:

```text
artifact=/home/ccheever/expose-build/images/pixel-d1b-display-card0-inventory-control-handoff-props-002/init_boot.img
sha256=a4e5ad41b6e8bc0eac5cedf4e399c0c76486ec827450ccb2aa9c4ab7c311d710
summary=/home/ccheever/expose-build/images/pixel-d1b-display-card0-inventory-control-handoff-props-002/run-20260429T-display-card0-inventory-control.summary.txt
evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T140227Z
evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T140238Z
```

It discovered the target tuple:

```text
connector=497
encoder=468
crtc=31
plane=252
mode=1344x2992
format=XR24
paydrminv=r=ok_st=planes_c=2_e=5_k=4_p=14_t=497:468:31:252:1344x2992:XR24
```

The targeted smoke payload then used that tuple:

```text
artifact=/home/ccheever/expose-build/images/pixel-d1b-display-card0-target-postmin-handoff-props-001/init_boot.img
sha256=1002911f46be9fdc5ce492406ed7663fa8dba7f345b12211ce4afb38a2f32901
summary=/home/ccheever/expose-build/images/pixel-d1b-display-card0-target-postmin-handoff-props-001/run-20260429T-display-card0-target-postmin.summary.txt
evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T140900Z
evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T140910Z
```

Retained payload result:

```text
paydrmtgt=r=ok_st=atomic_child_m=target-atomic-child-nonblock_t=497:31:252:1344x2992:XR24:504:e0
```

Interpretation: Pixel has crossed the software KMS gate in the handoff-marker
lane. `/dev/dri/card0` exists, the primary display target is identifiable, and a
dumb-buffer atomic `TEST_ONLY` plus child nonblocking real commit returned
success (`errno=0`). Physical visibility and no-handoff retention remain
separate gates.

## No-Handoff Visibility Results

Two no-handoff follow-ups intentionally avoided stock init after programming the
Pixel target:

```text
visible_artifact=/home/ccheever/expose-build/images/pixel-d3-card0-visible-nohandoff-bootloader-001/init_boot.img
visible_sha256=f94b946b61d32ddbc0bb7ca8b5f618996fa5355710f4e0e670e128ca44003f77
visible_summary=/home/ccheever/expose-build/images/pixel-d3-card0-visible-nohandoff-bootloader-001/run-20260429T-visible-nohandoff.summary.txt
visible_recovery=/home/ccheever/expose-build/images/pixel-d3-card0-visible-nohandoff-bootloader-001/recovery-watch-20260429T1425Z.log

acm_artifact=/home/ccheever/expose-build/images/pixel-d3-card0-acm-nohandoff-bootloader-001/init_boot.img
acm_sha256=d48196a455de545daa773e4505a484d65b335353ada7f1c371cd57cedb351fd1
acm_summary=/home/ccheever/expose-build/images/pixel-d3-card0-acm-nohandoff-bootloader-001/run-20260429T-acm-nohandoff.summary.txt
acm_monitor=/home/ccheever/expose-build/images/pixel-d3-card0-acm-nohandoff-bootloader-001/run-20260429T-acm-nohandoff.acm-monitor
```

Both runs were recoverable: Pixel eventually returned to fastboot as serial
`58160DLCQ001ZL`, product `mustang`, stock `init_boot_b` was restored, and
Android returned to `sys.boot_completed=1` on `CP1A.260405.005`. The second run
used a 600-second fastboot-return window and completed inside it.

No no-handoff internal marker survived. The data marker at
`/data/local/tmp/expose-stage0-marker.txt` was absent after restore,
`/debug_ramdisk/expose-stage0-marker.txt` was absent, production Android did
not expose useful pmsg/pstore/dmesg/previous-logcat data, and the ACM monitor
ended `result=no_device`.

Interpretation: Pixel no-handoff display attempts are recoverable, but further
unattended no-handoff repeats have low value until there is a better live or
retained evidence channel, or until an operator can observe the panel during
the visible hold.

The attended rerun converted that into a positive D3 display result:

```text
summary=/home/ccheever/expose-build/images/pixel-d3-card0-visible-nohandoff-bootloader-001/run-20260429T200158Z-attended-visible.summary.txt
postrestore_evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T201021Z
human_observed_display=1
human_observed_display_note=Expose D3 DRM and a bunch of colors
human_observed_display_utc=20260429T200338Z
human_observed_display_cycle=1
human_observed_display_cycle_note=cycled to a different boot screen, then returned to rainbow EXPOSE D3 DRM screen
human_observed_display_cycle_utc=20260429T200910Z
no_handoff_fastboot_return=1
fastboot_return_product=mustang
fastboot_return_slot=b
postrestore_boot_completed=1
```

Pixel returned to fastboot after 458 seconds, restored stock `init_boot_b`, and
booted stock Android again. The D1b no-handoff runner now defaults
`WAIT_FOR_FASTBOOT_RETURN_SECONDS=600` and keeps an additional 600-second
recovery watch after a primary timeout before declaring the run unrecovered.
This matches the observed Pixel return timing and reduces the need for a
separate manual watcher.

## D4 Keyboard-Observe Runs

Builder 1 produced the first Pixel D4 keyboard-observe no-handoff artifact:

```text
label=pixel-d4-card0-keyboard-observe-nohandoff-001
init_boot_sha256=011106793652ebfbdb64155a0b773d7e8c6b2daa135d55f5f4e646ab6f738706
build_log_sha256=93d20c3de12f7c52df4f74a62dd44c168fb15ccebfd087784fe828f47f5a2dc1
run_summary=/home/ccheever/expose-build/images/pixel-d4-card0-keyboard-observe-nohandoff-001/run-20260429T202823Z-attended-d4-keyboard.summary.txt
```

The payload keeps the Pixel DRM text surface active, writes candidate Pixel
USB-C role-switch paths to `host`, opens `/dev/input/event*`, and renders evdev
keyboard observations on screen. The attended run is inconclusive for D4:
cleanup found the Pixel absent from `build-machine` `adb`/`fastboot`, and the
only `18d1:4e11` device visible on the host was the Nothing phone. The manual
restore watcher later caught Pixel fastboot, restored stock `init_boot_b`, and
booted stock Android on slot `_b`.

Treat this as a D4 payload/display-stability and recovery datapoint plus a
physical topology miss, not as a negative keyboard result.

The powered hub/keyboard topology was later proven under stock Android: Pixel
charged through the hub and accepted typing from the USB keyboard. The attended
rerun with the same D4 artifact still did not reach the D4 renderer:

```text
run_summary=/home/ccheever/expose-build/images/pixel-d4-card0-keyboard-observe-nohandoff-001/run-20260430T091950Z-attended-d4-keyboard-hub.summary.txt
postrestore_evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260430T094739Z
human_observed_display_note=colored Google G logo; one bootloader-like screen with yellow exclamation and small white text; returned to colored G; never saw EXPOSE/rainbow stripes
result=display_regression_before_keyboard
postrestore_sys_boot_completed=1
postrestore_slot_suffix=_b
```

This second run is also not a keyboard failure. It shows the first D4 RC was too
aggressive because it forced Pixel USB role-switch paths to `host` before the
known-good D3 DRM commit. Builder 1 therefore produced a safer D4b artifact
that preserves the D3 visible sequence first and only attempts host-role writes
inside the post-commit keyboard-observe loop:

```text
label=pixel-d4-card0-keyboard-afterdrm-nohandoff-001
init_boot_sha256=b41c1eb4b8e39e656220bff40a068853f3b3105e24a4fd0d67c37d8e50f0871c
build_log_sha256=60d929f3d0109f53db942b0977c2e3ebea442cd6b8440d6273ca1d97cf4497d1
```

## Next Probe

Pixel should now be treated as a D3-visible co-lead candidate. The next useful
Pixel step is to run `pixel-d4-card0-keyboard-afterdrm-nohandoff-001`
attended. Keep Pixel on the build-machine cable until the D4 screen is visible;
then move Pixel USB-C to the powered hub, keep the keyboard in the hub, and
record whether keypresses update the on-screen `EVENTS`/`LAST` fields. The run
should use the same serial-pinned recovery watcher and avoid any pre-DRM USB
host-role forcing.

Any further Pixel builds should run on the Hetzner builders, then be copied to
`build-machine` only for serial-pinned physical phone orchestration. Pixel is
not D6-complete and should not start destructive writable-rootfs work until a
Pixel-specific persistence/recovery decision exists.

## Serial Discipline

The Linux build machine also has Nothing phones attached. Every Pixel command must pin:

```text
ANDROID_SERIAL=58160DLCQ001ZL
FASTBOOT_SERIAL=58160DLCQ001ZL
adb -s 58160DLCQ001ZL ...
fastboot -s 58160DLCQ001ZL ...
```
