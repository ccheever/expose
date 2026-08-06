# N-SILVER rung-1 attended run procedure

This is the runbook for `n-silver-rung1-exact-touch-v1`: one real finger taps
the Exact counter on N-SILVER. It is written now so the attended session is
validation, not live authoring.

**Do not schedule another phone session.** The `5b754197…` image was attempted
on 2026-08-06 and returned to the bootloader before runtime handoff, with no
CDC ACM endpoint. The replacement image must be rebuilt, structurally
compared, rebound across this runbook/profile/build record, and independently
reviewed under LLP 0151. See
`docs/nothing-rung1-n-silver-build-manifest.md` and
`tools/llp0151/n-silver-rung1-exact-touch-v1/README.md`.

## Run boundary

- Attended host: the local macOS operator host used for the CDC ACM capture.
  Move/connect N-SILVER there before preflight; this transaction does not use
  SSH or split phone control across the Linux build machine and the Mac.
- Device: N-SILVER, serial `00339362A000940`, installed build `2601281407`,
  expected slot `_a`.
- Mutation: one temporary `fastboot boot`; no flash, erase, set-active, or
  installed-mode write.
- Human action: one tap on `INCREMENT`, only after the live
  `EXACTPHONE touch=waiting` marker.
- Claim: attended N-SILVER developer integration only. It is not the N-CLEAR
  credited lane, not LLP 0147 `DeveloperPixelProof`, not LLP 0151 pixel credit,
  not item-12 qualification, and not evidence of the stock SGM power sequence.
- Module mismatch: modules are from `2603231635` while the phone reports
  `2601281407`. D3 (`acm-163`) successfully loaded the same archive, so this is
  precedented. It is still a limitation. Every new insertion uses
  `finit_module(..., flags=0)`; refusal is recorded and never overridden.

## Before the owner comes to the phone

The operator must have all of the following, or the session is cancelled:

1. a clean checkout of built Expose commit
   `76229b88365e80fa2e134c667df377c4638d9fcf` and Exact commit
   `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f`, both bound in the execution
   profile; commit `f15cf164929875adad6b6fbc3294dc584b5858ae` adds only the
   historical build record and is not the built source;
2. an independently reviewed profile tuple with every placeholder filled;
3. one final `*.noncredit-diagnostic.boot.img` produced by the separate
   declared-input assembler, never by the LLP 0137 qualification builder;
4. readback proof that the image contains every runtime path and hash in the
   build manifest, including the positive `/expose-noncredit-image.json`
   marker and `ft3683g.ko` copied from `vendor_dlkm`;
5. the profile-bound boot-image SHA-256
   `5b754197b4d1b8872c7f5d035513939d61294d17c7b57fab89475105e0a4fca3`
   and byte size `100663296`;
6. `cargo test --workspace`, the stage0-check corpus, and validation of the
   exact rung-1 recipe all passing at that source commit; and
7. a tested CDC ACM capture path on the host, with no competing process holding
   `/dev/cu.usbmodem*`.

The image must set `STAGE0_CONTROL_SECONDS` to at least 420 seconds and return
to the bootloader after the bounded no-handoff payload. A shorter outer timeout
can kill a healthy transaction during serialized display-readiness waits, the
two 45-second frame holds, the 90-second attended wait, and postmortem reads.

## Create the fresh transaction

Run these commands from a clean detached checkout of the built Expose commit.
Only the two absolute evidence paths are host-local inputs; do not discover or
edit any frozen identity during the attended session.

```sh
export FASTBOOT_SERIAL=00339362A000940
export BOOT_IMAGE=/absolute/reviewed/n-silver-rung1/n-silver-rung1-exact-touch-v1-noncredit-diagnostic.noncredit-diagnostic.boot.img
export IMAGE_EVIDENCE=/absolute/reviewed/n-silver-rung1/noncredit-diagnostic-evidence.json
export EXPECTED_BOOT_SHA256=5b754197b4d1b8872c7f5d035513939d61294d17c7b57fab89475105e0a4fca3
export EXPECTED_EXPOSE_COMMIT=76229b88365e80fa2e134c667df377c4638d9fcf
export TX="n-silver-rung1-exact-touch-v1-$(date -u +%Y%m%dT%H%M%SZ)-$(openssl rand -hex 8)"
export RUN_ROOT="/Users/ccheever/expose-build/nothing-rung1/$TX"
export EXPOSE_ROOT="$(pwd -P)"
export PROFILE_FILE="$EXPOSE_ROOT/tools/llp0151/n-silver-rung1-exact-touch-v1/README.md"
export LEDGER_TOOL="$EXPOSE_ROOT/tools/llp0151/n-silver-rung1-exact-touch-v1/transaction_ledger.py"
export PAYLOAD_FILE="$EXPOSE_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung1-n-silver-exact-touch-target.rc"
export TOUCH_MODULE_LIST="$EXPOSE_ROOT/src/phase0/nothing-builtin-init/modules/expose-focaltech-touch-modules.load"

test "$(git rev-parse HEAD)" = "$EXPECTED_EXPOSE_COMMIT"
test -z "$(git status --porcelain --untracked-files=all)"
test -f "$BOOT_IMAGE"
test -f "$IMAGE_EVIDENCE"
test "$(stat -f '%z' "$BOOT_IMAGE")" = 100663296
case "$(basename "$BOOT_IMAGE")" in
  *-noncredit-diagnostic.noncredit-diagnostic.boot.img) ;;
  *) echo 'refusing image without the noncredit diagnostic filename' >&2; exit 1 ;;
esac
test "$(shasum -a 256 "$BOOT_IMAGE" | awk '{print $1}')" = "$EXPECTED_BOOT_SHA256"
python3 - "$IMAGE_EVIDENCE" "$EXPECTED_BOOT_SHA256" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as source:
    evidence = json.load(source)
assert evidence["artifact"]["sha256"] == sys.argv[2]
assert evidence["claims"]["image_class"] == "noncredit-diagnostic"
assert evidence["claims"]["llp_0137_item_12_qualified"] is False
assert evidence["claims"]["llp_0147_developer_pixel_proof"] is False
assert evidence["claims"]["llp_0151_credit"] is False
assert evidence["claims"]["module_load_force"] is False
assert evidence["build_identities"] == {
    "installed_build": "2601281407",
    "module_archive_build": "2603231635",
    "relation": "mismatch-acknowledged",
}
PY
test ! -e "$RUN_ROOT"
python3 "$LEDGER_TOOL" prepare \
  --run-root "$RUN_ROOT" \
  --transaction-id "$TX" \
  --expose-commit "$EXPECTED_EXPOSE_COMMIT" \
  --boot-image "$BOOT_IMAGE" \
  --expected-boot-sha256 "$EXPECTED_BOOT_SHA256" \
  --profile-file "$PROFILE_FILE" \
  --payload-file "$PAYLOAD_FILE" \
  --module-list-file "$TOUCH_MODULE_LIST"
```

`prepare` exclusively creates `$RUN_ROOT`, `$RUN_ROOT/acm`, and the first
fsynced record in `ledger.v1.jsonl`. It binds the profile, ledger tool, payload,
module list, Exact/Expose commits, boot image, device identity, claim ceiling,
fresh nonce, ACM label, and boot label. Any pre-existing root or hash mismatch
fails before the first device command and consumes no old evidence.

## Device preflight

The owner places N-SILVER in bootloader fastboot and leaves it connected. Run,
in order:

```sh
fastboot devices >"$RUN_ROOT/preflight-fastboot-devices.txt" 2>&1
cat "$RUN_ROOT/preflight-fastboot-devices.txt"
fastboot -s "$FASTBOOT_SERIAL" getvar product >"$RUN_ROOT/preflight-product.txt" 2>&1
cat "$RUN_ROOT/preflight-product.txt"
fastboot -s "$FASTBOOT_SERIAL" getvar current-slot >"$RUN_ROOT/preflight-slot.txt" 2>&1
cat "$RUN_ROOT/preflight-slot.txt"
fastboot -s "$FASTBOOT_SERIAL" getvar is-userspace >"$RUN_ROOT/preflight-is-userspace.txt" 2>&1
cat "$RUN_ROOT/preflight-is-userspace.txt"
fastboot -s "$FASTBOOT_SERIAL" getvar unlocked >"$RUN_ROOT/preflight-unlocked.txt" 2>&1
cat "$RUN_ROOT/preflight-unlocked.txt"
```

Required observations are exactly one listed fastboot device with the expected
serial, product `FroggerPro`, current slot `a`, `is-userspace: no`, and
`unlocked: yes`. Any mismatch is an abort before boot. Do not omit `-s`, change
slots, or continue from userspace fastbootd.

## Start evidence before boot

In terminal A, start the macOS ACM capture:

```sh
scripts/monitor-macos-usb-serial-console.sh \
  --label "$TX-acm" \
  --open-timeout 90 \
  --capture-seconds 480 \
  --first-write "" \
  --final-write "" \
  --output-dir "$RUN_ROOT/acm"
```

In terminal B, wait for `$RUN_ROOT/acm/serial-read.txt` to appear, then follow
it live:

```sh
while [ ! -f "$RUN_ROOT/acm/serial-read.txt" ]; do sleep 1; done
tail -F "$RUN_ROOT/acm/serial-read.txt"
```

In terminal C, and only after terminals A and B are ready, perform the sole boot
mutation:

```sh
fastboot -s "$FASTBOOT_SERIAL" boot "$BOOT_IMAGE" \
  >"$RUN_ROOT/fastboot-boot.txt" 2>&1
```

No other device command is part of the transaction. Let the image return to
the bootloader on success or ordinary failure.

## What the owner does

1. Connect N-SILVER to the local macOS operator host, enter bootloader
   fastboot, and then watch the phone without touching it while modules load,
   the panel comes up, or `Count: 0` is first shown.
2. The operator watches terminal B for these milestones, in order:

   ```text
   EXPOSE_NONCREDIT event=evidence_channel channel=cdc-acm result=ready runtime_handoff_required=0
   EXPOSE_NONCREDIT event=marker_result result=ok ...
   EXPOSE_NONCREDIT event=module_pass_done ... pending=0 ...
   EXPOSE_NONCREDIT event=module_list_result result=ok count=<same-declared> ... force=0 ...
   event=payload_file_chunk ... label=noncredit_image_marker ... image_class ... noncredit-diagnostic ... llp_0137_item_12_qualified ... false ...
   event=payload_noncredit_module_list_result ... result=ok count=<same-declared> errno=0 force=0 item_12_qualified=false
   event=payload_wait_path_required_done ... label=drm_panel_ready ... exists=1
   event=payload_touch_chain_done ... result=ok
   event=payload_drm_probe_done ... result=ok
   EXACTPHONE execution=stage0-noncredit image_class=noncredit-diagnostic ... llp_0137_item_12_qualified=false ... module_archive_build=2603231635 installed_build=2601281407 archive_installed_build_relation=mismatch-acknowledged module_load_force=false ...
   EXACTPHONE frame=count-0 atomic_submit=accepted ... hold_seconds=45
   EXACTPHONE touch=discovered device_name=fts_ts evdev=/dev/input/eventN
   EXACTPHONE touch=waiting ... wait_seconds=90 ...
   ```

   The first four records come from the shim-owned ACM gadget before runtime
   handoff. The runtime adopts the same bound gadget and `ttyGS0`, so the
   remaining milestones continue on the same uninterrupted host capture.

3. Only after `touch=waiting`, confirm that `Count: 0` and the `INCREMENT`
   button are visibly stable. Tap once near the center of `INCREMENT` with a
   bare finger. Do not tap elsewhere first and do not repeat the tap.
4. Say aloud whether the number visibly changed to `Count: 1`; record that
   human observation in the terminal record after the device returns.

The owner has up to 90 seconds after `touch=waiting`. Taps during the initial
45-second count-0 hold are intentionally ignored because the evdev reader has
not opened yet.

## Success

Success requires all three evidence classes to agree:

- visual: the owner saw stable `Count: 0`, made one tap after the wait marker,
  and saw `Count: 1`;
- input/Exact telemetry:

  ```text
  EXACTPHONE touch=discovered device_name=fts_ts evdev=/dev/input/eventN
  EXACTPHONE touch=waiting ...
  EXACTPHONE touch=down logical_x=... logical_y=...
  EXACTPHONE frame=count-1 atomic_submit=accepted completion=out-fence hold_seconds=45
  EXACTPHONE frame=count-1 hold=complete hold_seconds=45
  EXACTPHONE execution=stage0-noncredit result=passed
  event=payload_exact_drm_done ... result=ok timed_out=0 status=0 signal=0
  event=payload_done ... failures=0
  ```

- terminal: the phone returns to bootloader fastboot, the complete ACM capture
  is retained, and the profile-specific terminal record joins its hashes to
  the original transaction ledger.

A visible increment without the input markers, or passing markers without the
owner observation, is not a successful attended run.

After the phone has returned to bootloader, wait for terminal A's capture
command to exit and stop terminal B's `tail`. Select the outcome and exact
classification from the table below, then close the profile-specific ledger:

```sh
export RUN_OUTCOME=passed
export RUN_CLASSIFICATION=rung1-real-finger-count-1
export HUMAN_OBSERVATION=count-1-seen

python3 "$LEDGER_TOOL" close \
  --run-root "$RUN_ROOT" \
  --transaction-id "$TX" \
  --outcome "$RUN_OUTCOME" \
  --classification "$RUN_CLASSIFICATION" \
  --human-observation "$HUMAN_OBSERVATION"
```

For a negative result set `RUN_OUTCOME=failed`, use the table's lowercase
classification, and choose `count-0-only` or `not-observed`. A pre-boot abort
uses `RUN_OUTCOME=aborted`. The closer refuses a passed record without
`count-1-seen`, hashes every regular evidence file under the fresh root,
rejects symlinks, fsyncs one terminal JSON line, and never changes an LLP
lifecycle status.

## Failure discriminator

| Last trustworthy observation | Classification | Meaning / next evidence |
| --- | --- | --- |
| Shim ACM says `event=marker_result result=failed ...`, followed by `event=terminal ... reason=marker-invalid` | `noncredit-marker-invalid` | The in-artifact positive claim ceiling did not match the PID-1 shim's compiled identities. No module insertion or ordinary stage0 runtime followed. Preserve the ACM capture and reject the image. |
| Shim ACM says `event=module_result ... result=deferred failure_class=missing-supplier errno=2 retryable=1` | Continue observing | This is the only retryable class: `finit_module` could not yet resolve a supplier. It is legitimate D3-style retry, not force-loading and not yet terminal. |
| Shim ACM says `event=module_result ... result=failed failure_class=identity-refusal\|identity-or-parameter-refusal ... retryable=0` | `d3-closure-module-identity-refused` | Vermagic/signature/format or symbol-version/parameter identity was refused. The latter share an `EINVAL` syscall class, so the shim conservatively fails it immediately. Never retry it as a dependency or force-load it. |
| Shim ACM says `event=module_list_result result=failed ... reason=no-progress` | `d3-closure-missing-supplier` | A complete pass resolved no additional modules. Preserve the preceding deferred rows; the closure/list cannot reach a fixed point. |
| Shim ACM says `event=module_result ... result=failed ... retryable=0` | `d3-closure-module-refused` | The named declared module input was malformed/missing or the kernel returned a non-retryable refusal. Never force-load or skip the row. |
| No ACM device within 90 s | `evidence-channel-absent` | The host cannot observe the same boot. Do not tap. Let the bounded image return; inspect USB enumeration and image ACM configuration before any new transaction. |
| `msm_drm_ready ... exists=0`, `drm_card0_ready ... exists=0`, or `drm_panel_ready ... exists=0` | `display-prerequisite-timeout` | The D3 display chain did not materialize. `ft3683g` was not loaded, so this cannot become the confusing touch-probed-before-panel case. |
| `payload_sgm_force_module_result ... failed` | `sgm-helper-load-failed` | Panel emission precondition is absent. `errno=2` means staging/path; module-load errors plus adjacent kernel text distinguish signature/KMI/symbol refusal. Do not infer touch from a dark panel. |
| `payload_touch_chain_refused ... drm_panel_not_ready` | `ordering-guard-refused` | The payload or image violated the load-bearing order. The touch module was not inserted. |
| `payload_touch_module_result ... module=<name> result=failed errno=<n>` | `touch-module-load-failed` | The named dependency/supplier/driver failed. `ENOENT` indicates packaging; module-format/signature/symbol errors are the acknowledged build mismatch becoming real. Never force-load. The exact failing name makes the result actionable. |
| Touch chain succeeds, then `payload_drm_probe_done ... failed` | `live-drm-profile-failed` | Display resources/profile discovery failed before Exact input. This is not a touch result. Read `drm-probe-stderr` chunks in the capture. |
| Exact says it cannot enumerate `/sys/class/input` or read an `eventN/device/name` | `touch-input-inventory-failed` | The resolver could not obtain a trustworthy kernel input inventory. This is sysfs/input-class plumbing or a disappearing probe, not permission to choose a node manually. |
| Exact error says no exact `fts_ts` and lists observed `eventN=name` pairs | `touch-input-not-registered` | The module returned but no uniquely named FocalTech input device appeared. Use the observed inventory plus `FTS`/`spi8` kernel excerpts; do not guess an event number. |
| Exact reports two or more exact `fts_ts` matches | `touch-input-ambiguous` | Probe produced duplicate candidates. The resolver deliberately refuses to choose. Record both nodes and stop. |
| `touch=discovered`, but axis query/open fails | `evdev-node-or-capability-failed` | Sysfs identified the device, but `/dev/input/eventN` creation/open or required MT axes failed. This separates node plumbing/capabilities from IRQ silence. |
| `touch=waiting`, then `reason=node-silent` | `bound-node-silent` | Correct named node opened but delivered zero records. Leading suspects are IRQ/SPI/power or notifier state; the DRM-before-touch guards make initial missing-panel probe substantially less likely. Check FTS probe, firmware-upgrade, GPIO/regulator, and IRQ logs. |
| Timeout `reason=events-without-pointer-down` | `events-no-pointer-down` | The node produced traffic, but it did not form a usable contact. This points at the driver protocol/decoder boundary, not a dead IRQ. |
| Timeout `reason=pointer-down-outside-viewport` | `touch-outside-exact-viewport` | A real down decoded, but mapped outside the 320x240 composed Exact viewport. Check transform/DRM offsets and where the owner tapped. |
| `touch=down` appears, then Exact reports routing/handler/dispatch failure | `input-succeeded-exact-failed` | Hardware input and evdev decoding worked; the failure is above the input boundary. Preserve the exact error. |
| Count-0 commit fails before `touch=waiting` | `first-drm-commit-failed` | Strict DRM or panel/rail path failed; no input judgment is possible. |
| `touch=down` appears, but count-1 atomic submit/out-fence fails | `touch-succeeded-second-drm-commit-failed` | Rung-1 input routing succeeded, but the updated pixels were not proven. Do not call the visual rung complete. |
| Owner tapped before `touch=waiting` and later timeout occurs | `operator-timing-invalid` | The early tap was not observed. Do not reinterpret the timeout. Close this transaction as invalid and decide separately whether a fresh reviewed retry is allowed. |
| Payload outer timeout/signal before a terminal Exact marker | `outer-timeout-or-kill` | Usually an image built with too-short `STAGE0_CONTROL_SECONDS`, a hung child, or host/device interruption. The inner deadline kills the whole child process group; an outer kill triggers the direct child's parent-death kill before bounded reboot. This is not a touch classification. |
| `payload_done ... failures=1` after postmortem chunks | `classified-payload-failure` | Expected structure for an Exact failure: the optional line allowed diagnostics to run, but the nonzero payload result preserves failure. Use the earlier discriminator, not this aggregate alone. |

External FocalTech firmware failure is not automatically a probe failure for
this module: its asynchronous worker can fall back to embedded data. The
initial 45-second display hold also gives that worker time to finish. Still
record any upgrade failure because it can explain version or resume behavior.

## Abort conditions

Abort before `fastboot boot` for any identity/hash/profile/preflight mismatch,
dirty source root, reused evidence root, missing ACM capture, or missing
machine review. Abort the human action—do not tap—if the panel is dark or
unstable, the displayed content is not the expected Exact counter, ACM stops,
any prerequisite/module/probe failure appears, or `touch=waiting` never
appears.

During a safety emergency (unexpected heat, smoke/odor, battery swelling,
rapid reboot loop, or an unbounded hang beyond the image's reviewed timeout),
disconnect external power if safe and use the device's physical long-press
recovery. Record the time and observed state. Safety aborts outrank evidence
completeness.

Never respond to a failure by flashing, changing slots, force-loading a
module, guessing `/dev/input/eventN`, injecting an unblank event, or rerunning
inside the same transaction root. An informative first failure is the result.

<!-- @ref LLP 0157#owner-decisions — N-SILVER first; tap alone, no haptic claim. -->
<!-- @ref LLP 0151#routine-successor-transaction-binding — Fresh identities, re-attestation, bounded claim, and profile-only closure. -->
