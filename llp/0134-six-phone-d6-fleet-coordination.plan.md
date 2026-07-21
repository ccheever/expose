# LLP 0134: Six-Phone D6 Fleet Coordination

**Type:** Plan
**Status:** Active
**Systems:** D6, Operations, Device Support, Multi-Agent Coordination, Boot, Display, Input, Storage, Recovery
**Author:** Charlie Cheever / Codex
**Date:** 2026-05-03
**Revised:** 2026-05-04 (post-rootfs, MAX77759, lane-status synthesis, and attended-operator pivot)
**Related:** LLP 0107, LLP 0108, LLP 0113, LLP 0114, LLP 0116, LLP 0120, LLP 0124, LLP 0126, LLP 0130, LLP 0131, LLP 0132, LLP 0135, LLP 0136, docs/d6-on-device-shell-demo.md, docs/nothing-rootfs-target-decision.md, docs/pixel-rootfs-target-decision.md, docs/pixel-10a-rootfs-target-decision.md

> **Routing note (2026-07-21, LLP 0138 acceptance):** LLP 0138 (Accepted) owns
> lane routing during the reset through 2026-08-19: N-CLEAR is the sole
> schedule-driving lane; other phone, analyzer, and Exynos lanes are paused
> except runs that state an N-CLEAR display hypothesis they can prove or
> disprove before 2026-08-19. This document's serial-pinning, recovery,
> destructive-write, attended-operation, claim, and stop-condition safety
> rules remain in force and are pinned by blob in
> `llp/acceptance-records/2026-07-21-llp-0137-0138-acceptance.md`. The
> six-agent claim/watcher machinery is not schedule-driving during the
> reset.

## Summary

This plan defines how six device-dedicated agents should coordinate while
pursuing D6 across the current six-phone fleet: three Nothing phones and three
Pixel phones.

This revision assumes the operator can be present for selected phone runs. The
plan is therefore **attended-first** for physical D6 work: use unattended work
to prepare artifacts, capsules, watchers, and evidence review, then spend the
operator's time on short, high-signal runs that need hub moves, keyboard input,
screen/camera observation, service tooling, or manual recovery. A phone run is
not better merely because it can be left alone; it is better if it can answer a
D6 gate with less ambiguity.

The operating model is **six lane agents, one phone each**, with deliberately
different risk profiles. One lane integrates the most likely demo path, two
lanes preserve high-quality evidence/control, and at least two lanes are
explicitly allowed to be sacrificial acceleration lanes once their restore paths
are proven. Each agent owns one device lane, keeps that lane's status current,
prepares build/static work for that lane, and proposes phone runs through a
shared coordination board. Agents may work in parallel on source analysis,
build artifacts, run capsules, background watchers, and evidence review.
Operator-attended phone work is serialized through the board's `operator`
resource. Agents must coordinate before touching physical devices, `adb`,
`fastboot`, Windows service tooling, destructive storage writes, or shared host
resources.

D6 still means exactly what LLP 0120 says: one device reaches a repeatable
on-device shell with an Expose-built kernel, Expose-owned PID 1, built-in
display text, USB keyboard input, persistent files, documented recovery, and
non-operator reproduction. Six lanes increase search throughput; they do not
change the D6 contract, and they do not allow partial achievements on different
devices to be combined into a fake D6. The fleet's current recovery confidence
changes the risk budget, not the evidence standard: agents may take riskier
device actions on assigned lanes, but they must still leave clean proof,
disproof, and recovery records.

Attended runs can discover and validate the route to D6, but they do not erase
the final reproducibility requirement. A D6 claim still needs a documented route
that can be reproduced by a non-operator using the recorded artifacts,
topology, commands, evidence paths, and recovery steps.

## 2026-05-04 Synthesis

The last day changed the plan in five ways:

1. `N-CLEAR` proved the first real D6 metadata-rootfs substrate on Nothing:
   `/metadata/d6` can be written from Expose stage0, read back after stock
   recovery, and hold the BusyBox/init/manifest/marker seed. This is storage
   progress, not D6 persistence proof, because the marker was not written from
   a visible Expose shell.
2. Clear split the remaining Nothing integration blocker into two smaller
   joints. The foreground DRM keyboard-shell wrapper stops at
   `checkpoint=before_mode` inside mode lookup before calling the generic line
   editor, while the shell-only path enters the line editor and writes durable
   transcript/summary files but sees no physical keyboard events after the
   Mac-to-powered-hub switch.
3. `N-PINK` remains the installed-mode sacrificial Nothing lane, but the latest
   no-hub `-sgm-003` drill was negative for the keyboard/shell gate: flash,
   fastboot return, and stock restore passed, but the operator saw black screen
   during the probe and no keyboard input topology was present.
4. `P-MUSTANG` cleanly handed the next Pixel USB variable to `P-GREEN`, and
   Green has now answered it negatively. Porcelain 017 and Green's
   source-backed MAX77759/TCPCI force-path run both show host role, normal
   orientation, xHCI/root hubs, no downstream hub/HID/input, and no positive
   `usb_comm=true`, so another userspace role ladder and this exact MAX77759
   force-path candidate are closed.
5. `P-GREEN` and `P-LAVENDER` are no longer unknown inventory lanes. Green's
   serial is confirmed and its reviewed MAX77759 force-path result is
   negative. Lavender is confirmed as `stallion` / Tensor G4 / `zumapro`, has
   restore proof, post-restore Android/bootloader recapture, qualification
   smoke PASS, stock Exynos display/USB inventory, and two reviewed Exynos
   D1/D4 handoff runs. The first run wrote stage0/module/display diagnostic
   markers but timed out before Android boot-completed, left `card0`/panel
   absent, and returned to stock after manual `init_boot_b` restore. The
   refined stock-selected-module retry lost USB before ADB evidence and needed
   manual bootloader recovery, then returned to stock after manual
   `init_boot_b` restore. A third evidence-retaining artifact now restores the
   broader first-run module closure while keeping supplier-bind pokes disabled,
   but Lavender still has no D6 display/input/rootfs phone proof.

The practical result is that the fleet should stop spending attended windows
on broad display/property repeats, duplicated role ladders, the now-tested
MAX77759 force path, or inventory that does not change a gate. The next useful
attended work is either Clear instrumentation that proves the USB-host keyboard
state through the shell-only phase, Pink with a powered hub/keyboard present
from the start, or a future Pixel USB candidate only after source/static work
names a sharper proof/disproof signal.

## Attended Operating Model

LLP 0134 did not require all or most work to be unattended, but the earlier
coordination shape treated operator attention as scarce enough that many runs
were filtered by whether they could be left alone. That filter is now the wrong
default. The current blockers are mostly physical and observational: cable and
hub topology, real keyboard input, built-in display readback, Windows service
tooling, and recovery from states where the phone may not return cleanly on its
own.

If the operator is available, the plan should use that fact. Operator presence
raises the odds of success because it can:

- keep the keyboard/powered hub attached from the beginning of a run instead of
  proving only the Mac-to-hub handoff case;
- confirm exactly when screen text appears, disappears, or changes, while the
  payload is still collecting retained evidence;
- type real shell commands at the moment the prompt is visible instead of
  relying only on fixed synthetic key sequences;
- recover phones through fastboot, physical buttons, or service tooling before
  a timeout turns a useful negative into a confounded result;
- let agents run sharper first-use role-switch, MAX77759, or installed-boot
  tests without pretending those tests are unattended-safe.

The attended plan is:

1. Agents do unattended preparation first: static/source analysis, builds,
   capsule writing, evidence watchers, hash checks, and recovery preflight.
2. The board owner picks one primary attended phone run at a time. The run must
   name the operator actions, exact prompt/timing, proof signal, disproof
   signal, stop conditions, and recovery path before it claims `operator`.
3. The operator physically attends only the selected run. Other agents may keep
   doing non-phone work or passive watchers, but they must not compete for the
   same host, hub, or recovery path.
4. The lane agent records the result immediately after the run, including what
   the operator saw or did, and either restores the phone or updates the board
   with the exact remaining recovery state.
5. When the operator is away, the fleet falls back to LLP 0130's unattended
   allowlist and uses that time to shorten the next attended run.

For the current board state, the attended queue should prefer these shapes in
order unless new evidence changes the board:

1. `N-CLEAR`: shell-only USB-host/input instrumentation with precise hub timing
   and durable state snapshots through the handoff.
2. `N-PINK`: installed-mode `-sgm-003` rerun with powered hub and keyboard
   present from the start, not another no-hub display-only repeat.
3. `P-LAVENDER`: no attended slot unless the reviewed `handoff-003`
   discriminator needs recovery help; keep powered-hub and storage attempts
   blocked.

## Scope

This LLP is the coordination plan for the six-agent operating mode. It does not
replace:

- LLP 0120 as the D6 milestone contract and critical path.
- LLP 0126 as the host, serial, and physical-machine source of truth.
- LLP 0130 as the attention-class taxonomy and unattended allowlist when the
  operator is away.
- LLP 0131 as the device-control rig plan.
- The lane-specific evidence LLPs and docs listed in the metadata header.

When this LLP conflicts with a lane-specific safety rule, use the stricter
rule. When this LLP conflicts with LLP 0126 about a host or serial, stop and
update LLP 0126 before running phone commands.

## Risk Posture

This six-phone sprint should be more aggressive than the earlier one- or
two-device posture, but the headline permission is "fleet recovery confidence
is high enough to absorb a brick" — it is not standing authorization for any
individual run. Bricking an assigned sacrificial lane is acceptable **only
after** the per-write gates in §Destructive Write Policy are satisfied: a
current run capsule, an explicit board claim on the relevant destructive-write
resource, a proven restore path for the physical unit, and (for destructive
writes) operator presence by default, with a recovery-safe semi-attended marker
only as an explicit exception.
LLP 0120 assumed fewer phones and a tighter posture; this LLP raises risk
tolerance against the recovery substrate captured in LLP 0107, LLP 0113, and
LLP 0126. Losing evidence, confusing serials, or colliding with another agent
is still not acceptable at any risk level.

The attended pivot changes scheduling, not safety. It is now acceptable for a
high-value phone run to require the operator, physical observation, manual hub
movement, or recovery intervention. It is not acceptable to remove capsules,
serial pinning, board claims, retained evidence, stop conditions, or recovery
preflight merely because the operator is watching. Treat operator attention as
a scarce resource that buys better proof/disproof, not as a substitute for the
proof/disproof.

Aggressive work includes:

- installed `boot_a` / `init_boot` experiments once restore is proven for that
  physical unit;
- early writable-target and rootfs preparation before display is solved, when
  the lane's job is to de-risk persistence in parallel;
- direct Type-C, VBUS, xHCI, metadata, or partition experiments on sacrificial
  lanes when a proof/disproof signal is named;
- longer recovery windows and manual recovery expectations on lanes assigned to
  sacrificial work;
- parking a lane quickly after negative evidence and reassigning its hypothesis
  instead of preserving every unit in a pristine state.

Aggressive work does not include:

- unqualified `adb` or `fastboot`;
- stale serial, slot, or stock-image assumptions;
- undocumented destructive writes;
- repeating broad probes without a sharper proof/disproof signal;
- treating a recovery success as a D6 proof.

The intended operating shape is: **one lead integration lane, two controlled
evidence lanes, two sacrificial acceleration lanes, and one hardware-diversity
lane**. The board may change those assignments, but it should record the reason.

Each role implies which axes from §Diversity Axes (below) it should mainly
advance: the integration lane converges all axes onto a single demo path,
controlled lanes prefer the conservative side of each axis to keep evidence
clean, sacrificial lanes prefer the aggressive/diverse side, and the
hardware-diversity lane prefers axes where its different hardware actually
changes the answer. A run capsule should be able to point at one row of the
diversity table and one role in this paragraph and explain how they line up.

## Fleet Lanes

The six lanes are named by stable lane ID. Agents should use these IDs in run
labels, capsules, evidence directories, and coordination-board entries.

| Lane | Device | Serial | Primary host | Current role |
| --- | --- | --- | --- | --- |
| `N-CLEAR` | Nothing Phone (4a) Pro Clear | `00339362A001843` | This Mac when attached | Lead Nothing integration lane: temporary boot, same-boot control, display+keyboard+rootfs convergence |
| `N-SILVER` | Nothing Phone (4a) Pro Silver | `00339362A000940` | `build-machine` | Controlled Nothing display-telemetry lane: source/static closure and passive transport only until a new RM69260/SDE variable is named |
| `N-PINK` | Nothing Phone (4a) Pro Pink | `003163628001520` | Windows bench | Sacrificial Nothing installed-mode lane: installed boot, powered-hub-from-start keyboard proof, later writable-rootfs/recovery drills |
| `P-MUSTANG` | Pixel 10 Pro XL Porcelain `mustang` | `58160DLCQ001ZL` | `build-machine` | Controlled Pixel evidence lane: preserve known D3/017 evidence; 018 source-backed module/bind audit is ready but operator/claim-gated; no role-ladder repeats |
| `P-GREEN` | Pixel 10 Pro XL Green | `63180DLCQ000AN` | `build-machine` | Sacrificial Pixel acceleration lane: MAX77759 force path reviewed negative; source/static work must name the next Pixel USB variable before more phone risk |
| `P-LAVENDER` | Pixel 10a Lavender `stallion` | `5B281JEA315841` | `build-machine` | Hardware-diversity lane: restore-proven and qualification-passed Pixel 10a with stock Exynos display/USB inventory; first Exynos D1/D4 run was diagnostic-only, refined retry artifact is reviewed |

`P-GREEN` serial `63180DLCQ000AN` is now confirmed as the transport serial, not
just a box-SN hypothesis. Green has run the board-approved MAX77759 attended
gate and matched the P-MUSTANG 017 split, so it must not jump directly to
destructive rootfs work or repeat that exact handoff without a new variable.
`P-LAVENDER` is confirmed as `stallion`, not `mustang`; it must not inherit
Pixel 10 Pro XL boot, display, USB, storage, or restore assumptions even though
the shared helper scripts are
partly reused.

## Diversity Axes

The six lanes should not all test the same cautious path. Each active phone run
should say which diversity axis it advances.

| Axis | Conservative side | Aggressive/diverse side | Primary lanes |
| --- | --- | --- | --- |
| Boot mode | temporary `fastboot boot` | installed `boot_a` / persistent `init_boot` | `N-CLEAR` vs `N-PINK`, `P-MUSTANG` vs `P-GREEN` |
| USB topology | host cable first, manual hub switch | already on powered hub / switch rig / no gadget control | `N-CLEAR`, `P-MUSTANG` vs `N-PINK`, `P-GREEN` |
| Evidence/control | ACM/HID gadget or retained telemetry | visible/persistent self-proof after gadget loss | `N-CLEAR`, `N-SILVER`, `P-MUSTANG` vs sacrificial lanes |
| Display | stock-KMI DRM side-effect closure | bootloader/simpledrm escape hatch, minimal vendor-userspace bootstrap, alternate hardware | `N-SILVER`, `N-CLEAR`, `P-LAVENDER` |
| Input | proven manual hub keyboard path | boot already in host mode, direct role/VBUS/xHCI writes | `N-CLEAR`, `P-MUSTANG`, `P-GREEN` |
| Persistence | target decision before write | early writable-target/rootfs proof on sacrificial unit | `N-CLEAR`, `P-MUSTANG` vs `N-PINK`, `P-GREEN` |

The board should become suspicious if the proposed run list contains six
variants of the same axis. Parallelism should buy independent search, not just
more logs for the same hypothesis.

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
- exact unattended preparation that makes the next phone run shorter or sharper;
- exact next attended phone run, including operator actions and timing;
- exact semi-attended fallback if the operator becomes unavailable;
- restore path and evidence path;
- any mismatch between this LLP and observed reality.

If a mismatch involves physical inventory, serials, hosts, or recovery state,
the agent updates LLP 0126 or blocks until the operator supplies the missing
fact. Do not let six agents build plans on stale physical inventory.

An agent should not mark its lane blocked merely because the next useful phone
run is attended. In this revision, attended physical work is the expected path
for the live D6 gates; the agent's job is to make that attended run precise,
bounded, and recoverable.

## Shared Coordination Files

Use the coordination files below for six-lane operation. They now exist in the
repo; the list remains here so fresh agents know the expected coordination
surface.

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
~/.expose/d6-fleet/locks/   (shared across worktrees; outside any repo checkout)
```

The board is the current coordination surface. Lane files are durable status
summaries. Run files are the markdown companion to the run capsule and evidence
directory. `decisions.md` records cross-lane choices such as promoting a lead,
parking a lane, or approving a first destructive write.

### Migration Status

The board has been migrated to the resource and risk-role schema in this LLP,
and all six lane files plus `docs/d6-fleet/decisions.md` now exist. Agents
should treat the live board and lane files as the durable coordination surface,
not recreate them from the templates below.

The remaining schema-sensitive rule is `decisions.md`: family-scoped
destructive-write resources stay locked until that file records a clean first
destructive-write recovery. Clear's metadata-rootfs readback is strong evidence
for the storage substrate, but it does not by itself unlock concurrent family
writes unless the board owner records the fleet decision.

### Board Template

`docs/d6-fleet/board.md` should use this shape:

```markdown
# D6 Fleet Board

Updated: YYYY-MM-DDTHH:MM:SSZ
Operator status: available | away | attended-window | active-attended-run | recovery-only

## Resource Claims

| Resource | Holder | Lane | Since | Expires | Operation | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| operator | none | - | - | - | - | - |
| this-mac-usb | none | - | - | - | - | - |
| build-machine-adb-server | none | - | - | - | - | - |
| build-machine-fastboot | none | - | - | - | - | - |
| build-machine-usb-silver | none | - | - | - | - | - |
| build-machine-usb-p-mustang | none | - | - | - | - | - |
| build-machine-usb-p-green | none | - | - | - | - | - |
| build-machine-usb-p-lavender | none | - | - | - | - | - |
| windows-bench-usb | none | - | - | - | - | - |
| powered-hub-keyboard | none | - | - | - | - | - |
| sacrificial-installed-boot | none | - | - | - | - | - |
| metadata-destructive-write | none | - | - | - | - | - |
| nothing-destructive-write | none | - | - | - | - | - |
| pixel-destructive-write | none | - | - | - | - | - |

## Lane Status

| Lane | Agent | Risk role | State | Last evidence | Next prep/unattended | Next attended/primary | Blocker |
| --- | --- | --- | --- | --- | --- | --- | --- |
| N-CLEAR | unassigned | integration | - | - | - | - | - |
| N-SILVER | unassigned | controlled-evidence | - | - | - | - | - |
| N-PINK | unassigned | sacrificial | - | - | - | - | - |
| P-MUSTANG | unassigned | controlled-evidence | - | - | - | - | - |
| P-GREEN | unassigned | sacrificial-after-admission | qualified | - | monitor supervisor / prep MAX77759 | MAX77759 attended handoff | no reviewed MAX77759 phone result |
| P-LAVENDER | unassigned | hardware-diversity-after-admission | qualification-passed/handoff-003-reviewed | `docs/d6-fleet/runs/20260504T093601Z-p-lavender-exynos-d1d4-handoff-003-artifact-review.md` | run evidence-retaining reversible discriminator only after board/lock alignment | none queued except recovery help if needed | no D6 display/input/rootfs proof |

## Proposed Phone Runs

| Priority | Lane | Attention | Label | Capsule | Resource needs | Operator actions | Proof | Disproof |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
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
- Risk role:
- Restore path:
- Last known good state:

## Current Blocker

One paragraph naming the blocker and why it blocks D6 on this lane.

## Next Work

- Next prep/unattended:
- Next attended/primary:
- Operator actions needed:
- Next semi-attended fallback:
- Next aggressive/sacrificial:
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
4. Claims are per physical resource, not only per device. `build-machine`
   currently hosts `N-SILVER`, `P-MUSTANG`, `P-GREEN`, and `P-LAVENDER`, so
   agents must claim both the global ADB/fastboot surface and the per-phone USB
   lane. Windows bench is shared by `N-PINK`; the powered hub and the operator
   are shared globally.
5. Any attended run must claim `operator` and list the exact physical actions
   expected from the operator. One operator means one active attended phone run
   at a time unless the board explicitly records a recovery-only exception.
6. No two agents may run `adb` or `fastboot` on the same host at the same time
   unless both commands are read-only, serial-pinned, and explicitly recorded as
   compatible on the board.
7. No destructive write may run while another destructive write is active in
   the same device family. The first rootfs destructive write across the fleet
   is globally serialized.
8. If the board has a merge conflict or unclear claim state, phone work stops.
   Agents may continue `U-STATIC` and `U-BUILD` work.
9. If an observed serial, product, slot, or host differs from the lane file,
   the agent stops before running the intended command.

Claiming a resource does not approve the run. It only prevents collisions. The
run still needs the attention class, capsule, restore path, and proof/disproof
signals required by LLP 0130 and this LLP.

### Atomic Locks

The markdown board is not atomic. Six agents must also use filesystem locks for
resources before phone commands. Worktree-safety matters: agents may run from
different repo checkouts, and per-checkout lock roots silently fail to mutually
exclude. The lock root must therefore be a single shared absolute path that
lives outside any repo checkout. Use `~/.expose/d6-fleet/locks/`:

```sh
LOCK_ROOT="$HOME/.expose/d6-fleet/locks"
mkdir -p "$LOCK_ROOT"
if mkdir "$LOCK_ROOT/build-machine-fastboot.lock"; then
  {
    echo "lane=P-MUSTANG"
    echo "agent=<agent-id>"
    echo "created_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "expires_utc=<timestamp>"
    echo "operation=<short-label>"
    echo "worktree=$(pwd)"
  } > "$LOCK_ROOT/build-machine-fastboot.lock/owner"
else
  cat "$LOCK_ROOT/build-machine-fastboot.lock/owner"
  exit 1
fi
```

Do not place the lock root under `.cache/` inside the repo: each worktree owns
its own `.cache/`, so per-worktree lock roots silently fail to mutually exclude.
On a host shared across multiple operators, override `LOCK_ROOT` with a
machine-wide path (for example `/var/lib/expose/d6-fleet/locks`) and record the
override in the board header so other agents pick the same path.

An agent removes only locks it created, and only after the post-run board update
or blocked-run note is written. If a lock is expired, another agent may take it
only after checking for live local or SSH processes that match the owner file.
If the lock owner and board disagree, phone work stops and the board is repaired
before continuing.

## Attention Classes

Use LLP 0130's attention classes without dilution.

This LLP's default for physical phone work is attended-first. A phone run that
needs the operator should stay classified as attended and should be scheduled
in an attended window; agents should not weaken the run or substitute lower
quality evidence just to make it unattended. Unattended work remains important,
but its primary job is to make the next attended phone run shorter, safer, and
more decisive.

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
does not make physical work unattended, and this revision no longer tries to
maximize unattended phone execution. Sacrificial lanes may have expected manual
recovery, but that makes them attended or semi-attended, not unattended.

## Run Capsule Requirements

Before any phone run, the lane agent writes or references a run capsule with
the fields required by LLP 0130. In this six-lane plan, every capsule also
records:

- `lane_id`: one of `N-CLEAR`, `N-SILVER`, `N-PINK`, `P-MUSTANG`, `P-GREEN`,
  `P-LAVENDER`.
- `board_claims`: resources claimed from `docs/d6-fleet/board.md`.
- `operator_actions`: exact cable moves, keypresses, screen/camera
  observations, service-tool steps, or recovery actions expected during an
  attended run.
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
9. Never use Pink/Windows service tooling casually. Pink is allowed to be
   sacrificial, but service-tool and EDL actions still need a capsule, a board
   claim, and a recovery/evidence goal.
10. Never downgrade an attended-only physical action to unattended because the
    script around it is automated. Hub moves, typing, display readback,
    service-tool steps, and physical recovery remain attended.
11. Never let the six agents optimize for local novelty over the shortest
    credible path to one complete D6.

## Lane Missions

### N-CLEAR

Primary mission: integrate the fastest Nothing D6 route in the temporary
`fastboot boot` mode, using Clear/macOS same-boot control and the proven manual
switch to powered hub plus keyboard. Clear is the lane where promising ideas
become a repeatable demo path; it is not the lane for every risky destructive
variant.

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
- Clear has now performed the first approved Nothing D6 metadata-rootfs write:
  `/metadata/d6` retained BusyBox, init, manifest, marker seed, phase files,
  and diagnostics through stock recovery and durable readback.
- The D6 keyboard-shell path is split. Checkpoint `004` reached
  `checkpoint=before_mode` inside the foreground DRM wrapper, before the
  generic line editor opened input devices. Shell-only `005` bypassed that
  wrapper and reached `phase=after_shell` with durable transcript/summary
  files, but captured `key_events=0`, no HID/raw USB counts, no commands, and
  no marker update after the hub handoff.
- Transient multicolor `EXPOSE D3` observations remain clues only. Clear still
  lacks a stable visible `EXPOSE D6 SHELL` with physical keyboard input.

Best next work:

1. Preserve shell-only USB-host/input post-state every second across the
   Mac-to-hub switch: Type-C role, `ssusb`, xHCI, HID, input, and relevant kmsg.
   The next Clear phone run should answer whether the keyboard topology is
   absent, late, or invisible to the line editor.
2. Separately fix or bypass the foreground DRM wrapper's mode-lookup stop. A
   display attempt that repeats the same `before_mode` failure without smaller
   checkpoints is not useful.
3. Keep the approved metadata rootfs seed in place and treat new rootfs images
   as follow-ups only when they add evidence value. Do not erase metadata unless
   recovery or a board cleanup decision requires it.
4. After stable visible text and keyboard events are on the same Clear route,
   rerun the shell command sequence from the on-screen prompt and use the
   existing rootfs readback path for reboot/power-cycle proof.
5. Pull in successful display/input/storage deltas from `N-SILVER` or `N-PINK`
   only after adapting them to Clear's temporary-boot, same-boot-control route.

Do not spend Clear time on:

- another generic KMS tuple/mode/format sweep;
- another proof that keyboards enumerate under the manual hub topology unless
  the proof is captured from the same shell-only D6 phase;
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
- The last day closed many tempting shortcuts without spending Silver phone
  risk: selected-DT AIQE, QSync/eSync/tearcheck, ESD/panel-status,
  demura/DPPS/display-state wrappers, SDE readout toggles, ULPS/idle/LP2,
  jitter/dynamic bit-clock, QDCM color assets, SurfaceFlinger-vsync mimics,
  displayconfig/backlight shortcuts, ARP/Video PSR, `sv_bl_scale=65535`, and
  `dimming_dyn_ctrl=1`. `dimming_min_bl` exists but has no stock caller/value.

Best next work:

1. Continue source/static analysis only until it names a concrete
   stock-generated payload or side effect below the already-crossed KMS/DSI
   latch.
2. If Silver transport must be checked, do a serial-pinned passive inventory
   after a board claim and locks; do not run display probes just because Silver
   appears in global `adb devices`.
3. Feed confirmed display deltas back to `N-CLEAR` only as candidate
   hypotheses until Clear proves them in its own boot/control topology.

Do not spend Silver time on:

- generic KMS mode/format/ROI/brightness/rail repeats already closed in LLP
  0120;
- property-name-only display guesses, including `dimming_min_bl`, without a
  stock value, caller, or board-recorded exploratory risk label;
- unqualified build-machine `adb` or `fastboot`;
- destructive rootfs work unless Silver is deliberately promoted by a board
  decision.

### N-PINK

Primary mission: act as the sacrificial installed-mode Nothing acceleration
lane. Pink should still keep Windows recovery warm, but with the current fleet
size and recovery confidence it should also explore risky installed-boot and
early persistence paths that would be too disruptive for Clear.

While Pink is mid-experiment in a state where Windows service tooling cannot
immediately recover it, the Nothing recovery anchor shifts to Clear via this
Mac's serial-pinned fastboot path against retained stock images, with Silver
on `build-machine` as the secondary anchor. The board must record which
Nothing unit currently owns the recovery-anchor role before authorizing any
Pink destructive run, and Pink must not start a destructive run while either
Clear or Silver is itself in a non-stock state. Two Nothing units in
non-recoverable states at once is a fleet-level stop condition.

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
- Pink has attended built-in panel proof for the `060c` shape: `EXPOSE D3 DRM`
  / `CARD0 KMS SMOKE` appeared on the phone, then returned to black. This is
  useful display evidence, not a D6 shell.
- The staged `-sgm-003` volatile keyboard-shell image has clean Windows
  provenance and passed a no-hub display-only flash/fastboot/restore drill, but
  that run was negative for the D6 keyboard gate because no keyboard topology
  was present and the operator reported black screen during the probe.
- Pink/Windows does not currently own same-boot ACM/HID control.
- Pink is the right Nothing unit for experiments where the expected recovery
  path may be Windows service tooling or EDL.

Best next work:

1. Passive readiness captures when the bench state may have changed.
2. Installed `boot_a` no-handoff variants that start closer to the final D6
   posture than Clear's temporary boot path.
3. Repeat `-sgm-003` only with powered hub/keyboard or an equivalent input
   topology present from the start. A no-hub rerun cannot answer the current
   Pink question.
4. Early metadata/rootfs target validation only after volatile keyboard proof,
   target sign-off, destructive-write board claims, and recovery preflight. These
   runs de-risk persistence; they do not claim D6 until readback happens from
   the on-screen Expose shell.
5. Recovery drills or evidence exports after risky runs, so the board knows how
   much aggression remains affordable.

Do not spend Pink time on:

- trying to make Pink/Windows same-boot endpoints pretty unless it directly
  enables an installed-mode D6 attempt;
- broad Windows service-tool exploration unrelated to a current recovery or
  installed-mode run;
- destructive writes without a target decision, board claim, and recovery
  preflight.

### P-MUSTANG

Primary mission: preserve the known Pixel 10 Pro XL evidence path and make
careful D4 powered-hub keyboard attempts after D3 display is already physically
proven. Porcelain is the controlled Pixel lane; risky Pixel variants should move
to `P-GREEN` once Green is admitted.

Read first:

- LLP 0108 for Pixel stock findings.
- LLP 0116 for Pixel stage0 and `init_boot` wrapper facts.
- LLP 0124 for Pixel graphics stack constraints.
- LLP 0120 and LLP 0130 for current Pixel D3/D4 state.
- LLP 0126 for shared-host serial discipline.

Current useful state:

- `P-MUSTANG` has source-built common/GKI boot, Expose PID 1 through the
  `init_boot` wrapper, early storage visibility, and D3 physical display.
- Display-first D4 screens render, but powered-hub keyboard input has not
  succeeded in the no-handoff Pixel lane.
- The attended 017 run classified the latest useful split: direct role writes
  can move `c450`/`desired_role` to host and create `xhci-hcd.3.auto` plus
  authorized root hubs with normal Type-C orientation, but no downstream
  `1-1`/`2-1`, HID/input, or positive `usb_comm capable true` transition
  appears.
- This makes further P-MUSTANG userspace role ladders a closed branch. Green's
  reviewed source-backed MAX77759/TCPCI force-path result matched the 017 split,
  so that exact candidate is also closed for Porcelain.
- The current P-MUSTANG-specific source-backed variable is the 018 read-only
  module/bind/supplier diagnostic. It dry-runs with `gate_gap_count=0` using the
  Porcelain supplier-refresh `init_boot` artifact, but execution is
  semi-attended and remains blocked while the operator is unavailable and the
  P-MUSTANG board rows/filesystem locks are unclaimed.

Best next work:

1. Preserve Porcelain as the controlled Pixel evidence unit and keep the 017
   retained evidence/analyzer result available for cross-lane comparison.
2. Keep the 018 artifact gates, reviewer wrapper, no-device status, and local
   attended launcher current. When the operator is present, claim `operator`,
   `powered-hub-keyboard`, `build-machine-adb-server`, `build-machine-fastboot`,
   `build-machine-usb-p-mustang`, and `pixel-destructive-write` plus matching
   filesystem locks, then run
   `scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute`.
3. Consume `P-GREEN` results only as cross-lane evidence, not as proof that
   Porcelain has D4. Do not reopen P-MUSTANG for the reviewed-negative
   MAX77759/TCPCI force path.
4. If a future source-backed variable is named specifically for P-MUSTANG,
   require a new capsule with a proof/disproof signal that is not another
   role-write ladder.
5. If keyboard input succeeds on any Pixel lane, add a shell loop and only then
   write a Pixel-specific rootfs target decision before persistence work.

Do not spend Pixel time on:

- direct-cable keyboard claims;
- arbitrary new role-write ladders promoted to unattended status;
- unattended P-MUSTANG phone commands, ADB/fastboot probes, cable-dependent
  checks, or `say` alerts while the operator is unavailable;
- running 018 without fresh P-MUSTANG board rows and filesystem locks;
- additional P-MUSTANG direct-role/VBUS repeats unless a source-backed
  non-role-ladder variable is named;
- duplicate Green transport/qualification polling while P-GREEN owns
  build-machine claims and publishes supervisor progress;
- destructive metadata/userdata work before a Pixel rootfs target decision.

### P-GREEN

Primary mission: admission, then sacrificial Pixel acceleration. This lane turns
the Green `mustang` unit from "plugged into build-machine" into the Pixel unit
that can take riskier persistent `init_boot`, direct role/VBUS/xHCI, and early
storage/rootfs experiments.

Admission and qualification gates:

1. Confirmed: transport serial equals `63180DLCQ000AN`; product is `mustang`.
2. Confirmed: stock Android capture, locked bootloader baseline, unlock
   confirmation, official CP1A.260405.005 restore transcript, and reviewer
   paths exist for this physical unit.
3. Confirmed: the Green supervisor terminal summary reports
   `PASS_QUALIFICATION_SMOKE`, and the attended MAX77759 handoff restored
   stock Android.
4. Still required before destructive Pixel rootfs work: current board claims,
   fresh post-restore/pre-write state, Pixel rootfs target sign-off, and an
   explicit destructive-write decision.

Green's first risky run was the source-backed MAX77759 USB data-switch handoff.
It restored stock Android but matched P-MUSTANG 017:
`SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW`, with no downstream `1-1`/`2-1`,
HID/input, or `usb_comm_true`. The next Green phone run should wait until
source/static work names a different Pixel USB variable or a sharper
instrumentation target explaining why the force path did not reach
`usb_comm=true`.

The next staged Green instrument is the read-only 018 module/bind audit. It
uses the stock-order GCPM module list and preserves `/proc/modules`,
`/sys/module`, platform/SPMI/I2C driver binds, `gcpm`, charger/PMIC,
TCPCI/MAX77759, Type-C, TCPM debugfs logs, DWC3/xHCI, HID/input, and bounded
kmsg evidence without new role writes. Its job is to explain the missing
`usb_comm=true` signal before any destructive Pixel rootfs work or another
role-switch variable; source review showed TCPM records mux and
`usb_comm capable` transitions in `/sys/kernel/debug/usb/tcpm-*/log`. The
paired runner is now host-verified for artifact and qualification gates, but it
must still stop unless current non-expired board claims and build-machine locks
name P-GREEN for the physical run.

Green's first risky run did not combine the MAX77759 proof with metadata
rootfs destruction. The host-only P-GREEN D6 metadata-rootfs shell wrapper is
useful staging for a later run, but it remains blocked until keyboard proof,
rootfs target sign-off, destructive-write claims, and a fresh pre-write snapshot
exist.

Do not copy `P-MUSTANG` evidence to `P-GREEN` as proof. It can justify using
the same first smoke artifact or comparator, but Green needs its own retained
phone evidence for any MAX77759, keyboard, or rootfs claim.

### P-LAVENDER

Primary mission: hardware-diversity for Pixel 10a Lavender after admission.
This is not another `mustang` lane. Its value is that different Pixel hardware
may change the D6 odds, but only after real stock, restore, display, storage,
and stage0 facts exist.

Admission steps now completed:

1. Capture the actual ADB/fastboot serial and codename/product.
2. Record stock build, active slot, bootloader state, Android fingerprint,
   storage size, Tensor variant if exposed, and host cable.
3. Update LLP 0126 or a successor fleet inventory with confirmed facts.
4. Create a Pixel 10a stock-findings note analogous to the Pixel 10 Pro XL
   getting-started/stock-findings docs.
5. Prove a restore path for this physical unit.
6. Only after restore proof, build the smallest Pixel 10a-specific stage0
   smoke. Do not use `EXPECTED_FASTBOOT_PRODUCT=mustang`.
7. Close post-restore Android/bootloader recapture and guarded qualification
   smoke before any D6 probe.

After admission, the board assigns this lane one of these roles:

- Pixel 10a display/storage exploration lane;
- fallback Pixel D6 lane if it clears early gates faster than the 10 Pro XL
  units;
- hardware-diversity lane for alternate bootloader framebuffer, display module,
  storage, and USB-role behavior;
- parked lane if the restore path, boot chain, or hardware facts make it slower
  than the other five lanes.

Do not copy `P-MUSTANG` or `P-GREEN` restore proof to `P-LAVENDER`. It is a
different Pixel class for D6 purposes until proven otherwise.

Post-restore Android/bootloader recaptures and Pixel 10a qualification smoke
now pass. The first reviewed `stallion` Exynos D1/D4 handoff artifact has run
and was diagnostic-only: it wrote stage0 markers, loaded part of the module
plan, found no `card0`/panel, timed out before Android boot-completed, and
returned to stock after `init_boot_b` restore. `P-LAVENDER` should not run
another phone probe until the board assigns fresh claims. The next reviewed
artifact is `handoff-002`, which reduces the module plan to stock-selected
Exynos display/USB entries, keeps the extra BOE panel module, and disables the
non-`stallion` supplier-bind poke. That refined retry also ran and was
negative in a different way: the phone disappeared from ADB, fastboot, and USB
sysfs before marker evidence was captured, required operator bootloader
recovery, and then returned to stock after manual `init_boot_b` restore.
`handoff-002` should not be repeated unchanged. The next reviewed artifact,
`handoff-003`, restores the 73-entry `handoff-001` module closure that kept ADB
evidence available, keeps the BOE panel extra, disables supplier-bind
diagnostics, and adds a bounded runner wait so no-USB failures do not hang the
process.

As of 2026-05-04, P-LAVENDER has stock Android admission evidence for serial
`5B281JEA315841`, product `stallion`, build `BD6A.251031.001.A4`, Tensor G4 /
`zumapro`, locked/green verified boot from Android properties, official
factory/OTA restore images, a pre-unlock bootloader baseline, unlock
confirmation, a positive official `CP1A.260405.005` restore proof,
post-restore Android and bootloader recaptures, a guarded
`PASS_QUALIFICATION_SMOKE`, host-side stock `init_boot` component analysis,
stock Exynos display/USB inventory, and a source/doc-pinned host-side
metadata-rootfs bundle. The reviewed Exynos D1/D4 artifact and its first run
are recorded in
`docs/d6-fleet/runs/20260504T084518Z-p-lavender-exynos-d1d4-artifact-review.md`
and
`docs/d6-fleet/runs/20260504T085536Z-p-lavender-exynos-d1d4-handoff-run.md`.
The run reported `stage0=1`, `modload=48`, `modfail=52`, no `card0`/panel, and
`display_def_sample=11100000.phy_platform:_wait_for_supplier_max77759tcpc_25`;
it closed no D6 gate. The refined retry artifact is recorded in
`docs/d6-fleet/runs/20260504T091055Z-p-lavender-exynos-d1d4-refined-artifact-review.md`
with `init_boot=0a5e0dad1f04b48b518282feb852c5770cde059f97170b900faa2d0e089d7506`.
Its phone run is recorded in
`docs/d6-fleet/runs/20260504T092406Z-p-lavender-exynos-d1d4-handoff-002-run.md`;
it produced no runtime markers because USB disappeared before ADB evidence,
then stock restore returned Android with `sys.boot_completed=1`.
The reviewed `handoff-003` artifact is recorded in
`docs/d6-fleet/runs/20260504T093601Z-p-lavender-exynos-d1d4-handoff-003-artifact-review.md`
with `init_boot=9ab0b0d4dbf5940f665bc5eb15c036927c3ce912e6b6f55a758132959fe81a52`.
Lavender still lacks no-handoff display text, physical keyboard input, shell
loop, metadata rootfs write/readback, reboot/power-cycle proof, and non-operator
reproduction.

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
7. Sacrificial lanes are allowed to fail harder, but they should not consume the
   operator's prime attended window unless the proof/disproof signal could
   unblock the lead integration lane or overtake it.
8. In the attended plan, the scarce resource is the operator window. Prefer a
   run where human presence is the missing variable over a run where human
   presence merely makes logging more comfortable.
9. A controlled lane should hand a risky follow-up to its matching sacrificial
   lane when the result would mainly test recovery tolerance, persistent boot,
   destructive writes, or destabilizing role changes.
10. Sacrificial lanes accelerate **search**, not promotion. A sacrificial-lane
   advance produces a hypothesis for a controlled lane, not a D6 candidate.
   D6 itself must be reached on a lane whose recovery and evidence posture
   meets the LLP 0120 contract; sacrificial-lane evidence is supporting, not
   load-bearing, for the final claim. A sacrificial lane may be promoted to
   integration only after it has independently rebuilt its evidence in a
   controlled posture (clean restore, full capsule, retained on-device proof).

## Destructive Write Policy

Destructive rootfs work is not a six-agent free-for-all, but it also should not
wait for the final display/input demo if a sacrificial lane can de-risk
persistence in parallel.

There are two classes of destructive writes:

**Integration destructive write:** the write that will be used to claim D6.
This still requires Expose PID 1, visible display text, and USB keyboard shell
input in the same boot route before it can count as the final persistence proof.

**Sacrificial destructive write:** an earlier write whose purpose is to answer
storage, formatting, rootfs, boot, and recovery questions. It can run before
display/input are solved if all of the following are true:

1. The lane is explicitly assigned sacrificial status on the board.
2. The physical unit has a proven restore path.
3. The lane has passed enough S0/storage visibility to identify the target
   device or partition.
4. A lane-specific rootfs target decision or addendum names the exact target,
   expected damage, and recovery route.
5. The board claims a destructive-write resource (see resource-scope rules
   below) plus `sacrificial-installed-boot` when relevant.
6. The operator is present by default. A recovery-safe semi-attended exception
   must be explicitly marked by the operator in the board and capsule.
7. The run capsule includes stock baseline, pre-write snapshot, target
   partition, image hash, rollback command, expected failure modes, and
   post-write verification.

Sacrificial destructive writes can prove that a rootfs target is writable,
mountable, recoverable, and readable on a later Expose boot. They do **not**
complete D6 until the marker is written and read back from the on-screen Expose
shell in the winning lane's final route.

As of 2026-05-04, Clear has run the first Nothing metadata-rootfs
write/readback and recovered stock Android. Treat that as proof that the Clear
metadata target is writable/readable under the tested route. Do **not** treat it
as final D6 persistence, and do not unlock concurrent family destructive writes
unless `docs/d6-fleet/decisions.md` records the fleet-level recovery decision.

Only one lane may perform the fleet's first destructive rootfs write. After it
recovers cleanly, the board may authorize a second sacrificial family lane or
the integration lane.

### Destructive-Write Resource Scope

The destructive-write resources on the board are tiered by scope:

- `metadata-destructive-write` is **fleet-global** and serializes the fleet's
  first destructive rootfs write across both phone families. It must be held
  for that first write regardless of family.
- `nothing-destructive-write` and `pixel-destructive-write` are **family-scoped**
  and may be held in parallel by different families — but only after the fleet's
  first destructive rootfs write has recovered cleanly and the recovery is
  recorded in `docs/d6-fleet/decisions.md`. Until that decision exists, both
  family resources defer to `metadata-destructive-write` and cannot be held
  concurrently.
- Within a single family, only one destructive write may be in flight at a
  time, even after the family resource is unlocked. This preserves
  §Common Safety Rules item 8 (no parallel persistent operations on multiple
  Nothing units) and the equivalent Pixel constraint once it applies.

The board's `decisions.md` is authoritative for whether the family resources
have been unlocked. If `decisions.md` does not record the fleet's first clean
destructive-write recovery, treat all destructive writes as fleet-global.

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
- unexpected unclaimed or unpinned device on the same host. **Unclaimed**
  means a transport-visible device whose serial is not recorded in any active
  lane file or in any current `Resource Claims` row on the board. **Unpinned**
  means the pending command does not carry an `adb -s <serial>` /
  `fastboot -s <serial>` argument (or the Windows equivalent for service
  tooling) that exactly matches the intended physical unit. A second device
  appearing on a host is also a stop condition even when one is correctly
  pinned, because the wrong-device hazard becomes available the moment the
  serial pin is dropped from any future command in the session;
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
   every non-winning lane has a current status recorded in its lane file by
   that lane's agent.
2. All six lanes hit documented hard walls, with evidence and a successor plan,
   recorded by each lane's agent in its lane file and summarized in
   `docs/d6-fleet/decisions.md` by the board owner.
3. A lower-scope demo is intentionally recorded as not-D6, with exact missing
   requirements and follow-up work, captured in
   `docs/d6-fleet/decisions.md` by the board owner.

The six-agent mode fails if agents produce many artifacts but the board cannot
answer: which lane is leading, what each phone's current state is, which
physical resource is safe to touch, and what the next D6-relevant run should be.

## Open Gaps

1. `N-CLEAR` has storage substrate proof but still needs both sides of the
   integrated shell: stable visible D6 text and physical keyboard events in the
   same route. The next Clear evidence should localize USB-host/input state in
   the shell-only phase and the DRM wrapper's mode-lookup stop.
2. `N-PINK` needs a powered-hub/keyboard-from-start rerun before it can answer
   whether installed-mode Pink can overtake Clear. No-hub display-only repeats
   are closed for the keyboard gate.
3. `P-GREEN` closed the source-backed MAX77759 force-path candidate as a
   negative: no downstream hub/HID/input and no `usb_comm_true`. The staged
   metadata rootfs shell wrapper remains blocked; the next prepared Pixel
   instrument is the read-only 018 module/bind audit for missing
   `gcpm`/TCPCI/MAX77759 bind, deferred-probe, or TCPM debugfs state-machine
   evidence, with a guarded runner that already passes host artifact gates and
   blocks execution on missing P-GREEN board/lock claims.
4. `P-LAVENDER` has serial, codename/product, stock baseline, official restore
   images, bootloader-side baseline, unlock/restore proof, post-restore
   recapture, qualification smoke PASS, stock Exynos display/USB inventory,
   host-only Pixel 10a smoke artifacts, a reviewed host-side rootfs bundle, and
   two reviewed `stallion` D1/D4 phone runs plus a third reviewed
   evidence-retaining artifact. The first phone run was diagnostic-only and
   ended in boot-completion timeout; the refined retry lost USB before evidence
   capture. Stock was restored after both runs, but Lavender still lacks all
   on-phone D6 proof gates.
5. `docs/d6-fleet/decisions.md` still records no clean first destructive-write
   recovery decision. Until the board owner updates it, family-scoped
   destructive-write resources remain locked despite Clear's successful
   metadata-rootfs write/readback.
6. If `docs/d6-fleet/board.md` becomes noisy or conflict-prone, replace the
   markdown board with a tiny lock-aware coordinator while keeping the markdown
   files as the durable record.
