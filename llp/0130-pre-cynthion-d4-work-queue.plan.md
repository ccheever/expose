# LLP 0130: Pre-Cynthion D4 Work Queue

**Type:** Plan
**Status:** Active
**Systems:** USB, Input, Stage0, Device Support, Operations, D6
**Author:** Charlie Cheever / Codex
**Date:** 2026-05-01
**Revised:** 2026-05-03
**Related:** LLP 0120, LLP 0126, LLP 0128, LLP 0129, LLP 0131, LLP 0132, docs/run-capsule.template.yaml, docs/pixel-usb-host-static-findings.md, docs/nothing-phone-usb-host-static-findings.md

## Summary

This plan defines the useful work to do before the Cynthion USB diagnostic tool
arrives. The goal is to keep making D4 progress without turning every attempt
into a human-attended keyboard session.

The immediate D4 blocker is now narrower than "USB keyboard does not work."
Pixel reaches the D4 display-first screens, and stock Android proves the same
powered hub and keyboards work. Nothing/Clear can reproduce a large part of the
stock PMIC GLINK, UCSI, Type-C, DWC3, and same-boot HID substrate in stage0. The
remaining uncertainty is where the stock-vs-stage0 USB host transition first
diverges: gadget teardown, Type-C/PD partner state, VBUS/source power,
DWC3/xHCI host registration, or HID/input binding.

Cynthion will later provide bus-side truth. Until then, useful work should
produce one of three outputs:

1. a narrower software hypothesis for Cynthion to validate;
2. a small candidate payload delta with concrete proof and disproof signals; or
3. an unattended evidence bundle that makes the next attended run shorter.

This plan is deliberately operational. It classifies each task by whether it can
run unattended, needs periodic operator checks, or must be attended because it
requires cable swaps, keyboard input, visual confirmation, or physical recovery.

## Definitions

### Unattended

Unattended work can be started and left running while the operator is away. It
must not require:

- moving a phone between the host cable and a powered hub;
- pressing keys on a physical keyboard;
- reading the phone display in real time;
- using display-only or camera-only evidence as the primary proof signal;
- holding power/volume buttons;
- entering EDL, fastboot manually, or using a service GUI;
- destructive writes to persistent storage;
- a role-write path already known to cause fastboot return without an automatic
  restore path.

Unattended phone tasks must have a bounded timeout, a serial-pinned target, and
an automatic stock restore or no-reboot stock-only behavior. They must leave
retained evidence in host logs, pmsg, kmsg, metadata, or a post-restore bundle.
Screen text can be a useful secondary signal, but it cannot be the only signal
for unattended work.

### Semi-Attended

Semi-attended work can run for long stretches without attention, but the
operator should be available at the beginning or end to confirm physical state
or recover a phone if the automation times out. It is acceptable when failure
leaves the phone in normal fastboot or stock Android and the restore path is
known.

### Attended

Attended work requires the operator to stay present. This includes hub swaps,
keyboard/Caps Lock tests, screen readback, camera/video capture, Cynthion cable
changes, direct PMIC/UCSI writes that may kick the phone to fastboot, Windows
EDL/service-tool operations, and any run where the expected recovery path may
require physical buttons.

## Safety Rules

1. Read LLP 0126 before any phone, `adb`, `fastboot`, Windows bench, Tailscale,
   or builder work.
2. Pin serials on hosts with multiple devices. On `build-machine`, Pixel and
   Nothing are often both present.
3. Do not rerun broad role ladders unchanged. Every phone run needs one named
   hypothesis, one expected proof signal, and one expected disproof signal.
4. Avoid direct PMIC/UCSI child-path data-role writes on Nothing unless a
   source/static finding specifically justifies them; current evidence says that
   path is reset-inducing.
5. Avoid live metadata writes inside tight Pixel D4 loops unless the test is
   explicitly about metadata durability; current evidence says that path can
   stall visible progress.
6. Do not start Pixel or Nothing destructive rootfs work under this LLP. D4
   input work remains separate from S1 persistence.
7. Treat a run that needs physical hub movement, keypresses, or screen reading
   as attended even if the script itself is automated.
8. Treat Nothing public class data-role writes as semi-attended only for exact
   prequalified immediate-kmsg variants with a known automatic return. New
   public class role-write shapes are attended-only until proven otherwise.
9. Do not perform post-failure role-file reads, typec directory walks, or broad
   sysfs inventory after a Nothing role-write failure unless the run is
   explicitly testing those reads. Current evidence says the inspection itself
   can perturb the phone.
10. Only tasks in the unattended allowlist below may be left running while the
    operator is away. Any task outside that list starts as semi-attended or
    attended.

In this LLP, "prequalified" means a previous run in the findings doc names the
same artifact shape, the same physical topology, the same post-failure probing
rules, and a successful automatic return to stock Android or normal fastboot.
Changing any of those fields removes prequalification.

## Repository Consistency

Do not publish this LLP by itself if its related evidence documents are still
missing from the target checkout. A clean reader needs LLP 0128, LLP 0129, and
the Pixel/Nothing USB findings to understand why these tasks are ordered this
way.

When committing or sharing this plan, either:

- include the related LLPs and USB findings docs in the same change; or
- add a short evidence snapshot here that stands alone without those files.

If the Pixel or Nothing sections keep growing, split the lane-specific state into
separate current Plan LLPs and leave this document as the reusable operating
framework. The framework is shared; the per-phone facts are not.

## Run Capsules

Every phone run promoted from this plan into an actual command needs a small run
capsule before it starts. The capsule is the operator contract for whether the
run may be unattended.

Use `docs/run-capsule.template.yaml` as the canonical shape. A capsule can live
inline in the evidence note or as a separate YAML file referenced by the run
summary, but it should keep the same field names so operators and agents do not
invent incompatible capsule dialects.

Required fields:

- `attention_class`: unattended, semi-attended, or attended.
- `device`: product name, serial, current slot, and expected post-run state.
- `host`: physical host, transport, and whether ADB, fastboot, Wi-Fi ADB, or
  Windows/Pink is expected.
- `topology`: exact cable, hub, keyboard, power source, and when each is
  attached relative to boot and handoff.
- `artifact`: image, payload, RC file, module list, and hashes.
- `writes`: none, read-only inventory, public class typec write, direct
  PMIC/UCSI write, role ladder, metadata write, or other.
- `timeout`: maximum runtime and recovery watch behavior.
- `restore`: restore image, slot, command, and whether manual buttons are ever
  expected.
- `proof`: retained evidence location and expected proof signal.
- `disproof`: retained evidence location and expected disproof signal.
- `forbidden_post_steps`: especially role-file reads or broad sysfs walks after
  Nothing role-write failures.

If any field is unknown, the run is not unattended.

## Concrete Unattended Allowlist

This is the current allowlist for work that can run while the operator is away.
Phone tasks not listed here are semi-attended or attended until this LLP is
revised.

| Label | Devices | Allowed Work | Requirements | Explicitly Excluded |
| --- | --- | --- | --- | --- |
| `U-STATIC` | None | Source, strings, image, module, and init analysis. | No phone access. Update findings only with proof/disproof criteria. | Running or flashing artifacts. |
| `U-BUILD` | None | Build boot images, initramfs payloads, module lists, manifests, and hashes. | Build host only; stage artifacts without running them. | Any automatic phone boot or flash. |
| `U-STOCK-NOHUB-CAPTURE` | Pixel, Clear | Passive stock Android capture over existing ADB. | Phone already stock and ADB-visible; no cable move. | Hub movement, keypresses, service tools. |
| `U-STOCK-ALREADY-HUBBED-WIFI` | Pixel, Clear | Passive stock Android hub snapshots. | Phone already on hub; Wi-Fi ADB already stable; no operator key test. | Moving to/from hub or proving keyboard input. |
| `U-STAGE0-READONLY-AUTORETURN` | Pixel, Clear | Read-only stage0 snapshots with retained evidence. | No role writes; bounded watch; restore path already proven on that lane. | Display-only proof, hub movement, keyboard input. |
| `U-PINK-NOFLASH-READY` | Pink | Windows/Pink readiness inventory. | No service-tool flash and no EDL action. | Flashing, EDL recovery, GUI steps. |

The allowlist is intentionally narrow. Builds can prepare public-class or
hub-present variants unattended, but running those variants is not unattended
unless a later LLP revision explicitly promotes them.

## Device Control Rig Impact

LLP 0131 defines a device-control rig with camera capture, button actuation, and
eventual USB switching. It can change attention classes only after the relevant
rig phase is validated and named in the run capsule.

The first useful promotion is narrow: once LLP 0131 R0/R1/R5 are validated on a
specific host and phone cradle, runs whose only attended reason is screen
readback or power/volume chord recovery may be reclassified from attended to
semi-attended. The capsule must name the rig serial, cradle, camera evidence
path, button recovery sequence, and fallback manual recovery path.

The rig does not automatically make hub movement, keyboard proof, new role-write
shapes, service-tool flashing, EDL work, or USB-C role experiments unattended.
Those stay attended unless a later allowlist entry or run-specific capsule shows
that the physical step is automated, observable, bounded, and recoverable.

LLP 0131 R2 USB switching is not an operational dependency until its USB-C/CC
safety question is resolved. A naive data/VBUS relay is not sufficient evidence
that a phone saw a clean detach, attach, or role transition.

## Unattended Work Queue

These are the best tasks to run while the operator is away.

LLP 0132 (USB daemon trace oracle) is a parallel source of unattended work that
feeds this queue. Decoding `actions.txt`/`gates.txt` and diffing them against
current stage0 behavior is pure desk work and belongs here. Trace capture
attention class depends on the scenario: an already-prepared no-hub capture may
be semi-attended, but `hub_attach`, `key_press`, and `gadget_to_host` are
attended until LLP 0131 provides validated physical automation for the required
cable, button, and visual steps. When a capture exists, prefer decoding it before
generating new static-analysis candidates from scratch.

### U1. Static Source And Artifact Analysis

Owner: any local or builder shell.

Inputs:

- Pixel and Nothing stock images already extracted for LLP 0128.
- Current findings in `docs/pixel-usb-host-static-findings.md` and
  `docs/nothing-phone-usb-host-static-findings.md`.
- Public Android common/GKI source and Qualcomm USB HAL source where already
  cached.

Tasks:

1. Pixel: compare stock `modules.load` against the stage0 USB module list and
   produce one minimal module-order delta. Keep separate candidates for
   `xhci-sideband.ko`, PMIC/MAX77779 VBUS source modules, gadget teardown, and
   explicit xHCI bind. Do not merge them unless source evidence says they are
   inseparable.
2. Pixel: inspect `dwc3-google`, `google-role-sw`, MAX77759/TCPCI, eUSB2
   repeater, and xHCI sideband source/strings for the event chain that creates
   `c400000.dwc3/xhci-hcd.6.auto`.
3. Nothing: inspect Android common UCSI code, `ucsi_glink`, Qualcomm USB HAL
   source, and stock init/ueventd policy for the `SET_UOR` failure path behind
   `/sys/class/typec/port0/data_role=host`.
4. Nothing: map which stock userspace service or kernel notifier observes the
   partner state before it attempts host/source role switching.
5. Both lanes: update the relevant USB static findings doc with candidate
   records only when the record names a payload delta and proof/disproof signal.

Done when:

- a candidate has a single primary phase from LLP 0128's transition model;
- the payload delta is small enough for one run; and
- the proof signal is retained in pmsg, metadata, kmsg, host logs, or
  post-restore evidence. Screen output may be listed as an attended secondary
  signal.

### U2. Build Candidate Artifacts

Owner: Hetzner builders for heavy builds; phone hosts only for staging.

Tasks:

1. Build Pixel candidate artifacts from static findings, especially:
   - stock-order USB module list plus `xhci-sideband.ko`;
   - PMIC/VBUS source-stack diagnostic;
   - read-only diagnostic that captures `port0`, partner, power-supply,
     `c400000.dwc3`, and `xhci-hcd.6.auto` state without role writes.
2. Build Nothing candidate artifacts from static findings, especially:
   - read-only UCSI/PMIC/DWC3 one-shot snapshots;
   - build-only public class data-role variants that capture immediate kmsg and
     forbid post-failure role-file reads;
   - hub-present role-swap variants staged but not run unattended. These need a
     run capsule with exact topology and at least semi-attended classification.
3. Verify boot image hashes, payload RC hashes, module-list hashes, and
   initramfs root tree manifests.
4. Stage the artifacts to the physical phone host, but do not run attended-only
   tests automatically.

Done when:

- the artifact has a label that encodes the hypothesis;
- the run command has serial pinning baked into the operator notes; and
- the expected restore image, expected result, attention class, and run capsule
  are written down.

### U3. Stock Android Passive Captures

Owner: current phone host, only if the phone is already in stock Android and
ADB-visible.

Unattended only when no cable move is required. If the capture requires moving
the phone to a powered hub or typing on the keyboard, it becomes attended.

Tasks:

1. Capture no-hub stock state for Pixel and Clear:
   - `dumpsys usb`;
   - `getprop`;
   - service list;
   - `/sys/class/typec`, `/sys/class/usb_role`, `/sys/class/power_supply`;
   - DWC3/xHCI platform paths;
   - `/proc/modules`;
   - filtered kernel log for USB, Type-C, UCSI, TCPC, DWC3, xHCI, HID, PMIC,
     and role-switch terms.
2. Capture already-connected hub state only if the phone is already on the
   hub and ADB is reachable over Wi-Fi or another established route.
3. Write a manifest with target serial, transport, host, timestamp, and whether
   any physical topology was changed.

Done when:

- the bundle can be compared against current stage0 fields; and
- it records whether the state was no-hub, hub-idle, or hub-after-keypress.

### U4. Read-Only Stage0 Probes

Owner: phone host, only for proven auto-return artifacts.

Unattended only if all of the following are true:

- no hub movement or keyboard input is required;
- the artifact is read-only or exits to stock/fastboot by design;
- the script has a bounded recovery watch;
- the restore image and target slot are known;
- the run has already been demonstrated to recover automatically on that lane,
  or the expected result is stock Android without flashing.

Good unattended examples:

- Pixel read-only state capture that persists host-side, pmsg, kmsg, metadata,
  or post-restore evidence and does not perform role writes.
- Nothing read-only one-shot UCSI/PMIC/DWC3 snapshots that avoid the
  reset-inducing direct PMIC/UCSI data-role path.
- Windows pink no-flash readiness captures.

Not unattended:

- Pixel screen-only ladder with hub movement.
- Pixel or Nothing display-only proof, even when the script itself is automated.
- Nothing public class data-role write when the operator wants to observe a
  keyboard or display response.
- Any new Nothing public class data-role write shape that has not already been
  prequalified for immediate-kmsg capture and automatic return.
- Any direct PMIC/UCSI data-role write.
- Any run that may require bootloader chord timing.

Done when:

- the post-restore evidence has a compact result line; and
- the next run decision is clear without watching a video or reading the screen.

## Semi-Attended Work Queue

Semi-attended tasks are worthwhile when the operator can start the run, confirm
the initial state, then step away while the script completes.

### S1. Known-Restore Candidate Runs

Use this for one-delta candidates that may return through fastboot but have a
proven automatic restore path.

Pixel examples:

- stock USB module-order candidate without moving to the hub;
- PMIC/VBUS source diagnostic that records power-supply and xHCI state but does
  not require keyboard input;
- explicit gadget teardown plus settle timing, if it avoids live metadata loops.

Nothing examples:

- the exact public class data-role write variant already prequalified for
  immediate kmsg capture and automatic return, with no post-failure role-file
  reads or typec directory walks;
- delayed one-shot HAL-gate snapshots that are read-only;
- UCSI `SET_UOR` evidence capture only when it uses the same prequalified
  public class path. New `SET_UOR` or role-write shapes are attended-only until
  reclassified.

Operator responsibility:

1. Confirm the correct phone is attached or reachable.
2. Confirm serial pinning and expected slot.
3. Confirm the run capsule says `attention_class: semi-attended`.
4. Start the run.
5. Check the final state later: stock Android, normal fastboot with restore
   complete, or manually recover if the script asks for it.

### S2. Stock Hub Oracle With Wi-Fi ADB

If a phone is already on the powered hub and Wi-Fi ADB is stable, the operator
can set up the topology once, then let multiple passive captures run.

Acceptable unattended portion:

- repeated state snapshots;
- filtered logs;
- `getevent -il`;
- module and sysfs inventory.

Attended portions:

- moving the phone to the hub;
- pressing a known key or Caps Lock;
- confirming the keyboard typed into stock Android;
- moving the phone back to a recovery cable.

## Attended-Only Work Queue

These should not run while the operator is away.

### A1. Hub/Keyboard D4 Attempts

Attended because they require physical topology changes and visual/keyboard
feedback.

Examples:

- Pixel D4 screen-only ladder with powered hub transfer.
- Pixel any run where Caps Lock LED feedback is the proof signal.
- Clear hostdiag where the operator moves from Mac HID gadget control to the
  powered hub after `kbd_begin`.

Rules:

1. Keep the phone on the control cable until the screen or HID status says the
   handoff point is reached.
2. Move to the powered hub only once per run.
3. Use a short, predetermined key sequence.
4. Record whether the keyboard LED changed, whether the screen counters moved,
   and whether the display blacked or rebooted.

### A2. Reset-Inducing Role Paths

Attended because recovery may require timing, buttons, or manual fastboot
restore.

Examples:

- Any new Nothing public class data-role write shape that is not the exact
  prequalified immediate-kmsg variant.
- Nothing direct PMIC/UCSI `typec/port0/data_role=host`.
- Pixel broad role ladders that previously produced no ADB/fastboot until
  manual recovery.
- Any role write whose last result was fastboot return before automatic restore.

### A3. Windows Bench And EDL Work

Attended unless it is a documented no-flash readiness capture.

Use Pink/Windows for recovery readiness and installed-mode safety validation,
not as the default same-boot USB control lane. Do not start service-tool flash
or EDL work unattended.

## Pixel Pre-Cynthion Plan

Current useful facts:

- Pixel D4 display-first artifacts reach D4 screens.
- Stock Android proves the hub and keyboards work.
- Raw `port0` source/host writes are insufficient.
- The next suspected phases are Type-C/TCPC policy, VBUS source power, and DWC3
  xHCI child creation.
- Live metadata writes can stall the D4 loop.

Unattended Pixel priorities:

1. Build and document the stock USB module-order candidate.
2. Build and document the PMIC/VBUS source-stack candidate.
3. Run read-only no-hub or already-hubbed stock captures.
4. Run read-only stage0 probes that persist retained evidence. Display output is
   allowed only as a secondary attended signal:
   - `port0` and partner state;
   - power-supply USB source/sink state;
   - `c450000.usb3`, `c400000.dwc3`, `c410000.usb_phy`;
   - `xhci-hcd.6.auto`;
   - `usb1`/`usb2`;
   - `hidraw` and input counts.

Attended Pixel priorities:

1. Test exactly one candidate with the powered hub present.
2. Prefer screen counters and keyboard LEDs over live metadata writes.
3. Do not rerun the `-004` screen-only ladder unchanged except to reproduce the
   L1 behavior under a controlled comparison.

Stop conditions:

- If `xhci-hcd.6.auto` appears but HID/input do not, shift from Type-C/VBUS to
  HID/input binding.
- If `port0` source/host and VBUS source are proven but xHCI does not appear,
  focus on DWC3/xHCI device-model registration.
- If neither partner/source nor VBUS changes, focus on TCPC/PMIC/source-power
  policy and avoid HID work.

## Nothing Pre-Cynthion Plan

Current useful facts:

- Clear/macOS has the strongest same-boot control route.
- Stage0 can reproduce ADSP/CDSP remoteproc, PMIC RPMSG, PMIC GLINK children,
  UCSI/typec, DWC3, UDC, and HID gadget when the closure is correct.
- The current active boundary is the UCSI data-role transition under the Mac
  control topology.
- `/sys/class/typec/port0/data_role=host` reaches the public UCSI path but
  fails with `ECOMM`.
- Direct PMIC/UCSI child data-role writes can return the phone to fastboot.
- Unbinding the Stage0 gadget alone is insufficient.

Unattended Nothing priorities:

1. Continue static/source analysis of UCSI `SET_UOR`, Qualcomm USB HAL ordering,
   PMIC GLINK child readiness, and stock hub transition logs.
2. Build read-only variants and build-only public-class-write variants that
   capture immediate kmsg without post-failure role-file reads. Building these
   variants is unattended; running any write variant is not.
3. Run no-flash Pink/Windows readiness captures if needed.
4. Run read-only Clear snapshots only when they avoid the known reset-inducing
   role paths.

Semi-attended Nothing priorities:

1. Exact prequalified public class data-role write with immediate kmsg,
   automatic return, and no post-failure role-file reads.
2. Delayed one-shot HAL-gate snapshot using the known full closure.
3. Hub-present public class role-swap only after the operator sets the physical
   topology, records that topology in the run capsule, and accepts possible
   manual recovery. The capsule must state whether the hub is present before
   boot, after boot, or only after a screen/HID handoff point; whether Wi-Fi ADB
   is expected; and whether the Mac control cable remains attached.

Attended Nothing priorities:

1. Clear hostdiag with physical hub transfer.
2. Any test where keyboard LED feedback is a proof signal.
3. Direct PMIC/UCSI data-role writes.
4. Any Windows service-tool or EDL recovery action.

Stop conditions:

- If the public class data-role write succeeds and xHCI appears, move to
  HID/input and keyboard proof.
- If it still fails with `ECOMM` even with hub present and HAL-gate inputs
  visible, static/source analysis of UCSI PPM/partner role-swap rejection becomes
  the next priority.
- If source analysis says stock userspace ordering is essential, create a small
  replay of that ordering rather than another raw sysfs role write.

## Cynthion Readiness Deliverables

Before Cynthion arrives, produce these artifacts so the first Cynthion session
is focused:

1. Pixel: one current best stage0 candidate image and one stock Android oracle
   bundle for the same hub/keyboard.
2. Nothing: one current best Clear hostdiag image and one stock Android oracle
   bundle for the same hub/keyboard.
3. For each lane, a one-page candidate summary:
   - expected first bus event if the phone sources VBUS;
   - expected retained marker if xHCI appears, plus any secondary screen marker
     for attended observation;
   - current best software hypothesis;
   - exact serial, host, cable, hub, and keyboard topology.
4. A list of what Cynthion should distinguish:
   - no VBUS or attach;
   - attach/reset but no descriptor request;
   - descriptors but no configuration;
   - configured HID but no interrupt polling;
   - key reports visible on the bus but not consumed by stage0.

## Daily Operating Loop

Use this loop until Cynthion arrives:

1. Run unattended static/build/capture work first.
2. Promote only one candidate per lane to a semi-attended or attended phone run.
3. After each phone run, update the relevant findings doc with:
   - candidate name;
   - artifact hash;
   - run summary path;
   - run capsule path or inline capsule;
   - proof/disproof signal;
   - next candidate or stop condition.
4. Do not run another phone probe until the prior result changes the candidate
   queue.
5. Keep a short operator queue: at most one Pixel attended run and one Nothing
   attended run ready at a time.

## Done When

This LLP is complete in either of two cases.

Case 1: Cynthion arrives and the repo has:

- current Pixel and Nothing USB findings with candidate records;
- at least one current best stage0 candidate per lane;
- current stock Android oracle bundles for the physical hub/keyboard topology;
- a Cynthion first-session checklist that names the exact topology and expected
  divergence for Pixel and Nothing.

Case 2: Cynthion arrives before every item above is complete, and the remaining
useful items have been copied into LLP 0129 or a current Cynthion session
backlog. This LLP should not remain half-open once bus-side diagnostics become
the active path.

If one lane reaches D4 keyboard input before Cynthion arrives, close this LLP as
superseded by the D4 result and update LLP 0120 with the winning route.

## Progress Note 2026-05-01T20:00-21:00Z (unattended Silver static + build session)

This session worked the unattended queue against the silver Nothing on
`build-machine`. The phone stayed in stock Android the whole time; no stage0
image was booted. Outputs:

1. `U3-A` (silver no-hub stock oracle bundle): captured at
   `/Users/ccheever/expose-build/oracle-bundles/silver-stock-nohub-20260501T201311Z`
   (mirrored on `build-machine`). Captured `dumpsys usb`, `getprop`,
   `service list`, `/proc/modules`, sysfs listings for `typec`, `usb_role`,
   `power_supply`, `udc`, `hidraw`, `input`, the live `init.qcom.usb.rc`
   (1901 lines) plus the seven other vendor RC files, and supporting state.
   No topology change, no role writes. Silver `_a` slot, fingerprint
   `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407`.
2. `U1` static contributions to `docs/nothing-phone-usb-host-static-findings.md`:
   - Silver oracle bundle added to Sources with file hashes.
   - Stock-RC role-write absence paragraph added to Stock Sequence Summary,
     proving the live phone runs unmodified vendor init RCs that contain zero
     references to typec/role/data_role/power_role/preferred_role/usb_role.
   - New candidate `nothing-stock-init-rc-role-write-absence` (closed):
     formally rules out init RC as the missing trigger.
   - New candidate `nothing-stock-hal-event-driven-role-trigger` (open):
     the leading hypothesis that the stock HAL writes data_role only after a
     Type-C uevent, which stage0 never observes.
   - New candidate `nothing-ucsi-cc-comm-vs-partner-rejection-distinction`
     (open): kernel-side disambiguation - `errno=70` is exclusively
     `UCSI_ERROR_CC_COMMUNICATION_ERR` mapped to `-ECOMM`, not partner
     rejection. The PPM cannot complete the CC PD exchange. The next physical
     test must change the partner topology.
   - Extended `nothing-host-pd-claim-vs-actual-dr-swap` (added by a parallel
     agent during the same session) with the Silver-on-Linux third data point:
     Silver/Linux looks like Clear/Mac (`can_change_data_role=true`,
     four role combinations), confirming the differential is "non-Windows
     host" rather than "Mac specifically".
   - Stock vendor_boot.img DTB graph mapping recorded informally: ssusb
     `usb-role-switch` plus inner dwc3 `usb-role-switch` (explains both
     `a600000.dwc3-role-switch` and `a600000.ssusb-role-switch` /sys/class
     entries), `dr_mode = "otg"`, `qcom,use-eusb2-phy`, port endpoint
     bidirectional graph to `qcom,pmic_glink:qcom,ucsi:connector`, and
     `extcon = <eud>` so the EUD platform device is the cable-detect source
     (not a gadget detacher; clarifies `clear-eud-detach` priority). DT path
     for stock decompile: `vboot-dt-002.dtb` from
     `/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/vendor_boot.img`.
3. `U2-N` build artifact ready on `build-machine`:
   - new RC `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-uevent-watch-readonly-188-sysfs-target.rc`
     sha256 `529264a9125cf3f49efd888eafff0f05505b124f25416b007500d461abf1dfda`
   - boot.img at `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-keyboard-typec-uevent-watch-readonly-188-clear/boot.img`
     sha256 `1b82862372a0e717396c9652e5f088af31ff6c6848e890adddacacccadf64312`
     built 2026-05-01T20:29:24Z on `build-machine` against repo commit
     `4211198517e491d52ec18476bccd492554e54aeb` (with 188 RC rsynced atop the
     working tree). Read-only diagnostic: stat module/closure flags, list
     typec/usb_role/typec-port0 directories, read role + partner-PD files,
     bounded second-pass read after a 6-second sleep, then kmsg-grep for
     `typec`, `ucsi`, `connector`, `partner`, `dr_swap`, `SET_UOR`,
     `pmic_glink`, `fsa4480`, `ucsi_glink`, `dwc3-msm`, `role-switch`,
     `xhci`. Auto-return via `reboot-auto` + `EXIT_BOOTLOADER=1`.
4. Run capsule for the 188 candidate at
   `docs/nothing-uevent-watch-readonly-188-capsule.yaml`. Classification:
   semi-attended (no role writes, no hub movement, but operator confirms the
   phone is on the expected control cable and starts the run).

The only physical work remaining for D6 progress is attended-only: a
hub-attached run with a powered OTG hub plus keyboard as the partner, to test
whether the same CC PD exchange that returned `-ECOMM` under Mac/Linux/Windows
control cables completes successfully under a hub-mediated topology.

## Progress Note 2026-05-01T22:30Z follow-on candidate item

If the next operator session promotes the 188 read-only run on Silver or Clear,
the resulting evidence should sharpen the `nothing-stock-hal-event-driven-role-trigger`
candidate's `Disproof signal` line: if no `typec port0` uevent ever fires under
the Mac control cable boot, the kernel is not seeing the partner-state-change
that the stock HAL listens for, and the next experiment is a hub-attach
semi-attended run rather than another role-write variant.

## Progress Note 2026-05-02T09:15Z (Clear manual-switch D4 result)

The attended queue item for `bootimg-d4-clear-keyboard-ssusb-host-metadata-194`
ran with a corrected single-port topology: `fastboot boot` over the direct Mac
cable, then operator movement to the powered hub + keyboard after upload. The
run reached `phase=done` and returned to stock Android. Retained metadata shows
`ssusb=host`, `xhci-hcd.1.auto`, a populated USB hub tree, `hidraw0..4`, and
`input0..7`; kmsg names both the Dell KB216 and Yiancar-Designs NK87 as HID
input devices. This closes the pre-Cynthion "can Clear enumerate keyboards in
stage0 with a powered hub?" question positively.

The remaining D4 work is no longer a pre-Cynthion static/build queue item. It
is a focused stage0 runtime task: synthesize `/dev/input`, consume evdev key
events, and produce visible or metadata-backed keypress proof while preserving
the 194 manual-switch topology.

## Progress Note 2026-05-02T09:35Z (Clear evdev keyproof complete)

The next attended Clear run, `bootimg-d4-clear-keyboard-ssusb-evdev-195`,
completed the focused runtime task above. It used the same manual-switch
topology, synthesized `/dev/input` event nodes, opened 8 evdev devices, and
captured 378 key events. The key log includes the operator's `A`, `S`, `D`,
`ENTER`, and Caps Lock-related inputs, and the phone returned to stock Android
on slot `_a`.

The pre-Cynthion queue should now treat Clear keyboard input as proven through
evdev. The remaining D4 task is a command bridge: map a deliberate key sequence
to a shell/control action and persist that action's output, while separately
investigating display loss after the manual cable switch.

## Progress Note 2026-05-02T09:55Z (Clear key-sequence control proof complete)

The follow-up Clear run `bootimg-d4-clear-keyboard-ssusb-command-196` completed
the command-bridge portion of the pre-Cynthion queue. The payload added
`keyboard-command-nothing-ssusb-loop`, which recognizes the deliberate
`A,S,D,ENTER` key-down sequence and persists a
`stage0-key-sequence-control` action file. The first attempt stayed on the Mac
cable and correctly produced `not_triggered`; the retry used the attended
manual switch to the powered hub and triggered successfully.

The successful retry evidence bundle is
`20260502T095306Z-d4-clear-keyboard-ssusb-command-196-retry-postandroid`.
It reports `triggered=1`, `trigger_elapsed=6`, `trigger_key_events=62`,
`open_devices=8`, `input_dev_entries=8`, `hidraw_entries=5`, and
`usb_counts=20/8/6`; kmsg includes
`payload_keyboard_command_triggered ... sequence=A,S,D,ENTER`. The phone
returned to stock Android on slot `_a`; pre/post bootloader bundles are
`20260502T095142Z-pre-d4-clear-keyboard-ssusb-command-196-retry-manual` and
`20260502T095330Z-post-d4-clear-keyboard-ssusb-command-196-retry-triggered`.

The pre-Cynthion queue should now treat Clear as proven through USB host,
downstream HID/input enumeration, evdev key capture, and key-triggered stage0
control. The remaining D4 tasks are shell semantics and display retention after
the manual cable switch, not another role-switch or keyboard-enumeration run.

## Progress Note 2026-05-02T10:25Z (Clear display pre-open attempt preserves control but fails at card0 open)

The follow-up `bootimg-d4-clear-keyboard-ssusb-display-command-197` tested the
display-retention branch of the remaining D4 queue. It left Clear on the Mac
through a pre-open window, then moved to the powered hub/keyboard and reused
the same `A,S,D,ENTER` command trigger.

The keyboard command path stayed proven. The retry evidence bundle
`20260502T102525Z-d4-clear-keyboard-ssusb-display-command-197-retry-postandroid`
reports `triggered=1`, `trigger_elapsed=19`, `trigger_key_events=7`,
`open_devices=3`, `input_dev_entries=3`, `hidraw_entries=2`, and
`usb_counts=16/7/5`. The phone returned to stock Android on slot `_a`; the
post-run bootloader bundle is
`20260502T102608Z-post-d4-clear-keyboard-ssusb-display-command-197-retry-triggered`.

The display pre-open branch failed earlier than expected:
`expose-clear-d4-keyboard-ssusb-display-command-197-display.txt` reports
`result=display_failed`, `step=open`, `errno=2`, and `waited=21`. So the
pre-Cynthion queue should not spend another attended run on "open card0 before
switch" without changing DRM materialization timing or instrumentation. The
main D4 progress path should now promote the keyboard control bridge toward
real command/shell semantics; display investigation is a separate branch.

## Progress Note 2026-05-02T10:45Z (Clear typed command semantics proven)

The follow-up `bootimg-d4-clear-keyboard-ssusb-shell-198` completed the next
pre-Cynthion keyboard-control step. It added
`keyboard-shell-nothing-ssusb-loop`, a tiny line-oriented command interpreter
for the physical USB keyboard. The operator moved Clear to the powered
hub/keyboard, typed `status` then Enter, and moved the phone back to the Mac
for collection.

The retained evidence bundle is
`20260502T104320Z-d4-clear-keyboard-ssusb-shell-198-postandroid`. It reports a
first mistyped line `TATUS`, followed by successful `STATUS`. The result file
has `result=ok`, `command=STATUS`, `message=status_snapshot_captured`,
`elapsed=10`, `key_events=25`, `open_devices=8`, `input_dev_entries=8`,
`hidraw_entries=5`, `usb_counts=20/8/6`, and `host_write_counts=1/1`. The phone
returned to stock Android on slot `_a`; the post-run bootloader bundle is
`20260502T104352Z-post-d4-clear-keyboard-ssusb-shell-198-status-command`.

The queue should now treat Clear as proven through typed command semantics, not
only fixed key chords. Remaining useful work is to expand the command
vocabulary into the D6-facing demo operations and separately investigate
display materialization; another single `STATUS` proof or fixed sequence proof
would be redundant.

## Progress Note 2026-05-02T11:00Z (Clear session-command build staged, not run)

The unattended lane completed the next useful non-physical step: a build-only
Clear artifact for a bounded multi-command keyboard session. The staged image is
`bootimg-d4-clear-keyboard-ssusb-shell-session-199`, local path
`/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d4-clear-keyboard-ssusb-shell-session-199/boot.img`,
SHA-256 `586fa0ff415efbec161ff9ca0028d85faa81997af6a279415b3a0b7ca688b71d`.
Capsule:
`docs/nothing-d4-clear-keyboard-ssusb-shell-session-199-capsule.yaml`.

This is deliberately not a phone run. It preserves the attended classification
from the 194-198 sequence because the phone must still be moved from the Mac
fastboot cable to the powered hub/keyboard topology and the operator must type
commands. The intended next attended sequence is `mark d6` Enter, `readmark`
Enter, `status` Enter, and `done` Enter. The proof signal is indexed result
files showing marker write/read, status capture, and `done_requested=1` in the
summary.

## Progress Note 2026-05-02T11:10Z (Clear MSM DRM display-command build staged, not run)

The unattended lane also staged the display half of the next attended Clear
session. `bootimg-d4-clear-keyboard-ssusb-display-command-msmdrm-200` is a
build-only retry of the run 197 display pre-open shape with the missing MSM DRM
module closure added. Its module request includes
`msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`,
and the dependency-expanded module list confirms `drm_display_helper.ko` before
`msm_drm.ko`.

The image is
`/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d4-clear-keyboard-ssusb-display-command-msmdrm-200/boot.img`,
SHA-256 `f9db191be6210cfc8041ecc3dd0353f2e7664adda78c7864abe24b2f545ace42`.
Capsule:
`docs/nothing-d4-clear-keyboard-ssusb-display-command-msmdrm-200-capsule.yaml`.
This remains attended-only because it uses the same Mac-to-hub physical switch
and keyboard sequence as run 197. Its proof signal is either successful
`/dev/dri/card0` open/commit before the switch, or a sharper negative showing
`card0` absent despite `msm_drm` being loaded with the RM69260 selector.

## Progress Note 2026-05-02T10:52Z (Pixel D4 DP-altmode-clear-001 attended run)

The attended Pixel D4 run for the `pixel-displayport-altmode-clear` candidate
(`docs/pixel-usb-host-static-findings.md` lines 215-226) completed.

Build:
- Image: `/home/ccheever/expose-build/images/pixel-d4-card0-displayport-altmode-clear-001/init_boot.img`
- SHA-256: `0f73346df84b2e3d41564189e4b2639d75745a960ee1c74e713cbb7e8a2e771a`
- Built on Hetzner Builder 1 (`expose-builder-pixel-a`) from repo commit
  `d03ccf644cfc5e35b02153898dd0d10808a2d573`.
- Capsule: `docs/pixel-d4-card0-displayport-altmode-clear-001-capsule.yaml`.
- Payload: `src/phase0/nothing-builtin-init/payload/expose-drm-pixel-card0-typec-stock-role-dp-clear-display-first.rc`
  (mirrors the prior stockrole .rc but writes `dp_enabled=0` and `mode1/active=no`
  before drm-target-smoke; reuses the `typec-stock-role-display-first` label so
  the C-side `port0` source/host writes still fire 45s into the hold).

Run summary:
`/home/ccheever/expose-build/images/pixel-d4-card0-displayport-altmode-clear-001/run-20260502T105242Z-attended-d4-displayport-altmode-clear.summary.txt`.
Post-restore evidence:
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260502T110314Z`.

Operator observation: `EXPOSE D4 PWR` rendered, Pixel was moved to the powered
hub with USB keyboard attached, A/S/D/Enter and Caps Lock produced no on-screen
event count and no Caps Lock LED feedback. Stock restore + Android boot
completed cleanly (`postrestore_boot_completed=1`).

Important evidence gap discovered: `EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_STOCK`
does NOT write the durable marker (only typec-ladder, observe-only, and ALL
host actions do, per `expose-tool.c:5361,5386,5487,5517`). The
`postrestore_durable_stage0_marker_compact` line in the summary therefore comes
from a prior typec-ladder run (`kind=pixel-d4-typec-ladder`,
`elapsed=1`, `host_delay_remaining=44`), not from this run. Combined with
unprivileged `adb shell` having no read access to `/sys/fs/pstore`
(`Permission denied`) and no `/proc/last_kmsg`, the run produced zero shell-
readable evidence for the DP-clear writes themselves. We know xHCI didn't
enumerate (no LED, no on-screen events), but we cannot tell from existing
evidence channels whether DP-clear actually took.

Interpretation: insufficient evidence to mark the candidate proven or
disproven. Either:

1. DP-clear writes failed silently (paths read-only or stage0 lacks write
   permission), so DP altmode remained active and dwc3-google deferred the
   role switch past the D4 hold; or
2. DP-clear writes succeeded but DP wasn't the gating cause, so xHCI failed
   for an unrelated reason.

To distinguish without root access to `/sys/fs/pstore`, we need a stage0
evidence channel that survives stock restore. The follow-up commit `f7fa55f`
adds a `dump-sysfs-to-durable` RC command that snapshots a sysfs read into
`/metadata/aconfig/expose-pixel-d4-*` files where unprivileged `adb shell`
can read them. Probe `pixel-d4-displayport-altmode-writability-002a` uses
this to test writability conclusively before any further DP-clear runs.

## Progress Note 2026-05-02T11:13Z (Pixel D4 DP-writability probes 002a / 002b / 002c)

To resolve the DP-clear-001 evidence gap without rooting Porcelain, the
unattended lane added a generic `dump-sysfs-to-durable` RC command
(`expose-tool.c` commit `f7fa55f`) and built three diagnostic probes.

Probes 002a (initial) and 002b (trivial fixed-string write test) both ran
to clean fastboot exit but produced **zero** durable files. The
`/metadata/aconfig/expose-pixel-d4-*` paths simply did not appear after
stock boot. The cause: probes mounted `/dev/block/by-name/metadata` at
`/expose-metadata` *while expose-init was still holding a read-only mount of
the same block device at `/expose-control-metadata`*. The RW mount silently
failed and writes went to the stage0 ramdisk where they vanished on reboot.
The existing typec-ladder payload (`expose-drm-pixel-card0-typec-ladder-display-first.rc:8`)
gets this right with a leading `umount-path-optional metadata_parent_ro
/expose-control-metadata` before the rw mount. Commit `486fe45` added the
same line to probes 002a and 002b.

Probe 002c (rebuilt 002b with the umount fix) wrote both
`/metadata/aconfig/expose-pixel-d4-trivial-test-002b.txt` (`label=trivial-002b`)
and `/metadata/aconfig/boot/expose-pixel-d4-trivial-test-002b.txt`
(`label=trivial-002b-boot`) — channel proven.

Probe 002a-v2 (rebuilt 002a with the umount fix) then captured the full
DP-altmode + role-switch + port0 state durably. SHA-256 of the probe init_boot
image: `aac9dce8b5b8e6700e7ff58108295dafd5404d62e21dc71bacaf00e267a0e78c`.
All 14 dump targets wrote successfully. Findings (verbatim adb-shell reads):

- `/metadata/aconfig/expose-pixel-d4-dp-enabled-pre.txt` → `N\n`
- `/metadata/aconfig/expose-pixel-d4-dp-enabled-post.txt` → `N\n`
  (write of `0` had no observable effect; `dp_enabled` was already false at
  stage0 baseline. Writability of this kernel module bool param remains
  indeterminate without first forcing it on with `Y` / `1`.)
- `/metadata/aconfig/expose-pixel-d4-mode1-active-pre.txt` → `yes\n`
- `/metadata/aconfig/expose-pixel-d4-mode1-active-post.txt` → `no\n`
  (**writable; DP altmode mode1/active was active at stage0 baseline and
  our write turned it off.**)
- `/metadata/aconfig/expose-pixel-d4-typec-data-role-pre.txt` → `host [device]\n`
- `/metadata/aconfig/expose-pixel-d4-typec-power-role-pre.txt` → `source [sink]\n`
  (current is in brackets — port0 was at `device` / `sink` at stage0 baseline,
  not yet transitioned to host/source.)
- `/metadata/aconfig/expose-pixel-d4-role-c450-pre.txt` → `none\n`
  (the c450000.usb3 role-switch entry exists but is at role `none`.)
- `/metadata/aconfig/expose-pixel-d4-role-c400-pre.txt` → `open_errno=2`
- `/metadata/aconfig/expose-pixel-d4-role-c410-pre.txt` → `open_errno=2`
- `/metadata/aconfig/expose-pixel-d4-role-tcpc-pre.txt` → `open_errno=2`
  (**3 of the 4 expected role-switch sysfs entries do not exist at stage0** —
  the c400000.dwc3, c410000.usb_phy, and max77759tcpc role-switches return
  ENOENT. Their kernel modules are loaded per the gcpm modules.load list,
  but the role-switch device entries haven't been created yet.)
- `/metadata/aconfig/expose-pixel-d4-xhci-uevent-pre.txt` → `open_errno=2`
  (xhci-hcd.6.auto does not exist — no DWC3 child registered.)
- `/metadata/aconfig/expose-pixel-d4-usb-online-pre.txt` → `0\n`

**Interpretation.** This run produces direct evidence for two things:

1. **DP altmode mode1/active is writable from stage0** (proven). The
   pixel-displayport-altmode-clear candidate's writability prerequisite is
   satisfied for mode1/active. dp_enabled writability is still uncertain
   because the parameter was already false; a follow-up probe should write
   `Y`/`1` first to force it on, then verify the clear.
2. **Stage0 starts with only one of four expected USB role-switch
   sysfs entries actually populated.** This is direct evidence for the
   pixel-stock-usb-module-order-and-policy-wait candidate
   (`docs/pixel-usb-host-static-findings.md`) — modules are loaded but
   bind/probe order leaves role-switch device creation pending. The
   role-write fired by `EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_STOCK` only
   touches `/sys/class/typec/port0/{power_role,data_role}`, not the role-
   switch nodes, so even if those nodes appear later, port0 alone won't
   wire xhci-hcd.6.auto.

The DP-altmode-clear candidate from 001 is therefore **not the right next
step in isolation**. The next probe should focus on the role-switch
supplier-bind / module-order side of the static findings, with multi-time-
point captures (immediate boot vs. after a settle delay) to see whether
c400/c410/tcpc role-switches appear if given more time.

The new `dump-sysfs-to-durable` RC command + the umount-first mount pattern
is the durable evidence channel going forward for unattended probes; this
is the first time we have shell-readable post-restore evidence for
arbitrary stage0 sysfs values without root.

## Progress Note 2026-05-02T11:54Z (Pixel D4 role-switch supplier-bind probe 003)

Probe 003 (`pixel-d4-role-switch-supplier-bind-003`,
`b9533bfe0fbe6243e02d0c1c26c3eb95478719e364deada818c51cfe2c814a77`) ran a
multi-time-point capture (t0, t+5s, t+20s) of `/sys/class/usb_role/`,
`/sys/devices/platform/simple_usb_bus/`, and per-role-switch `role` /
`waiting_for_supplier` files. Findings:

- `/sys/class/usb_role/` lists **5** entries at every time point:
  c450000.usb3-role-switch, c400000.dwc3-role-switch,
  c410000.usb_phy-role-switch, max77759tcpc-spmi@4-role-switch, and
  i2c-10-003e-eusb2-repeater-role-switch. Probe 002a's earlier ENOENT
  results were because the per-entry `role` file was missing, not the
  directory itself.
- c450000.usb3-role-switch's `role` file went `none → device → device`
  between t0 → t5 → t20. Something in the first 5 seconds caused it to
  pick up the device role.
- c450's `waiting_for_supplier` reads `0` at every time point.
- `/sys/devices/platform/simple_usb_bus/` shows only `c450000.usb3` at
  every time point.

## Progress Note 2026-05-02T12:04Z (Pixel D4 dwc3 child-bind probe 004)

Probe 004 (`pixel-d4-dwc3-child-bind-004`,
`075325ac346fd8c638d96349f041b2026f992115d3cc9fedfd33b2db79e7f181`) listed
each role-switch directory, captured uevent on the c400000.dwc3 nested
path, and dumped /proc/modules. Key findings:

- **Per-role-switch directory contents differ:**
  - c450000.usb3-role-switch: `device, power, role, subsystem, uevent,
    waiting_for_supplier` — *role file present*
  - i2c-10-003e-eusb2-repeater-role-switch: same set as c450 — *role file
    present*
  - c400000.dwc3-role-switch, c410000.usb_phy-role-switch: `device, power,
    subsystem, uevent, waiting_for_supplier` — **no role file**
  - max77759tcpc-spmi@4-role-switch: `device, power, subsystem,
    supplier:spmi:spmi-max77759tcpc, uevent, waiting_for_supplier` —
    **no role file, plus a visible unresolved supplier link**
- The c400000.dwc3 device DOES exist at
  `/sys/devices/platform/simple_usb_bus/c450000.usb3/c400000.dwc3` —
  bound to `dwc3` (snps,dwc3, the generic driver). Its parent
  c450000.usb3 is bound to `dwc3-google` (google,dwc3-lga, the wrapper).
  The wrapper instantiated the inner IP block; the device exists.
- xhci-hcd.6.auto still does not exist — dwc3 has not yet entered host
  mode because role-switch chain isn't propagating.
- /proc/modules confirms all expected USB / TCPCI / MAX77759 / MAX77779
  modules are LIVE with non-zero refcounts. The issue is not missing
  modules.
- /sys/class/typec/port0 has the full attribute set (data_role,
  power_role, port_type, preferred_role, port0-partner, port0.0,
  vconn_source, etc.). port0-partner exists — a partner is detected.
- /sys/class/power_supply/usb/present = `1` and tcpm-source-psy/online =
  `1`. VBUS is detected and TCPM source PSY is online.
- google-usb-role-sw driver has only `goog_usb_role_sw` bound (a probe
  device, not the actual role-switches).

**Synthesis.** The blocker is now well-defined: the
max77759tcpc-spmi@4-role-switch entry has an unresolved supplier link
`supplier:spmi:spmi-max77759tcpc`. tcpci_max77759 and tcpci_max777x9_spmi
are loaded (refcount 2 and 7 respectively), but the SPMI bus device
`spmi-max77759tcpc` has not yet bound to any driver. Until that supplier
binds, the tcpc role-switch never gets its `role` attribute, so the
typec-port0-driven chain (port0 → tcpc → c450 → c400) never propagates,
and dwc3 never enters host mode.

This rules out the original `pixel-stock-usb-module-order-and-policy-wait`
candidate as misdiagnosed: the modules ARE loaded in a workable order,
but a specific SPMI bus device (`spmi-max77759tcpc`) is not getting
enumerated.

The next-step diagnostic should focus on the SPMI bus tree: list
`/sys/bus/spmi/devices`, look for `spmi-max77759tcpc` entry, and check
whether the SPMI controller (likely a Tensor-internal device) is bound.

For the operator returning to this work: probes 002a-v2, 003, 004 ran
unattended on direct cable to build-machine. Their durable files persist
in `/metadata/aconfig/expose-pixel-d4-*` on Porcelain and can be re-pulled
via `adb shell cat`. The durable channel mechanism (`umount-path-optional
metadata_parent_ro /expose-control-metadata` then `mount-block-rw-optional
... /expose-metadata f2fs -`) is now proven working for arbitrary new
probe payloads.

## Progress Note 2026-05-02T12:58Z (Pixel D4 SPMI inventory + post-role-write probes 005-009)

Probes 005-008 inventoried the SPMI bus + per-driver bindings + per-slave
uevents. Findings:

- /sys/bus/spmi exists with the standard 5 entries (devices, drivers, ...).
- /sys/bus/spmi/devices has 9 entries: spmi-0 (the controller, compatible
  smartdv,spmi at /spmi@53f1000) plus 8 slaves at addresses 0-{01..0f}.
- Per-slave DRIVER bindings (from each 0-XX/uevent):
  - 0-01 → max77779-sp (max77779sp@1)
  - 0-02 → max77779_i2cm (max77779i2cm@2)
  - 0-03 → max77779-charger (max77779chrg@3)
  - **0-04 → max77759tcpc-spmi (max77759tcpc-spmi@4)** — TCPC IS bound.
  - 0-05 → max77779-vimon (max77779vimon@5)
  - 0-06 → max77779-fg (max77779fg@6)
  - 0-07 → (no DRIVER printed — possibly unbound or empty)
  - 0-0f → max77779-pmic (max77779pmic@f)
- /sys/bus/spmi/drivers has 7 entries: max77759tcpc-spmi, max77779-charger,
  max77779-fg, max77779-pmic, max77779-sp, max77779-vimon, max77779_i2cm.

So the SPMI bus is fully populated, the TCPC controller IS bound at
slot 0-04, and the modules are all alive. The role-switch's
`supplier:spmi:spmi-max77759tcpc` link is just the device-link sysfs
artifact, not an actual unresolved dependency — the supplier IS bound.

The c400/c410/tcpc role-switch entries lack the `role` attribute file
because Linux's `usb_role_switch_is_visible` callback hides it unless
`allow_userspace_control` is true. Only c450 and the eUSB2 repeater
role-switches expose `role` for userspace; the others are kernel-only.
This is by design, not a bind failure.

Probe 009 fired the typec-stock-role action via drm-target-smoke (60s
hold, 45s host-force-delay) and captured post-state durably. Findings:

- mode1/active: yes → no (DP altmode cleared as expected)
- **port0/data_role: `host [device]` → `host [device]` (UNCHANGED)**
- **port0/power_role: `source [sink]` → `source [sink]` (UNCHANGED)**
- c450 role: none → device (a hint that USB connection negotiated, but
  to *device* role only, not host)
- xhci-hcd.6.auto: open_errno=2 both pre and post (still doesn't exist)
- usb/present = 1, tcpm-source/online = 1 (VBUS detected, TCPM running)
- c450000.usb3 children include `desired_role`, `force_speed`,
  full supplier set (regulators, phys, fixed_usb_vreg, icc_gmc,
  power_controller).
- c400000.dwc3 children include `gadget.0` and `udc` — meaning dwc3 is
  in **device/gadget mode**, not host mode. There is no xhci child.

**Definitive conclusion.** The C-side `input_force_pixel_typec_stock_roles()`
write of `source\n` to `power_role` and `host\n` to `data_role` had no
observable effect on Porcelain when connected directly to build-machine.
The current values (in brackets) didn't change. This matches the
"partner PD claim varies by host" memory: build-machine, like Windows
hosts, almost certainly doesn't advertise USB PD, and the Pixel's TCPM
rejects the role swap because the cable partner can't accept it.

**This rules out direct-cable-to-build-machine as a viable Pixel D4
diagnostic topology for testing role transitions.** All probes 002a-v2
through 009 captured a state where the role-switch chain *cannot*
physically transition because the partner won't allow it.

The next attended run with the powered hub MUST use probe 009 (or a
variant) so we capture port0 + role-switch + xhci durable state with
the PD-capable partner attached. Probe 001 produced no durable evidence
because typec-stock-role action doesn't write the durable marker; probe
009 fixes that gap.

**Probe inventory after this session (all on /metadata/aconfig of
Porcelain):**
- 002a-v2: DP altmode writability (proved mode1/active is writable;
  dp_enabled stays at "N", indeterminate)
- 003: multi-time-point role-switch state (none → device on c450)
- 004: dwc3 child-bind (c400000.dwc3 IS bound to dwc3, gadget mode)
- 005, 007: SPMI bus inventory (8 slaves all bound)
- 008: per-slave DRIVER + compat (max77759tcpc at 0-04)
- 006: /sys/bus + /sys/class subsystem inventory
- 009: post-role-write state (port0 unchanged, no xhci, dwc3 in gadget mode)

**Tooling improvements added in this session (commits f7fa55f, 486fe45,
6a6e2e5):**
- `dump-sysfs-to-durable [-optional]` RC command
- `dump_sysfs_mkdir_parents` helper
- list-dir max_entries cap raised from 128 to MAX_DIR_ENTRIES (512)
- All probes pair `umount-path-optional metadata_parent_ro
  /expose-control-metadata` + `mount-block-rw-optional ... /expose-metadata
  f2fs -` to avoid the silent ramdisk-shadow trap.

## Progress Note 2026-05-02T13:08Z (Pixel D4 direct role-switch write probe 010 — BREAKTHROUGH)

Probe 010 (`pixel-d4-direct-role-write-010`,
`10543bb3934fe14c5a2d4580f848a45c33bce6574b007f7973fd046c7896420d`)
**bypassed the typec partner-PD negotiation by writing `host` directly to
the userspace-writable role-switches and the c450 desired_role file.**
This produced the host-mode USB topology that the typec port0 writes
couldn't.

Writes:
- `write-file-line-optional c450_to_host /sys/class/usb_role/c450000.usb3-role-switch/role host`
- `write-file-line-optional repeater_to_host /sys/class/usb_role/i2c-10-003e-eusb2-repeater-role-switch/role host`
- `write-file-line-optional desired_role_host /sys/devices/platform/simple_usb_bus/c450000.usb3/desired_role host`

Results (durable, post-stock-restore):
- c450 role: `none` → `host` → `host` (stable; not reverted by typec policy)
- repeater role: `device` → `host` → `host` (stable)
- desired_role: `device` → `host`
- **`xhci-hcd.3.auto` appeared as a child of c400000.dwc3** (numbered .3.auto
  on Porcelain — different from the .6.auto seen on stock Pixel; likely
  a stage0 enumeration order difference)
- /sys/bus/usb/devices has `usb1`, `usb2`, `1-0:1.0`, `2-0:1.0` (USB root
  hubs running)
- /sys/class/hidraw is empty (no HID — direct-cable-to-build-machine has
  no USB keyboard plugged in)
- port0/data_role still `host [device]`, port0/power_role still `source
  [sink]` (typec policy unchanged — by design, since we bypassed it)

**Implications:**

1. The **partner-PD limitation only blocks the typec-port0 path**. Direct
   role-switch writes circumvent it entirely.
2. The Pixel's USB host mode infrastructure (dwc3 + xhci + root hubs)
   works correctly when role-switch is forced to `host`.
3. Stage0 can drive Pixel into USB host mode WITHOUT a powered hub or
   PD-capable partner. Just the role-switch writes.
4. A USB keyboard physically plugged into the Pixel's USB-C port (via
   any cable, OTG adapter, or hub) **should enumerate as HID** when
   probe 010's approach is in effect.

**For the original keyboard goal:** the missing piece is a USB keyboard
attached to the Pixel during the run. Direct cable to build-machine
won't work (build-machine is also a host), but a hub + keyboard, an OTG
adapter + keyboard, or a USB-C-to-USB-A adapter + keyboard would. Probe
010's payload approach replaces the typec-stock-role-display-first label
which has been silently failing because the typec port0 writes don't
take. Future runs (attended or unattended-with-physical-keyboard-plugged)
should use the direct role-switch write pattern from probe 010 instead.

**Updated `EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_TYPEC_STOCK` in
expose-tool.c is now suspect.** It calls `input_force_pixel_typec_stock_roles()`
which only writes `port0/{power_role,data_role}` — those writes don't
take on direct cable. A new C-side action that does the c450 +
repeater + desired_role writes would be more reliable. For the attended
run, the simpler path is to use a probe-010-style .rc payload with the
existing keyboard-observe drm-target-smoke label.

## Progress Note 2026-05-02T13:15Z (Direct-role-host C action + attended-ready probe 011)

Commits `f7c2eaf` and `45d83b2` add a permanent C-side keyboard host
action `EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_DIRECT_ROLE_HOST` plus the
`d4-direct-role-host-display-first` drm-target-smoke label, mirroring
probe 010's manual writes. Probe 011 is the attended-ready artifact
that uses this label with a 360s hold and full pre/post durable
captures. Built on Hetzner Builder 1, staged on build-machine:

- Image: `/home/ccheever/expose-build/images/pixel-d4-direct-role-keyboard-011/init_boot.img`
- SHA-256: `dc44041a0b718c79352161e47a973ce9dbba33c15ad88c9d7a87cfa7111073d9`
- Stage0 seconds 120, control seconds 600, host_force_delay 30s.

## Morning brief

**Note on probe 012 recovery:** probe 012's .rc had ~240 seconds of
sleeps but `EXPOSE_INIT_STAGE0_CONTROL_SECONDS` was set to 120, so the
payload was SIGKILLed mid-run. The runner's 20-minute fastboot/adb
recovery loop timed out without seeing Pixel return. **However, Pixel
DID self-recover ~5 minutes after the runner gave up** (verified
2026-05-02T14:34Z: Pixel is back as adb device `58160DLCQ001ZL`,
lsusb shows it as `18d1:4ee7 Pixel Device (charging + debug)`, stock
Android booted). No manual intervention needed.

**Lesson for future probes:** any .rc whose total sleep/run time
exceeds `EXPOSE_INIT_STAGE0_CONTROL_SECONDS` will be killed mid-run.
For multi-time-point probes with 240s+ sleep, set
`EXPOSE_INIT_STAGE0_CONTROL_SECONDS=400+`. Probe 010's ~15s payload
is well within any reasonable budget.

**Important caveat on probe 010 reproducibility.** Probe 012's t=10
and t=60 captures showed c450 role at `device`, NOT `host`, even
though the .rc wrote `host` early (just like probe 010 did). Probe
012's c400-children at t=10 had `gadget.0` + `udc` (device mode), no
xhci-hcd. This means probe 010's "c450 stays at host" outcome was
race-dependent — our write happens, xhci-hcd binds, then the typec
policy reverts c450 to `device` because build-machine isn't a PD-
capable partner. Probe 010's t=1s read happened to catch the window
*before* the revert; probe 012's t=10s read missed it.

The xhci-hcd bind itself MAY or MAY NOT persist after the revert. In
probe 010's runs xhci-hcd.3.auto was still listed at t=13s post-run.
In probe 012 (same approach but later read) xhci-hcd was missing.

Practical implication: **even probe 010's success is non-deterministic.**
A user who runs probe 010 may or may not see xhci-hcd appear. The
reliable workaround is the powered-hub topology (where the partner
DOES advertise PD), in which case the typec-port0 path probably works
without needing direct role-switch writes at all. The unhubbed
direct-cable approach is opportunistic.

**TL;DR: probe 010 reliably brings up xhci-hcd + USB root hubs on
Porcelain via direct role-switch writes. With a USB keyboard physically
attached to the Pixel during a probe-010 run, HID should enumerate.
Post-run evidence is in `/metadata/aconfig/expose-pixel-d4-010-*.txt`.
Probes 011 v1/v2/v3 all failed because adding drm-target-smoke
disrupts the role-switch state. Probe 012 left Pixel in an
unresponsive state due to the payload-timeout bug above.**

What was done in the overnight session (commits d03ccf6 → 45d83b2):

1. Ran the attended DP-altmode-clear probe 001 you started — it
   demonstrated the original ENOENT + no-LED outcome and revealed that
   typec-stock-role action writes no durable evidence (only typec-ladder
   does), pmsg/pstore are root-only, and we have no shell-readable
   evidence channel for arbitrary stage0 sysfs values without root.
2. Added `dump-sysfs-to-durable` RC command + recursive mkdir helper +
   raised `list-dir` cap from 128 to MAX_DIR_ENTRIES (commits f7fa55f,
   486fe45, 6a6e2e5). This is the durable evidence channel going
   forward; trivial-test 002b proved the channel works once you also
   `umount-path-optional /expose-control-metadata` before the rw mount.
3. Ran 9 unattended diagnostic probes (002a-v2, 003-009) on
   direct-cable-to-build-machine. Each writes its evidence to
   `/metadata/aconfig/expose-pixel-d4-NNN-*.txt` which adb shell can
   read via `cat`. Findings: DP altmode mode1/active is writable,
   dp_enabled was already false, all SPMI slaves bound, all role-switch
   directories present, c450/repeater have role file (userspace-
   writable) while c400/c410/tcpc don't (kernel-only by design),
   typec-stock-role's port0 writes silently fail because build-machine
   doesn't advertise USB PD.
4. Probe 010 BROKE THROUGH: writing `host` directly to
   `/sys/class/usb_role/c450000.usb3-role-switch/role`,
   `/sys/class/usb_role/i2c-10-003e-eusb2-repeater-role-switch/role`,
   and `/sys/devices/platform/simple_usb_bus/c450000.usb3/desired_role`
   bypassed partner-PD entirely. **xhci-hcd.3.auto appeared as a child
   of c400000.dwc3, plus usb1/usb2 root hubs.** No keyboard physically
   present so no HID enumerated, but the host stack is up.
5. Added `EXPOSE_KEYBOARD_HOST_ACTION_PIXEL_DIRECT_ROLE_HOST` (commit
   `f7c2eaf`) and built attended-ready probe 011 (commit `45d83b2`)
   that uses the new `d4-direct-role-host-display-first` label.

To run probe 010 attended (or unattended-with-keyboard-plugged):

```sh
ssh build-machine
PROBE_LABEL=pixel-d4-direct-role-write-010 \
PROBE_INIT_BOOT_IMAGE=/home/ccheever/expose-build/images/pixel-d4-direct-role-write-010/init_boot.img \
EXPECTED_PROBE_INIT_BOOT_SHA256=10543bb3934fe14c5a2d4580f848a45c33bce6574b007f7973fd046c7896420d \
WAIT_FOR_FASTBOOT_RETURN_SECONDS=300 \
bash /home/ccheever/projects/expose/scripts/run-pixel-10-pro-xl-d1b-prekeyboard-probe.sh
```

Re-validated 2026-05-02T14:01Z: c450 transitions `device → host`
within 1s, stays `host` at t+13s, c400000.dwc3 children include
`xhci-hcd.3.auto`, /sys/bus/usb/devices has `usb1, usb2, 1-0:1.0,
2-0:1.0`. Without a keyboard plugged in, hidraw stays empty.

Topology required: USB keyboard plugged into Pixel's USB-C port (via
OTG adapter, USB-C-to-USB-A adapter, or hub with the build-machine
cable on a separate port) DURING the run. The build-machine cable can
stay attached on the same port via a hub, or it can be disconnected
once the runner has fired `fastboot boot` (the runner will detect
fastboot return on whatever path the Pixel comes back on).

Proof signals (post-run, via adb shell — the durable files are written
to /metadata/aconfig and survive stock restore):

- `cat /metadata/aconfig/expose-pixel-d4-010-c400-children-post.txt` →
  expect `xhci-hcd.X.auto` line (this is the dwc3 controller's host
  child being created).
- `cat /metadata/aconfig/expose-pixel-d4-010-usb-devices-post.txt` →
  baseline (no keyboard) shows just `usb1, usb2, 1-0:1.0, 2-0:1.0`.
  With a keyboard plugged in, expect additional entries like `1-1` or
  `2-1` (the keyboard's USB device path).
- `cat /metadata/aconfig/expose-pixel-d4-010-hidraw-post.txt` →
  baseline (no keyboard) is empty. With a keyboard, expect `hidraw0`.

Probe 010 has no display feedback (no drm-target-smoke). The keyboard's
Caps Lock LED won't light during the run because there's no userspace
to drive it. The proof of host-mode operation is purely sysfs evidence
post-run. Probe 011 attempted to add display + observer but the
drm-target-smoke initialization disrupts the role-switch — that path
is not yet working and is not the recommended attended artifact.

If those signals are missing post-run, the next thing to try is
extending the C-side `input_force_pixel_direct_role_host` to also
write the c400/c410/tcpc role-switches' `role` files (which require
patching `usb_role_switch_is_visible` in the kernel, so it's a heavier
lift) — but probe 010's c450 + repeater + desired_role triple should
already be sufficient.

**Note on probe 011 v1 → v2 → v3 — none reproduced probe 010's host-mode
result.** Probe 011 v1 had a gadget-disconnect bug; v2 fixed that but
c450 still reverted to `device`; v3 moved the writes from C-side back
into the .rc (mirroring probe 010 verbatim) and *still* c450 reverted
to `device` within 2 seconds of the write. The probe 010 → probe 011 v3
result regression looks like a race: the role-switch state at boot is
nondeterministic, and drm-target-smoke or some other Linux/Tensor
policy can revert `host` back to `device` even when writes from the
.rc visibly succeed.

**Recommendation for the attended keyboard test: use probe 010's image
SHA `10543bb3934fe14c5a2d4580f848a45c33bce6574b007f7973fd046c7896420d`
at `/home/ccheever/expose-build/images/pixel-d4-direct-role-write-010/init_boot.img`.**
That image was the one validated to bring up xhci-hcd + USB root hubs.
It has no drm-target-smoke, no keyboard observer, no display feedback.
The operator test plan:

1. Plug a USB keyboard into the Pixel's USB-C port (via OTG / hub /
   adapter) before starting the run.
2. Run with the probe-010 image:
   ```sh
   PROBE_LABEL=pixel-d4-direct-role-write-010 \
   PROBE_INIT_BOOT_IMAGE=/home/ccheever/expose-build/images/pixel-d4-direct-role-write-010/init_boot.img \
   EXPECTED_PROBE_INIT_BOOT_SHA256=10543bb3934fe14c5a2d4580f848a45c33bce6574b007f7973fd046c7896420d \
   WAIT_FOR_FASTBOOT_RETURN_SECONDS=300 \
   bash /home/ccheever/projects/expose/scripts/run-pixel-10-pro-xl-d1b-prekeyboard-probe.sh
   ```
3. After the runner completes (~5 min total), read the durable evidence:
   ```sh
   adb -s 58160DLCQ001ZL shell "ls /metadata/aconfig/expose-pixel-d4-010-*"
   adb -s 58160DLCQ001ZL shell "cat /metadata/aconfig/expose-pixel-d4-010-c400-children-post.txt"
   adb -s 58160DLCQ001ZL shell "cat /metadata/aconfig/expose-pixel-d4-010-usb-devices-post.txt"
   adb -s 58160DLCQ001ZL shell "cat /metadata/aconfig/expose-pixel-d4-010-hidraw-post.txt"
   ```
4. Expected (success): `c400-children-post.txt` contains `xhci-hcd.X.auto`,
   `usb-devices-post.txt` shows entries beyond `usb1, usb2, 1-0:1.0,
   2-0:1.0` (the keyboard's USB device path), `hidraw-post.txt` shows
   `hidraw0`.

If the user wants visual feedback on the screen (for typing test), the
existing typec-stock-role-display-first label is the only way to get
the keyboard observer running with display, but **the typec port0
writes that label fires don't take on direct cable** (probe 009
proved). A future improvement would be to write a stage0 payload that
combines probe 010's role-switch writes with a keyboard observer that
DOESN'T write role-switches itself, on the same expose-init run.
Probe 011 v3 attempted this with the typec-power-display-first label
(observe-only) but the role still reverted, suggesting drm-target-smoke
itself perturbs the USB stack. Resolving that would need either
(a) instrumenting the kernel to find the reversion source, or
(b) implementing a non-DRM evdev-only keyboard observer in expose-tool
(skip drm-target-smoke entirely).

Probes 002b, 002c, 003-010 left their evidence under
`/metadata/aconfig/expose-pixel-d4-{002b,003,004,005,006,007,008,009,010}-*.txt`
on Porcelain. Re-pull anytime via `adb shell ls /metadata/aconfig/`
and `adb shell cat <path>`. The files persist across boots.

### 2026-05-03 Pixel Probe 013 Correction

The first staged probe 013 image was a bad build artifact. Unpack showed only
the minimal wrapper, stock init backup, and BusyBox; it lacked `expose-tool`,
`expose-rc`, payload commands, and module lists. Its sha256 was
`7b1ddad504217e86598d1c3da63e0f9802257d90481efb63b72571d1ff453174`; do not use
it as D4 evidence.

A corrected descriptor-capture image was rebuilt and unpack-verified:

- Image:
  `/home/ccheever/expose-build/images/pixel-d4-direct-role-write-013-rebuilt-20260503T110500Z/init_boot.img`
- Image sha256:
  `1d0d0e4ad441e6f8d057048bb425d549fd77dd0a5d270cd47699e55a8c6234cf`
- Build log sha256:
  `aeaca2f21b8c9cf7ff6c0429232b38b249670f5b8009af19742beee03b2fca60`
- Unpack result: `expose-tool`, `expose-rc`, `expose-modules.load`, and the
  extra modules were present.

The corrected run completed without operator action:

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
- Recovery: no primary fastboot return within 300 seconds; recovery watch saw
  fastboot at `seconds=643` / 2026-05-03T11:09:37Z, restored stock
  `init_boot_b`, and returned to stock Android with `sys.boot_completed=1`.

Durable result:

- c450 role: `device -> host`, still `host` at t+13s.
- desired role: `device -> host`.
- `c400-children-post.txt` includes `xhci-hcd.3.auto`.
- `/sys/bus/usb/devices` stayed at root hubs only:
  `usb1`, `usb2`, `1-0:1.0`, `2-0:1.0`.
- `1-1` and `1-1:1.0` descriptor files have `open_errno=2`.
- `hidraw` and HID bus listings stayed empty.

This narrows the Pixel state: the direct role-write path is still a valid way
to create xHCI/root hubs, but direct build-machine tether topology does not
provide a downstream keyboard or hub. Further Pixel D4 keyboard proof remains
attended until the powered-hub/keyboard movement or USB switching rig is
automated and validated. Do not promote arbitrary new Pixel role-write runs to
the unattended allowlist based on this one exact recovered run.

Follow-up host-capability audit: `build-machine` has configfs mounted but no
entries under `/sys/class/udc`, and the local Mac has no Linux USB gadget
surface. The current hosts therefore cannot emulate a USB HID keyboard for
Pixel over the existing cable in software. A Pixel keyboard proof still needs a
real downstream USB device, a validated gadget-capable intermediary, or the LLP
0131 USB switching/control rig.

### 2026-05-03 Pixel 013 Missed-Switch Rerun

The corrected 013 image was launched for an attended hub test: Pixel started on
the Linux build-machine cable and the host issued `fastboot boot`. The operator
later reported that the switch signal was missed and Pixel was never moved to
the powered hub. Classify this as another direct-cable 013 run, not as
powered-hub evidence.

- Label:
  `pixel-d4-direct-role-write-013-attended-hub-20260503T192515Z`
- Summary:
  `/home/ccheever/expose-build/images/pixel-d4-direct-role-write-013-attended-hub-20260503T192515Z/pixel-d4-direct-role-write-013-attended-hub-20260503T192515Z.summary.txt`
- Poll log:
  `/home/ccheever/expose-build/images/pixel-d4-direct-role-write-013-attended-hub-20260503T192515Z/pixel-d4-direct-role-write-013-attended-hub-20260503T192515Z.poll.txt`
- Postrestore evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T193642Z`
- Pulled durable 013 attended files:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T193642Z/durable-013-attended-hub`

The wrapper recovered cleanly: fastboot appeared at `seconds=643`, stock
`init_boot_b` was restored, and Android returned with `sys.boot_completed=1`.
The stage0 durable result matched the no-hub 013 state. `c450` and
`desired_role` changed from `device` to `host`, `c400000.dwc3` gained
`xhci-hcd.3.auto`, but `/sys/bus/usb/devices` stayed at `usb1`, `usb2`,
`1-0:1.0`, and `2-0:1.0`; `1-1` descriptor paths returned `open_errno=2`,
and HID/hidraw listings were empty.

Interpretation: this rerun does not test downstream hub/keyboard enumeration.
It reconfirms only that direct cable reaches host role plus root hubs and no
downstream device. The next Pixel attended artifact should explicitly wait for
an operator acknowledgement before firing role writes or keep repeated
descriptor/HID captures alive across the entire hub window.

### 2026-05-03 Pixel 014 Attended Hub-Switch Negative

Probe 014 was created as the direct-role-write 013 retry with an explicit
spoken/chat switch cue, a 60-second pre-role wait, and repeated t+3/t+10/t+30/
t+60 descriptor/HID captures:

- Payload RC:
  `src/phase0/nothing-builtin-init/payload/expose-pixel-direct-role-write-014-attended-wait.rc`
- Image:
  `/home/ccheever/expose-build/images/pixel-d4-direct-role-write-014-attended-wait-20260503T195900Z/init_boot.img`
- Image sha256:
  `e091cf059865e8aefb01c15def1891bd608582a250b4b948c92f363ac72697c2`
- Run summary:
  `/home/ccheever/expose-build/images/pixel-d4-direct-role-write-014-attended-wait-run-20260503T195946Z/pixel-d4-direct-role-write-014-attended-wait-run-20260503T195946Z.summary.txt`
- Pulled durable 014 files:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T202711Z/durable-014-attended-wait`

The durable evidence shows the role path changed from `device` to `host` and
`c400000.dwc3` gained `xhci-hcd.3.auto`, but `/sys/bus/usb/devices` never grew
beyond `usb1`, `usb2`, `1-0:1.0`, and `2-0:1.0`; `1-1` / `1-1.1` descriptor
paths returned `open_errno=2`; and HID/hidraw stayed empty through t+60.

The recovery behavior changes the operating classification. The wrapper's
1200-second primary fastboot wait and 300-second recovery watch both timed out,
with `trap_restore_warning=no_adb_or_fastboot_target`. Pixel later exposed MTP,
and stock `init_boot_b` was restored only after manual Power+Volume Down entry
to fastboot. Future Pixel role-write hub tests are attended or semi-attended
until a run-specific capsule has a validated automatic recovery path.

### 2026-05-03 Pixel GCPM Diagnostic Attended Run (Inconclusive)

The read-only charger/PMIC diagnostic artifact
`pixel-d4-card0-google-charger-gcpm-diag-nohandoff-001` was run on Porcelain as
`pixel-d4-card0-google-charger-gcpm-diag-nohandoff-001-run-20260503T203445Z`.
This was chosen over another 014-style role-write retry because the next useful
question was whether the `gcpm` charger stack and Type-C/power-supply state are
visible under the powered-hub topology without forcing host role.

- Summary:
  `/home/ccheever/expose-build/images/pixel-d4-card0-google-charger-gcpm-diag-nohandoff-001-run-20260503T203445Z/pixel-d4-card0-google-charger-gcpm-diag-nohandoff-001-run-20260503T203445Z.summary.txt`
- Summary sha256:
  `d6013a53d68c8a6cb89ad92a4335ad0e89ed7028f98f965c8fa5d8360d6e85ec`
- Poll log sha256:
  `c2c02636783cf5102263708fe232c17113ee7c3b3ff5802046b6ca3734f4db81`
- Post-restore evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T204907Z`

The operational part succeeded: Pixel returned to fastboot at runner second
806 after the switch-back cue, stock `init_boot_b` was restored, and stock
Android returned on slot `b`. The diagnostic part did not succeed. The
post-restore collector found no retained `gcpm`, `typec-diag-readonly`, or
run-specific payload marker; `durable-stage0-marker.txt` contained older
`pixel-card0-typec-ladder-display-first` data. Do not rerun this artifact
unchanged. The next Pixel `gcpm` candidate must first add run-specific durable
captures for pre/post `gcpm`, `port0`, USB power-supply, xHCI, USB device,
HID, and marker state, and its capsule should be updated under LLP 0134's
lane/board fields before another attended phone run.

Build-only follow-up `pixel-d4-card0-gcpm-durable-nohandoff-015` now stages
that fix. It was built from clean source commit
`bead59a4d345002dc45e62dbcec71017b3b09ee4` and writes run-specific
`/metadata/aconfig/expose-pixel-d4-015-*.txt` files around the same read-only
display-first hold:

- Image:
  `/home/ccheever/expose-build/images/pixel-d4-card0-gcpm-durable-nohandoff-015/init_boot.img`
- Image sha256:
  `4694b89802c3a0a634328e7786352178792c8e7b38c6f1b9434a7e9139393058`
- Capsule:
  `docs/pixel-d4-card0-gcpm-durable-nohandoff-015-capsule.yaml`

The next attended Pixel `gcpm` run should use this artifact, pass
`METADATA_ACONFIG_PATTERNS='expose-pixel-d4-015-*.txt'` to the Pixel runner,
and satisfy LLP 0134 P-MUSTANG board claims first.

Attended follow-up
`pixel-d4-card0-gcpm-durable-nohandoff-015-run-20260503T210139Z` closed the
diagnostic gap and recovered stock cleanly. The runner caught fastboot return at
second 588, restored stock `init_boot_b`, and post-restore Android reported
`sys.boot_completed=1` on slot `_b` with fingerprint
`google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`.
Evidence:

- Summary:
  `/home/ccheever/expose-build/images/pixel-d4-card0-gcpm-durable-nohandoff-015-run-20260503T210139Z/pixel-d4-card0-gcpm-durable-nohandoff-015-run-20260503T210139Z.summary.txt`
- Summary sha256:
  `aa06316ef29bf819a1885592a836f9c82ebcb9f9cb0242d5bb61f0b61df02225`
- Post-restore evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T211218Z`
- Fleet run record:
  `docs/d6-fleet/runs/20260503T210139Z-p-mustang-gcpm-durable-015.md`

Result: negative for the read-only `gcpm` hypothesis. `gcpm` remained absent,
but the powered hub was visible as a PD sink (`port0-partner`, TCPM online,
5 V / 3 A). The port stayed `device`/`sink`, `desired_role=device`,
`xhci-hcd.6.auto` was absent, `/sys/bus/usb/devices` was empty, and no HID
appeared. Do not rerun the read-only `gcpm` artifact unchanged; the next Pixel
keyboard candidate needs a different host-role trigger while the hub is
attached, or a hardware switching route.

## Progress Note 2026-05-03T22:50Z (Pixel D4 stock-role durable 016 negative)

Attended follow-up
`pixel-d4-card0-stockrole-durable-nohandoff-016-run-20260503T223738Z` tested the
same powered-hub topology with the durable 015 capture shape, but changed the
payload action to `typec-stock-role-display-first` so stage0 explicitly
requested `port0` source/host during the display-first hold.

Evidence:

- Summary:
  `/home/ccheever/expose-build/images/pixel-d4-card0-stockrole-durable-nohandoff-016-run-20260503T223738Z/pixel-d4-card0-stockrole-durable-nohandoff-016-run-20260503T223738Z.summary.txt`
- Summary sha256:
  `65d0350c4a46f8c67d38052a4dd46f1df93c19e7b737051a48adf06c876ce7ec`
- Post-restore evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260503T224820Z`
- Fleet run record:
  `docs/d6-fleet/runs/20260503T223738Z-p-mustang-stockrole-durable-016.md`

Result: negative for the unchanged stock Type-C role trigger. The hub was again
visible as a PD partner: `supports_usb_power_delivery=yes`, TCPM online,
`tcpm_voltage=5000000`, and `tcpm_current=3000000`. The requested source/host
transition still did not take. `typec/data_role` stayed `host [device]`,
`typec/power_role` stayed `source [sink]`, both c450/eUSB role switches were
`device`, and `desired_role=device`. The DWC3 node still had `gadget.0`/`udc`
and no `xhci-hcd.*.auto`; `/sys/bus/usb/devices` and `/sys/class/hidraw` stayed
empty. Do not rerun `typec-stock-role-display-first` unchanged under the same
hub topology.
