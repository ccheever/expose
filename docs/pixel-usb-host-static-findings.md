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

## Update 2026-05-01T13:00Z: DTB Confirms google-charger as VBUS-Source Gatekeeper

Source artifact added:

- decompiled vendor_kernel_boot base DTB:
  `/home/ccheever/expose-build/scratch/usb-static-20260501T/pixel-base-dtb.dts`
  (29157 lines)
- decompiled dtbo overlay #0:
  `/home/ccheever/expose-build/scratch/usb-static-20260501T/pixel-dtb.dts`
  (12469 lines; one of 34 dtb entries in dtbo.img, but the USB additions are
  identical across the laguna/mustang dtbs)

### Base DTB (vendor_kernel_boot) - dwc3 controller side

```dts
fixed_usb_vreg {
    compatible = "regulator-fixed";
    status = "ok";
    regulator-name = "fixed_usb_vreg";
    regulator-always-on;          // <-- always-on logic supply, not VBUS source
    phandle = <0x4bd>;
};

simple_usb_bus {
    compatible = "simple-bus";
    ...
    usb3@c450000 {
        compatible = "google,dwc3-lga";
        ...
        vdd0p75-supply = <0x4bd>; // fixed_usb_vreg, logic
        vdd1p2-supply  = <0x4bd>; // fixed_usb_vreg, logic
        usb-vc = <0x01>;
        ...
        dwc3@c400000 {
            compatible = "snps,dwc3";
            ...
            usb-psy-name = "usb";
            phys = <0x4bc 0x00 0x4bc 0x01>;
            phy-names = "usb2-phy", "usb3-phy";
            usb-role-switch;
            role-switch-default-mode = "peripheral";   // !
            ...
        };
    };
};
```

Key facts:

- `fixed_usb_vreg` is **always-on** and only powers the USB controller
  logic rails (vdd0p75, vdd1p2). It is **not** the VBUS source rail. The
  DTB has no `vbus-supply` for `c450000.usb3` or `c400000.dwc3`. VBUS
  source on the cable is supplied by the **MAX77759 TCPC** internally
  (the Maxim 77759 has built-in VBUS source/sink).
- DWC3 has `role-switch-default-mode = "peripheral"`. When the role
  switch state machine has no decisive partner state, DWC3 stays in
  peripheral. Role transitions require something positive to push DWC3
  into host.

### dtbo overlay - MAX77759 TCPC and google,charger

```dts
max77759tcpc-spmi@4 {
    dev-name = "max77759tcpc-spmi";
    compatible = "max77759tcpc-spmi";
    reg = <0x04 0x00>;
    usb-psy-name = "usb";              // <-- usb_psy registers as "usb"
    chg-psy-name = "gcpm";             // <-- TCPC looks up "gcpm" charger psy
    conn = <0x5c>;
    orientation-switch;
    mode-switch;
    pullup-supply = <0xffffffff>;
    phy-mode-mux;
    bcl-usb-voting;
    phandle = <0x64>;                  // <-- referenced from google,charger

    connector { ... usb-c-connector ... }
};

google,charger {
    compatible = "google,charger";
    google,chg-power-supply = "gcpm";  // <-- registers gcpm
    google,bat-power-supply = "battery";
    google,usb-power-supply = "usb";
    google,tcpm-power-supply = <0x64>; // <-- references the TCPC by phandle
    ...
};

max77779pmic@f {
    compatible = "maxim,max77779pmic-spmi";
    reg = <0x0f 0x00>;                 // <-- MAX77779 PMIC at SPMI addr 0x0f
    ...
};
```

### Interpretation - new lead candidate

The Pixel TCPC has `chg-psy-name = "gcpm"` and `google,charger` has
`google,chg-power-supply = "gcpm"`. Without `google-charger.ko` loaded:

1. `gcpm` does not exist as a `/sys/class/power_supply/` entry.
2. The TCPC driver (`tcpci_max77759.ko`) and `usb_psy.ko` cannot resolve
   their `chg-psy-name` linkage; `usb_psy.ko` emits the
   `chg-psy-name not set` / `chg psy not up` warning seen in its strings.
3. The TCPC may still complete CC attach and PD partner detection at the
   chip level, but the charger policy that decides "we are now the
   source, sink the partner, and OK to enable VBUS source at N mA" lives
   in the userspace/kernel `google_charger` agent that is missing.
4. The TCPC's internal VBUS source path is not engaged because the
   PD source/sink contract is never negotiated.
5. Stage0 writes to `/sys/class/typec/port0/power_role=source` succeed
   syntactically but the TCPC never enables VBUS source on the cable.
6. With no VBUS source, the powered hub still self-powers from its own
   adapter, but the phone's data role + power role never reach the
   stock-source state, and DWC3's role-switch chain never gets the
   positive "host mode now" trigger that overrides
   `role-switch-default-mode = "peripheral"`.

This is the strongest single explanation that ties together all of:

- the 6+ stage0 D4 attempts that wrote `port0/power_role=source` and
  `data_role=host` with no observable effect,
- the missing PMIC stack in `pixel-10-pro-xl-stage0-display-usb-drm-core.modules.load`,
- the live stock loaded modules including `google_charger`, `google_bms`,
  `max77779_pmic`, `max77779_pmic_spmi`, `regmap_goog_spmi`,
- the dwc3-google deferral message `probe deferred due to dwc3_drd_sw is not ready`.

### Refined Candidate (supersedes pixel-pmic-vbus-source-stack)

Candidate: pixel-google-charger-gcpm-bind
Phase: 3. VBUS source power
Status: open
Hypothesis: stage0 is missing `google-charger.ko` and the `max77779_pmic_spmi.ko` / `regmap-goog-spmi.ko` / `google-bms.ko` stack that lets it bind. Without `google-charger`, the `gcpm` power_supply that the MAX77759 TCPC references via `chg-psy-name = "gcpm"` does not exist. The TCPC therefore cannot engage VBUS source on the cable when the hub is attached, and the role-switch chain never gets the positive "host" trigger that overrides DWC3's `role-switch-default-mode = "peripheral"`.
Stock evidence:
  - vendor_kernel_boot DTB on the TCPC: `chg-psy-name = "gcpm"`
  - vendor_kernel_boot DTB on `google,charger`: `google,chg-power-supply = "gcpm"`, `google,tcpm-power-supply = <0x64>` (the TCPC phandle)
  - live stock Android `/proc/modules` has google_charger, google_bms, max77779_pmic, max77779_pmic_spmi, regmap_goog_spmi, max77779_charger, max77779_charger_spmi, max77779_fg, max77779_fg_spmi, max77779_vimon, max77779_vimon_spmi, max77779_i2cm_spmi all loaded
  - usb_psy.ko strings include "chg-psy-name not set" and "chg psy not up"
  - dwc3-google base DTB has `role-switch-default-mode = "peripheral"`
Stage0 divergent state: stage0 USB module list omits all of those charger / PMIC / regmap / bms modules. The TCPC driver loads but cannot find gcpm.
Paths/functions:
  - DT: `chg-psy-name`, `google,chg-power-supply`, `google,tcpm-power-supply`
  - sysfs: `/sys/class/power_supply/gcpm` (must exist for stage0)
  - sysfs: `/sys/class/power_supply/usb` (already gated by usb_psy.ko)
  - kernel: `tcpci_max77759.c::tcpc_get_chg_psy()`, `usb_psy_setup()`,
    `google-charger`'s `chg-power-supply` registration
Payload delta: extend the stage0 module list in stock load order, after the existing TCPC group:
  ```text
  regmap-goog-spmi.ko
  spmi-smartdv.ko
  max77779_pmic.ko
  max77779_pmic_irq.ko
  max77779_pmic_pinctrl.ko
  max77779_pmic_sgpio.ko
  max77779_pmic_spmi.ko
  max77779_charger.ko
  max77779-charger-spmi.ko
  max77779_fg.ko
  max77779-fg-spmi.ko
  max77779_sp.ko
  max77779-sp-spmi.ko
  max77779_vimon.ko
  max77779-vimon-spmi.ko
  max77779_i2cm.ko
  max77779_i2cm_spmi.ko
  max77729-pmic.ko
  max77759-charger.ko
  google-bms.ko
  google-charger.ko
  ```
  Then the existing typec-power-observe-display-first or typec-stockrole-display-first variant. Persist `/sys/class/power_supply/gcpm` presence and contents as a durable marker so the run can prove whether google-charger bound.
Proof signal: `/sys/class/power_supply/gcpm` exists, `power_supply/usb` reports a coherent state, port0 reaches `data_role=host`/`power_role=source` with `port0-partner` present, hub keyboard enumerates within the D4 hold.
Disproof signal: gcpm exists and is registered, but D4 still does not produce `xhci-hcd.6.auto`. That moves the next candidate to DWC3 DRD-software wait or the desired_role direct write.
Conflict set: pixel-displayport-altmode-clear, pixel-role-switch-supplier-bind, any payload that adds extra Pixel role writes on top of this delta.
Confidence: high - this is the only candidate whose DT and live-module evidence converge on the same gap.

### Superseded Operational Note

The diag-readonly artifact built today
(`pixel-d4-card0-typec-diag-readonly-displayfirst-nohandoff-001`,
sha256 `6b8bc7198479db77d6afe025879cfcd738eb61311bbcb17ab074cd1a98976820`)
was the right first run before the later LLP 0130 unattended work produced
cleaner `pixel-d4-card0-google-charger-gcpm-*` build-only artifacts and local
capsules. Keep this older three-artifact sequence as provenance, but use the
2026-05-01 LLP 0130 update below as the current operator handoff.

### 2026-05-01 Unattended LLP 0130 Update

LLP 0130 unattended work added stock no-hub evidence and staged the next
operator artifacts. No powered-hub movement, keyboard observation, screen-only
proof, or D4 role-write run was performed without an operator.

Stock no-hub capture:

- Path: `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-hub-state/20260501T201434Z-llp0130-stock-nohub-v2`
- Manifest sha256: `da18c8068390b44f16ac4cd29bde918036fdceee4d0e369499fd96be3aaa8453`
- Capture bundle sha256 file sha256: `8f06a9571f8df1252a59026b572f30906099f114933fb85f72fcb26c2b7c3b44`
- `port0-values.txt` sha256: `5ce8fa3d29438fdca3f56ae926086dbc236cbe6cb0fd7e314a08d0c23f591769`
- `proc-modules.txt` sha256: `912093b5bed8bc094d9cf2cfaab750b555ea7cb017c2c241c5e23c1518205902`
- Topology: no hub, existing build-machine USB cable, stock Android
  `CP1A.260405.005`, serial `58160DLCQ001ZL`, slot `_b`.
- Type-C state: `data_role` shows `host [device]`, `power_role` shows
  `source [sink]`, `port_type` shows `[dual] source sink`, and PD is active.
- Stock `/sys/class/power_supply/` includes `gcpm`, `gcpm_pps`, `usb`,
  `tcpm-source-psy-spmi-max77759tcpc`, `main-charger`, `max77779fg`, and
  `vimon`.
- Stock `/proc/modules` includes the `google_charger`, `google_bms`,
  MAX77779 PMIC/SPMI/charger/fuel-gauge/vimon/i2cm stack, `tcpci_max77759`,
  `tcpci_max777x9_spmi`, `usb_psy`, `google_role_sw`, `google_usb_phy`,
  `dwc3_google`, `xhci_sideband`, `xhci_goog_dma`, and `aoc_usb_driver`.
- `dmesg` is permission denied on stock user builds, so this bundle relies on
  sysfs, `/proc/modules`, and getprop evidence.

Read-only auto-return wrapper probes:

- `pixel-u4-usb-charger-bind-handoff-props-001` completed and restored stock
  `init_boot_b`. Summary:
  `/home/ccheever/expose-build/images/pixel-u4-usb-charger-bind-handoff-props-001/run-20260501T201611Z-unattended-u4-charger-handoff.summary.txt`,
  sha256 `86552348358820febb22c590a3fabb73f1e36cf5cdb474dbd98d19e424744efb`.
  Probe image sha256:
  `0192f4312622e01f6f7a0bbc21e1a6f1e727929243be1c3fc5ba6d08e0d4c5e9`.
  Marker fields: `stage0=1`, `storage=1`, `ufsbound=1`, `byname=88`,
  `realblk=93`, `modreq=114`, `modload=102`, `modfail=51`. Failure sample
  includes display-side modules and `max77779_i2cm_spmi:2`.
- `pixel-u4-usb-gcpm-min-handoff-props-001` completed and restored stock
  `init_boot_b`. Summary:
  `/home/ccheever/expose-build/images/pixel-u4-usb-gcpm-min-handoff-props-001/run-20260501T202145Z-unattended-u4-gcpm-min-handoff.summary.txt`,
  sha256 `7b7f956d6855ffe6a5c4cdf7d5e072850b7fd0fd40e94ecfa0d1b67b23934c9c`.
  Probe image sha256:
  `07e878544e4a56d0c3abf6509aef6501ae7b95870c1c28107f7a9e650d1b1fb8`.
  Module list sha256:
  `c12fe8f8981f3bc43f66cb95a855ad5752d248fc3f4eebe994231fbb0090dd46`
  for 60 requested modules. Marker fields: `stage0=1`, `storage=1`,
  `ufsbound=1`, `byname=88`, `realblk=93`, `modreq=60`, `modload=57`,
  `modfail=8`. Failure sample is only repeated `dwc_dptx:2` and
  `dwc3-google:2`; `ufsdefsample` contains
  `google_usbc_port_cooling_dev_platform:_supplier_spmi-max77759tcpc_not_ready`.
  This is a narrower signal than the 114-module run and suggests the minimal
  charger/PMIC set is much closer to binding cleanly, with the next unresolved
  edge around TCPC supplier readiness and DWC3/DP.
- `pixel-u4-usb-gcpm-min-handoff-props-002` repeated that unattended
  auto-return path with the 62-module local module list. Summary:
  `/home/ccheever/expose-build/images/pixel-u4-usb-gcpm-min-handoff-props-002/run-20260501T202620Z-unattended-u4-gcpm-min-handoff.summary.txt`,
  sha256 `80f662cac76e310aca9d8b86f87e9b9aef498c4477f96122b5ff8c122ca699b2`.
  Probe image sha256:
  `298fcc742893d566276950ac48205bd63fc8b247c45fd7e961e00a22374e57ab`.
  Module list sha256:
  `9c6e6091087102c4d378cfa12f17a46739c3925252f2a210d40890649b2b3bd0`
  for 62 requested modules. Marker fields: `stage0=1`, `storage=1`,
  `ufsbound=1`, `byname=88`, `realblk=93`, `modreq=62`, `modload=61`,
  `modfail=0`, `modfailsample=-`, `modexist=1`. `ufsdefsample` again
  contains `google_usbc_port_cooling_dev_platform:_supplier_spmi-max77759tcpc_not_ready`.
  This is the cleanest unattended result so far: the minimal charger/PMIC
  list loads without recorded module failures, and the remaining blocker is
  TCPC supplier readiness plus the DWC3/DP edge that still requires an
  operator-attended D4 topology test.

Build-only D4 artifacts:

- `pixel-d4-card0-google-charger-gcpm-diag-nohandoff-001`:
  `/home/ccheever/expose-build/images/pixel-d4-card0-google-charger-gcpm-diag-nohandoff-001/init_boot.img`,
  sha256 `93bdefa088f777571419cdf1f6fe647ca1d79c55bbb92d83723e2b11ed1468dd`.
  Build log sha256:
  `1b8ceb1d2958c433197b79a87579a6301f911e876c9085fbfbf076c763310f71`.
  Module list sha256:
  `e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66`.
  Reproducible module list:
  `scripts/pixel-10-pro-xl-stage0-google-charger-gcpm.modules.load`.
  Local capsule:
  `docs/pixel-d4-card0-google-charger-gcpm-diag-nohandoff-001-capsule.yaml`.
  Run capsule marks this as `attention_class: attended`; future proof is
  `gcpm`, USB power-supply state, `port0` partner/source/host, `xhci-hcd.6.auto`,
  and HID/input.
  Attended run
  `pixel-d4-card0-google-charger-gcpm-diag-nohandoff-001-run-20260503T203445Z`
  was operationally clean but diagnostically inconclusive. Pixel was flashed on
  `build-machine`, moved to the powered hub after the spoken switch cue, moved
  back to `build-machine` during the recovery window, returned to fastboot at
  runner second 806, restored stock `init_boot_b`, and booted stock Android
  (`sys.boot_completed=1`). Summary:
  `/home/ccheever/expose-build/images/pixel-d4-card0-google-charger-gcpm-diag-nohandoff-001-run-20260503T203445Z/pixel-d4-card0-google-charger-gcpm-diag-nohandoff-001-run-20260503T203445Z.summary.txt`,
  sha256 `d6013a53d68c8a6cb89ad92a4335ad0e89ed7028f98f965c8fa5d8360d6e85ec`.
  Poll log sha256:
  `c2c02636783cf5102263708fe232c17113ee7c3b3ff5802046b6ca3734f4db81`.
  Post-restore evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T204907Z`.
  The collector found no `gcpm` or `typec-diag-readonly` retained marker; the
  only durable stage0 marker was stale `pixel-card0-typec-ladder-display-first`
  data. Do not rerun this artifact unchanged. The next `gcpm` probe must write
  the key pre/post `gcpm`, `port0`, xHCI, HID, and USB power-supply state to a
  run-specific durable path before the phone returns to fastboot.
- `pixel-d4-card0-gcpm-durable-nohandoff-015` fixes that retained-evidence
  gap as a build-only successor. It keeps the same read-only GCPM module list
  and display-first hold, performs no role writes, and writes pre/post
  `/metadata/aconfig/expose-pixel-d4-015-*.txt` files for `gcpm`, `port0`,
  USB power-supply state, xHCI, USB devices, HID, and input state. Image:
  `/home/ccheever/expose-build/images/pixel-d4-card0-gcpm-durable-nohandoff-015/init_boot.img`,
  sha256 `4694b89802c3a0a634328e7786352178792c8e7b38c6f1b9434a7e9139393058`.
  Build log sha256:
  `d651ea809db6612813fcca8bf7a6a1a3b99c1779a7bad017c2392bab3fd31ad5`.
  Inputs sha256:
  `9c71025d680cadc633f7b90ddb55acc8ff2540bb3c6abce9f450aa4f93c49f12`.
  Payload sha256:
  `69d47adca177956f1f9d102be175e4b815530bce07290144ec7bfe8ce75e11c3`.
  Local capsule:
  `docs/pixel-d4-card0-gcpm-durable-nohandoff-015-capsule.yaml`. A future run
  must pass `METADATA_ACONFIG_PATTERNS='expose-pixel-d4-015-*.txt'` and
  `DURABLE_STAGE0_MARKER_PATH=/metadata/aconfig/expose-pixel-d4-015-gcpm-phase.txt`
  to the Pixel runner. Under LLP 0134, it also needs P-MUSTANG board claims
  before any phone work.
  Attended run
  `pixel-d4-card0-gcpm-durable-nohandoff-015-run-20260503T210139Z` executed
  the artifact and recovered cleanly. Summary:
  `/home/ccheever/expose-build/images/pixel-d4-card0-gcpm-durable-nohandoff-015-run-20260503T210139Z/pixel-d4-card0-gcpm-durable-nohandoff-015-run-20260503T210139Z.summary.txt`,
  sha256 `aa06316ef29bf819a1885592a836f9c82ebcb9f9cb0242d5bb61f0b61df02225`.
  Poll log sha256:
  `f65e8368c76847dcf96a016e581f5c1f2cf3765b29342ae2a18f3b6ce91e296f`.
  Post-restore evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T211218Z`;
  metadata index sha256:
  `1afbd3412c77617e075b0e444e29f84c6c31c8fb4879c99de50dc2dda4538936`.
  The retained marker was `phase=done`. This is a useful negative for the
  read-only `gcpm` hypothesis: `/sys/class/power_supply/gcpm` was absent before
  and after hub attach (`gcpm/online` `open_errno=2`). The hub did attach as a
  PD sink: post-hub `port0-partner` existed, orientation was `normal`, partner
  PD support was `yes`, USB and TCPM were online, `tcpm_voltage=5000000`, and
  `tcpm_current=3000000`. It did not reach host mode: Type-C stayed
  `host [device]` / `source [sink]`, both role switches and `desired_role`
  were `device`, `xhci-hcd.6.auto` was absent, `/sys/bus/usb/devices` was
  empty, `hidraw` was empty, and input stayed at the baseline `event0/input0`.
  Do not rerun this read-only `gcpm` artifact unchanged.
- `pixel-d4-card0-stockrole-durable-nohandoff-016`:
  `/home/ccheever/expose-build/images/pixel-d4-card0-stockrole-durable-nohandoff-016/init_boot.img`,
  sha256 `51d9af1a2548b669b1c4431db64aafee5b058c532e5f780f11210aec1e47cb9e`.
  This was an attended durable follow-up that changed the action from read-only
  observation to `typec-stock-role-display-first`, while keeping the powered hub
  and retained evidence shape. Run summary:
  `/home/ccheever/expose-build/images/pixel-d4-card0-stockrole-durable-nohandoff-016-run-20260503T223738Z/pixel-d4-card0-stockrole-durable-nohandoff-016-run-20260503T223738Z.summary.txt`,
  sha256 `65d0350c4a46f8c67d38052a4dd46f1df93c19e7b737051a48adf06c876ce7ec`.
  Manual retained bundle:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T224820Z/durable-016-manual`,
  SHA256SUMS sha256
  `cd63fbe4e3283df236d9cf1457106a9b62ee78f9a6570bb1dd37a3e2108ffd01`.
  Result: the hub again supplied PD (`partner_pd=yes`, TCPM online,
  `5000000` uV, `3000000` uA), but the Type-C role request still left Pixel in
  device/sink: `host [device]`, `source [sink]`, c450/eUSB role `device`,
  `desired_role=device`, no `xhci-hcd.*.auto`, empty `/sys/bus/usb/devices`,
  empty `hidraw`, and descriptor `1-1` paths `open_errno=2`. Do not rerun the
  unchanged stock-role trigger under this topology.
- `pixel-d4-card0-google-charger-gcpm-stockrole-nohandoff-001`:
  `/home/ccheever/expose-build/images/pixel-d4-card0-google-charger-gcpm-stockrole-nohandoff-001/init_boot.img`,
  sha256 `1055fc17b4c82b0ed3ad7035bd014192d289b1c40df15fd6e39f04879aad07f2`.
  Build log sha256:
  `07ec693582d938a2d74417c9490bae0f34e51efc378d24c28996153b8016b1bb`.
  Module list sha256:
  `e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66`.
  Reproducible module list:
  `scripts/pixel-10-pro-xl-stage0-google-charger-gcpm.modules.load`.
  Local capsule:
  `docs/pixel-d4-card0-google-charger-gcpm-stockrole-nohandoff-001-capsule.yaml`.
  Run capsule marks this as `attention_class: attended`; it writes
  `port0` source/host after the display-first wait and should not be run while
  the operator is away.

### 2026-05-03 Direct Role-Write 013 Rebuild And Run

The originally staged `pixel-d4-direct-role-write-013` image was not a valid
descriptor-capture artifact. Unpacking
`/home/ccheever/expose-build/images/pixel-d4-direct-role-write-013/init_boot.img`
showed only the minimal wrapper plus stock init backup: no `expose-tool`, no
`expose-rc`, no module list, and no payload. Its sha256 was
`7b1ddad504217e86598d1c3da63e0f9802257d90481efb63b72571d1ff453174`; do not
reuse that image for D4 evidence.

A corrected image was rebuilt from a narrow source sync and verified by unpack:

- Image:
  `/home/ccheever/expose-build/images/pixel-d4-direct-role-write-013-rebuilt-20260503T110500Z/init_boot.img`
- Image sha256:
  `1d0d0e4ad441e6f8d057048bb425d549fd77dd0a5d270cd47699e55a8c6234cf`
- Build log sha256:
  `aeaca2f21b8c9cf7ff6c0429232b38b249670f5b8009af19742beee03b2fca60`
- Unpack check: ramdisk contains `expose-tool`, `expose-rc`,
  `expose-modules.load`, and the expected extra modules.

The corrected run was bounded and restored stock:

- Summary:
  `/home/ccheever/expose-build/images/pixel-d1b-prekeyboard-20260503T105854Z.summary.txt`
  sha256 `6f739c47ef325ea21d4b31c1b2ae2891417c74f6430785a59ec12fb54dfd38ad`
- Poll log:
  `/home/ccheever/expose-build/images/pixel-d1b-prekeyboard-20260503T105854Z.poll.txt`
  sha256 `98f45718a5546111d12619eac8cb2d76c7f9f609e5ce451c57b39de4abd597e2`
- Postrestore evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T111022Z`
- Pulled durable 013 files:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T111022Z/durable-013`
  with `SHA256SUMS` sha256
  `ca912f0904c2854c5b267388363c250c077f891c5f397ad6b0531f91034965c8`
- Recovery: primary 300-second fastboot wait expired, recovery watch caught
  Pixel fastboot at 2026-05-03T11:09:37Z (`seconds=643`), stock `init_boot_b`
  was restored, Android returned with `sys.boot_completed=1` and fingerprint
  `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`.

Durable 013 evidence:

- `role-c450-pre.txt`: `device`
- `role-c450-t1.txt` and `role-c450-t13.txt`: `host`
- `desired-role-pre.txt`: `device`
- `desired-role-t13.txt`: `host`
- `c400-children-post.txt`: includes `xhci-hcd.3.auto`
- `usb-devices-{t3,t8,post}.txt`: only `usb1`, `usb2`, `1-0:1.0`, `2-0:1.0`
- descriptor paths for `1-1` and `1-1:1.0`: `open_errno=2`
- `class-hidraw-post.txt` and `bus-hid-post.txt`: empty
- `class-input-post.txt`: `event0`, `input0`

Interpretation: the probe 010 direct role-write shape still creates the Pixel
host controller and root hubs when rebuilt as 013, but the current unattended
build-machine tether topology provides no downstream USB device for descriptor
capture. The absence of `1-1` descriptors in 013 is a topology result, not a HID
binding result. The next useful Pixel proof still needs a powered-hub/keyboard
topology or a validated USB switching rig; otherwise direct role-write reruns
will keep proving only `xhci-hcd.*` plus root hubs.

The next useful step is an operator-attended D4 run from one of the two
`pixel-d4-card0-google-charger-gcpm-*` artifacts or the proven probe-010 direct
role-write image with a keyboard/hub already attached. The unattended lane is
exhausted for keyboard proof because further proof depends on powered-hub
topology, screen state, keyboard/HID observation, or validated physical
automation.

Host-side HID emulation check, 2026-05-03: `build-machine` has configfs mounted
but `/sys/class/udc` is empty, and the local Mac has no Linux USB gadget
surface. That means the existing Pixel-to-build-machine cable cannot be turned
into a host-emulated HID keyboard in software from these hosts. This matches
the corrected 013 result: Pixel can become USB host and create root hubs, but
there is no downstream USB device to enumerate unless physical topology changes
or a separate validated USB gadget/switching rig is introduced.

Missed-switch rerun, 2026-05-03T19:25Z: the corrected 013 image was launched
for an attended hub test, but the operator later reported that Pixel was never
moved to the powered hub. Classify this as another direct-cable 013 run, not as
powered-hub evidence. The run still recovered cleanly without hardware-key
intervention:

- Label:
  `pixel-d4-direct-role-write-013-attended-hub-20260503T192515Z`
- Summary:
  `/home/ccheever/expose-build/images/pixel-d4-direct-role-write-013-attended-hub-20260503T192515Z/pixel-d4-direct-role-write-013-attended-hub-20260503T192515Z.summary.txt`
  sha256 `1405d3b2f0e1907bea4a676c15b52b6bad089e97c98bec94a3beaedeeb57d8d6`
- Poll log:
  `/home/ccheever/expose-build/images/pixel-d4-direct-role-write-013-attended-hub-20260503T192515Z/pixel-d4-direct-role-write-013-attended-hub-20260503T192515Z.poll.txt`
  sha256 `fefc1e9e204cf37f33180a9e2aeaec77fe04982493220052031890d7cbee9ae8`
- Postrestore evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T193642Z`
- Pulled durable 013 attended files:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T193642Z/durable-013-attended-hub`
  with `SHA256SUMS` sha256
  `b2c966ffe589e1d8b8070f8e268657989938136d601a8004ce016a3afb1e0866`
- Recovery: fastboot appeared at `seconds=643`, stock `init_boot_b` was
  restored, and Android returned with `sys.boot_completed=1` and fingerprint
  `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`.

The durable result matched the no-hub 013 state: `c450` and
`desired_role` changed from `device` to `host`, `c400000.dwc3` gained
`xhci-hcd.3.auto`, but `/sys/bus/usb/devices` still contained only `usb1`,
`usb2`, `1-0:1.0`, and `2-0:1.0`. `1-1` and downstream `1-1.*` descriptor
paths returned `open_errno=2`, `class-hidraw-post.txt` and
`bus-hid-post.txt` were empty, and `class-input-post.txt` contained only
`event0` / `input0`.

Interpretation: this run does not test Pixel downstream hub/keyboard
enumeration. It only reconfirms that the direct build-machine cable path reaches
host role plus root hubs and no downstream device. The next Pixel attended
topology artifact should give an unmissable switch/ack point before role writes
or use repeated late descriptor captures across the whole hub window.

### 2026-05-03 Direct Role-Write 014 Attended Hub Switch

Probe 014 was built to retry the attended Pixel hub test with an explicit
spoken switch cue, a 60-second pre-role wait, and repeated durable captures
through t+60 after the role writes.

- Payload RC:
  `src/phase0/nothing-builtin-init/payload/expose-pixel-direct-role-write-014-attended-wait.rc`
- Image:
  `/home/ccheever/expose-build/images/pixel-d4-direct-role-write-014-attended-wait-20260503T195900Z/init_boot.img`
  sha256 `e091cf059865e8aefb01c15def1891bd608582a250b4b948c92f363ac72697c2`
- Build log sha256:
  `f418be8abb4d6f36d2e3c189d22978c693caad89775e94035ebc56315b05cf9a`
- Run label:
  `pixel-d4-direct-role-write-014-attended-wait-run-20260503T195946Z`
- Summary:
  `/home/ccheever/expose-build/images/pixel-d4-direct-role-write-014-attended-wait-run-20260503T195946Z/pixel-d4-direct-role-write-014-attended-wait-run-20260503T195946Z.summary.txt`
  sha256 `7747492418f945eb866d027f9e57317c36135d80ecbebfb4fc4e8ea67682952c`
- Poll log:
  `/home/ccheever/expose-build/images/pixel-d4-direct-role-write-014-attended-wait-run-20260503T195946Z/pixel-d4-direct-role-write-014-attended-wait-run-20260503T195946Z.poll.txt`
  sha256 `b33f88ae910c715343266023a1bcb992b2eec0178a35b8c204d697b8bc4dc1c2`
- Manual post-restore evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T202711Z`
  with `summary.txt` sha256
  `0b7898db3e553e1d95d42ac7dbd786fdcf7366ad32122337d3a445986d0aebb9`
- Pulled durable 014 files:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T202711Z/durable-014-attended-wait`
  with `SHA256SUMS` sha256
  `ceb6ae05ba7feec7c313f225723cac4f15986acbce70e72d10b5aec5a4f5a737`

The durable result shows the direct role writes landed after the switch window:
`role-c450-pre.txt` and `desired-role-pre.txt` were `device`, while the t+3 and
t+60 captures were `host`. `c400000.dwc3` contained `xhci-hcd.3.auto` at t+3
and t+60. However, `/sys/bus/usb/devices` still contained only root hubs
(`usb1`, `usb2`, `1-0:1.0`, `2-0:1.0`) at t+3, t+10, t+30, and t+60; `1-1`
and `1-1.1` descriptor paths returned `open_errno=2`; `class-hidraw` and
`/sys/bus/hid/devices` stayed empty; and `/sys/class/input` contained only
`event0` / `input0`.

Recovery was not automatic. The wrapper timed out its primary 1200-second
fastboot wait and 300-second recovery watch with no ADB or fastboot target,
then recorded `trap_restore_warning=no_adb_or_fastboot_target`. At the recovery
timeout Linux saw Pixel MTP interfaces, and manual Power+Volume Down entry into
fastboot allowed stock `init_boot_b` to be flashed. Android then returned with
`sys.boot_completed=1` and fingerprint
`google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`.

Interpretation: 014 is an attended physical-switch negative for downstream
enumeration. It confirms that the Pixel can reach host role and xHCI/root hubs
after the operator hub move, but the attached hub/keyboards still did not appear
as `1-1`/HID within a 60-second post-role window. It also downgrades this
role-write shape from unattended-safe to attended/semi-attended: recovery may
require a hardware bootloader chord.

### Source-Backed P-MUSTANG 017 Orientation/VBUS Root-Port Diagnostic (2026-05-03)

The next P-MUSTANG successor should not add another blind role ladder. Public
Pixel USB PHY source now gives a narrower diagnostic target:
`drivers/phy/phy-google-usb.c` defines `USBCS_PHY_CFG1_SYS_VBUSVALID`, clears
it when Type-C orientation is `TYPEC_ORIENTATION_NONE`, and sets it for any
non-none orientation through `google_usb_set_orientation()` and PHY init. That
fits the 014 split: direct role writes created `xhci-hcd.3.auto`, `usb1`, and
`usb2`, but no `1-1` or `2-1` downstream connection appeared.

The stock hub oracle has the missing full-host side of the split: `port0` is
`[host]` / `[source]`, `gcpm` exists, `xhci-hcd.6.auto` owns both root hubs, and
the Dell/NK87 devices appear under `1-1*` / `2-1*` with HID/input symlinks.
Runs 015 and 016 prove the powered hub can supply PD while Pixel remains
device/sink; run 014 proves host/root-hub creation is possible but does not
prove the Type-C orientation/VBUS-valid and root-port connect path.

Staged payload source:
`src/phase0/nothing-builtin-init/payload/expose-pixel-direct-role-vbus-rootdiag-017-attended-wait.rc`.
It intentionally keeps the 014 action shape unchanged: clear DP altmode, write
`c450000.usb3-role-switch=host`, write eUSB repeater role `host`, and write
`desired_role=host`. It adds durable pre/t+3/t+15/t+60 captures for:

- `port0` data/power/orientation/power-operation and partner PD state.
- c450/c400/c410/MAX77759/eUSB role-switch leaf state and `desired_role`.
- `gcpm`, TCPM, and USB power-supply online state.
- `c400000.dwc3` children, root-hub directories, `usb1`/`usb2` authorization,
  `1-1`/`2-1` descriptors, HID, input, and filtered kmsg for VBUS,
  orientation, xHCI, DWC3, USB, and role messages.

Expected proof: after the operator hub switch, 017 captures non-none
orientation plus host/source state, downstream `1-1` or `2-1` descriptors, and
HID/input. Expected disproof: orientation/PD/root-hub state looks stock-like
but the root-hub port still never sees a downstream connect. Expected split:
host/root hubs appear while orientation, C410/MAX77759 role, or root-hub port
state diverges; that would name the next single-variable candidate.

This payload remains attended or semi-attended only. It needs the operator to
move P-MUSTANG to the powered hub/keyboard during the 60-second switch window,
and 014 showed this family may require Power+Volume Down before stock
`init_boot_b` can be restored.

Build-only artifact, 2026-05-03T23:36Z:

- Image:
  `/home/ccheever/expose-build/images/pixel-d4-direct-role-vbus-rootdiag-017-attended-wait/init_boot.img`
- Image sha256:
  `33196a28b57941c008741551d1f77c8f82923988cba9f2d5a7d82f275b8e3558`
- Source commit:
  `3f0a1fc652dc6897ce344fd9b558fb035e803828`
- Payload sha256:
  `58ff6dc43bfbb52574151318c7cfce1f02cfb20db099e453de123d7032c4ab70`
- Build log sha256:
  `73f414dadcbbab2a75d1ade5636f935119bf4f07e56e4c5120df7b2d50a86d10`
- Inputs sha256:
  `c8ae5e0b97d49cf033c90a3e0db0b351232f6475ddc60744e1fbcf204150d8e3`
- Capsule:
  `docs/pixel-d4-direct-role-vbus-rootdiag-017-attended-wait-capsule.yaml`

Unpack/AVB verification found `expose-tool`, `expose-rc`,
`expose-modules.load`, `init`, and `init.expose-stock` in the ramdisk and a
valid `init_boot` AVB footer. The no-root unpack command could not recreate
device nodes under `dev/`, which is expected for a non-root cpio extraction and
does not affect the file-presence check.

### Post-017 Candidate: MAX77759 USB Data-Switch Enable (2026-05-03)

Source review after staging 017 found one concrete single-variable successor.
The attended 017 run on 2026-05-04 satisfied the condition for using it as the
next Pixel USB variable: `docs/d6-fleet/runs/20260503T235219Z-p-mustang-direct-role-vbus-rootdiag-017.md`
records c450/desired host, normal Type-C orientation, `xhci-hcd.3.auto`, and
authorized root hubs, but no downstream `1-1`/`2-1`, no HID/input, and no
positive `usb_comm capable true` transition. In the public Pixel common source,
`drivers/usb/typec/tcpm/tcpci_maxim_core.c` defines the MAX77759 TCPC vendor
USB switch register as `TCPC_VENDOR_USBSW_CTRL = 0x93`, with
`TCPC_VENDOR_USBSW_CTRL_ENABLE_USB_DATA = 0x9` and disable value `0`. The
driver callback `max_tcpci_set_partner_usb_comm_capable()` writes that register
when TCPM reports whether the partner is USB-communication capable.

The callback is not an arbitrary side effect. `drivers/usb/typec/tcpm/tcpci.c`
wires it into `tcpc.set_partner_usb_comm_capable`, and
`drivers/usb/typec/tcpm/tcpm.c` calls it in the PD negotiation states:

- source path: after accepting a sink request, using `RDO_USB_COMM`;
- sink path: after seeing source capabilities, using `PDO_FIXED_USB_COMM`;
- reset path: clears the flag on port reset.

This explains a plausible 014/017 split. A direct write to the Google role
switch can drive DWC3 into host and create `xhci-hcd.*.auto` plus root hubs,
but it may bypass the TCPM PD state transition that tells MAX77759 to connect
the physical USB data path. If the TCPC data switch remains disabled, the root
hub can exist while no downstream `1-1` or `2-1` device ever connects.

017 decision rule result:

- If 017 proves downstream `1-1`/`2-1` plus HID/input, this candidate is
  obsolete.
- If 017 shows no xHCI/root hubs, this candidate is not first; stay on the
  DWC3/role-switch path.
- 017 showed xHCI/root hubs, non-none orientation, no downstream device, and
  no positive `usb_comm capable true` style transition. The next Pixel
  variable should be MAX77759 USB data-switch enablement.

Do not implement that variable as another userspace role ladder. The register
is behind the TCPC/SPMI/regmap driver path (`spmi-0/0-04` on stock Pixel), and
there is no documented stage0 sysfs knob for raw `0x93` access. The safer
implementation route is a source-backed kernel change or tiny helper that uses
the existing TCPCI/MAX77759 driver path, captures before/after evidence, and
is run first on P-GREEN after admission/restore proof. P-MUSTANG should remain
the controlled-evidence lane and should not take the first MAX77759 data-switch
experiment.

2026-05-04 P-GREEN result: the source-backed MAX77759 force-path diagnostic ran
on Green and restored stock Android, but it did **not** change the split. Review
`docs/d6-fleet/runs/20260504T081329Z-p-green-max77759-review-result.md`
classified the candidate as `FAIL_MATCHES_BASELINE_SPLIT`: host role, normal
orientation, xHCI/root hubs, no downstream `1-1`/`2-1`, no HID/input, and no
positive `usb_comm_true`, matching P-MUSTANG 017. Do not repeat this exact
force-path handoff or reopen P-MUSTANG on this evidence alone. The next Pixel
USB candidate needs either a different source-backed variable or sharper
instrumentation explaining why the force path did not make the TCPCI/MAX77759
stack report `usb_comm=true`.

018 follow-up instrumentation: stage
`src/phase0/nothing-builtin-init/payload/expose-pixel-module-bind-audit-018-readonly.rc`
with the same stock-order
`scripts/pixel-10-pro-xl-stage0-google-charger-gcpm.modules.load` module list
before another Pixel role or storage experiment. This read-only payload does
not write Type-C, role-switch, charger, DWC3, xHCI, rootfs, or userdata state.
It preserves `/proc/modules`, `/sys/module`, platform/SPMI/I2C driver and
device inventories, charger/PMIC/TCPCI/role-switch/DWC3/xHCI bind directories,
`gcpm`/USB/TCPM power-supply state, Type-C/partner/USB-role leaves, HID/input
state, and bounded kmsg greps for module/probe/defer/fail, `gcpm`,
`google_charger`, `usb_psy`, Type-C/TCPM/TCPCI/MAX77759, `usb_comm`, role,
DWC3, xHCI, and HID terms. The 2026-05-04T09:03Z refresh also mounts debugfs
and preserves bounded `/sys/kernel/debug/usb/tcpm-*/log` snapshots because
Pixel `tcpm.c` records mux role/orientation and `Setting usb_comm capable`
there rather than in kmsg. The 2026-05-04T09:20Z refresh adds regmap debugfs
directory, `name`, and `range` metadata for likely MAX77759 TCPC paths, but
does not dump `registers`; the kernel regmap debugfs `registers` file would
read live TCPC hardware, which is too intrusive for this audit. The
2026-05-04T18:49Z refresh adds power-supply `uevent`, voltage/current, regulator
class, `regulator.2`, `fixed_usb_vreg`, `regulator`, and `vbus` evidence for the
`pixel-pmic-vbus-source-stack` and `pixel-usb-psy-chg-name-diagnostic`
branches. The P-MUSTANG 2026-05-05T02:15Z refresh adds the class-level
`/sys/class/usb_role/*/waiting_for_supplier` values and `device` symlink targets
for all five stock role switches, matching the `pixel-role-switch-supplier-bind`
candidate rather than relying only on platform-device supplier files. Its proof
signal is a concrete missing supplier, deferred probe, absent driver bind,
absent `gcpm`, absent USB/TCPM power-supply state, missing regulator/VBUS path,
absent role-switch supplier/device-link state, absent TCPM log, missing TCPC
regmap metadata, or TCPM state-machine reason that explains why the MAX77759
force path did not produce `usb_comm=true`; its disproof signal is a fully
present bind chain with the same no-downstream/no-HID split.

Host-only packaging for P-GREEN is staged at
`/home/ccheever/expose-build/images/p-green-module-bind-audit-018-readonly/init_boot.img`
with sha256 `2cbc3573bb05594d8c0fc1dd4b1ad52c10478d5271830d0c919f470800a010a4`.
The embedded payload hash is
`adbf9aee168de9ab404e7f1375c597f2daf0cde62cffa3d77a362566f4584e11`, the
embedded module list hash remains
`e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66`, and the
stock `init_boot` AVB footer properties were retained. No phone command has run
for 018. The paired runner
`scripts/run-p-green-module-bind-audit-018.sh` has a build-machine dry-run at
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T093552Z/summary.txt`
with `gate_gap_count=0` and
`result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE`; its execute path requires
current non-expired P-GREEN board claims, including `pixel-destructive-write`
for the temporary active-slot `init_boot` flash, and build-machine shared locks
for build-machine ADB/fastboot/USB plus `pixel-destructive-write` before any
device command.
`scripts/review-p-green-module-bind-audit-018.sh` is ready to classify the
future retained evidence as a positive USB delta, missing power/TCPCI bind
chain, missing TCPM debugfs review, complete bind chain with the same split, or
incomplete review bundle. The debugfs review fields include log presence,
mux-host requests, PD traffic, explicit `usb_comm capable false`, and positive
`usb_comm capable true`; the regmap review fields include
`tcpc_regmap_present` and `tcpc_regmap_range_0_95`.

### 2026-05-05 Green 018 Detail Refresh: Deferred-Probe Follow-Up

The P-MUSTANG no-device wake-up path now carries the detailed Green 018
review fields instead of only the high-level classifier. That detail is useful
for Porcelain, but it is cross-lane evidence only: it does not prove the same
state on P-MUSTANG and it does not replace the attended Porcelain 018 run.
P-MUSTANG stays blocked until the operator is present and the fresh board rows
and filesystem locks for 018 are held by P-MUSTANG.

Green's reviewed 018 detail points to `pixel_deferred_probe_bind_followup` as
the next source-review candidate, not to another role ladder. The important
details are:

- `goog_usb_role_sw` still reported a deferred probe because
  `eusb-role-sw` was not ready.
- `max77759tcpc-spmi` reported "Downstream phy mux not found, deferring
  probe".
- `dwc3-google c450000.usb3` reported a deferred probe because
  `dwc3_drd_sw` was not ready.
- The waiting-supplier detail fields were `none`, so the immediate signal is
  not an active `waiting_for_supplier=1` leaf.
- The TCPC role-switch device link existed
  (`role-tcpc-device-t8:../../../0-04`), which narrows the suspect area toward
  bind order and downstream device-link readiness rather than total TCPC
  absence.
- DP altmode remained ambiguous: `mode1-active-t8:yes` while
  `dp-enabled-t8:N`. Keep DP-altmode capture/clear in the discriminator
  because `dwc3-google.ko` has a DP-active role-switch defer path.

If Porcelain's own 018 run reproduces this pattern, the successor should be a
single-delta deferred-probe/bind-order capsule. It should capture and, only if
the source review justifies it, reorder or re-trigger the narrow chain around
`eusb-role-sw`, MAX77759 downstream PHY mux readiness, `dwc3_drd_sw`,
`goog_usb_role_sw`, and `dwc3-google` before any host-role write. It should
also preserve the DP altmode leaves before/after any clear. Do not fold PMIC
VBUS-source broadening or raw MAX77759 data-switch forcing into that first
follow-up; those remain separate candidates unless the deferred-probe chain is
shown complete on Porcelain.

Proof signal: the deferred-probe chain resolves, role-switch device links are
present, DP-altmode state is known or cleared, and the next role transition
creates downstream `1-1`/`2-1`, HID/input, keyboard events, or positive
`usb_comm_true`.

Disproof signal: Porcelain shows the deferred-probe/device-link/DP-altmode
chain already complete or resolved, but the same xHCI-root-hub/no-downstream
split remains. In that case, do not repeat this candidate; return to the
separate PMIC/VBUS-source or TCPM policy candidates with a new one-variable
capsule.

#### Source Map For That Follow-Up

The CP1A DTBO decompile gives this candidate a concrete device-model shape.
Representative entries such as
`/home/ccheever/expose-build/tmp/pixel-dtbo-cp1a-260405005/dts/entry-029-id70505-rev10000.dts`
show the same USB-role topology that 018 now audits:

- `max77759tcpc-spmi@4` is `compatible = "max77759tcpc-spmi"`, has
  `orientation-switch` and `mode-switch`, owns connector endpoints for mux,
  mode, and switch notifications, and exposes a `usb-role-switch` endpoint.
- `tiusb2e11@3E` is the eUSB2 repeater node with
  `compatible = "goog-eusb2-repeater"` and its own `usb-role-switch`; the
  DTBO fixups also tie its `vdd33-supply` to `ldo_19m_reg`.
- `goog_usb_role_sw` is `compatible = "google,usb-role-sw"` and has
  `eusb-role-sw-dev = <0x66>`, tying the Google role-switch wrapper to the
  eUSB2 role-switch path.

The public common source explains one half of the deferred chain. In
`common/drivers/phy/qualcomm/phy-qcom-snps-eusb2.c`, the SNPS eUSB2 PHY probe
gets its downstream repeater with `devm_of_phy_get_by_index(dev, np, 0)` and
its `set_mode` callback delegates to `phy_set_mode_ext(phy->repeater, ...)`.
In `common/drivers/phy/qualcomm/phy-qcom-eusb2-repeater.c`, the repeater
registers a PHY provider and implements the matching set-mode path. So a
missing repeater/provider can plausibly explain both the
`goog_usb_role_sw` eUSB-role-switch defer and later DWC3 DRD readiness defer.

The MAX77759 side is separate from the already-closed raw USB-data-switch
branch. `common/drivers/usb/typec/tcpm/tcpci_maxim_core.c` still confirms the
vendor register path for `set_partner_usb_comm_capable`, but Green's force-path
negative means a successor should not start by forcing register `0x93` again.
Instead, use 018's retained files to decide whether the DTBO role-switch,
eUSB2 repeater, MAX77759 SPMI, and DWC3 readiness chain is present before any
role transition.

The existing P-MUSTANG 018 payload already captures the needed pre-successor
discriminators at t+8 and t+28: `devices_deferred`, all five
`/sys/class/usb_role/*/waiting_for_supplier` leaves, the role-switch `device`
symlinks, `dp_enabled`, `mode1/active`, TCPC regmap metadata, TCPM debugfs log
paths, the eUSB role-switch device link, and the c450/c400/xHCI driver/waiting
state. Do not build a deferred-probe follow-up until Porcelain 018 says which
of those is actually missing or stale on Porcelain.
