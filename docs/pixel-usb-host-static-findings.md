# Pixel USB Host Static Findings

Date: 2026-05-01

Scope: LLP 0128 Pixel lane. This note records clean stock-vs-stage0 USB host findings for Pixel 10 Pro XL. It does not include stock blob contents, decompiler output, or proprietary pseudocode.

## Sources

- Stock Android hub oracle: `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-hub-state/20260501T100704Z`
  - `summary.txt`: `899689d37d4a790808d39b065d0ba995ad78ab7ea749df55ef1dd7d053af32f3`
  - `dumpsys-usb.txt`: `0ad8774b72524a59031056f4c4b1f678ed144cf832939b59bc63d9e65a577af1`
  - `sysfs-stock-hub.txt`: `6dd42d0e3fc49d45c310386ccf3b201c6cd3ad1f45aed04d1a962231f472aca4`
- Stock vendor kernel boot module order: `/home/ccheever/expose-build/images/pixel-vendor-kernel-boot-inventory-manual-20260429T014627Z/ramdisk/lib/modules/modules.load`
  - `3dfdaf260f7c711e59bda12a6dbe779c67d9c0f98c27af6c56659c7c42cdeff0`
- Current stage0 Pixel USB module list: `scripts/pixel-10-pro-xl-stage0-display-usb-drm-core.modules.load`
  - `21ab2560273fc75d5e6a15571bb2507c24e325c57bacb6cb4619ee8b29bfdb08`
- Dynamic run summaries: `docs/pixel-display-path-decision.md`

Tool versions:

- `rg`: `ripgrep 15.1.0 (rev af60c2de9d)`
- local `adb`: `Android Debug Bridge version 1.0.41`
- `build-machine` `modinfo`: `kmod version 34.2`
- `build-machine`: `Linux ccheever-minisforum-AI-Series 6.17.0-23-generic #23-Ubuntu SMP PREEMPT_DYNAMIC Sat Apr 11 23:29:57 UTC 2026 x86_64 GNU/Linux`

## Stock Sequence Summary

The working stock Android hub capture has `port0` connected as DFP/source/host. `dumpsys usb` reports `current_mode=dfp`, `power_role=source`, `data_role=host`, `host_connected=true`, `source_power=true`, and the Dell KB216 plus NK87 keyboards as host devices. The sysfs tree has `c450000.usb3` bound to `dwc3-google`, `c400000.dwc3` bound to `dwc3`, `c410000.usb_phy` bound to `google_usb_phy`, `goog_usb_role_sw` present, and an xHCI child at `xhci-hcd.6.auto` with `usb1` and `usb2`.

The stock hub capture also shows the USB gadget side being removed before the host tree appears. That is consistent with a normal DRD transition, but it is not by itself enough to explain the stage0 failure: the stock-role D4 probe already unbound the gadget and requested `port0` source/host without producing xHCI, HID, input events, Caps Lock LED feedback, or screen progress past the USB wait.

The static module-order difference is concrete. Stock `modules.load` places `xhci-sideband.ko` at line 7, `google-role-sw.ko` at line 35, `xhci-goog-dma.ko` at line 36, MAX77759/TCPCI support at lines 38-46, `google-usb-phy.ko` and `google-eusb2-repeater.ko` at lines 102-103, `dwc3-google.ko` at line 105, and `aoc_usb_driver.ko` at line 117. The current stage0 list loads `xhci-goog-dma.ko`, `google-role-sw.ko`, `google-usb-phy.ko`, `google-eusb2-repeater.ko`, TCPCI/MAX77759 modules, and `dwc3-google.ko` in a compressed block at lines 29-44, and omits `xhci-sideband.ko` and `aoc_usb_driver.ko`.

## Working Conclusion

The first unresolved divergence is still before HID and likely before xHCI registration. Stage0 can request visible role state, but the stock host tree is created only when the Pixel Type-C/TCPCI/role-switch policy and DWC3 host transition run through the device model in the stock order. Treat explicit xHCI binding and HID work as downstream until `port0` source/host, partner state, VBUS/source state, and `xhci-hcd.6.auto` creation are tied together in one evidence bundle.

## Candidates

Candidate: pixel-stock-usb-module-order-and-policy-wait
Phase: Type-C / PD partner state
Status: open
Hypothesis: Stage0 loads the right general Pixel USB components, but it compresses or reorders the stock bring-up around role switch, TCPCI/MAX77759, PHY/repeater, and DWC3. The missing side effect is not a raw `port0` role write; it is the stock notifier path that observes partner/source state and then lets DWC3 create `xhci-hcd.6.auto`.
Stock evidence: Stock hub Android reaches `port0` DFP/source/host and creates `c400000.dwc3/xhci-hcd.6.auto`, `usb1`, `usb2`, HID, and input nodes. Stock module order has early `xhci-sideband.ko`, role switch at line 35, TCPCI/MAX77759 at lines 38-46, PHY/repeater at lines 102-103, and `dwc3-google.ko` at line 105.
Stage0 divergent state: D4 stock-role and ladder probes requested source/host through `port0` and Pixel role paths but saw no xHCI child, no HID/input movement, and no keyboard LED proof. The stage0 module list loads PHY/repeater/DWC3 earlier relative to the stock USB policy block and omits `xhci-sideband.ko` and `aoc_usb_driver.ko`.
Paths/functions: `/sys/class/typec/port0/*`, `/sys/class/usb_role/*`, `/sys/devices/platform/simple_usb_bus/c450000.usb3/c400000.dwc3/`, `goog_usb_role_sw`, `scripts/pixel-10-pro-xl-stage0-display-usb-drm-core.modules.load`.
Payload delta: Build one Pixel D4 payload or module list that replays the stock USB module order for the named block, adds `xhci-sideband.ko`, and waits/logs for `port0-partner`, `data_role=host`, `power_role=source`, source power, TCPC driver presence, and `xhci-hcd.6.auto` before the keyboard loop. Do not add a broad new role ladder in the same run.
Proof signal: The post-gadget proof channel or screen shows `xhci-hcd.6.auto`, `usb1`/`usb2`, nonzero HID/input entries, key events, or Caps Lock LED feedback.
Disproof signal: The payload reaches `port0` host/source with partner/source power visible, but `xhci-hcd.6.auto` remains absent and kmsg/durable logs show no DWC3/TCPCI transition or error explaining the absence.
Conflict set: pixel-gadget-soft-connect-wait, pixel-explicit-xhci-bind, any payload that rewrites the same role paths after the stock-order wait.
Confidence: medium

Candidate: pixel-gadget-soft-connect-wait
Phase: Gadget teardown
Status: open
Hypothesis: Stock clears the gadget/UDC path and lets the peripheral state settle before host/source transition. Stage0 unbound the gadget, but may not be matching stock `soft_connect`, UDC-empty, and settle timing closely enough.
Stock evidence: The stock hub `dumpsys usb` event log includes UDC removal/change events before the host device list is visible.
Stage0 divergent state: Existing stock-role D4 evidence says raw gadget unbind plus role writes were insufficient; there is not yet a durable marker proving `soft_connect=0`, empty UDC, and stable no-gadget state immediately before Pixel host policy runs.
Paths/functions: configfs gadget UDC, any present DWC3 `soft_connect`, `/sys/class/udc/*`, `/sys/devices/platform/simple_usb_bus/c450000.usb3/c400000.dwc3/gadget.0`.
Payload delta: In a separate run from the module-order candidate, explicitly clear UDC, write `soft_connect=0` only when present, wait until no gadget UDC binding is visible, then run the existing bounded Pixel host/source role sequence with durable xHCI/HID markers.
Proof signal: Gadget state becomes empty, host/source transition follows, and `xhci-hcd.6.auto` appears.
Disproof signal: Gadget state is empty and settled, but `port0`/TCPCI/source or xHCI state still does not move.
Conflict set: pixel-stock-usb-module-order-and-policy-wait, broad Pixel role ladder probes.
Confidence: medium-low

Candidate: pixel-explicit-xhci-bind
Phase: xHCI registration
Status: downstream effect
Hypothesis: If DWC3 has already created an unbound xHCI child, an explicit bind could attach the host driver. This is not the first suspected divergence because failed stage0 runs do not show the child at all.
Stock evidence: Stock host mode has `xhci-hcd.6.auto` bound and root hubs present.
Stage0 divergent state: The D4 failures observed no `xhci-hcd.6.auto` child, so there is no unbound xHCI device to bind yet.
Paths/functions: `/sys/bus/platform/drivers/xhci-hcd/bind`, `/sys/devices/platform/simple_usb_bus/c450000.usb3/c400000.dwc3/xhci-hcd.6.auto`.
Payload delta: Do not run as a standalone next payload. Only attempt an explicit bind if a prior run proves the child exists unbound.
Proof signal: Existing unbound child binds and root hubs appear.
Disproof signal: No child exists, or bind fails while earlier Type-C/source/DWC3 states remain divergent.
Conflict set: pixel-stock-usb-module-order-and-policy-wait, any DWC3 role transition candidate.
Confidence: low

## Update 2026-05-01T12:30Z: Live Stock Module Map And New Candidates

Source artifacts added:

- live stock-Android port0=DEVICE/SINK oracle (no hub, phone tethered to
  build-machine cable):
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-hub-state/20260501T120000Z-rich-state/`
  - `all-modules.txt` (live `/proc/modules` output, 380 modules)
  - `class-typec.txt`, `class-usb_role.txt`, `class-power-supply.txt`
  - `port0-listing.txt`, `port0-values.txt`
  - `devices-53f1000-spmi.txt` (full TCPC sysfs tree)
  - `dumpsys-usb.txt`
- vendor.img init scripts extracted via `debugfs`:
  `/home/ccheever/expose-build/scratch/usb-static-20260501T/pixel-extract/vendor-init/`
  - `init.laguna.usb.rc` (524 lines)
  - `init.laguna.rc` (838 lines)
  - `init/android.hardware.usb-service.rc`
  - `init/android.hardware.usb.gadget-service.rc`
- vendor ueventd:
  `/home/ccheever/expose-build/scratch/usb-static-20260501T/pixel-extract/vendor-ueventd/ueventd.rc`

### Live stock topology (2026-05-01T12:00Z, no hub attached)

- `port0`: `data_role=host [device]`, `power_role=source [sink]`,
  `port_type=[dual] source sink`, `preferred_role=sink`,
  `usb_typec_revision=1.2`, `usb_power_delivery_revision=3.0`
  (active values are in brackets - currently device + sink)
- `c400000.dwc3` exists with child `gadget.0` (configfs gadget bound)
- five role switches under `/sys/class/usb_role/`:
  `c400000.dwc3-role-switch`, `c410000.usb_phy-role-switch`,
  `c450000.usb3-role-switch`, `i2c-10-003e-eusb2-repeater-role-switch`,
  `max77759tcpc-spmi@4-role-switch`
- in DEVICE mode the role-switch leaf files `role` are not all readable from
  the shell (production build, no su); some are `Permission denied`, some
  show `No such file or directory`. The `device` symlink target and
  `waiting_for_supplier` files are present
- `c400000.dwc3` child is `gadget.0` in device mode; expected to swap to
  `xhci-hcd.6.auto` in host mode
- `desired_role` file exists at
  `/sys/devices/platform/simple_usb_bus/c450000.usb3/desired_role` (root-only)

### Live stock loaded-module dependencies (selected)

- `tcpci_max77759` users include `google_bms` and `tcpci_max777x9_spmi`
- `tcpci_max777x9_spmi` has 8 users
- `gvotable` has 21 users including `tcpci_max77759`, `usb_psy`,
  `google_role_sw`, `usbc_cooling_dev`, and `aoc_usb_driver`
- `xhci_sideband` is loaded; user is `aoc_alsa_dev_util`
- `xhci_goog_dma` users include `aoc_usb_driver` and `dwc3_google`
- `regmap_goog_spmi` users include all `max77779_*_spmi` modules
- `max77779_pmic` users are 9: `max77779_pmic_i2c`, `max77779_fwupdate`,
  `google_bcl`, `max77779_fg`, `max77779_charger`, `max77779_pmic_irq`,
  `max77779_pmic_pinctrl`, `max77779_pmic_spmi`, `max77779_pmic_sgpio`

### Init script facts that change the candidate list

From `/vendor/etc/init/android.hardware.usb-service.rc`:

- vendor.usb HAL is the userspace process that owns
  `/sys/class/typec/port0/{power_role,data_role,port_type,preferred_role}`
  and the related MAX77759 sysfs paths under
  `/sys/devices/platform/53f1000.spmi/spmi-0/0-04/`
- the HAL also owns `/sys/devices/platform/goog_usb_role_sw/disable_usb_data`,
  `/sys/devices/platform/google,pogo/enable_usb`, and
  `/sys/devices/platform/c600000.dwc_dptx/drm-displayport/*`
- the HAL chowns these files but does not write to them at init time; the
  decision logic is in the daemon binary

From `init.laguna.usb.rc`:

- the configfs gadget root is named `g1` not `expose`; stock writes
  `mkdir /config/usb_gadget/g1` and binds the UDC via
  `setprop sys.usb.controller "c400000.dwc3"` then
  `write /config/usb_gadget/g1/UDC ${sys.usb.controller}`
- the `start usbd` trigger is the path that actually flips
  configfs<->UDC and likely triggers the host transition through the
  vendor.usb daemon
- DisplayPort altmode is enabled by `persist.vendor.usb.displayport.enabled=1`
  via writes to `/sys/module/dwc_dptx/parameters/dp_enabled` and
  `/sys/class/typec/port0/port0.0/mode1/active`

From `init.laguna.rc`:

- `wait /sys/class/power_supply/usb` blocks `on init && property:ro.bootmode=charger` until `usb_psy.ko` registers - this confirms
  that the `power_supply/usb` node is the canonical readiness signal for
  USB power-supply state on this platform

### dwc3-google.ko strings (relevant)

- `DP active, deferring role switch for %d ms` - DP altmode defers role
  transition
- `phy didn't register a usb_role_switch object` - the PHY must register the
  role switch via DT
- `probe deferred due to dwc3_drd_sw is not ready` - DRD software
  prerequisite
- `register xhci full reset on remove vh failed` - vendor hook
- writable sysfs: `desired_role`
- DT props: `role-switch-default-mode`, `usb-role-switch`

### google-role-sw.ko strings (relevant)

- `%s: role unchanged, skip downstream.` - chained role-switch behavior
- `Missing downstream device`
- `probe deferred due to eusb-role-sw device is not ready` - downstream =
  eUSB2 repeater

### Stage0 modules MISSING vs stock (USB-relevant only)

```text
xhci-sideband.ko             (line 7 in stock - very early)
regmap-goog-spmi.ko          (line 87)
spmi-smartdv.ko              (line 88)
aoc_usb_driver.ko            (line 117)
google-charger.ko            (line 120)
max77729-pmic.ko             (line 126)
max77759-charger.ko          (line 127)
max77779-charger.ko          (line 128)
max77779-fg.ko               (line 129)
max77779-sp.ko               (line 130)
max77779-vimon.ko            (line 131)
max77779_i2cm.ko             (line 132)
max77779_pmic.ko             (line 133)
max77779_pmic_irq.ko         (line 134)
max77779_pmic_pinctrl.ko     (line 135)
max77779_pmic_sgpio.ko       (line 136)
max77779-charger-spmi.ko     (line 138)
max77779-fg-spmi.ko          (line 139)
max77779-sp-spmi.ko          (line 140)
max77779-vimon-spmi.ko       (line 141)
max77779_i2cm_spmi.ko        (line 142)
max77779_pmic_spmi.ko        (line 143)
google-bms.ko                (charger framework prereq)
```

### New Candidates

Candidate: pixel-displayport-altmode-clear
Phase: DRD / DWC3 host mode
Status: open
Hypothesis: dwc3-google.ko emits "DP active, deferring role switch for %d ms" when DisplayPort altmode is active. If stage0 inherits or sets a stale enable-state, the role switch may be deferred past the D4 hold.
Stock evidence: init.laguna.usb.rc gates DP altmode on `persist.vendor.usb.displayport.enabled` and writes `/sys/module/dwc_dptx/parameters/dp_enabled` and `/sys/class/typec/port0/port0.0/mode1/active "yes"`.
Stage0 divergent state: stage0 does not explicitly clear `dp_enabled` or `mode1/active`. Stage0 module list includes `dwc3-google.ko` but no diagnostic of dp altmode state has been captured.
Paths/functions: `/sys/module/dwc_dptx/parameters/dp_enabled`, `/sys/class/typec/port0/port0.0/mode1/active`, `dwc3_google_set_role` / `dwc3_google_usb_role_switch_set` in dwc3-google.ko.
Payload delta: in the next D4 diagnostic payload, before role-switch writes, capture the current `dp_enabled` and `mode1/active` values, then write 0 and "no" respectively if writable. Persist as durable marker.
Proof signal: post-write reads equal 0/"no" and subsequent xhci-hcd.6.auto appearance.
Disproof signal: values were already 0/"no" at baseline; xhci still does not register.
Conflict set: pixel-stock-usb-module-order-and-policy-wait, pixel-pmic-vbus-source-stack.
Confidence: medium

Candidate: pixel-pmic-vbus-source-stack
Phase: VBUS source power
Status: open
Hypothesis: stage0's module list omits the entire MAX77779 PMIC SPMI stack. The c450000.usb3 device tree node has supplier `fixed_usb_vreg` and `regulator:regulator.2`. Without the PMIC drivers, those regulators may not register, the TCPC may not be able to gate VBUS source, and even successful role writes do not produce real source power on the cable.
Stock evidence: live stock /proc/modules has google_bms, google_charger, max77779_pmic, max77779_pmic_spmi, regmap_goog_spmi, max77779_charger, max77779_charger_spmi, max77779_fg, max77779_fg_spmi, max77779_vimon all loaded; tcpci_max77759 has google_bms among its users.
Stage0 divergent state: scripts/pixel-10-pro-xl-stage0-display-usb-drm-core.modules.load has none of those modules.
Paths/functions: /sys/class/regulator/, /sys/class/power_supply/usb, /sys/devices/platform/simple_usb_bus/c450000.usb3 (suppliers: fixed_usb_vreg, regulator.2, power_controller, icc_gmc).
Payload delta: extend the stage0 module list with the MAX77779 PMIC SPMI stack in stock-load order: regmap-goog-spmi.ko, spmi-smartdv.ko (if needed), max77779_pmic.ko, max77779_pmic_irq.ko, max77779_pmic_pinctrl.ko, max77779_pmic_sgpio.ko, max77779_pmic_spmi.ko, max77779_charger.ko, max77779-charger-spmi.ko, max77779_fg.ko, max77779-fg-spmi.ko, max77779_sp.ko, max77779-sp-spmi.ko, max77779_vimon.ko, max77779-vimon-spmi.ko, max77779_i2cm.ko, max77779_i2cm_spmi.ko, max77729-pmic.ko, max77759-charger.ko. Optionally add google-bms.ko + google-charger.ko if the simpler set is insufficient.
Proof signal: /sys/class/power_supply/usb appears, regulator.2 and fixed_usb_vreg show up under /sys/class/regulator/, hub keyboard enumerates.
Disproof signal: modules load cleanly but xhci-hcd.6.auto still does not appear when port0 transitions to source/host.
Conflict set: pixel-stock-usb-module-order-and-policy-wait, pixel-displayport-altmode-clear.
Confidence: medium

Candidate: pixel-role-switch-supplier-bind
Phase: DRD / DWC3 host mode
Status: open
Hypothesis: google-role-sw.ko logs "Missing downstream device" and "probe deferred due to eusb-role-sw device is not ready" if the eUSB2 repeater role-switch is not bound first. Even with all modules loaded, the device-model bind order may leave one of the five role-switch nodes without a working downstream pointer in stage0.
Stock evidence: stock has all five role-switch entries under /sys/class/usb_role and routinely transitions roles. waiting_for_supplier file exists on each.
Stage0 divergent state: stage0 module-load order matches stock for the relevant modules, but a freshly-mounted system without uevent replay may leave some downstream links unsatisfied at first probe.
Paths/functions: /sys/class/usb_role/*/waiting_for_supplier; /sys/bus/platform/drivers/google_role_sw/bind for re-bind.
Payload delta: after modules load, walk /sys/class/usb_role/* and read waiting_for_supplier; persist any non-zero. Optionally trigger a uevent replay or re-bind via /sys/bus/platform/drivers/google_role_sw/bind.
Proof signal: all five role-switches show waiting_for_supplier=0 with the expected device link before role writes.
Disproof signal: all show 0 already; D4 still fails.
Conflict set: pixel-displayport-altmode-clear.
Confidence: medium

Candidate: pixel-usb-psy-chg-name-diagnostic
Phase: VBUS source power
Status: open (diagnostic-only)
Hypothesis: usb_psy.ko logs "chg-psy-name not set" when the DT property is missing or the named charger psy is not registered. Stage0 lacks the charger drivers, so even if usb_psy probes, it cannot link to the charger.
Stock evidence: live stock has google-charger, max77759-charger, max77779-charger loaded with usb_psy.
Stage0 divergent state: stage0 does not load any *charger.ko modules.
Paths/functions: drivers/usb/typec/tcpm/google/usb_psy.c chg_psy_name path; /sys/class/power_supply/usb attributes.
Payload delta: in the next D4 diagnostic payload, persist the contents (or absence) of /sys/class/power_supply/usb as a marker field. Use that to gate whether candidate pixel-pmic-vbus-source-stack is the cause.
Proof signal: /sys/class/power_supply/usb is present and reports a coherent state before role writes.
Disproof signal: /sys/class/power_supply/usb absent; pixel-pmic-vbus-source-stack must run.
Conflict set: pixel-pmic-vbus-source-stack.
Confidence: low (it is an evidence-channel candidate, not a payload one)

Candidate: pixel-xhci-sideband-load
Phase: xHCI registration
Status: open (low priority unless other diagnostics fail)
Hypothesis: stock loads xhci-sideband.ko at line 7 (very early). Stage0 does not. Live stock has it bound with aoc_alsa_dev_util as its only user. The keyboard path is not strictly dependent on it; but missing xhci-sideband may stall xHCI registration paths that expect sideband hooks.
Stock evidence: line 7 of modules.load; loaded under stock.
Stage0 divergent state: not in stage0 module list.
Payload delta: add xhci-sideband.ko early in stage0 module list and confirm via /sys/module/xhci_sideband. Probably not standalone-effective; bundle behind one of A-D.
Proof signal: only meaningful if combined with C: PMIC + sideband; xhci-hcd.6.auto appears.
Disproof signal: added with no effect.
Conflict set: pixel-pmic-vbus-source-stack.
Confidence: low

Candidate: pixel-configfs-gadget-full-removal
Phase: Gadget teardown
Status: open
Hypothesis: expose-tool.c writes empty string to /config/usb_gadget/expose/UDC and soft_connect=0. The configfs gadget object remains, and existing function symlinks under configs/c.1/ remain. Stock simply swaps UDC binding via the gadget HAL. Stage0 may need to remove function symlinks before DWC3 will switch to host mode.
Stock evidence: stock c400000.dwc3 has gadget.0 child while in device mode; the child swaps to xhci-hcd.* in host mode. The exact action is hidden in the gadget HAL.
Stage0 divergent state: stage0 just clears UDC and writes soft_connect=0; the gadget tree under /config/usb_gadget/expose remains.
Payload delta: after writing empty UDC, also unlink each function symlink from configs (rmdir /config/usb_gadget/expose/configs/c.1 contents). Capture gadget.0 presence pre/post in the durable marker.
Proof signal: gadget.0 child of c400000.dwc3 disappears before role switch; xhci-hcd.6.auto appears after role switch.
Disproof signal: gadget.0 disappears with current input_disconnect_usb_gadget() and host transition still does not occur.
Conflict set: pixel-displayport-altmode-clear.
Confidence: low-medium

Candidate: pixel-c450000-desired-role-write
Phase: DRD / DWC3 host mode
Status: open
Hypothesis: dwc3-google driver exposes a writable sysfs attribute desired_role on the c450000.usb3 wrapper. Strings include desired_role_show and dev_attr_desired_role. Writing port0 typec roles may be insufficient if the dwc3-google glue ignores the typec call until desired_role matches; writing desired_role directly may be the missing trigger.
Stock evidence: /sys/devices/platform/simple_usb_bus/c450000.usb3/desired_role exists on stock (root-only).
Stage0 divergent state: stage0 does not write desired_role.
Paths/functions: /sys/devices/platform/simple_usb_bus/c450000.usb3/desired_role; dwc3_google_set_default_role(), dwc3_google_setup_role_switch().
Payload delta: after gadget teardown and after waiting for partner, write "host" to /sys/devices/platform/simple_usb_bus/c450000.usb3/desired_role. Persist file contents pre/post.
Proof signal: post-write read returns "host"; subsequent c400000.dwc3 child changes to xhci-hcd.6.auto.
Disproof signal: desired_role write returns the same value; no DWC3 transition.
Conflict set: pixel-role-switch-supplier-bind.
Confidence: low-medium

## Phase Matrix (working hypothesis)

| Phase | Stock evidence (working hub) | Stage0 evidence (D4 attempts) | First divergence? |
|---|---|---|---|
| 1. Gadget teardown | gadget unbinds when partner detected; gadget.0 -> xhci-hcd.6.auto swap | input_disconnect_usb_gadget() writes empty UDC and soft_connect=0 | likely ok; no readback of post-teardown gadget.0 state |
| 2. Type-C / PD partner state | port0-partner symlink appears; port0 shows DFP/source/host | unknown; no D4 evidence yet records port0-partner presence under hub attach | suspected first divergence in role-write timing |
| 3. VBUS source power | /sys/class/power_supply/usb reports SOURCE; hub powered through phone | unknown; module list excludes the entire MAX77779 PMIC SPMI stack and google-charger | strong candidate |
| 4. DRD / DWC3 host mode | c400000.dwc3 transitions, gadget child removed | unknown; D4 saw no movement | depends on previous phases and DP altmode state |
| 5. xHCI registration | xhci-hcd.6.auto appears with usb1/usb2 | not seen in any D4 run | downstream effect |
| 6. HID / input nodes | hidraw + event3..event10 keyboards | event count stayed at touch/power baseline | downstream effect |
| 7. Post-gadget proof | not stress-tested under stock | metadata-write evidence channel works after gadget disconnect | covered by other LLP |

The "first divergence" judgment is preliminary. The next D4 diagnostic-only
payload (Section "Proposed Next D4 Payload Delta" below) is what sharpens it.

## Proposed Next D4 Payload Delta

The single highest-information lowest-risk next probe is a **diagnostic-only**
payload built from `expose-drm-pixel-card0-typec-ladder-screenonly-display-first.rc`
that:

1. before any role write, captures and displays / persists:
   - `port0/data_role`, `power_role`, `port_type`, `preferred_role`,
     `port_type` brackets and active values
   - presence of `/sys/class/typec/port0/port0-partner` symlink
   - `/sys/class/usb_role/*/waiting_for_supplier` for all five
   - `/sys/devices/platform/simple_usb_bus/c450000.usb3/desired_role`
     (write `cat` result; root can read)
   - `/sys/module/dwc_dptx/parameters/dp_enabled` (if present)
   - `/sys/class/typec/port0/port0.0/mode1/active` (if present)
   - `/sys/class/power_supply/usb` presence
   - `c400000.dwc3` immediate children list (gadget.0 vs xhci-hcd.*)
2. **does not change** any of those values on the first run; the run is
   pure read for one D4 hold.
3. after the diagnostic frame, opportunistically attempts the existing
   port0/role writes for the second half of the hold so the run still has a
   chance of showing keyboard enumeration.

Output: a screen + durable marker that picks the strongest candidate from
A-H to schedule for the next *change-bearing* D4 run.

This rule (one diagnostic payload before any change-bearing payload) follows
LLP 0128 "Phone validation lane should test at most one new side effect per
run unless a source finding says several actions are inseparable."

## Open Questions

1. Why is `c400000.dwc3-role-switch/role` not present as a file in
   `/sys/class/usb_role/c400000.dwc3-role-switch/` even when in device mode?
   Live capture shows directory has only `device`, `power`, `subsystem`,
   `uevent`, `waiting_for_supplier`. Some Linux configurations only expose
   `role` after the supplier link is established. Worth re-checking under
   hub attach with root visibility. (See Candidate D.)
2. Does the `goog_usb_role_sw/disable_usb_data` knob (visible in
   vendor/etc/init/android.hardware.usb-service.rc) need to be 0 for host
   mode? init scripts chmod it but do not write to it.
3. Is there a `wait /sys/class/power_supply/usb` style gate that stage0
   should add between modules.load and the D4 typec writes?
4. Are there per-subsystem `suspend` blockers
   (`/sys/devices/.../power/control`) that stage0 leaves at "auto" so the
   controller never wakes for the role transition?

