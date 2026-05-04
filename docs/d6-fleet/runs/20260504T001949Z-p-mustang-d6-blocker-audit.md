# 20260504T001949Z P-MUSTANG D6 Blocker Audit

Lane: `P-MUSTANG`
Attention: unattended
Status: blocked
Classification: completion audit / no phone run

## Purpose

Audit the Porcelain Pixel lane against the actual D6 contract before doing any
more phone work. This is a documentation/evidence check only. No `adb reboot`,
`fastboot`, flashing, metadata write, hub move, or payload execution was run.

## Objective Restatement

The active objective is to work toward D6 while owning only `P-MUSTANG` under
LLP 0134. D6 requires one device, not a combination of lanes, to boot
Expose-controlled code with an Expose-built kernel and Expose-owned PID 1,
show text on the built-in display, accept physical USB keyboard input into an
on-screen shell, persist a file across reboot and a physical power cycle,
document image/source/partition/recovery details, and be reproducible by a
non-operator.

For `P-MUSTANG`, LLP 0134 now narrows the lane to preserving Porcelain as the
controlled Pixel evidence unit after run 017. Further userspace role ladders on
Porcelain are a closed branch unless a new source-backed, non-role-ladder
variable is explicitly assigned back to this lane.

## Current Evidence Sources

- D6 requirements: `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`.
- P-MUSTANG routing: `llp/0134-six-phone-d6-fleet-coordination.plan.md`.
- Current lane summary: `docs/d6-fleet/lanes/p-mustang.md`.
- Latest phone result:
  `docs/d6-fleet/runs/20260503T235219Z-p-mustang-direct-role-vbus-rootdiag-017.md`.
- Analyzer:
  `scripts/analyze-pixel-017-durable-evidence.sh`.
- Live read-only stock check, 2026-05-04T00:18Z from `build-machine`, serial
  `58160DLCQ001ZL`: `adb get-state` returned `device`,
  `sys.boot_completed=1`, active slot `_b`, and stock Android remained on the
  Linux USB cable. Type-C files showed available host/source options but current
  roles still bracketed as device/sink (`data_role=host [device]`,
  `power_role=source [sink]`).

## Prompt-To-Artifact Checklist

| Requirement | Evidence inspected | Coverage |
| --- | --- | --- |
| Follow LLP 0134 and own only one device lane | LLP 0134 `P-MUSTANG` section and lane file | Covered. Work stayed scoped to Porcelain and did not claim other lane resources. |
| Work unattended when operator is away | Lock directory empty; board has other-lane dirty edits; Porcelain remains in stock Android | Covered for this turn. Only read-only checks and docs were done. |
| Periodically read other lane progress | Board and recent P-GREEN/P-LAVENDER run docs reviewed, including the P-GREEN MAX77759 source plan | Covered. No other-lane result unblocks Porcelain. |
| Track needed operator actions | P-MUSTANG lane file says no pending operator action | Covered. The next Pixel USB action is Green-owned, not a Porcelain attended request. |
| Expose-built kernel active for D6 | Historical P-MUSTANG stage0/common-GKI evidence in LLP 0134 and prior runs | Partially covered historically, not in a completed D6 run. |
| Expose-owned PID 1 for D6 | Historical P-MUSTANG `init_boot` wrapper evidence in LLP 0134 | Partially covered historically, not in a completed D6 run. |
| Host-repeatable boot path | 017 documents serial-pinned flash/boot/restore path and stock recovery | Partially covered. Repeatable recovery exists; repeatable D6 boot does not. |
| Built-in display text | D3 physical display is documented in lane history and LLP 0134 | Partially covered. Display is proven, but not with a completed shell/input/persistence demo. |
| Physical USB-C keyboard types into on-screen shell | 014/015/016/017 and lane file show no downstream `1-1`/`2-1`, HID, hidraw, or keyboard input | Missing. This is the active P-MUSTANG blocker. |
| Shell writes a file to on-device rootfs | No P-MUSTANG D6 shell loop or Pixel rootfs target decision exists | Missing. Destructive Pixel rootfs work is forbidden before keyboard success and a target decision. |
| File survives reboot and physical power cycle | No P-MUSTANG persistent shell file proof exists | Missing. |
| Exact image, source ref, partition layout, and recovery procedure documented | 017 image hashes and restore procedure are documented; D6 image/rootfs recipe is not | Missing for D6. |
| Non-operator reproduction | No complete P-MUSTANG D6 recipe exists to reproduce | Missing. |
| No-handoff observation/control through keyboard phase | 017 retained metadata evidence exists, but no keyboard phase succeeds | Missing for D6. |

## Audit Result

P-MUSTANG has useful Pixel evidence but has not reached D6. The decisive gap is
still USB keyboard input on the same device/boot path as the display and
Expose-owned runtime. The 017 result is a sharper negative, not a D4/D6 proof:
direct role writes created DWC3/xHCI root hubs with normal orientation, but no
downstream USB device, HID/input, or positive `usb_comm capable true` transition
appeared.

Because LLP 0134 routes the next Pixel USB variable to P-GREEN, another
Porcelain role/VBUS run would repeat a closed branch. The productive
P-MUSTANG state is therefore blocked/monitoring: keep Porcelain stock, preserve
017 evidence and analyzer output, and only reopen phone work if a new
source-backed variable is assigned specifically to P-MUSTANG.

## Reopen Conditions

P-MUSTANG phone work should reopen only if one of these happens:

1. P-GREEN proves or disproves the MAX77759 USB data-switch variable and the
   board asks Porcelain to run a controlled replication or comparison.
2. A source-backed, non-role-ladder P-MUSTANG variable is named with a new
   capsule and a proof/disproof signal.
3. A Pixel lane gets real keyboard input, and P-MUSTANG is reassigned to add or
   validate the shell loop, rootfs target decision, and persistence proof.

## Operator Actions

No pending P-MUSTANG operator action. Keep Porcelain on stock Android unless a
future board update explicitly reopens the lane.
