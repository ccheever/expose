# LLP 0134: Six-Phone D6 Fleet Coordination

**Type:** Plan
**Status:** Active
**Systems:** D6, Operations, Device Support, Multi-Agent Coordination, Boot, Display, Input, Storage, Recovery
**Author:** Charlie Cheever / Codex
**Date:** 2026-05-03
**Revised:** 2026-05-04 (P-MUSTANG 017 split classification)
**Related:** LLP 0107, LLP 0108, LLP 0113, LLP 0114, LLP 0116, LLP 0120, LLP 0124, LLP 0126, LLP 0130, LLP 0131, LLP 0132, docs/d6-on-device-shell-demo.md, docs/nothing-rootfs-target-decision.md

## Summary

This plan defines how six device-dedicated agents should coordinate while
pursuing D6 across the current six-phone fleet: three Nothing phones and three
Pixel phones.

The operating model is **six lane agents, one phone each**, with deliberately
different risk profiles. One lane integrates the most likely demo path, two
lanes preserve high-quality evidence/control, and at least two lanes are
explicitly allowed to be sacrificial acceleration lanes once their restore paths
are proven. Each agent owns one device lane, keeps that lane's status current,
prepares build/static work for that lane, and proposes phone runs through a
shared coordination board. Agents may work in parallel on source analysis,
build artifacts, run capsules, and evidence review. They must coordinate before
touching physical devices, `adb`, `fastboot`, Windows service tooling,
destructive storage writes, or shared host resources.

D6 still means exactly what LLP 0120 says: one device reaches a repeatable
on-device shell with an Expose-built kernel, Expose-owned PID 1, built-in
display text, USB keyboard input, persistent files, documented recovery, and
non-operator reproduction. Six lanes increase search throughput; they do not
change the D6 contract, and they do not allow partial achievements on different
devices to be combined into a fake D6. The fleet's current recovery confidence
changes the risk budget, not the evidence standard: agents may take riskier
device actions on assigned lanes, but they must still leave clean proof,
disproof, and recovery records.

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

## Risk Posture

This six-phone sprint should be more aggressive than the earlier one- or
two-device posture, but the headline permission is "fleet recovery confidence
is high enough to absorb a brick" — it is not standing authorization for any
individual run. Bricking an assigned sacrificial lane is acceptable **only
after** the per-write gates in §Destructive Write Policy are satisfied: a
current run capsule, an explicit board claim on the relevant destructive-write
resource, a proven restore path for the physical unit, and (for destructive
writes) operator presence or an explicit recovery-safe semi-attended marker.
LLP 0120 assumed fewer phones and a tighter posture; this LLP raises risk
tolerance against the recovery substrate captured in LLP 0107, LLP 0113, and
LLP 0126. Losing evidence, confusing serials, or colliding with another agent
is still not acceptable at any risk level.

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
| `N-SILVER` | Nothing Phone (4a) Pro Silver | `00339362A000940` | `build-machine` | Controlled Nothing display-telemetry lane: live ACM and one-variable RM69260/SDE experiments |
| `N-PINK` | Nothing Phone (4a) Pro Pink | `003163628001520` | Windows bench | Sacrificial Nothing installed-mode lane: installed boot, hub-from-start, early writable-rootfs/recovery drills |
| `P-MUSTANG` | Pixel 10 Pro XL Porcelain `mustang` | `58160DLCQ001ZL` | `build-machine` | Controlled Pixel evidence lane: preserve known D3/017 evidence; 018 source-backed module/bind audit is ready but operator/claim-gated; no role-ladder repeats |
| `P-GREEN` | Pixel 10 Pro XL Green | `63180DLCQ000AN` box SN; confirm via ADB/fastboot | `build-machine` | Sacrificial Pixel acceleration lane after admission: persistent `init_boot`, risky role/VBUS/xHCI, early Pixel storage |
| `P-LAVENDER` | Pixel 10a Lavender | `5B281JEA315841` | `build-machine` | Hardware-diversity lane after admission: test whether Pixel 10a changes display/storage/USB odds |

`P-GREEN` and `P-LAVENDER` must not run D6 probes, flashing, or destructive
storage commands until their physical-unit identity, serial, host, stock build,
unlock state, and restore path are recorded in LLP 0126 or a successor fleet
inventory LLP. `P-GREEN` may use box SN `63180DLCQ000AN` only as a temporary
pinning hypothesis until `adb devices -l` or fastboot confirms the real
transport serial. `P-LAVENDER` must not inherit `mustang` assumptions:
Pixel 10a needs its own codename, Tensor variant, display, storage, and restore
facts before it becomes an active D6 probe lane.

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
~/.expose/d6-fleet/locks/   (shared across worktrees; outside any repo checkout)
```

The board is the current coordination surface. Lane files are durable status
summaries. Run files are the markdown companion to the run capsule and evidence
directory. `decisions.md` records cross-lane choices such as promoting a lead,
parking a lane, or approving a first destructive write.

### Migration From Earlier Schema

Some coordination files already exist under `docs/d6-fleet/` (`board.md` and
`docs/d6-fleet/lanes/p-mustang.md` at the time of this revision). They use the
earlier schema: a single `build-machine-usb` row in Resource Claims, no
`Risk role` column in Lane Status, no per-family destructive-write resources,
and no `Risk role` / `Next aggressive/sacrificial` fields in lane files.
Six-agent mode must not start until those files are regenerated against the
templates in this LLP. Land that migration in the same change that activates
the mode; otherwise the first agent to read the LLP will diverge from the live
board on its first claim. The migration is a documentation operation, not a
phone operation, and may run unattended.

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

| Lane | Agent | Risk role | State | Last evidence | Next unattended | Next attended | Blocker |
| --- | --- | --- | --- | --- | --- | --- | --- |
| N-CLEAR | unassigned | integration | - | - | - | - | - |
| N-SILVER | unassigned | controlled-evidence | - | - | - | - | - |
| N-PINK | unassigned | sacrificial | - | - | - | - | - |
| P-MUSTANG | unassigned | controlled-evidence | - | - | - | - | - |
| P-GREEN | unassigned | sacrificial-after-admission | admission | - | inventory | - | serial confirmation / restore proof |
| P-LAVENDER | unassigned | hardware-diversity-after-admission | admission | - | inventory | - | serial/product / restore proof |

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
- Risk role:
- Restore path:
- Last known good state:

## Current Blocker

One paragraph naming the blocker and why it blocks D6 on this lane.

## Next Work

- Next unattended:
- Next semi-attended:
- Next attended:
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
does not make physical work unattended. Sacrificial lanes may have expected
manual recovery, but that makes them attended or semi-attended, not unattended.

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
9. Never use Pink/Windows service tooling casually. Pink is allowed to be
   sacrificial, but service-tool and EDL actions still need a capsule, a board
   claim, and a recovery/evidence goal.
10. Never let the six agents optimize for local novelty over the shortest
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
5. Pull in successful display/input/storage deltas from `N-SILVER` or `N-PINK`
   only after adapting them to Clear's temporary-boot, same-boot-control route.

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
- Pink/Windows does not currently own same-boot ACM/HID control.
- Pink is the right Nothing unit for experiments where the expected recovery
  path may be Windows service tooling or EDL.

Best next work:

1. Passive readiness captures when the bench state may have changed.
2. Installed `boot_a` no-handoff variants that start closer to the final D6
   posture than Clear's temporary boot path.
3. Hub-from-start or minimal-gadget variants that avoid Clear's Mac-to-hub
   handoff assumption.
4. Early metadata/rootfs target validation after the Nothing rootfs target
   decision is current, even if display is not solved yet. These runs de-risk
   persistence; they do not claim D6 until readback happens from the on-screen
   Expose shell.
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
   write a
   Pixel-specific rootfs target decision before persistence work.

Do not spend Pixel time on:

- direct-cable keyboard claims;
- arbitrary new role-write ladders promoted to unattended status;
- unattended P-MUSTANG phone commands, ADB/fastboot probes, cable-dependent
  checks, or `say` alerts while the operator is unavailable;
- running 018 without fresh P-MUSTANG board rows and filesystem locks;
- additional P-MUSTANG direct-role/VBUS repeats unless a source-backed
  non-role-ladder variable is named;
- destructive metadata/userdata work before a Pixel rootfs target decision.

### P-GREEN

Primary mission: admission, then sacrificial Pixel acceleration. This lane turns
the Green `mustang` unit from "plugged into build-machine" into the Pixel unit
that can take riskier persistent `init_boot`, direct role/VBUS/xHCI, and early
storage/rootfs experiments.

Required first steps:

1. Confirm whether the transport serial equals the box SN `63180DLCQ000AN`.
2. Record exact model, codename/product, storage, host cable, stock build,
   active slot, bootloader state, and Android fingerprint.
3. Update LLP 0126 or a successor fleet inventory with confirmed facts.
4. Capture stock Android and bootloader baselines before unlocking where
   possible.
5. Prove a restore path for this physical unit.
6. Only after restore proof, run the smallest `mustang` stage0 smoke.

After admission, the lane progresses through a short qualification phase
before becoming aggressive:

1. One no-op stage0 smoke that reproduces a known-good Porcelain baseline on
   Green, with retained evidence and a clean restore back to stock.
2. One read-only gadget/USB/storage capture that establishes Green's own
   topology baseline so later anomalies can be attributed to a variant rather
   than to Green's inherent state.
3. One restore-and-rebaseline cycle to confirm the stock path on Green is
   actually robust under the same conditions used during admission.

Only after qualification passes does the lane assume its default aggressive
acceleration role:

- persistent `init_boot` and longer no-handoff windows;
- direct role/VBUS/xHCI experiments that are too destabilizing for Porcelain;
- Pixel metadata/userdata writable-target validation after a Pixel rootfs
  target decision exists;
- powered-hub-from-start or switch-rig variants once physical topology allows;
- spare recovery/control lane only if the board deliberately parks aggression.

Green's first risky run must not also be Green's first real run. Confounders
cluster on first runs; the qualification phase exists so any later anomaly can
be attributed to the new variant rather than to Green itself.

Do not copy `P-MUSTANG` evidence to `P-GREEN` as proof. It can justify using
the same first smoke artifact, but Green needs its own stock capture, restore
proof, and run evidence.

Until admission passes, `P-GREEN` does not run D6 probes. Until qualification
passes, `P-GREEN` does not run risky variants. After qualification, `P-GREEN`
should not spend many sessions merely reproducing Porcelain positives; it
should take the next risk that Porcelain should not.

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
- hardware-diversity lane for alternate bootloader framebuffer, display module,
  storage, and USB-role behavior;
- parked lane if the restore path, boot chain, or hardware facts make it slower
  than the other five lanes.

Do not copy `P-MUSTANG` or `P-GREEN` restore proof to `P-LAVENDER`. It is a
different Pixel class for D6 purposes until proven otherwise.

Until admission passes, `P-LAVENDER` does not run D6 probes.

As of 2026-05-04, P-LAVENDER has stock Android admission evidence for serial
`5B281JEA315841`, product `stallion`, build `BD6A.251031.001.A4`, Tensor G4 /
`zumapro`, locked/green verified boot from Android properties, official
factory/OTA restore images, a pre-unlock bootloader baseline, unlock
confirmation, a positive official `CP1A.260405.005` restore proof, host-side
stock `init_boot` component analysis, and staged host-only Pixel 10a smoke
artifacts. It still lacks post-restore Android and bootloader recaptures, so it
still must not run D6 phone probes.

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
8. A controlled lane should hand a risky follow-up to its matching sacrificial
   lane when the result would mainly test recovery tolerance, persistent boot,
   destructive writes, or destabilizing role changes.
9. Sacrificial lanes accelerate **search**, not promotion. A sacrificial-lane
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
6. The operator is present or has explicitly marked the run as recovery-safe
   semi-attended.
7. The run capsule includes stock baseline, pre-write snapshot, target
   partition, image hash, rollback command, expected failure modes, and
   post-write verification.

Sacrificial destructive writes can prove that a rootfs target is writable,
mountable, recoverable, and readable on a later Expose boot. They do **not**
complete D6 until the marker is written and read back from the on-screen Expose
shell in the winning lane's final route.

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

1. `P-GREEN` needs serial confirmation and restore proof; `P-LAVENDER` has
   serial, codename/product, stock baseline, official restore images,
   bootloader-side baseline, unlock/restore proof, and host-only Pixel 10a
   smoke artifacts, but still needs post-restore Android and bootloader
   recaptures before D6 phone probes.
2. The shared coordination files under `docs/d6-fleet/` already exist in the
   earlier schema (`board.md` and `lanes/p-mustang.md` at minimum). They need
   to be migrated to the schema in this LLP before six-agent mode starts. See
   §Shared Coordination Files §Migration From Earlier Schema.
3. The first run of the six-agent mode should be a dry inventory pass, not six
   simultaneous phone probes.
4. If `docs/d6-fleet/board.md` becomes noisy or conflict-prone, replace the
   markdown board with a tiny lock-aware coordinator while keeping the markdown
   files as the durable record.
