# LLP 0128: USB Host Static Decompile Workstream

**Type:** Plan
**Status:** Active
**Systems:** USB, Input, Stage0, Device Support, Reverse Engineering, D6
**Author:** Charlie Cheever / Codex
**Date:** 2026-05-01
**Revised:** 2026-05-02
**Related:** LLP 0114, LLP 0116, LLP 0118, LLP 0120, LLP 0122, LLP 0126, LLP 0129, LLP 0132, LLP 0133, docs/pixel-display-path-decision.md, docs/nothing-phone-4a-pro-display-path-decision.md, docs/nothing-phone-usb-host-static-findings.md

## Summary

This LLP defines a bounded static-analysis and decompile workstream for the D6 USB keyboard blocker on Pixel 10 Pro XL and Nothing Phone (4a) Pro. The goal is not to reverse-engineer Android USB wholesale. The goal is to identify the smallest stock Android side effect that Expose stage0 is currently missing when it tries to switch a single-port phone from USB gadget/control mode into USB host mode for a physical keyboard.

This work runs in parallel with attended D4 phone probes. It should consume existing stock images, kernel modules, init scripts, logs, and already-captured evidence while the operator continues screen-only and hostdiag runs. It should produce clean findings and concrete next payload deltas, not checked-in decompiler output.

The controlling question for every lane is: what is the first stock-vs-stage0 divergence along the USB transition chain? Later symptoms such as missing HID nodes or missing `xhci-hcd.*` are useful only when they are tied back to the earliest phase that diverged.

For background on what the vendor HAL is and where this workstream fits among the static / bus-side / trace-oracle approaches, see [LLP 0133](./0133-vendor-hal-and-learning-the-dance.explainer.md).

## Motivation

LLP 0120 makes USB host keyboard input a D6 requirement. The current D4 evidence says the blocker is no longer "do we know how to render text?" or "does the keyboard hardware work?"

On Pixel 10 Pro XL, the display-first D4 path reaches `EXPOSE D4 KBD`, `EXPOSE D4 USB`, and `EXPOSE D4 PWR`, but the powered-hub keyboard does not enumerate in stage0. Stock Android proves the same hub and keyboards work: `port0` reaches `current_mode=dfp`, `power_role=source`, and `data_role=host`; `xhci-hcd.6.auto`, `usb1`/`usb2`, `hidraw`, and keyboard input events appear. Stage0's stock-role-only attempt showed that requesting `port0` host/source alone is insufficient. The likely missing piece is a Pixel-specific Type-C, TCPC/VBUS, DWC3/xHCI, module/init, permission, or uevent side effect.

On Nothing, Clear/macOS has the strongest same-boot control route, and Qualcomm USB role-switch paths are already known entry points. But D4 still needs a robust handoff from USB gadget control to USB host keyboard mode, with evidence that survives after the Mac HID channel disappears.

Dynamic probes have narrowed the problem enough that static analysis has a useful target. The next static work should name one missing Android-side action at a time and feed that action back into a small D4 payload.

## Scope

### In scope

- Stock Android init, ueventd, service, property-trigger, SELinux, and module-load inspection for USB host mode.
- Static inspection of vendor modules and userspace binaries that own Type-C, PD, role switching, VBUS, DWC3, xHCI, HID enumeration, or keyboard input setup.
- DTB/DTBO and device-tree graph inspection for connector, role-switch, VBUS supply, repeater, regulator, pinctrl, PHY, DWC3, xHCI, and HID/input links.
- Strings, symbols, exported functions, public kernel source, and lightweight disassembly before full decompilation.
- Focused decompiler use when strings/symbols/source are insufficient to understand a candidate action.
- Machine-readable stock-vs-stage0 timeline diffs, not just static snapshots.
- Clean notes that reduce findings to sysfs writes, module order, service triggers, ioctl names, property dependencies, required uevents, or device-model actions.
- Parallel Pixel and Nothing tracks that can each generate candidate D4 payload changes.

### Out of scope

- Replacing USB firmware, PD firmware, TCPC firmware, or HID drivers.
- Building a general Android USB HAL compatibility layer, including promoting a vendor USB daemon diagnostic into the D6 runtime architecture.
- Shipping or committing vendor blobs, Ghidra databases, screenshots of proprietary code, copied pseudocode, or large decompiler excerpts.
- Destructive storage writes or persistence work. This work feeds D4 only.
- Repeating broad role-switch probes without a named finding from either dynamic evidence or static analysis.

## Provenance Rules

LLP 0118 applies. Treat extracted stock binaries, decompiler databases, pseudocode, and prompts containing proprietary code as local-only tainted artifacts. They may be referenced by hash, source image, path, tool version, and short clean summary, but they must not be committed.

The repo may contain:

1. extraction recipes and artifact hashes;
2. clean summaries of observable protocol or policy facts;
3. payload plans expressed as sysfs writes, module order, uevent triggers, or diagnostic reads;
4. clean implementation code based on those summaries and runtime validation.

When a finding comes from decompiled code, record it as an observation, not as copied structure. Example: "stock service writes `source` to `port0/power_role` after detecting max77759 partner state X" is acceptable if backed by evidence. A decompiled function body is not.

## Parallelization Model

This work has three lanes that can run concurrently:

1. **Pixel static lane:** owns Pixel stock artifacts, Tensor/GKI source, Pixel USB modules, and Pixel USB/Type-C userspace services.
2. **Nothing static lane:** owns Nothing stock artifacts, Qualcomm USB modules, Qualcomm/PMIC GLINK/UCSI userspace services, and Clear/Pink/Silver differences.
3. **Phone validation lane:** continues the screen-only Pixel ladder and Clear hostdiag runs from LLP 0120. Static work should not block these runs unless it produces a better candidate before the operator starts. Once Cynthion is available, LLP 0129 supplies bus-side evidence for this lane.

Static lanes should produce small candidate deltas. The phone validation lane should test at most one new side effect per run unless a source finding says several actions are inseparable.

Within each static lane, multiple variant agents may run concurrently against different static targets - for example TCPC/VBUS source bring-up, xHCI child registration, init/uevent ordering, SELinux/permission posture, and USB policy daemon behavior - and produce independent finding notes with their own candidate payload deltas. Variants do not block each other. The phone validation lane may queue and consume more than one candidate per run when the candidates touch disjoint actions.

## Transition Phase Model

Classify every finding and candidate payload into exactly one primary phase:

1. **Gadget teardown:** Expose's USB gadget, UDC binding, `soft_connect`, configfs state, EUD/debug mode, and host-control endpoint shutdown.
2. **Type-C / PD partner state:** CC attach, cable/partner detection, TCPC or UCSI state, orientation, data role, and preferred/current mode.
3. **VBUS source power:** PMIC, TCPC, power-supply, regulator, and current-limit state that actually powers the hub.
4. **DRD / DWC3 host mode:** role-switch, `dr_mode`, OTG/DRD state, PHY and repeater mode, and DWC3 controller transition.
5. **xHCI registration:** platform child creation, driver bind, bus numbering, root hub, and `xhci-hcd.*` appearance.
6. **HID / input nodes:** HID raw/input registration, keyboard LEDs, evdev events, and the stage0 keyboard decoder.
7. **Post-gadget proof:** metadata, pmsg, screen, storage, or other evidence that survives after the Mac/Linux gadget-control channel disappears.

A useful candidate names one phase, one first divergent state, and one bounded action that could move that phase. If a finding starts at a downstream phase, the note should say why earlier phases are already proven equivalent to stock.

## Candidate Record Format

Maintain candidate lists in the finding notes using this compact schema:

```text
Candidate:
Phase:
Status: open | downstream effect | validated | closed
Hypothesis:
Stock evidence:
Stage0 divergent state:
Paths/functions:
Payload delta:
Proof signal:
Disproof signal:
Conflict set:
Oracle:
Confidence:
```

`Conflict set` names candidates that touch the same controller, role path, module, regulator, or device-model edge and therefore should not be merged into the same phone run without source evidence that they are inseparable. `Proof signal` and `Disproof signal` must be concrete enough to evaluate from the next evidence bundle. `Oracle` is the LLP 0132 trace-oracle attestation field; use `none` until a trace exists, then update it as `confirmed | refuted | partial — <date> — <capture_id>` with a short note when the action list materially changes the candidate.

## Pixel Work Package

### Inputs

- Pixel stock images already staged for LLP 0116 and LLP 0120.
- Pixel stock Android working-hub captures under the documented `stock-hub-state` evidence directories.
- Current D4 run summaries in `docs/pixel-display-path-decision.md`.
- Public Tensor/GKI kernel source used for the Pixel build lane.
- Extracted Pixel `vendor_boot`, `vendor_kernel_boot`, `vendor_dlkm`, `system_dlkm`, and vendor/system init files.
- Stock USB-host oracle bundle. With the powered hub plus keyboard working under stock Android, capture machine-readable snapshots at four points: no hub attached, hub attached before any keypress, keyboard enumerated idle, and after one known keypress or Caps Lock toggle. Each snapshot should include `dumpsys usb`, `dmesg`, full `/sys/class/typec/`, `/sys/class/usb_role/`, `/sys/bus/typec/`, `/sys/devices/.../c400000.dwc3/`, `/sys/class/power_supply/usb*/`, module state, input/HID nodes, ueventd printk trace, `getprop`, and `service list`. When available, also capture regulator, clock, wakeup, and dynamic-debug/ftrace summaries around the attach window. This is the temporal counterpart to the stock SDM oracle that unblocked display.

### Static targets

Start with text and source-level targets:

1. `init*.rc`, `ueventd*.rc`, `fstab*`, and property triggers mentioning USB, Type-C, TCPC, `dwc3`, xHCI, HID, role switching, or `max77759`.
2. Module lists and module parameters for `dwc3_google`, `google_usb_phy`, `xhci_goog_dma`, `google_eusb2_repeater`, `google_role_sw`, MAX77759/TCPCI, and related Type-C or USB PHY modules.
3. DTB/DTBO graph extraction for USB connector, Type-C controller, role-switch, `vbus-supply`, extcon, PHY, eUSB2 repeater, DWC3, xHCI child, regulator, and pinctrl edges.
4. Public kernel source for the platform paths already named by evidence: `c450000.usb3`, `c400000.dwc3`, `c410000.usb_phy`, `xhci-hcd.6.auto`, `port0`, and `goog_usb_role_sw`.
5. Stock logs and `dumpsys usb` captures that show the order in which port mode, power role, data role, xHCI, USB bus, HID, and input nodes appear.

Use binary inspection only after the above are exhausted:

6. Strings/symbols from Pixel USB/Type-C HALs or services discovered by init files.
7. Strings/symbols from the Pixel USB modules listed above.
8. Focused decompilation around candidate functions that mention role changes, VBUS/source enablement, xHCI child registration, partner detection, or uevent emission.

### Named side-effect candidates

Mirror the display playbook's named-target catalog (`vm_request_state=1`, `idle_pc_state=1`, op `0x44`=LP=ON, op `0x64`=brightness) by maintaining a Pixel USB candidate list. Initial entries:

- Explicit gadget/UDC teardown before host transition: unbind configfs gadget, clear UDC, write `soft_connect=0` where present, and wait for gadget/device state to settle.
- `port0/preferred_role` and `port0/mode` (DRP -> DFP transition before role writes)
- MAX77759/TCPCI partner-detect notifier path
- `goog_usb_role_sw` invoked via device-model bind/unbind rather than only through sysfs role writes
- `c400000.dwc3` `dr_mode` runtime override versus DTS-only configuration
- eUSB2 repeater enable sequence
- `xhci-hcd.6.auto` device-model `bind` trigger after DWC3 mode change
- SELinux contexts that allow stock `init`, `vold`, vendor USB services, or `usbd` to write role/mode/soft_connect, plus the stock denial baseline. Absent denials in stock vs present denials in stage0 is itself a finding.

Use the Candidate Record Format above. Candidate status is `open`, `downstream effect` (not the first cause), `validated` (proven trigger), or `closed` (tested or disproven). Add and prune as oracle/static work names new candidates.

### Questions to answer

1. Which transition phase is the first known stock-vs-stage0 divergence?
2. What stock action fully tears down gadget/peripheral state before host/source transition?
3. What exact stock action creates `xhci-hcd.6.auto` from `c400000.dwc3` in the working hub topology, if earlier phases already match stock?
4. Is VBUS/source power enabled by a sysfs role write, a Type-C class write, a PMIC/TCPC service, a kernel notifier, or a vendor userspace service?
5. Does stock Android wait for partner/PD state before setting `data_role=host` or `power_role=source`?
6. Are `dwc3_google`, `google_usb_phy`, `xhci_goog_dma`, `google_eusb2_repeater`, `google_role_sw`, and MAX77759/TCPCI brought up by module order, device bind, uevent replay, service start, or property trigger?
7. Does stage0 need to write a different path than `port0` roles, or does it need to trigger the kernel/device model so the same role writes have an effect?
8. Is there a minimal xHCI registration or DWC3 mode transition action that can be tested without broad role-switch forcing?

### Deliverable

Write a Pixel finding note in `docs/pixel-display-path-decision.md` or a separate `docs/pixel-usb-host-static-findings.md` if the material grows. The note must include:

- source artifact hashes and paths;
- tool versions;
- clean summary of the stock sequence;
- candidate record with phase, status, conflict set, and confidence;
- one proposed next D4 payload delta;
- what screen or post-restore evidence would prove or disprove it.

## Nothing Work Package

### Inputs

- Nothing stock boot/vendor artifacts from LLP 0114 and LLP 0122.
- Clear, Pink, and Silver D4/USB evidence from LLP 0120 and display decision docs.
- Qualcomm USB role-switch paths already observed in stage0:
  `/sys/class/usb_role/a600000.ssusb-role-switch/role`,
  `/sys/class/usb_role/a600000.dwc3-role-switch/role`, and the eUSB2 repeater role path when present.
- Current Clear hostdiag payloads and pmsg/HID/metadata-write evidence behavior. The metadata-write evidence channel committed 2026-05-01 is the working hypothesis for post-gadget-disconnect self-proof; this work package validates whether it carries enough state to localize a failed candidate.
- Stock USB-host oracle bundle on Clear (and pink/silver if topology differs). With the powered hub plus keyboard working under stock Android, capture machine-readable snapshots at four points: no hub attached, hub attached before any keypress, keyboard enumerated idle, and after one known keypress or Caps Lock toggle. Each snapshot should include `dumpsys usb`, `dmesg`, `/sys/class/typec/`, `/sys/class/usb_role/`, `/sys/bus/typec/`, `/sys/devices/.../a600000.dwc3/`, `/sys/class/power_supply/usb*/`, module state, input/HID nodes, ueventd printk trace, `getprop`, and `service list`. When available, also capture regulator, clock, wakeup, and dynamic-debug/ftrace summaries around the attach window.

### Static targets

Start with text and source-level targets:

1. `init*.rc`, `ueventd*.rc`, `fstab*`, and property triggers mentioning USB, Type-C, UCSI, PMIC GLINK, EUD, role switching, `dwc3-msm`, xHCI, HID, or `a600000`.
2. Module lists and parameters for `qti_pmic_glink`, `ucsi_qti_glink`, `qti_battery_charger`, `qti_battery_debug`, `charger-ulog-glink`, `qti-glink-adc`, `pmic-glink-debug`, `eud`, `dwc3-msm`, `phy-msm-m31-eusb2`, `phy-msm-snps-eusb2`, `phy-msm-ssusb-qmp`, `repeater`, `repeater-qti-pmic-eusb2`, `fsa4480-i2c`, `altmode-glink`, `wcd_usbss_i2c`, and `xhci-sideband`.
3. DTB/DTBO graph extraction for USB connector, UCSI/PMIC GLINK, role-switch, `vbus-supply`, extcon, PHY, eUSB2 repeater, FSA4480, DWC3, xHCI sideband, regulator, and pinctrl edges.
4. Public or stock-extracted kernel source references for Qualcomm DWC3, UCSI GLINK, PMIC GLINK, EUD, and eUSB2 repeater role switching.
5. Stock Android logs around hub attach, role changes, and keyboard enumeration if captured or easy to capture later under serial-pinned device operation.

Use binary inspection only after the above are exhausted:

6. Strings/symbols from Nothing USB/Type-C services or HALs discovered by init files.
7. Strings/symbols from Qualcomm USB/PMIC/UCSI modules.
8. Focused decompilation around candidate role, VBUS, PD, mux, or xHCI registration functions.

### Named side-effect candidates

Mirror the display playbook's named-target catalog. Initial Nothing entries:

- Explicit gadget/UDC teardown before host transition: unbind configfs gadget, clear UDC, write `soft_connect=0` where present, and wait for gadget/device state to settle. Run 178 unbound the Stage0 gadget successfully, but the public Type-C data-role write still failed with `ECOMM` and no xHCI child appeared, so gadget binding is not the first blocker.
- `a600000.ssusb-role-switch/role` versus `a600000.dwc3-role-switch/role` ordering and authoritativeness (one likely mirrors the other; confirm direction)
- UCSI GLINK partner-state wait before role writes take effect. Run 177 proved the corrected HAL gate is already present (`port0`/partner, `supports_usb_power_delivery=yes`, `power_operation_mode=usb_power_delivery`, USB PD `pd0`), while run 178 still failed `UCSI_SET_UOR` through the public class write. The next useful distinction is partner/PPM role-swap rejection versus missing userspace ordering.
- EUD detach as a precondition for host transition
- `dwc3-msm` `mode` sysfs and `dr_mode` override
- FSA4480 mux state and switch sequencing
- eUSB2 repeater enable on the Qualcomm path
- SELinux contexts gating stock role/mode writes; stock denial baseline versus stage0

Use the Candidate Record Format above. Candidate status is `open`, `downstream effect` (not the first cause), `validated` (proven trigger), or `closed` (tested or disproven). Add and prune as evidence accumulates.

### Questions to answer

1. Which transition phase is the first known stock-vs-stage0 divergence?
2. What stock action changes the Qualcomm controller from gadget/peripheral into host mode in a way that also powers the hub?
3. Does UCSI/PMIC GLINK require a userspace service, property trigger, delayed notifier, or different physical partner topology before `UCSI_SET_UOR` succeeds?
4. Does EUD or the Expose gadget bind block host transition until UDC `soft_connect` and gadget UDC binding are explicitly dropped? Run 178 makes the Expose gadget-binding portion unlikely as the first cause.
5. Is `xhci-sideband` or a similar sideband module required before HID devices enumerate behind a powered hub?
6. Which observed role-switch path is authoritative for Clear's D4 topology, and which paths are mirrors or downstream effects?
7. What minimal post-gadget-disconnect self-proof should Clear persist once Mac HID control disappears?

### Deliverable

Write a Nothing finding note in `docs/nothing-phone-4a-pro-display-path-decision.md` or a separate `docs/nothing-phone-usb-host-static-findings.md` if the material grows. The note must include:

- source artifact hashes and paths;
- tool versions;
- clean summary of the stock sequence;
- candidate record with phase, status, conflict set, and confidence;
- one proposed next D4 payload delta;
- what HID, pmsg, metadata, screen, or post-restore evidence would prove or disprove it.

## Tooling Expectations

Prefer increasingly expensive tools in this order:

1. `rg`, `find`, `readelf`, `nm`, `objdump`, `strings`, `modinfo`, `dtc`/`fdtdump`, and source search.
2. Android image unpacking and module extraction scripts already in the repo or artifact tree.
3. Ghidra/IDA/Binary Ninja only for narrow functions named by strings, symbols, source, or logs.
4. LLM-assisted decompiler summarization only after a human or agent records the exact function address, source blob hash, and question being answered.

Do not paste large decompiler output into prompts that will later be committed. Summarize locally, then commit only clean findings.

## Candidate Payload Rule

A static finding is useful only if it can produce one of these payload-level actions:

1. add, remove, or reorder one module or module parameter;
2. bind or unbind one named platform device or driver;
3. write one named sysfs role, mode, power, or soft-connect path;
4. replay a bounded uevent or device-model trigger;
5. wait for one named state before the existing role switch;
6. persist one new diagnostic field that tells us which of the above failed.
7. toggle one named Linux-visible regulator, mux, PHY, or repeater debug knob only when stock evidence names the same state and the action is reversible.

If a finding cannot be translated into a bounded payload action or a concrete diagnostic, keep it as background research and do not let it interrupt D4 runs.

When two variants produce candidate deltas that touch the same controller, role path, or module, prefer the candidate with the stronger live-stock evidence. If neither has live evidence, run them as two separate phone payloads, not a merged one. Findings rooted in upstream public source (for example Linux Type-C class state-machine behavior in `drivers/usb/typec/class.c`) are general and may be cited by both lanes; only stock-derived facts are device-bound.

## Near-Term Sequence

**Day 1, before any decompile.** Both lanes produce, in parallel:

- a stock USB-host oracle bundle captured during a working-hub keyboard session (see Inputs);
- a grep-based inventory of init/ueventd/property triggers/module lists touching USB, Type-C, role switching, xHCI, and HID;
- a DTB/DTBO graph of the USB connector, role, VBUS, PHY, repeater, regulator, DWC3, xHCI, and input edges;
- a stock-vs-stage0 phase matrix that identifies the earliest known divergent phase;
- the starting Named side-effect candidate list with each entry converted into the Candidate Record Format and checked against the oracle bundle.

No decompiler use yet. The cheap tools (`rg`, `strings`, `readelf`, source grep, oracle diffs) are expected to retire several candidates on their own.

**Day 2 and onward.** Fan out variants from the Named candidate list per the Parallelization Model. Multiple variants run concurrently. Decompiler use is engaged only when source, strings, and oracle evidence cannot answer the question for a specific candidate. The phone validation lane consumes candidates from either Pixel or Nothing as operator slots open; it does not wait for one lane to finish before the other can submit a payload.

**When Cynthion arrives.** Use LLP 0129 to identify the first missing bus milestone: attach, VBUS/reset, descriptor request, configuration, HID polling, or key report delivery. Feed that milestone into the Named candidate list before choosing another phone-side delta.

**Continuous.** Run the Pixel screen-only ladder from LLP 0116/0120 and Clear hostdiag runs from LLP 0120 whenever an operator slot is active. Static work does not block these. Do not combine Pixel and Nothing conclusions unless the same mechanism is independently evidenced on both, except for findings rooted in upstream public source.

## Breakthrough Spikes

These are optional high-upside sidecars. They are allowed only when they produce one clean candidate record, one reusable diagnostic, or one clear closure result without becoming a new architecture.

1. **Pre-armed stock trace handoff.** Stage0 enables ftrace, dynamic debug, or kprobes for role-switch, Type-C, DWC3, xHCI, regulator, and input registration functions, then hands off to stock Android for a working hub attach. Preserve only the trace summary and hashes unless the raw trace is clean to store.
2. **Local vendor USB daemon diagnostic.** In a local-only tainted workspace, launch the discovered stock USB/Type-C service or HAL under stage0 with minimal property/socket stubs and trace only its sysfs/ioctl writes. Do not adopt this as a runtime dependency; commit only clean observed actions and validation.
3. **USB-C/PD physical oracle.** Use an inline PD analyzer or microcontroller interposer to observe CC orientation, negotiated role, VBUS voltage/current, and source timing during stock and stage0 attempts. This can distinguish "sysfs says source" from "the hub is actually powered."
4. **Deterministic keyboard interposer.** Use a keyboard emulator with an independent serial/BLE/Wi-Fi side channel to send known key events and report LED/host state after the phone leaves gadget mode. This strengthens D4 proof without depending on the Mac HID channel.
5. **Timeline delta-debugger.** Once the stock oracle names a finite state-change sequence, replay bounded prefixes or disjoint subsets in stage0 to isolate the smallest causative prefix. Do not merge unrelated actions unless the candidate record's conflict set says they are inseparable.

## Stop-Loss

Stop a lane's static/decompile pass when any of the following is true:

1. three candidate payload deltas from static analysis fail without improving the observed D4 state;
2. the only remaining path appears to require a long-running Android HAL/service compatibility layer;
3. the required behavior is inside firmware or a signed/opaque service that cannot be influenced through Linux-visible module, sysfs, or device-model actions;
4. a different device lane proves USB keyboard input first.

Stopping this workstream does not mean D6 is impossible. It means this specific static/decompile lever is no longer the fastest path for that lane.

## Done Criteria

This LLP is done when at least one of these outcomes is recorded:

1. Pixel D4 keyboard input works, and the static finding that unlocked it is linked from the winning payload or evidence note.
2. Nothing D4 keyboard input works, and the static finding that unlocked it is linked from the winning payload or evidence note.
3. Both Pixel and Nothing static lanes have clear stop-loss records, and LLP 0120 is revised to route D4 through another topology, another device, or a lower-scope demo.
4. Static analysis produced one or more reusable findings that materially shape the playbook for a future Expose device, even if neither current lane converged. Capture these in `docs/` so the next device's USB host work starts from a stronger position than D4 did.

The preferred successful ending is not a beautiful reverse-engineering report. It is a small, named stage0 action that makes a USB keyboard type into the Expose on-screen path.

## Progress Note 2026-05-01T13:30Z (overnight Pixel lane)

Pixel static lane completed Day 1 cheap-tools work. Findings recorded in
`docs/pixel-usb-host-static-findings.md`. The strongest current candidate
is `pixel-google-charger-gcpm-bind`: stage0's USB module list omits
`google-charger.ko` and the `max77779_pmic_spmi.ko` / `regmap-goog-spmi.ko`
/ supporting MAX77779 PMIC SPMI stack. The MAX77759 TCPC's DT property
`chg-psy-name = "gcpm"` and `google,charger`'s `google,chg-power-supply = "gcpm"`
require `google-charger.ko` to register `gcpm` as a `power_supply`.
`usb_psy.ko` strings (`Neither chg_psy nor main_chg_psy found for reading current_now`,
`chg_psy_name not found`) confirm the module bails when `gcpm` is missing,
so the TCPC source contract cannot complete and `data_role=host` /
`power_role=source` writes succeed syntactically without engaging VBUS
source on the cable.

Three Pixel D4 artifacts are pre-staged on `build-machine` for the next
operator session, in the order they should be tested under one-named-action
discipline:

1. `pixel-d4-card0-typec-diag-readonly-displayfirst-nohandoff-001`
   (sha256 `6b8bc7198479db77d6afe025879cfcd738eb61311bbcb17ab074cd1a98976820`)
   - existing module set + read-only diagnostic RC
   - confirms `gcpm` absent at baseline and captures `port0-partner`,
     `waiting_for_supplier`, `desired_role`, DP altmode, gadget vs xHCI
     child, and `power_supply` state under hub attach
2. `pixel-d4-card0-typec-charger-diag-displayfirst-nohandoff-001`
   (sha256 `902db7a9407d5b9b5b7e16b5ef2b7905de0d2866566618ed1541f74925a9bfc9`)
   - augmented module set with PMIC SPMI + charger stack + same diag RC
   - confirms `gcpm` registers and captures whether the TCPC reaches stock
     `port0` host/source on its own without explicit role writes
3. `pixel-d4-card0-typec-charger-stockrole-displayfirst-nohandoff-001`
   (sha256 `4b5aa8404e604987697473e59b795938e0a4e5f235cee0aa6bff9230e9c00c0e`)
   - augmented module set + the existing typec-stock-role RC
   - end-to-end test of the gcpm hypothesis with role writes restored

Each artifact preserves the proven D3 visible path before any USB action,
so display destabilization is unlikely. None of the three uses live
`/metadata` writes - the screenonly and observe-only paths avoid the
`elapsed=1` stall observed in the durable-marker runs from earlier today.

If artifact 003 produces hub keyboard enumeration, the LLP 0128 done
criterion #1 is satisfied; revise `docs/pixel-usb-host-static-findings.md`
to mark `pixel-google-charger-gcpm-bind` validated and link the winning
payload here. If 003 produces gcpm + port0 host/source state but no
xHCI child, the next iteration moves to candidate `pixel-displayport-altmode-clear`
or `pixel-c450000-desired-role-write`. If 002 fails to register gcpm
because the wrapper module loader cannot find dependencies, the next
iteration adds the missing modules to `vendor-d4-displayfirst-extra-modules`
or extends the load list further.

Nothing static lane work is unchanged in this overnight pass; the pre-existing
`docs/nothing-phone-usb-host-static-findings.md` already names the
PMIC GLINK / UCSI child wait as the leading Clear candidate, and the
two staged Clear UCSI RCs (`expose-keyboard-ucsi-observe-only-target.rc`,
`expose-keyboard-ucsi-kmsg-durable-target.rc`) are already prepared for
the next Clear/macOS session. The silver Nothing on `build-machine` was
rebooted to stock and a partial sysfs capture taken; production-build
SELinux blocks much of the typec class to shell, so the silver capture
is limited but confirms only `a600000.dwc3-role-switch` and
`a600000.ssusb-role-switch` exist on Nothing's role-switch chain (vs
five on Pixel).

## Progress Note 2026-05-01T20:55Z (Clear fixed-closure role split)

The Nothing lane made two material advances. First, runs 182 through 186
were reclassified as under-loaded vendor_dlkm closure runs rather than
true full-closure failures: `smp2p.ko` and `smp2p_sleepstate.ko` were
copied into `/lib/modules` but omitted from `/expose-modules.load`. The
build script now resolves requested vendor modules from
`EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR` when they are missing from
`VENDOR_MODULES_DIR`, preserving the dependency-expanded load position.
Run 187 proves the fix: `smp2p`, PAS, PMIC GLINK, UCSI, remoteproc
`remoteproc0..3`, `port0`/partner, and PMIC UCSI all materialize again.

Second, runs 189 and 190 split Type-C UCSI role state from Qualcomm
controller host mode. Run 189 repeats `/sys/class/typec/port0/data_role=host`
under the fixed closure and still gets `errno=70` (`ECOMM`); Type-C remains
`host [device]` and no USB bus devices appear. Run 190 writes only
`/sys/class/usb_role/a600000.ssusb-role-switch/role=host`; the write
returns `EINVAL`, but readback becomes `host`, `xhci-hcd.1.auto` appears,
and `/sys/bus/usb/devices` gains `usb1`, `usb2`, `1-0:1.0`, and `2-0:1.0`.
The downstream `a600000.dwc3-role-switch` class entry has no writable
`role` file. Therefore `a600000.ssusb-role-switch` is the authoritative
DWC3/xHCI host-mode trigger on Clear, while UCSI `data_role` remains a
separate partner/PPM communication problem under the Mac control-cable
topology.
Vendor `dwc3-msm.ko` strings and `modinfo` back this interpretation: the
module exposes Qualcomm's role-switch set/get path, host start/stop path,
`mode_store`, `dynamic_disable`, `bus_vote`, and the same `min/max/cancel
only.` message that appears around the run 190 transition.

The next Clear D4 payload should use the fixed closure plus one explicit
`a600000.ssusb-role-switch=host` write, ignore the write return code in
favor of readback and xHCI/root-hub evidence, and persist the post-control
state in `/metadata/aconfig`: role readback, `xhci-hcd.1.auto`,
`/sys/bus/usb/devices`, `/sys/class/hidraw`, `/dev/input`, and USB/DWC3/HID
kmsg summaries. Full proof still requires an attended physical topology with
a known-good powered hub/keyboard, because the successful run 190 was cabled
to the Mac host and could only prove root hubs, not downstream HID.

That payload is now staged as corrected build-only artifact
`bootimg-d4-clear-keyboard-ssusb-host-metadata-194`:
`boot.img` sha256 `f72e9af79e675283cc3f259f288f2d0a050a555777da5c3e8f01b5df90f64cb7`,
`stage0-payload.manifest` sha256
`8db7ee1259f4f32895bbfc89764a4909e8ff9cc0f57b364f0615782877abd564`,
and `payload/expose-rc` sha256
`89eedb5f4652a010355434197aea450cb14ca34ef90ac9960dd05ab03a1beccf`.
It uses a new `expose-tool` host action that disconnects the gadget and writes
only `a600000.ssusb-role-switch=host`, then relies on readback, xHCI/root-hub,
HID, input, and durable metadata evidence. Its native init is built with
`native_init_stage0_usb_role_force=0` and `native_init_stage0_usb_driver_diag=0`,
so the payload is no longer fighting the older periodic device-role force loop.
Build-only 191 through 193 are superseded intermediate artifacts. Do not run
this unattended against the bare Mac control cable; it is intended for the next
powered-hub/keyboard topology slot.
The attended run contract is recorded in
`docs/nothing-d4-clear-keyboard-ssusb-host-metadata-194-capsule.yaml`.

## Progress Note 2026-05-01T22:05Z (Pixel capsule reconciliation)

The Pixel lane has a later, cleaner handoff than the three-artifact list in
the 13:30Z progress note. LLP 0130 unattended work proved the minimal Pixel
charger/PMIC module list can load without recorded module failures in an
auto-return probe, and staged two current build-only D4 artifacts on
`build-machine`:

1. `pixel-d4-card0-google-charger-gcpm-diag-nohandoff-001`
   (sha256 `93bdefa088f777571419cdf1f6fe647ca1d79c55bbb92d83723e2b11ed1468dd`)
   - augmented `pixel-google-charger-gcpm` module list, read-only diagnostic
     payload, no role writes
   - local attended capsule:
     `docs/pixel-d4-card0-google-charger-gcpm-diag-nohandoff-001-capsule.yaml`
2. `pixel-d4-card0-google-charger-gcpm-stockrole-nohandoff-001`
   (sha256 `1055fc17b4c82b0ed3ad7035bd014192d289b1c40df15fd6e39f04879aad07f2`)
   - same augmented module list plus the display-first stock-role payload
   - local attended capsule:
     `docs/pixel-d4-card0-google-charger-gcpm-stockrole-nohandoff-001-capsule.yaml`

Both are attended only. Do not run them while the operator is away: the proof
depends on powered-hub topology, visible screen state, keyboard/HID evidence,
and stock `init_boot_b` restore on `build-machine`. The older
`pixel-d4-card0-typec-charger-*` artifacts remain useful provenance, but the
current next Pixel step should come from the two `google-charger-gcpm`
capsules.

## Progress Note 2026-05-02T09:15Z (Clear run 194 crosses HID enumeration)

The attended Clear D4 run for
`bootimg-d4-clear-keyboard-ssusb-host-metadata-194` completed with the
manual-switch topology that the single USB-C port requires: `fastboot boot`
from the direct Mac cable, then operator movement to the powered hub with a
Dell KB216 and Yiancar-Designs NK87 attached after upload. The phone returned
to stock Android on slot `_a` with verified boot still `orange`; pre/post
bootloader captures are recorded under
`20260502T090311Z-pre-d4-clear-keyboard-ssusb-host-metadata-194-manual` and
`20260502T091211Z-post-d4-clear-keyboard-ssusb-host-metadata-194-manual-switch`.

The retained metadata closes the downstream enumeration part of D4 for
Clear's powered-hub topology. The payload reached `phase=done`; Type-C stayed
`host [device]` and `source [sink]`; `ssusb` readback stayed `host`;
`xhci-hcd.1.auto`, `usb1`, and `usb2` existed; `/sys/bus/usb/devices`
contained the hub tree; `/sys/class/hidraw` exposed `hidraw0..4`; and
`/sys/class/input` exposed `event0..7` / `input0..7`. Kmsg shows both
keyboards enumerating as HID/input under `usb-xhci-hcd.1.auto`.

This is not yet D4-complete because `/dev/input` was missing in stage0 and the
RM69260 DRM diagnostic failed at `/dev/dri/card0` open after the manual cable
switch. The next payload should preserve the same manual-switch host topology,
synthesize `/dev/input` event nodes from `/sys/class/input`, add a small
evdev-to-counter or evdev-to-shell loop, and either restore a visible display
path after the switch or persist a key-event proof to metadata. Do not return
to broad Type-C role ladders for Clear unless this narrower input/display
follow-up regresses.

## Progress Note 2026-05-02T09:35Z (Clear run 195 captures evdev keys)

The attended follow-up `bootimg-d4-clear-keyboard-ssusb-evdev-195` used the
same single-port manual-switch topology as run 194, but removed the DRM
dependency and exercised the existing evdev observer. Fastboot upload happened
over the direct Mac cable; after `Booting` the operator moved Clear to the
powered hub with the keyboards attached and pressed `A`, `S`, `D`, `Enter`,
and Caps Lock during the observer window.

The phone returned to stock Android on slot `_a` with verified boot still
`orange`. Evidence is in
`20260502T093106Z-d4-clear-keyboard-ssusb-evdev-195-postandroid`; pre/post
bootloader captures are
`20260502T092838Z-pre-d4-clear-keyboard-ssusb-evdev-195-manual` and
`20260502T093115Z-post-d4-clear-keyboard-ssusb-evdev-195-manual-switch`.

This closes the "can stage0 read real keyboard events?" layer. The payload
reached `phase=done`, `ssusb` remained `host`, Type-C stayed `host [device]`
and `source [sink]`, HID exposed `hidraw0..4`, and the observer opened 8 input
event devices. Kmsg captured `payload_keyboard_observe_key` lines for `A`,
`S`, `D`, `ENTER`, and Caps Lock-related codes; the final observer line reports
`devices=8 events=378 last_code=30 last_value=0 last_name=A`.

Run 195 is still not an on-device shell. The remaining D4 step is a small
key-sequence-to-command bridge, plus a separate display-retention check for why
`/dev/dri/card0` is absent after the cable switch. A nonblocking rc bug in the
195 artifact used `160` for optional directory snapshot limits where the
payload parser accepts at most `128`; it prevented some post-loop directory
files from persisting but did not affect evdev capture. The checked-in rc was
corrected after the run for future rebuilds.

## Progress Note 2026-05-02T09:55Z (Clear run 196 triggers stage0 control)

The attended follow-up `bootimg-d4-clear-keyboard-ssusb-command-196` added a
minimal key-sequence-to-control bridge rather than a shell dependency, because
the stage0 initramfs carries `/expose-init` and `/expose-tool` but no shell or
toybox. The new `keyboard-command-nothing-ssusb-loop` command recognizes the
key-down sequence `A,S,D,ENTER` and writes a durable
`stage0-key-sequence-control` action file under `/metadata/aconfig`.

The first attempt intentionally remains in the evidence trail as a topology
miss: the phone was left on the Mac cable, and the action file reported
`result=not_triggered`, `key_events=0`, and no HID/input devices. The retry used
the same manual-switch topology as runs 194 and 195. After `fastboot boot`
reported `Booting`, the operator moved Clear to the powered hub, typed the
sequence, and moved the phone back to the Mac for collection.

The retry returned to stock Android on slot `_a` with verified boot still
`orange`. Evidence is in
`20260502T095306Z-d4-clear-keyboard-ssusb-command-196-retry-postandroid`;
pre/post bootloader captures are
`20260502T095142Z-pre-d4-clear-keyboard-ssusb-command-196-retry-manual` and
`20260502T095330Z-post-d4-clear-keyboard-ssusb-command-196-retry-triggered`.

This closes the "can physical keyboard input trigger trusted stage0 control?"
layer. The action file reports `result=triggered`, `triggered=1`,
`sequence=A,S,D,ENTER`, `trigger_elapsed=6`, and `trigger_key_events=62`.
The command summary reports `open_devices=8`, `input_dev_entries=8`,
`hidraw_entries=5`, and `usb_counts=20/8/6`; kmsg contains
`payload_keyboard_command_triggered ... sequence=A,S,D,ENTER`.

Run 196 is still not an interactive on-device shell. The next D4 step is either
to promote the internal control action into real shell/command semantics or to
separately recover a visible display path after the manual cable switch. USB
host mode, HID/input enumeration, evdev capture, and key-triggered control are
no longer the active Clear blockers.

## Progress Note 2026-05-02T10:25Z (Clear run 197 keeps keyboard control but card0 is still absent)

The attended follow-up `bootimg-d4-clear-keyboard-ssusb-display-command-197`
tested whether the display problem was only caused by switching away from the
Mac before stage0 opened the DRM device. The payload wrapped the proven
`keyboard-command-nothing-ssusb-loop` with a new
`drm-keyboard-command-nothing-ssusb-loop`, intended to open `/dev/dri/card0`,
commit a status framebuffer, keep the fd live, and then run the same
`A,S,D,ENTER` command loop across the manual hub switch.

The first attempt missed the switch cue and returned to fastboot. The retry
left Clear on the Mac through the pre-open window, then moved to the powered
hub/keyboard and typed the sequence. The phone returned to stock Android on
slot `_a` with verified boot still `orange`; evidence is in
`20260502T102525Z-d4-clear-keyboard-ssusb-display-command-197-retry-postandroid`.
Pre/post bootloader captures are
`20260502T101615Z-pre-d4-clear-keyboard-ssusb-display-command-197-manual` and
`20260502T102608Z-post-d4-clear-keyboard-ssusb-display-command-197-retry-triggered`.

The keyboard/control layer stayed good: the action file reports
`result=triggered`, `triggered=1`, `sequence=A,S,D,ENTER`,
`trigger_elapsed=19`, and `trigger_key_events=7`. The command summary reports
`open_devices=3`, `input_dev_entries=3`, `hidraw_entries=2`, and
`usb_counts=16/7/5`.

The display hypothesis did not hold. The display summary reports
`result=display_failed`, `step=open`, `errno=2`, `waited=21`, `fb=0`, and
`draw_count=0`. That means `/dev/dri/card0` was absent for the whole 20-second
open window, even before the successful hub switch. The next display task is
therefore not another "keep card0 open across the switch" retry; it needs to
explain or change DRM device materialization timing before `/dev/dri/card0`
exists. In parallel, D4 can keep moving by turning the proven keyboard-control
bridge into real command/shell semantics.

## Progress Note 2026-05-02T10:45Z (Clear run 198 executes a typed STATUS command)

The attended follow-up `bootimg-d4-clear-keyboard-ssusb-shell-198` promoted the
keyboard control bridge from a fixed chord to a tiny command-line interpreter.
The new `keyboard-shell-nothing-ssusb-loop` collects printable key-down events
into a line buffer, treats Enter as submit, and executes built-in commands
without requiring a POSIX shell in the initramfs. The first proof command is
`STATUS`, which captures and persists a live USB/input/Type-C/module snapshot.

The run used the same manual-switch topology as the 194-197 sequence: fastboot
upload from the direct Mac cable, move Clear to the powered hub/keyboard after
Booting/OKAY, type `status` Enter, then move back to the Mac for evidence. The
phone returned to stock Android on slot `_a` with verified boot still `orange`;
evidence is in
`20260502T104320Z-d4-clear-keyboard-ssusb-shell-198-postandroid`. Pre/post
bootloader captures are
`20260502T104120Z-pre-d4-clear-keyboard-ssusb-shell-198-manual` and
`20260502T104352Z-post-d4-clear-keyboard-ssusb-shell-198-status-command`.

The result file reports `result=ok`, `line=STATUS`,
`trimmed_line=STATUS`, `command=STATUS`,
`message=status_snapshot_captured`, `elapsed=10`, `key_events=25`,
`open_devices=8`, `input_dev_entries=8`, `hidraw_entries=5`,
`usb_counts=20/8/6`, `role_writes=1`, `host_write_counts=1/1`, and
`host_write_errno=0`. It also reports `pmic_ucsi=1/1/1/1` and
`modules=1/1/1/1/1` in the command output. The transcript shows one mistyped
line, `TATUS`, followed by the successful `STATUS` submission.

This is not a general shell yet, but it is D4-useful shell semantics: physical
keyboard input now enters a command line, stage0 parses that command, executes
logic selected by the line, and persists command output for post-Android
verification. The next D4 progress step should expand the command vocabulary
toward the D6 demo contract while display materialization remains a separate
branch.

## Progress Note 2026-05-02T11:00Z (Clear run 199 staged as a shell session build)

The unattended follow-up stayed off the phone and produced a build-only artifact
for the next attended manual-switch run:
`bootimg-d4-clear-keyboard-ssusb-shell-session-199`. It extends the run 198
one-line interpreter with `keyboard-shell-session-nothing-ssusb-loop`, a bounded
multi-command session that accepts up to eight non-empty submitted lines and
exits on `DONE`, `EXIT`, or `QUIT`.

The staged vocabulary is `STATUS`, `HELP`, `ECHO <text>`, `MARK <text>`,
`READMARK`/`READ`, and `DONE`. Each command writes the latest durable line/result
files and an indexed `-NN` copy, so the next run can prove a sequence like
`mark d6`, `readmark`, `status`, `done` without losing the earlier command
outputs. `MARK` writes a durable metadata marker file and `READMARK` extracts
the marker value back from that file.

The image is
`/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d4-clear-keyboard-ssusb-shell-session-199/boot.img`
with SHA-256
`586fa0ff415efbec161ff9ca0028d85faa81997af6a279415b3a0b7ca688b71d`.
It was built at `2026-05-02T10:58:42Z` on `expose-builder-nothing-primary`
(`linux_host_name=expose-builder-pixel`) from repo commit
`7430238e387904c3f772d71f020fafabecb5a983` with a dirty tree. The payload
hashes are `expose-tool`
`1fc1837cf2575d7ddffa4deceac6d563992e325b27a859ac20e2fb2ddd8b4baa` and
`expose-rc` `401f04f952499c4159b4d611dc29fae097237ea95f83d5a66b45e0b045b5866b`.
Capsule: `docs/nothing-d4-clear-keyboard-ssusb-shell-session-199-capsule.yaml`.
This artifact is not a phone result and does not reduce the attention class:
the run still requires the Mac fastboot cable, a switch to the powered hub, and
physical keyboard input.

## Progress Note 2026-05-02T11:10Z (Clear run 200 stages the MSM DRM closure for the display pre-open)

The same unattended build window also staged a display-materialization follow-up:
`bootimg-d4-clear-keyboard-ssusb-display-command-msmdrm-200`. This is not a
phone result. It corrects a build-level gap in run 197: the run 197 module
request was the fixed USB host closure and did not include the MSM DRM display
module closure, so `/dev/dri/card0` being absent was not yet a clean display
registration negative.

The 200 artifact keeps the 197 control shape but requests
`msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`
alongside the proven USB host modules. Dependency expansion preserved the panel
selector and inserted `drm_display_helper.ko` before `msm_drm.ko`; the expanded
module list SHA-256 is
`80bfc216c6800a3c90c0dc1e86a9202cf2692cf0e2997c1dff5fa2464666587e`.
The RC also persists `/proc/modules`, `/sys/module/msm_drm/parameters/dsi_display0`,
`/dev/dri`, `/sys/class/drm`, `/sys/kernel/debug/dri`, and DRM/SDE/DSI kmsg
greps to metadata before/after the pre-open attempt.

The image is
`/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d4-clear-keyboard-ssusb-display-command-msmdrm-200/boot.img`
with SHA-256
`f9db191be6210cfc8041ecc3dd0353f2e7664adda78c7864abe24b2f545ace42`.
It was built at `2026-05-02T11:07:31Z` on `expose-builder-nothing-primary`
(`linux_host_name=expose-builder-pixel`) from repo commit
`7430238e387904c3f772d71f020fafabecb5a983` with a dirty tree. Payload hashes:
`expose-tool` `1fc1837cf2575d7ddffa4deceac6d563992e325b27a859ac20e2fb2ddd8b4baa`;
`expose-rc` `5cc2ce4aa099a0c134647a9c81d2d2bdce80ce9e9596b5f03545e39866921d52`.
Capsule:
`docs/nothing-d4-clear-keyboard-ssusb-display-command-msmdrm-200-capsule.yaml`.
The next attended result should distinguish "card0 absent because MSM DRM was
not packaged" from "card0 absent despite MSM DRM loading with the RM69260
selector."
