# LLP 0134: Six-Phone D6 Fleet Coordination

**Type:** Plan
**Status:** Active
**Systems:** D6, Operations, Device Support, Multi-Agent Coordination, Boot, Display, Input, Storage, Recovery
**Author:** Charlie Cheever / Codex
**Date:** 2026-05-03
**Related:** LLP 0107, LLP 0108, LLP 0113, LLP 0114, LLP 0116, LLP 0120, LLP 0124, LLP 0126, LLP 0130, LLP 0131, LLP 0132, docs/d6-on-device-shell-demo.md, docs/nothing-rootfs-target-decision.md

## Summary

This plan defines how six device-dedicated agents should coordinate while
pursuing D6 across the current six-phone fleet: three Nothing phones and three
Pixel phones.

The operating model is **six lane agents, one phone each**. Each agent owns one
device lane, keeps that lane's status current, prepares build/static work for
that lane, and proposes phone runs through a shared coordination board. Agents
may work in parallel on source analysis, build artifacts, run capsules, and
evidence review. They must coordinate before touching physical devices,
`adb`, `fastboot`, Windows service tooling, destructive storage writes, or
shared host resources.

D6 still means exactly what LLP 0120 says: one device reaches a repeatable
on-device shell with an Expose-built kernel, Expose-owned PID 1, built-in
display text, USB keyboard input, persistent files, documented recovery, and
non-operator reproduction. Six lanes increase search throughput; they do not
change the D6 contract, and they do not allow partial achievements on different
devices to be combined into a fake D6.

## Scope

This LLP is the coordination plan for the six-agent operating mode. It does not
replace:

- LLP 0120 as the D6 milestone contract and critical path.
- LLP 0126 as the host, serial, and physical-machine source of truth.
- LLP 0130 as the current D4 unattended/semi-attended/attended task framework.
- LLP 0131 as the device-control rig plan.
- The lane-specific evidence LLPs and docs listed in the metadata header.

When this LLP conflicts with a lane-specific safety rule, use the stricter
rule. When this LLP conflicts with LLP 0126 about a host or serial, stop and
update LLP 0126 before running phone commands.

## Fleet Lanes

The six lanes are named by stable lane ID. Agents should use these IDs in run
labels, capsules, evidence directories, and coordination-board entries.

| Lane | Device | Serial | Primary host | Current role |
| --- | --- | --- | --- | --- |
| `N-CLEAR` | Nothing Phone (4a) Pro Clear | `00339362A001843` | This Mac when attached | Lead Nothing same-boot control and D4 keyboard/shell-semantics lane |
| `N-SILVER` | Nothing Phone (4a) Pro Silver | `00339362A000940` | `build-machine` | Linux-side live ACM, display instrumentation, and non-persistent probe lane |
| `N-PINK` | Nothing Phone (4a) Pro Pink | `003163628001520` | Windows bench | Recovery-heavy, installed-mode validation, and EDL/service-tool readiness lane |
| `P-MUSTANG` | Pixel 10 Pro XL `mustang` | `58160DLCQ001ZL` | `build-machine` | D3-visible Pixel lane, D4 USB-host/keyboard hedge |
| `P-GREEN` | Pixel 10 Pro XL Green | `63180DLCQ000AN` box SN; confirm via ADB/fastboot | `build-machine` | Admission lane for the second `mustang` body until stock baseline, serial confirmation, unlock state, and restore path are recorded |
| `P-LAVENDER` | Pixel 10a Lavender | pending first ADB handshake | `build-machine` | Admission lane for Pixel 10a until exact codename, serial, stock baseline, unlock state, and restore path are recorded |

`P-GREEN` and `P-LAVENDER` must not run D6 probes, flashing, or destructive
storage commands until their physical-unit identity, serial, host, stock build,
unlock state, and restore path are recorded in LLP 0126 or a successor fleet
inventory LLP. `P-GREEN` may use box SN `63180DLCQ000AN` only as a temporary
pinning hypothesis until `adb devices -l` or fastboot confirms the real
transport serial. `P-LAVENDER` must not inherit `mustang` assumptions:
Pixel 10a needs its own codename, Tensor variant, display, storage, and restore
facts before it becomes an active D6 probe lane.

## Agent Contract

Each device agent has exactly one lane. It may read other lanes, but it should
not write their lane files, run their phones, or "borrow" their host without an
explicit coordination-board handoff.

Every agent starts by reading:

1. LLP 0000 for LLP conventions.
2. LLP 0120 for the D6 contract and active critical path.
3. LLP 0126 for host, serial, and recovery routing.
4. LLP 0130 for attention classes and run-capsule rules.
5. This LLP.
6. The lane-specific LLPs and docs named in the lane mission below.

Every agent's first output should be a lane inventory note, not a phone run.
The lane inventory records:

- device name, serial, host, active slot if known, and stock baseline;
- current D-level reached;
- current blocker;
- exact next unattended work;
- exact next semi-attended or attended work;
- restore path and evidence path;
- any mismatch between this LLP and observed reality.

If a mismatch involves physical inventory, serials, hosts, or recovery state,
the agent updates LLP 0126 or blocks until the operator supplies the missing
fact. Do not let six agents build plans on stale physical inventory.

## Shared Coordination Files

Create the coordination files below before launching the six agents. The files
are not required to exist at the moment this LLP is created, but the six-agent
mode should not start until they do.

```text
docs/d6-fleet/board.md
docs/d6-fleet/lanes/n-clear.md
docs/d6-fleet/lanes/n-silver.md
docs/d6-fleet/lanes/n-pink.md
docs/d6-fleet/lanes/p-mustang.md
docs/d6-fleet/lanes/p-green.md
docs/d6-fleet/lanes/p-lavender.md
docs/d6-fleet/runs/YYYYMMDDTHHMMSSZ-<lane>-<label>.md
docs/d6-fleet/decisions.md
```

The board is the current coordination surface. Lane files are durable status
summaries. Run files are the markdown companion to the run capsule and evidence
directory. `decisions.md` records cross-lane choices such as promoting a lead,
parking a lane, or approving a first destructive write.

### Board Template

`docs/d6-fleet/board.md` should use this shape:

```markdown
# D6 Fleet Board

Updated: YYYY-MM-DDTHH:MM:SSZ
Operator status: available | away | attended-window | recovery-only

## Resource Claims

| Resource | Holder | Lane | Since | Expires | Operation | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| operator | none | - | - | - | - | - |
| this-mac-usb | none | - | - | - | - | - |
| build-machine-usb | none | - | - | - | - | - |
| windows-bench-usb | none | - | - | - | - | - |
| powered-hub-keyboard | none | - | - | - | - | - |
| metadata-destructive-write | none | - | - | - | - | - |

## Lane Status

| Lane | Agent | State | Last evidence | Next unattended | Next attended | Blocker |
| --- | --- | --- | --- | --- | --- | --- |
| N-CLEAR | unassigned | - | - | - | - | - |
| N-SILVER | unassigned | - | - | - | - | - |
| N-PINK | unassigned | - | - | - | - | - |
| P-MUSTANG | unassigned | - | - | - | - | - |
| P-GREEN | unassigned | admission | - | inventory | - | serial confirmation / restore proof |
| P-LAVENDER | unassigned | admission | - | inventory | - | serial/product / restore proof |

## Proposed Phone Runs

| Priority | Lane | Attention | Label | Capsule | Resource needs | Proof | Disproof |
| --- | --- | --- | --- | --- | --- | --- | --- |
```

### Lane File Template

Each lane file should use this shape:

```markdown
# <Lane ID>: <Device Name>

Updated: YYYY-MM-DDTHH:MM:SSZ
Agent: <name or session id>

## Current State

- Device:
- Serial:
- Host:
- Active slot:
- Stock baseline:
- D-level reached:
- Restore path:
- Last known good state:

## Current Blocker

One paragraph naming the blocker and why it blocks D6 on this lane.

## Next Work

- Next unattended:
- Next semi-attended:
- Next attended:
- Work explicitly not worth repeating:

## Evidence

| Time | Label | Result | Evidence path | Notes |
| --- | --- | --- | --- | --- |

## Risks

- Serial/host:
- Recovery:
- Display:
- Input:
- Storage:
```

Agents update their lane file after every meaningful result, including
negative results. They update the board before and after claiming resources.

## Claim Rules

Markdown is the human-readable coordination record. It is not a substitute for
resource discipline. These rules make the six-agent mode safe enough to run:

1. An agent must re-read the board immediately before any phone command.
2. An agent must claim every resource it needs before the command starts.
3. Claims must include an expiration time. Expired claims are stale, but another
   agent should still check for running processes before taking the resource.
4. Claims are per physical resource, not only per device. `build-machine-usb`
   is shared by `N-SILVER` and `P-MUSTANG`; Windows bench is shared by `N-PINK`;
   the powered hub and the operator are shared globally.
5. No two agents may run `adb` or `fastboot` on the same host at the same time
   unless both commands are read-only, serial-pinned, and explicitly recorded as
   compatible on the board.
6. No destructive write may run while another destructive write is active in
   the same device family. The first rootfs destructive write across the fleet
   is globally serialized.
7. If the board has a merge conflict or unclear claim state, phone work stops.
   Agents may continue `U-STATIC` and `U-BUILD` work.
8. If an observed serial, product, slot, or host differs from the lane file,
   the agent stops before running the intended command.

Claiming a resource does not approve the run. It only prevents collisions. The
run still needs the attention class, capsule, restore path, and proof/disproof
signals required by LLP 0130 and this LLP.

## Attention Classes

Use LLP 0130's attention classes without dilution.

Unattended work includes source analysis, static decompile notes, stock image
inspection, build-only artifact preparation, and prequalified read-only phone
captures with automatic restore. Unattended phone work must have a bounded
timeout, serial pinning, and retained evidence.

Semi-attended work can run while the operator is nearby and recovery is expected
to be normal fastboot or stock Android. It still needs a run capsule.

Attended work includes hub moves, keyboard input, screen observation, camera
capture, service-tool actions, EDL, physical button recovery, first use of a
new role-write shape, and first destructive rootfs writes.

The six-agent mode increases the amount of unattended build/static work. It
does not make physical work unattended.

## Run Capsule Requirements

Before any phone run, the lane agent writes or references a run capsule with
the fields required by LLP 0130. In this six-lane plan, every capsule also
records:

- `lane_id`: one of `N-CLEAR`, `N-SILVER`, `N-PINK`, `P-MUSTANG`, `P-GREEN`,
  `P-LAVENDER`.
- `board_claims`: resources claimed from `docs/d6-fleet/board.md`.
- `cross_lane_dependency`: any result borrowed from another lane and why it is
  safe to use only as a hypothesis, not as proof.
- `serial_pinning`: exact `adb -s` and `fastboot -s` values or Windows
  equivalents.
- `stop_conditions`: conditions that force immediate stop and recovery.
- `post_run_board_update`: what the agent will update whether the run passes,
  fails, or times out.

If any of those fields is unknown, the run is not ready.

## Common Safety Rules

1. Never run unqualified `adb` or `fastboot`.
2. Never infer the current phone from the only visible device. Pin serials even
   when only one device appears.
3. Never move a probe from one phone to another without recording why the stock
   image, boot mode, partition target, module list, and recovery path are
   compatible.
4. Never repeat a broad ladder or generic display/USB probe unchanged. A repeat
   needs a new proof/disproof signal or a known confounder being removed.
5. Never treat post-handoff Android logs as D6 proof for a no-handoff session.
6. Never treat a human-observed flash of color as stable D3. It is a clue until
   paired with retained evidence or a repeatable visible text loop.
7. Never start Pixel or Nothing destructive rootfs work without a lane-specific
   rootfs target decision and an explicit board decision.
8. Never perform persistent operations on multiple Nothing units in parallel.
9. Never use Pink/Windows service tooling casually. Pink's role is recovery and
   installed-mode validation unless the board deliberately promotes it.
10. Never let the six agents optimize for local novelty over the shortest
    credible path to one complete D6.

## Lane Missions

### N-CLEAR

Primary mission: pursue the fastest Nothing D6 route in the temporary
`fastboot boot` mode, using Clear/macOS same-boot control and the proven manual
switch to powered hub plus keyboard.

Read first:

- LLP 0114 for Nothing stage0, no-handoff, and Clear ACM/HID evidence.
- LLP 0120 for D6 gates and Clear's current role.
- LLP 0130 for the Clear D4 run sequence.
- `docs/nothing-rootfs-target-decision.md` before any S1 work.

Current useful state:

- Clear/macOS has same-boot ACM/HID command/ACK in temporary `fastboot boot`.
- Clear has proven USB host, downstream HID/input enumeration, evdev key
  capture, fixed key-sequence control, and typed command semantics in the
  manual Mac-cable-to-powered-hub topology.
- The staged shell-session artifact should exercise D6-facing commands, but it
  is still attended because the phone must move to the hub and the operator
  must type.
- Display materialization remains the blocker for a real on-screen shell on
  Nothing.

Best next work:

1. Build/static work that names a specific missing stock display side effect
   before another phone display run.
2. A run capsule for the next display attempt that does not repeat generic KMS,
   DCS brightness, first-frame 120, early wakeup, expected-present, or other
   closed branches from LLP 0120.
3. After visible text is repeatable, combine the typed command path with the
   visible text loop.
4. Only after display plus keyboard semantics are on the same lane, promote S1
   metadata-rootfs work under `docs/nothing-rootfs-target-decision.md`.

Do not spend Clear time on:

- another generic KMS tuple/mode/format sweep;
- another proof that keyboards enumerate under the manual hub topology;
- another fixed `A,S,D,ENTER` proof without added shell/display/rootfs value.

### N-SILVER

Primary mission: support the Nothing lead by using the Linux host and live ACM
lane to narrow the RM69260 display blocker with retained telemetry.

Read first:

- LLP 0114 and LLP 0122 for Nothing stock/module/display facts.
- LLP 0120 for Silver display closure notes.
- LLP 0126 for shared-host serial discipline with Pixel.

Current useful state:

- Silver is attached to `build-machine`, often alongside `P-MUSTANG`; serial
  pinning is mandatory.
- Silver has strong Linux-side ACM and evidence capture.
- Silver has repeatedly reached valid MSM DRM/KMS commits, RM/SDE engine
  activity, DSI command paths, vblank/fence activity, and retained counters.
- Stable physical text output is not proven; transient rainbow observations are
  clues only.

Best next work:

1. Static/source analysis of the exact downstream MSM/SDE/RM69260 frame
   accounting gap.
2. Build one-variable display payloads that test named stock side effects with
   high-quality retained telemetry.
3. Feed confirmed display deltas back to `N-CLEAR` only as candidate
   hypotheses until Clear proves them in its own boot/control topology.

Do not spend Silver time on:

- generic KMS mode/format/ROI/brightness/rail repeats already closed in LLP
  0120;
- unqualified build-machine `adb` or `fastboot`;
- destructive rootfs work unless Silver is deliberately promoted by a board
  decision.

### N-PINK

Primary mission: keep the Nothing recovery and installed-mode validation lane
warm. Pink is the fleet's recovery-heavy Nothing unit, not the default D6
interaction lane.

Read first:

- LLP 0107 for Nothing fleet posture.
- LLP 0113 for Pink recovery and Windows service-tool procedures.
- LLP 0126 for Windows bench access.
- docs/nothing-phone-4a-pro-pink-windows-bench.md before Windows bench work.

Current useful state:

- Windows bench recovery, `NothingFlashTool`, stock images, and installed-mode
  wrapper validation are the strongest on Pink.
- Pink has validated many Clear-built images in installed `boot_a` mode and
  returned to stock Android.
- Pink/Windows does not currently own same-boot ACM/HID control.

Best next work:

1. Passive readiness captures when the bench state may have changed.
2. Installed-mode safety validation for candidate images only when that
   validation materially helps the likely D6 route.
3. Recovery drills or evidence exports when the board needs confidence before a
   destructive Nothing write.

Do not spend Pink time on:

- trying to make Pink/Windows same-boot endpoints work unless Clear fails or
  the board promotes Pink as the D6 unit;
- broad Windows service-tool exploration during active D6 phone sessions;
- persistent writes without a board decision and recovery preflight.

### P-MUSTANG

Primary mission: pursue the known Pixel 10 Pro XL hedge, especially D4 keyboard
input after D3 display is already physically proven.

Read first:

- LLP 0108 for Pixel stock findings.
- LLP 0116 for Pixel stage0 and `init_boot` wrapper facts.
- LLP 0124 for Pixel graphics stack constraints.
- LLP 0120 and LLP 0130 for current Pixel D3/D4 state.
- LLP 0126 for shared-host serial discipline.

Current useful state:

- `P-MUSTANG` has source-built common/GKI boot, Expose PID 1 through the
  `init_boot` wrapper, early storage visibility, and D3 physical display.
- Display-first D4 screens render, but powered-hub keyboard input has not yet
  succeeded in the no-handoff Pixel lane.
- Direct role-write can create xHCI/root hubs, but direct build-machine tether
  topology does not provide a downstream keyboard or hub.
- Further Pixel D4 keyboard proof is attended until a powered-hub movement or
  USB switching rig is automated and validated.

Best next work:

1. Build/static work that names the smallest TCPC/VBUS/xHCI delta likely to
   make the powered-hub keyboard enumerate.
2. Attended powered-hub run capsules that use the latest known-good role-write
   or successor artifact, with durable evidence and a long enough recovery
   watch.
3. If keyboard input succeeds, add a shell loop and only then write a
   Pixel-specific rootfs target decision before persistence work.

Do not spend Pixel time on:

- direct-cable keyboard claims;
- arbitrary new role-write ladders promoted to unattended status;
- destructive metadata/userdata work before a Pixel rootfs target decision.

### P-GREEN

Primary mission: admission for the second Pixel 10 Pro XL body. This lane turns
the Green `mustang` unit from "plugged into build-machine" into a usable D6
experiment lane with its own restore proof.

Required first steps:

1. Confirm whether the transport serial equals the box SN `63180DLCQ000AN`.
2. Record exact model, codename/product, storage, host cable, stock build,
   active slot, bootloader state, and Android fingerprint.
3. Update LLP 0126 or a successor fleet inventory with confirmed facts.
4. Capture stock Android and bootloader baselines before unlocking where
   possible.
5. Prove a restore path for this physical unit.
6. Only after restore proof, run the smallest `mustang` stage0 smoke.

After admission, the board assigns this lane one of these roles:

- Porcelain comparison lane for D4 USB-host deltas;
- Pixel storage/persistence target lane after a Pixel rootfs decision exists;
- spare recovery/control lane for Pixel 10 Pro XL;
- parked lane if it adds no near-term D6 value.

Do not copy `P-MUSTANG` evidence to `P-GREEN` as proof. It can justify using
the same first smoke artifact, but Green needs its own stock capture, restore
proof, and run evidence.

Until admission passes, `P-GREEN` does not run D6 probes.

### P-LAVENDER

Primary mission: admission for Pixel 10a Lavender. This is not another
`mustang` lane. Its value is that different Pixel hardware may change the D6
odds, but only after real stock, restore, display, storage, and stage0 facts
exist.

Required first steps:

1. Capture the actual ADB/fastboot serial and codename/product.
2. Record stock build, active slot, bootloader state, Android fingerprint,
   storage size, Tensor variant if exposed, and host cable.
3. Update LLP 0126 or a successor fleet inventory with confirmed facts.
4. Create a Pixel 10a stock-findings note analogous to the Pixel 10 Pro XL
   getting-started/stock-findings docs.
5. Prove a restore path for this physical unit.
6. Only after restore proof, build the smallest Pixel 10a-specific stage0
   smoke. Do not use `EXPECTED_FASTBOOT_PRODUCT=mustang`.

After admission, the board assigns this lane one of these roles:

- Pixel 10a display/storage exploration lane;
- fallback Pixel D6 lane if it clears early gates faster than the 10 Pro XL
  units;
- parked lane if the restore path, boot chain, or hardware facts make it slower
  than the other five lanes.

Do not copy `P-MUSTANG` or `P-GREEN` restore proof to `P-LAVENDER`. It is a
different Pixel class for D6 purposes until proven otherwise.

Until admission passes, `P-LAVENDER` does not run D6 probes.

## Cross-Lane Promotion Rules

The board may promote, demote, or park lanes. Use these rules:

1. Promote the lane with the shortest credible path to all D6 requirements, not
   the lane with the most interesting new result.
2. A fact from another lane can justify a hypothesis or build artifact, but it
   is not proof on the receiving lane until reproduced there.
3. Display plus keyboard on one lane beats display on one lane and keyboard on
   another.
4. A lane with strong recovery and evidence/control wins ties over a lane with
   a slightly more exciting but harder-to-observe result.
5. If a lane burns two attended sessions without narrowing its blocker, demote
   it until build/static work names a sharper next test.
6. If a lane reaches D6 minus persistence, it becomes the only candidate for
   the first destructive write unless its recovery mapping is weaker than
   another lane's complete route.

## Destructive Write Policy

Destructive rootfs work is not a six-agent free-for-all.

Before the first destructive write on any lane:

1. The lane has Expose PID 1, visible display text, and USB keyboard shell
   input in the same boot route, or the board records an explicit lower-scope
   reason for testing persistence earlier.
2. The lane has a rootfs target decision document.
3. The restore path has been tested recently on the same physical unit or an
   explicitly equivalent recovery unit.
4. The board claims `metadata-destructive-write` or another named destructive
   resource.
5. The operator is present.
6. The run capsule includes stock baseline, pre-write snapshot, target
   partition, image hash, rollback command, and post-write verification.

Only one lane may perform the fleet's first destructive rootfs write. After it
recovers cleanly, the board may authorize another lane.

## Evidence And Result Standards

Every result, positive or negative, should end with a short machine-readable
summary in the run file and a one-paragraph human interpretation in the lane
file.

At minimum, a result records:

- lane ID, device serial, host, active slot, source ref, image path, and hashes;
- exact command or wrapper used;
- attention class and claimed resources;
- proof signal result;
- disproof signal result;
- recovery result;
- whether the result changes D6 routing.

The result should use one of these classifications:

- `advance`: narrows a blocker or completes a gate.
- `closed`: proves a branch is not sufficient and should not be repeated.
- `confounded`: run happened but cannot answer the question.
- `recovery`: no new D6 fact, but recovery/readiness improved.
- `inventory`: records baseline facts for future work.
- `blocked`: no safe run because required state is missing.

## Stop Conditions

All agents stop phone work and update the board if any of these happen:

- serial mismatch;
- unexpected second device on the same host;
- missing stock restore image;
- unexpected boot slot for a persistent or destructive operation;
- phone disappears from both ADB and fastboot outside the expected timeout;
- Windows service tooling reports an unknown state;
- metadata/userdata target mapping is unclear;
- board claims conflict;
- operator is unavailable for an attended step;
- a run would rely on display-only evidence while unattended;
- an agent is about to repeat a closed branch without a new proof/disproof
  signal.

## Done Criteria

This LLP succeeds when the six-agent mode produces one of the LLP 0120 outcomes
without unsafe coordination drift:

1. One lane reaches D6, `docs/d6-on-device-shell-demo.md` is completed, and
   every non-winning lane has a current status.
2. All six lanes hit documented hard walls, with evidence and a successor plan.
3. A lower-scope demo is intentionally recorded as not-D6, with exact missing
   requirements and follow-up work.

The six-agent mode fails if agents produce many artifacts but the board cannot
answer: which lane is leading, what each phone's current state is, which
physical resource is safe to touch, and what the next D6-relevant run should be.

## Open Gaps

1. `P-GREEN` needs serial confirmation and restore proof; `P-LAVENDER` needs
   serial, codename/product, stock baseline, and restore proof before D6 phone
   probes.
2. The shared coordination files under `docs/d6-fleet/` need to be created
   before the six agents start.
3. The first run of the six-agent mode should be a dry inventory pass, not six
   simultaneous phone probes.
4. If `docs/d6-fleet/board.md` becomes noisy or conflict-prone, replace the
   markdown board with a tiny lock-aware coordinator while keeping the markdown
   files as the durable record.
