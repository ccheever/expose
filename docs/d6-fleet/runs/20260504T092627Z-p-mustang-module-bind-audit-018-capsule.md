# 20260504T092627Z P-MUSTANG Module/Bind Audit 018 Capsule

Lane: `P-MUSTANG`
Attention: attended / read-only USB-state payload / temporary init_boot flash
Status: prepared; not executed
Classification: Porcelain-only source-backed diagnostic before next D4 change

## Purpose

Get Porcelain closer to D6 without repeating the closed role ladder or the
reviewed-negative MAX77759 force path. P-MUSTANG 017 reached host/root hubs but
no downstream hub, HID/input, or `usb_comm=true`. The stock Porcelain USB oracle
then proved that stock Android has `gcpm`, `usb`, and
`tcpm-source-psy-spmi-max77759tcpc` present in the normal cable state.

This capsule runs the shared mustang 018 evidence payload on Porcelain itself.
The payload makes no Type-C, USB-role, charger, userdata, or D6-rootfs changes.
It captures module/probe/bind state, power supplies, TCPC/MAX77759, Type-C,
USB-role, DWC3/xHCI, HID/input, bounded kmsg filters, TCPM debugfs logs,
MAX77759 regmap debugfs metadata, and supplier/deferred-probe/device-link
signals. The result should tell the next Porcelain run whether the first
missing D4 joint is module/probe bind state, TCPM `usb_comm`, DWC3/xHCI
transition, supplier deferral, DisplayPort altmode, or downstream hub
enumeration.

## Artifact

- Runner: `scripts/run-p-mustang-module-bind-audit-018.sh`
- Reviewer wrapper: `scripts/review-p-mustang-module-bind-audit-018.sh`
- Payload:
  `src/phase0/nothing-builtin-init/payload/expose-pixel-module-bind-audit-018-readonly.rc`
- P-MUSTANG `init_boot` artifact:
  `/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-supplier-refresh/init_boot.img`
- Expected `init_boot` sha256:
  `308cfe6072debbbed585b8dede0e3b1dbd2a95f8ac270d9d17a12ed4b5d6e231`
- Source boot probe image:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002/boot.img`
- Expected source boot probe sha256:
  `38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3`
- Source boot probe policy:
  `neutral_common_gki_no_force_usb_comm`; cmdline has no
  `tcpci_maxim.force_usb_comm_capable=1`.
- Expected artifact `SHA256SUMS` sha256:
  `744c337b716583d66f4ed8bc67349e36bb51d7e292ad28832c4d2324bfe4bc01`
- Stock restore `init_boot` sha256:
  `65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7`
- P-MUSTANG stock oracle:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/20260504T091104Z-p-mustang-stock-usb-oracle/summary.txt`

## Execution Gate

The default runner mode is a dry run. Phone execution requires:

```sh
EXPOSE_BUILD_ROOT=/home/ccheever/expose-build \
  ./scripts/run-p-mustang-module-bind-audit-018.sh --execute --attended-hub-ack
```

From the Mac, use the local attended launcher instead of running the remote
command by hand:

```sh
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute
```

The local launcher checks local and remote git state before `--execute`. It
blocks on stale remote HEAD (`BLOCKED_REMOTE_REF_MISMATCH`) or a dirty remote
checkout (`BLOCKED_REMOTE_DIRTY_CHECKOUT`) before starting the remote runner.
It then checks the remote board `Operator status` before it starts the remote
runner, and blocks as `BLOCKED_REMOTE_OPERATOR_UNAVAILABLE` while the board
says unavailable/asleep/no-attended-runs.

Before that command, the board must assign these resources to `P-MUSTANG`:

- `operator`
- `powered-hub-keyboard`
- `build-machine-adb-server`
- `build-machine-fastboot`
- `build-machine-usb-p-mustang`
- `pixel-destructive-write`

The board `Operator status` must also be explicit and available. The runner
blocks `--execute` when the status contains unavailable/asleep/no-attended-runs,
even if stale or mistaken P-MUSTANG claims and locks exist.

The build-machine shared lock root must also contain `lane=P-MUSTANG` owner
files for:

- `build-machine-adb-server`
- `build-machine-fastboot`
- `build-machine-usb-p-mustang`
- `pixel-destructive-write`

If the board policy treats `/metadata/aconfig` retained evidence as a global
metadata destructive write, also claim `metadata-destructive-write` before
execution. The runner itself always records that the payload writes retained
metadata evidence and temporarily flashes/restores `init_boot`.

## Operator Actions

1. Keep Porcelain on the build-machine direct cable for the serial-pinned flash
   and boot start.
2. When the Pixel display reaches the audit/hub window, move Porcelain to the
   powered hub with keyboard attached.
3. Observe whether the display changes and whether keyboard LEDs react.
4. Move Porcelain back to the build-machine cable for fastboot return or
   recovery. If automatic return fails, use the documented Power+Volume Down
   bootloader recovery used by 014/017.

## Proof And Disproof

Proof that this diagnostic reopens a Porcelain D4 path:

- retained `expose-pixel-d4-018-*.txt` evidence reaches `phase=done`;
- the P-MUSTANG reviewer sees the supplier/deferred-probe/device-link and
  DisplayPort-altmode retained files from the supplier-refresh artifact;
- reviewer returns `PASS_018_BIND_AUDIT_CLASSIFIED` or
  `PASS_018_POSITIVE_USB_DELTA_REVIEW_REQUIRED`; and
- the reviewed evidence shows a new actionable delta against P-MUSTANG 017,
  such as `gcpm`/TCPC bind present plus `usb_comm=true`, DWC3/xHCI state
  movement, downstream `1-1`/`2-1`, HID/input, or a specific missing supplier
  that can be addressed by one source-backed payload change.

Disproof:

- marker missing or not `phase=done`;
- wrong serial/product or failed stock restore;
- reviewer reports the same no-downstream/no-HID/no-`usb_comm=true` split with
  no new missing bind/debugfs signal; or
- the evidence shows only the already-closed role intent/root-hub state.

## Current Status

Prepared only. The P-MUSTANG-specific supplier refresh artifact was built on
build-machine. The runner now pairs it with the neutral common/GKI boot probe
instead of the reviewed-negative P-GREEN MAX77759 force-path boot image. The
current no-device dry-run gate passed at:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T130047Z/summary.txt
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
gate_gap_count=0
probe_boot_status=pass
probe_boot_actual_sha256=38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3
probe_boot_policy=neutral_common_gki_no_force_usb_comm
probe_boot_policy_status=pass
probe_boot_force_usb_comm_capable=no
```

The current no-device status is:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
next_p_mustang_action=wait_for_operator_then_claim_and_run_p_mustang_018
mustang_018_board_operator_status=unavailable-asleep-no-attended-runs
mustang_018_board_operator_lane=-
mustang_018_board_powered-hub-keyboard_lane=-
mustang_018_board_build-machine-adb-server_lane=-
mustang_018_board_build-machine-fastboot_lane=-
mustang_018_board_build-machine-usb-p-mustang_lane=-
mustang_018_board_pixel-destructive-write_lane=-
mustang_018_lock_build-machine-adb-server_lane=missing
mustang_018_lock_build-machine-fastboot_lane=missing
mustang_018_lock_build-machine-usb-p-mustang_lane=missing
mustang_018_lock_pixel-destructive-write_lane=missing
mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
mustang_018_attended_preflight_gap_count=17
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
```

The P-MUSTANG reviewer wrapper now pins the Porcelain supplier-refresh artifact
SHA and requires the supplier/deferred-probe/device-link/DP-altmode retained
files before a Porcelain 018 review can pass; see
`docs/d6-fleet/runs/20260504T131755Z-p-mustang-018-supplier-reviewer-gate.md`.
The P-MUSTANG watchers default to this operator-unavailable 018-ready baseline
without `--check-device`. The latest watcher updates also surface the 018
board/lock claim lanes, neutral boot policy, and attended-preflight status in
progress and final summaries; see
`docs/d6-fleet/runs/20260504T120245Z-p-mustang-watchers-018-claim-fields.md`,
`docs/d6-fleet/runs/20260504T123913Z-p-mustang-watchers-018-boot-policy.md`,
and `docs/d6-fleet/runs/20260504T130117Z-p-mustang-018-attended-preflight-status.md`.

Next P-MUSTANG action: wait until the operator is present, then request/claim
the attended resources if the board queue permits Porcelain. Before running the
launcher, verify `mustang_018_attended_preflight_status` changes to
`READY_FOR_018_ATTENDED_EXECUTE`.
