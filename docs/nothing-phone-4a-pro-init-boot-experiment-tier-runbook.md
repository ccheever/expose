# Nothing Phone (4a) Pro Experiment-Tier `init_boot` Probe Runbook

Operator-facing companion to the dry-run gate in
[`scripts/preflight-nothing-phone-init-boot-write.sh`](../scripts/preflight-nothing-phone-init-boot-write.sh).
Read [LLP 0099](../llp/0099-nothing-phone-4a-pro-initial-stock-findings.research.md),
[LLP 0106](../llp/0106-nothing-phone-4a-pro-edl-unbrick.plan.md),
[LLP 0107](../llp/0107-nothing-phone-4a-pro-device-fleet.issue.md), and
[LLP 0111](../llp/0111-nothing-phone-phase0-script-and-artifact-audit.research.md) first.

This runbook is for a future experiment-tier device only.
It is **not** permission to write `init_boot` on the silver reserve unit.

## Step 1 - Prepare a host-local manifest

Copy the committed example manifest to a host-local path on the Linux build machine:

```bash
cp docs/nothing-phone-4a-pro-init-boot-experiment-tier-manifest.example.env \
  ~/nothing-phone-init-boot-experiment-tier.env
```

Edit the copy. The manifest is the explicit write plan and rescue story for the run.
The committed example stays fail-closed on purpose.

## Step 2 - Fill the required fields

Before filling the manifest, review the staged stock set on the Linux host:

```bash
ANDROID_SERIAL=<nothing-phone-serial> \
./scripts/review-nothing-phone-stock-restore-set.sh
```

That writes a summary under:

```text
~/expose-build/firmware/nothing-4a-pro/restore-set-review/<timestamp>/
```

Use that summary to decide whether you actually have an exact staged stock set or only an adjacent one.
Do not mark `STOCK_RESTORE_SET_REVIEWED=yes` from memory.

Review and update these fields before you run the preflight:

- `ANDROID_SERIAL`
- `EXPECTED_LIVE_BUILD_FINGERPRINT`
- `TARGET_SLOT`
- `TARGET_PARTITION`
- `WRITE_ACTION`
- `PROBE_IMAGE`
- `PROBE_SUMMARY_FILE`
- `STOCK_INIT_BOOT_IMAGE`
- `STOCK_ARCHIVE_ZIP`
- `SERVICE_ARCHIVE`
- `RESCUE_RUNBOOK`
- `RESCUE_VALIDATION_RECORD`
- `RESCUE_VALIDATION_STATUS`
- `RESCUE_RESTORE_TARGET_BUILD`
- `RESCUE_STAGED_STOCK_FINGERPRINT`
- `DEVICE_RISK_TIER`
- `RESCUE_PATH_EXERCISED_ON_OTHER_HARDWARE`
- `REDUNDANCY_READY`
- `STOCK_RESTORE_SET_REVIEWED`
- `WRITE_PLAN_REVIEWED`

The important discipline here is that the manifest must name:

- the exact connected device you think you are targeting
- the exact slot and `init_boot_<slot>` partition you intend to write
- the exact probe image path that would be written
- the exact staged stock and service assets you are counting on for restore
- the exact repo documents that justify the rescue path

## Step 3 - Run the dry-run gate

```bash
./scripts/preflight-nothing-phone-init-boot-write.sh \
  --manifest ~/nothing-phone-init-boot-experiment-tier.env
```

The script never reboots or writes anything. It writes a summary under:

```text
~/expose-build/firmware/nothing-4a-pro/init-boot-write-preflight/<timestamp>/
```

## Step 4 - Interpret the result

`status=blocked` is the expected result unless all of these are true:

- the connected serial is not one of the known reserve serials
- the write plan names a coherent `TARGET_SLOT`, `TARGET_PARTITION`, and `WRITE_ACTION`
- the probe image, stock archive, stock `init_boot`, and Nothing service archive all exist locally
- the rescue runbook and validation record are present in the repo checkout
- the live phone identity matches the manifest
- the staged stock footer and the reviewed rescue manifest agree
- the operator assertions for experiment-tier hardware, rescue rehearsal, redundancy, restore-set review, and write-plan review are all explicitly set

`status=ready` still does **not** authorize a write by itself.
It only means the dry-run inputs are coherent enough for a separate human approval step.

## Current reference result

The manifest-driven dry run on April 15, 2026 against the connected silver reserve unit wrote:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-write-preflight/20260415T033319Z/summary.txt
```

That run set the manifest fields, write-plan fields, rescue references, and operator assertions coherently.
It still returned `status=blocked`, which is the correct outcome, because:

- the connected serial was the known-good reserve unit `00339362A000940`
- the staged stock `init_boot` footer fingerprint `.../2603231635` still did not match the live bootimage fingerprint `.../2601281407`

The preceding restore-set review on the same host should also show:

- one coherent staged boot chain for `FroggerPro_B4.1-260323-1635`
- no exact staged source archive or unpacked archive directory matching live incremental `2601281407`

## Current reserve-device rule

If the connected serial is the silver reserve unit `00339362A000940`, the preflight must stay blocked.
If it ever returns `ready` for that device before the fleet and rescue facts change, treat that as a gate bug.
