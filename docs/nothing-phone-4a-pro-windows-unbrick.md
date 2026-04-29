# Nothing Phone (4a) Pro - Windows Unbrick Steps

Operator-facing companion to [LLP 0106: Nothing Phone (4a) Pro EDL Unbrick Plan](../llp/0106-nothing-phone-4a-pro-edl-unbrick.plan.md).
Read LLP 0106 before using this document. This guide only covers the Windows-host half of that plan.

## Read this first

This is a **try-to-unbrick** procedure, not a guaranteed recipe.

For the D6 sprint, Pink/Windows is also the recovery and installed-mode
validation bench described in
[Nothing Phone (4a) Pro - Pink Windows Bench](./nothing-phone-4a-pro-pink-windows-bench.md).
That bench role is deliberately narrower than same-boot control: keep the
EDL/service-tool path warm and validate installed `boot_a` flash/restore, but
do not spend time chasing Windows ACM/HID/control endpoints unless LLP 0120's
lead lane changes.

The repo now has a staged Windows service path that has been validated in read-only mode on a healthy silver `FroggerPro` unit:

- `NothingFlashTool.exe`
- `flash.dll`
- `imageChecker.dll`
- `25111Pro_release_user_20260204_221542.ntpi`

That read-only validation is recorded in [LLP 0109](../llp/0109-nothing-phone-4a-pro-windows-read-only-validation.research.md). It means the Windows host, Qualcomm driver, staged package, and `NothingFlashTool` path are credible for `Check Status` and `ReadBack`.

It does **not** mean repair writes are automatically safe. Everything past read-only inspection remains gated by LLP 0106's flash-plan review and human approval.

If you find yourself wanting to click "Download" in QFIL with a near-match loader because you are tired of waiting, stop and re-read LLP 0106 Guardrails #1 ("No random-loader roulette"). A second bad write on a device already in `9008` can make the situation strictly worse.

## Current validated Windows path

The current repo-validated Windows path is:

1. Qualcomm `9008` driver binds the phone as `Qualcomm HS-USB QDLoader 9008`.
2. `NothingFlashTool` is launched from the same directory as the `.ntpi` and its companion DLLs.
3. `Check Status` succeeds.
4. `ReadBack` succeeds for GPT, boot-chain partitions, and boot-control metadata.

On the healthy silver unit, a successful read-only session ended with:

- `Task Complete` in the tool UI
- a disconnect from the temporary `9008` session
- the phone later returning to normal `adb`

Treat that as a valid read-only outcome, not as an automatic failure.

One important interpretation rule from LLP 0109:

- zero-filled `slot b` images in `NothingFlashTool` readbacks are not, by themselves, evidence that the device's inactive slot is corrupted

## What you need on the Windows box

- Windows 10 or 11, 64-bit, with local admin.
- A known-good USB-C data cable. Not a charge-only cable. Not a long dock cable. If in doubt, swap it.
- A USB-A or USB-C port directly on the machine. Avoid hubs for EDL work.
- Qualcomm USB drivers (see below).
- Python 3.11+ with `pip`, if you plan to run `bkerler/edl`.
- `adb` and `fastboot` from Android platform-tools, on `PATH` - only useful if the device ever leaves `9008`, but worth having staged.
- The exact identifiers from LLP 0122 pinned somewhere you can see them:
  - codename `FroggerPro`, model `A069P`
  - HWID `002d80e101cf0000`
  - PK hash prefix `3118d4be87c9eea4`
  - last known stock build `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- Any archived Nothing stock bundles already on disk (for example `FroggerPro_B4.1-260323-1635`), mapped to their build fingerprints.
- A notes file or incident log where you will paste every command, output, and error verbatim. LLP 0106 Phase 0 requires this.

## Step 1 - Confirm the phone is actually in EDL mode

1. Leave the phone powered off. Do not hold any keys yet.
2. Open **Device Manager** on Windows (`Win+X` -> Device Manager).
3. Plug the phone into the Windows machine with the known-good cable.
4. Watch Device Manager for a new entry. On a phone that is in EDL mode, you should see one of:
   - `QHSUSB_BULK` (drivers not installed yet) under "Other devices" with a yellow warning
   - `Qualcomm HS-USB QDLoader 9008` (drivers installed) under "Ports (COM & LPT)"
5. Either way, note the **VID/PID**. You want `VID_05C6&PID_9008`. You can see this by right-clicking the device -> Properties -> Details -> "Hardware Ids".

What you are checking:

- The device enumerates at all. A dead board does not enumerate.
- It enumerates as `05c6:9008`, not as some other Qualcomm or Nothing USB interface.
- It is stable in that state - it does not flap between modes or drop off every few seconds.

If you see nothing in Device Manager:

- Try a different cable.
- Try a different port (direct, not a hub).
- Try a different physical machine if you have one.
- Do **not** start pressing volume / power combos hoping to jiggle it into another state. At this point in the plan, `9008` is actually the state you want.

Record the result in your notes before doing anything else. Per LLP 0106 Phase 0, the first job is to freeze the evidence, not to fix it.

## Step 2 - Install the Qualcomm USB drivers

You need Windows to bind the device to a real COM port driver, not leave it stuck as an unknown `QHSUSB_BULK`.

Options, in order of preference:

1. **Qualcomm USB Driver for Windows** (the "QDLoader HS-USB Driver" package). This is the standard Qualcomm-signed driver and the one QPST / QFIL expect. Install it with admin rights, then re-plug the phone.
2. **Nothing's own driver bundle**, if one is shipped with a Nothing service tool you have legitimately obtained via LLP 0106 Phase 1. Prefer this over a generic Qualcomm installer if it exists, because it will match what the service tool expects.
3. **Zadig** (last resort, and only for `bkerler/edl`). Zadig can rebind the `9008` device to WinUSB / libusb, which is what `edl.py` wants on Windows. But switching the driver back and forth between Qualcomm's driver and WinUSB is error-prone. Pick one tool path and stick to it for a given attempt.

After installing, re-plug the phone and confirm in Device Manager that it now shows up as a clean `Qualcomm HS-USB QDLoader 9008` under **Ports (COM & LPT)** (for QPST/QFIL) or as a WinUSB device (for `bkerler/edl` + Zadig). Note the COM port number if you see one.

Again: record the driver you installed and the resulting Device Manager state in your notes. This is part of the Phase 0 evidence freeze.

## Step 3 - Decide which Windows tool path you will use

You have three realistic Windows tool paths. Pick one per attempt - do not run them concurrently against the same device.

### Path A: `bkerler/edl` (Python, cross-platform, works on Windows)

This is what the repo has historically used. It already failed with Sahara `0x29` against a near-match loader, so the tool is known to reach the device; the problem is the programmer asset, not the wrapper.

Setup:

1. Install Python 3.11+ from python.org. During install, check "Add Python to PATH".
2. Open an elevated PowerShell.
3. `pip install --upgrade pip`
4. `pip install edl` (or clone `https://github.com/bkerler/edl` and `pip install .` from the checkout, if you need the latest).
5. Use Zadig to bind the `QHSUSB__BULK` / `QUSB_BULK` device to WinUSB, as Zadig documents. Yes, this replaces the Qualcomm driver binding; that is expected for this path.
6. Verify with `edl.py printgpt --loader <path-to-programmer>` **only once you have a validated programmer** from LLP 0106 Phase 1. Until then, you can run `edl.py --help` to confirm the tool works, and that is it.

Do not run `edl.py` write commands (`w`, `wl`, `wf`, `e`, `reset`) on this device without a validated programmer and a Phase 3 approval.

### Path B: Qualcomm QPST / QFIL (Windows-native)

`QFIL` is Qualcomm's "Qualcomm Flash Image Loader" GUI. It is the tool most OEM service flows expect, and it is the one a Nothing service package is most likely to ship alongside.

Setup:

1. Install `QPST` (Qualcomm Product Support Tools). This bundles `QFIL`.
2. Launch `QFIL`.
3. With the phone plugged in and enumerated as `Qualcomm HS-USB QDLoader 9008`, `QFIL` should auto-detect it and list the COM port at the top.
4. **Do not load a programmer or a rawprogram file yet.** In `QFIL`, the "Select Build Type" / "Select Programmer" / "Load XML" buttons are the danger zone. You use them only after Phase 1 produces a validated, identifier-matched package for `FroggerPro` / `A069P`.
5. What you *can* do now: confirm `QFIL` sees the device and is sitting in a ready state. Screenshot it. Save the screenshot.

Path B is the most likely correct path if the LLP 0106 Phase 1 asset search returns a Nothing service package. The package will usually be structured as: one signed programmer (`.elf` or `.mbn`), a `rawprogram*.xml`, a `patch*.xml`, and a set of partition images. `QFIL` consumes exactly that shape.

### Path C: `NothingFlashTool` or equivalent OEM service tool

The current staged `NothingFlashTool` path is the preferred Windows path for this device family because it has already completed one read-only validation round on the healthy silver unit.

Setup is tool-specific. Do not guess. Use the tool's own documentation, and stage it on the Windows box in a way that matches whatever provenance you have for it. Record the exact version and origin in your notes.

Before treating the staged package as an exact-build rescue set, run the local static review:

```bash
./scripts/review-nothing-phone-service-package.sh
```

That writes a summary under:

```text
~/expose-build/firmware/nothing-4a-pro/service-package-review/<timestamp>/
```

Current local result:

- the extracted service bundle is complete enough to identify the tool path
- `NothingFlashTool.exe` clearly references `LoadBinaryByNtpi`, `25111Pro_DP_Full.melf`, `25111Pro_DP_Lite.melf`, `rawprogram*.xml`, `patch*.xml`, and `ReadBack`
- the `.ntpi` file exposes the `NTPI` plaintext header, but simple plaintext search does **not** reveal the silver unit's exact build incremental `2601281407`

Interpret that correctly:

- the package remains a strong **service-tool candidate**
- it is **not** yet an exact-build proof for the silver unit from static local inspection alone
- exact-build confirmation still requires either decrypted package internals, a Windows-side live tool capture, or some other stronger provenance channel

Before treating the staged OEM bundle as a reviewed write plan, also run:

```bash
bash ./scripts/review-nothing-phone-service-manifest-surface.sh
```

That writes a summary under:

```text
~/expose-build/firmware/nothing-4a-pro/service-manifest-surface-review/<timestamp>/
```

Current local result:

- `status=service-manifest-surface-opaque`
- `NothingFlashTool.exe` exposes manifest-variant hints, including:
  - `rawprogram0.xml` through `rawprogram5.xml`
  - `rawprogram_unsparse0.xml`
  - `rawprogram_unsparse_all.xml`
  - `rawprogram_unsparse0_no_persist.xml`
  - `rawprogram_unsparse_all_no_persist.xml`
  - `patch0.xml` through `patch5.xml`
  - `patch_all.xml`
- the same strings also confirm:
  - `LoadBinaryByNtpi`
  - `ReadBack`
  - rawprogram / patch parsing logic inside the Windows tool
- the staged package still does **not** expose:
  - readable `rawprogram*.xml` or `patch*.xml` files
  - slot-specific names for the current evidence-based first-write set
  - a host-readable archive listing of the `.ntpi` payload

Interpret that correctly:

- the staged Windows path now exposes **capability and variant hints**, not a reviewed partition write map
- the `_no_persist` rawprogram names are useful evidence that multiple manifest variants likely exist
- the repo still needs either:
  - a dynamic Windows capture of the tool's effective rawprogram / patch selection, or
  - deeper static reverse engineering of the `.ntpi` container
- until then, the first-write review remains blocked even though the current likely write scope is narrower

Before relying on prior Windows readback evidence, also review whether the dated
snapshot directories are actually staged in the reachable workspace:

```bash
./scripts/review-nothing-phone-windows-readback-set.sh
```

That writes a summary under:

```text
~/expose-build/firmware/nothing-4a-pro/windows-readback-review/<timestamp>/
```

It reviews extracted directories only. If you received the snapshot set as a ZIP,
extract it under `roms-etc/` first.

Current local result:

- the extracted `25111Pro` service package is present
- the dated `ReadBackFiles-silver-20260414`, `LogFiles-silver-20260414`, `ReadBackFiles-pink-20260413`, and `LogFiles-pink-20260413` snapshot directories are staged and locally reviewable
- the silver required slot-a readback set is present for `boot_a`, `vendor_boot_a`, `dtbo_a`, `vbmeta_a`, `vbmeta_system_a`, `vbmeta_vendor_a`, `xbl_a`, `xbl_config_a`, `misc`, `metadata_1`, `metadata_2`, `metadata_3`, `gpt_main0`, and `gpt_backup0`
- the remaining silver gap is `init_boot_a`
- the pink readback set includes `init_boot_a`

Interpret that correctly:

- the validated Windows path is still useful evidence
- the snapshot directories themselves are now staged and preserved
- the repo-side Windows evidence now independently reproduces the old LLP claim that the silver symmetric set is missing only `init_boot_a`
- the remaining exact-readback-set gap is therefore narrow and concrete, not ambiguous

## Step 4 - Do not flash yet. Read first.

This is the step operators skip and regret. It is called out explicitly in LLP 0106 Phase 2 and Phase 3.

Once - and only once - you have a programmer candidate that satisfies the Phase 1 acceptance criteria (explicitly tied to `FroggerPro` / `A069P`, consistent with HWID `002d80e101cf0000` and PK hash prefix `3118d4be87c9eea4`, obtained from a credible channel), the first thing you do with it on Windows is:

1. Load the programmer through your chosen tool path.
2. Confirm the device accepts it and transitions past Sahara into Firehose.
3. Read back device info, GPT, partition inventory, and slot / boot-control metadata **without writing anything**.
4. Capture:
   - the current GPT
   - dumps of `boot_*`, `init_boot_*`, `vendor_boot_*`, `dtbo_*`, `vbmeta*`, `misc`, `metadata` where readable
   - any device-unique partitions the vendor workflow would touch
5. Save every log and every dump into a dedicated directory on the Windows box and then copy it off the machine. Do not let the only copy of the pre-write snapshot live on the one laptop you are about to flash from.

If the programmer refuses to load (any Sahara error, any `0x29`-shaped failure, any "device not responding in Firehose"), stop. Go back to LLP 0106 Phase 1. Do **not** try another near-match loader to see if it works. That is exactly the "random-loader roulette" guardrail.

If `NothingFlashTool` shows `Task Complete`, then disconnects from `9008`, check `adb devices` before declaring failure. A healthy unit can leave EDL after a read-only pass and come back normally.

## Step 5 - Flash is gated on human approval

Even after Step 4 succeeds, Windows is not where the decision gets made.

Before any write, you must have:

- a coherent signed AVB chain (`boot` + `init_boot` + `vendor_boot` + `dtbo` + relevant `vbmeta*`) for one slot, from the exact last known build or an explicitly justified same-device same/newer set
- a written plan for which slot to target (prefer the inactive slot first)
- a written plan for how boot-control metadata will be updated so the repaired slot is actually selected for next boot (the tool's equivalent of `set_active`)
- pre-write snapshots from Step 4 saved off-device
- human approval per LLP 0106 Guardrail #10

Only then do you run the tool's write / download action. On `QFIL`, that is the "Download" button with the right programmer and XML selected. On `bkerler/edl`, that is the specific `w` / `wl` commands called out by the rescue manifest. On a Nothing service tool, that is whatever the tool's documented flash action is.

After the write completes, the recovery is not over. You still need to:

1. Confirm the phone exits pure `9008`-only behavior.
2. Confirm bootloader fastboot becomes reachable.
3. Confirm stock Android boots (or at least recovery / fastbootd).
4. Re-capture stock state and archive the exact restore package that worked, per LLP 0106 Phase 6.

## Failure modes you should expect on Windows

- **Device Manager shows nothing.** Cable, port, or driver. Try each in isolation.
- **Device Manager shows `QHSUSB_BULK` with a yellow warning.** Driver not installed. Install the Qualcomm USB driver or use Zadig, depending on tool path.
- **Device Manager shows the device, but `QFIL` or `edl.py` does not see it.** Wrong driver binding for the tool you picked. `QFIL` wants the Qualcomm COM-port driver; `bkerler/edl` on Windows wants WinUSB / libusb via Zadig. You cannot have both bound at once.
- **Sahara error `0x29`.** This is the failure mode that already bit this device. Do not retry with a different near-match loader. Go back to the asset search.
- **Any other Sahara error, or Firehose "no response".** Log it verbatim and stop. These are LLP 0106 Phase 2 "Reject" outcomes, not invitations to improvise.
- **The tool appears to flash successfully, but the phone is still stuck in `9008`.** Possible boot-control / slot-activation step was missed. Review the Phase 3 plan's `set_active` / boot-control update step. Do not immediately re-flash.
- **The tool appears to flash successfully, and the phone disappears.** Unplug, wait, replug. If it never re-enumerates at all - not in EDL, not in fastboot, not in ADB - that is a worse state than you started in. Stop and escalate per LLP 0106's out-of-scope hard-rescue branch (OEM service, JTAG/ISP, or write-off).

## When to stop

Per LLP 0106's timebox and stop-loss, this track is not allowed to silently consume the schedule. If you have spent three focused workdays on Windows without either:

- a credible validated programmer
- a concrete OEM/service artifact in hand
- an active vendor case with a near-term delivery commitment

then mark the device `Blocked on rescue assets` and stop treating the unbrick effort as critical-path work. This is a parking rule, not a verdict. Windows is not the bottleneck; asset correctness is.

## What to capture even if you make no progress

Every Windows attempt should leave behind:

- the Device Manager state (driver name, COM port, VID/PID)
- the tool path you chose (`bkerler/edl`, `QFIL`, Nothing service tool) and its exact version
- the exact programmer file attempted, if any, and its provenance
- the full verbatim tool output, including any Sahara / Firehose error codes
- a timestamped note linking the above to the LLP 0106 Phase you were in

Those notes are recovery inputs for the next attempt, whether that attempt happens on the same Windows machine, a different host, or an OEM service bench.
