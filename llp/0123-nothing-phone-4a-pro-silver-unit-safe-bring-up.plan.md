# LLP 0123: Nothing Phone (4a) Pro Silver Unit Safe Bring-Up

**Type:** Plan
**Status:** Superseded
**Systems:** Hardware, Boot, Recovery, Device Support, Operations
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-13
**Revised:** 2026-04-28
**Related:** LLP 0058, LLP 0066, LLP 0103, LLP 0106, LLP 0107, LLP 0114, LLP 0122, docs/phase0-getting-started.md

## Summary

This plan records the original conservative bring-up path for the **silver
Nothing Phone (4a) Pro**. It is now superseded by the accelerated fleet posture
in LLP 0107 and the active cross-machine execution plan in LLP 0114.

The old key conclusion from LLP 0122, LLP 0106, and LLP 0107 was:

> **The silver phone is not currently allowed to take persistent-flash risk.**

That conclusion is no longer current as of 2026-04-28. The operator accepted a
higher hardware-risk posture to move faster toward running Expose-controlled
software, including replacing a bricked phone if needed. The current rule is:

> **Silver may become a second experiment lane after a fresh Linux-side baseline capture and an explicit write-scope record.**

That is not caution for caution's sake. It is a direct operational consequence of what already happened:

- the pink phone was bricked by a persistent `init_boot` experiment
- the current recovery path still depends on a partially validated Windows/EDL service-tool workflow
- Unit 2 is the only working Nothing unit currently in hand

The original conservative plan was:

1. capture far more stock and bootloader evidence than we had before
2. prove the recovery ladder as far as the current hardware state allows
3. keep all experiments transient until the rescue path is validated elsewhere

If this plan is followed well and the silver phone still later bricks, the project should at least gain a much richer record of the exact device state, exact build, exact slot state, exact boot-chain assets, and exact recovery options than it had for the pink incident.

## Supersession Snapshot

As of 2026-04-28:

- pink is the primary early-userspace experiment unit and has already proven
  persistent `init_boot_a` stock-control, build-prop breadcrumb, and minimal
  `/init` wrapper flows per LLP 0114
- silver is no longer protected as the permanent known-good reserve
- the fresh Linux-side Android and bootloader baseline capture completed under
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T100812Z/`
  and
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T100822Z-silver-linux-20260428/`
- the matching restore-set review is
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/restore-set-review/20260428T100915Z/`
  with `status=adjacent-staged-set-only`
- the first Linux-only aggressive reversible probe succeeded: a source-built
  `boot.img` with a built-in initramfs ran `/expose-init` as PID 1 via
  non-persistent `fastboot boot`, logged `EXPOSE-BUILTIN-INITRAMFS`, handed off
  to stock `/init`, and returned Android with `sys.boot_completed=1`
- the immediate follow-up replaced the shell `/expose-init` with a static native
  AArch64 binary from `src/phase0/nothing-builtin-init/expose-init.c`; it logged
  `EXPOSE-BUILTIN-NATIVE-INIT`, handed off to stock `/init`, and returned to
  installed stock Android
- the black Nothing phone should become the replacement reserve candidate once
  its first stock captures exist

The remaining content in this LLP is useful historical guidance and a checklist
source. Where it conflicts with LLP 0107 or LLP 0114, the newer documents win.

## Progress Snapshot

As of 2026-04-14, the silver-unit track has already completed several of the plan's early gates:

- **Phase 0 complete:** retail-box identity is recorded, the locked Android and bootloader captures exist, and the running build is pinned as `FroggerPro_B4.1-260128-1407`
- **Phase 1 partially complete:** a same-device stock archive and an EDL/service archive are staged on disk, but the exact-build stock bundle is still missing and the LLP 0106 rescue path is still not validated end-to-end
- **Phase 2 complete:** the silver unit has been unlocked, wiped, and re-captured in Android and bootloader-fastboot states
- **Phase 3 started successfully:** a transient stock-`boot.img` control probe returned cleanly to Android, a footer-aware exact repack control also returned cleanly, and a footer-aware cmdline-marker probe returned cleanly with a recoverable Android-visible breadcrumb

Before supersession, the plan's remaining work was no longer "establish a baseline." It was:

1. strengthen the restore story
2. keep later Unit 2 experiments transient and tightly scoped
3. continue to avoid persistent boot-chain writes until the rescue gate actually opens

Under the accelerated posture, item 3 is replaced by: persistent writes on
silver are allowed only after a fresh baseline, explicit target-slot/write-scope
record, and a named recovery route.

Most recent restore-story update:

- the exact silver-unit build `FroggerPro_B4.1-260128-1407` is still not present in the known local or public `Nothing Archive` paths
- the only publicly indexed `FroggerPro` full OTA currently confirmed is `FroggerPro_B4.1-260323-1635`
- that means the restore ladder is still operating with a same-device adjacent-build stock bundle plus a partially validated `25111Pro` service package, not with an exact-build stock set

## Motivation

The silver unit has to serve two purposes at once:

- it is the only working Nothing phone currently available for forward progress
- it is also the fleet's only non-bricked reserve, which means losing it would collapse the hardware track again

That creates an operational asymmetry:

- **read-only and transient work is valuable now**
- **persistent boot-chain writes are not worth the current risk**

The plan therefore optimizes for:

- maximum evidence capture before risk
- explicit gates instead of informal "this seems probably fine"
- stock-preserving work first
- narrow, reversible probes second
- persistent flashing only after the rescue path is materially stronger than it is today

## Lessons From The Pink Unit

The pink phone already answered several questions, and the silver plan should reuse those answers instead of rediscovering them expensively.

### 1. `boot.img` and `init_boot.img` are different control points

Per LLP 0122, a transient custom `boot.img` can change kernel and cmdline behavior, but it does **not** necessarily replace the generic ramdisk that runs `/init`.

Practical consequence:

- use transient `boot.img` probes for kernel and cmdline experiments
- do not assume a `boot.img` result tells us the same thing as an `init_boot.img` result

### 2. Persistent `init_boot` flashing is the known destructive step

The pink unit did not brick from an ordinary transient `fastboot boot` probe. It bricked after a wrapper-style `init_boot` change was flashed persistently.

Practical consequence:

- `fastboot flash init_boot_*` is out of scope for routine experimentation on Unit 2
- any future `init_boot` persistence requires a separate explicit gate

### 3. EDL recovery is real but not yet routine

LLP 0106 has moved the project from "no clue" to a plausible `NothingFlashTool` / `.ntpi` rescue path, but that path is still not yet a normal, operator-proof restore workflow.

Practical consequence:

- the existence of a promising rescue package is **not** enough to justify risky writes
- the rescue path must be treated as partial until it has been validated read-only and, ideally, proven on non-primary hardware

### 4. Observability is weaker than it first looked

The device does not give us a friendly serial-console path by default. Stock bootargs and the split boot chain mean a plausible probe can run while still being operationally blind.

Practical consequence:

- every probe needs explicit evidence goals
- "it booted something" is not enough; each step must produce reviewable artifacts

## Safety Invariants

These rules apply to the silver unit unless a later LLP revises them explicitly.

### 1. No persistent boot-chain writes during the initial silver-unit track

Specifically forbidden in this phase:

- `fastboot flash init_boot`
- `fastboot flash boot`
- `fastboot flash vendor_boot`
- `fastboot flash dtbo`
- ad hoc flashing of `vbmeta*`

Exception:

- a coherent stock restore is allowed if the phone has already degraded and the restore path has been reviewed

### 2. No experiment without a capture target

Every meaningful step must answer:

- what exact question is this step meant to answer?
- what artifact should exist afterward if it succeeds?
- what host-visible evidence should exist if it fails?

If those are unclear, the step is not ready.

### 3. One probe variable at a time

Do not combine:

- a new kernel
- a new cmdline
- a new initramfs
- a new handoff model

in the same first-pass probe unless there is a strong reason. The pink path already showed how quickly ambiguity compounds.

### 4. Preserve the stock state aggressively

Before any nontrivial experiment, the project should already have:

- retail-box identity
- locked Android stock-state capture
- locked bootloader-state capture
- unlocked stock-state capture
- unlocked bootloader-state capture
- exact staged stock boot-chain artifacts for the currently running build, or a documented same-device fallback with known limitations

### 5. If the phone degrades, stop immediately

If Unit 2 stops behaving like ordinary stock Android or ordinary bootloader fastboot:

- stop experimentation
- capture evidence first
- restore only after the evidence bundle is coherent
- do not "try one more thing" interactively

## Tooling Gaps To Close First

The biggest early tooling gap is now closed:

- `scripts/collect-nothing-phone-device-info.sh` exists
- `scripts/capture-nothing-phone-bootloader-state.sh` now exists and should be treated as part of the standard Nothing capture flow

That script matters because the project needs a repeatable fastboot-visible snapshot for:

- locked state
- unlocked state
- post-probe state
- post-restore state

Its minimum job is to capture:

1. `fastboot devices`
2. `fastboot getvar all`
3. required vars such as `product`, `serialno`, `unlocked`, `current-slot`, `slot-count`
4. partition inventory for `boot`, `init_boot`, `vendor_boot`, `dtbo`, `vbmeta*`, `super`, `metadata`, `misc`
5. any device-identifying values surfaced by fastboot or bootloader screens
6. labeled bundles such as `locked`, `unlocked`, `post-probe-fastboot`, and `restored-stock`

The remaining operational gap is no longer script existence. It is disciplined use of those capture tools before risk.

That early capture work is now complete on Unit 2 and linked from LLP 0107.

The current next implementation work in this plan is:

1. close the exact-build stock-bundle gap for `FroggerPro_B4.1-260128-1407`
2. validate the LLP 0106 read-only Windows/EDL path on the pink-unit recovery track
3. keep Unit 2 probe work transient, with one variable changed per run and evidence bundles captured before and after

## Artifact Layout

The silver-unit track should keep artifacts under the existing Nothing directories, but with stronger discipline about naming and linking.

Expected locations:

```text
$HOME/expose-build/firmware/nothing-4a-pro/stock-state/<timestamp>/
$HOME/expose-build/firmware/nothing-4a-pro/bootloader-state/<timestamp>-<label>/
$HOME/expose-build/firmware/nothing-4a-pro/probe-evidence/<timestamp>-<label>/
$HOME/expose-build/firmware/nothing-4a-pro/factory-images/
```

At minimum, LLP 0107 should link or name:

- the first locked-state stock bundle for Unit 2
- the first locked-state bootloader bundle for Unit 2
- the first unlocked-state stock bundle for Unit 2
- the first unlocked-state bootloader bundle for Unit 2
- the exact stock-image or service-package directory selected as the leading restore candidate

## Phase 0: Freeze The Stock Baseline

Before unlocking anything or modifying the phone:

1. photograph the retail box label and preserve the original image path or copy
2. boot the phone to stock Android and complete only the minimal setup needed for USB debugging
3. run `./scripts/collect-nothing-phone-device-info.sh`
4. create and run `./scripts/capture-nothing-phone-bootloader-state.sh --label locked`
5. stage the exact stock image bundle and record its path and checksums
6. confirm the silver unit's exact build fingerprint, bootloader version, slot state, and visible partition inventory

Required outputs:

- a locked-state Android bundle
- a locked-state bootloader bundle
- a written note naming the exact stock build fingerprint
- a written note naming the leading restore/rescue bundle on disk

**Done when:** the project can identify the silver unit's exact stock software state and its bootloader-visible partition layout without relying on memory or inference.

## Phase 1: Establish Restore Confidence Before Any Probe

The restore ladder for Unit 2 should be explicit before any experimental boot.

That ladder should distinguish three cases:

1. **Android still boots.**
   - collect logs and stock-state evidence first
   - then reboot to bootloader fastboot if restore is needed
2. **Bootloader fastboot still works.**
   - capture fastboot-visible state first
   - then restore a coherent stock boot chain rather than improvising one-partition fixes
3. **Only EDL / `9008` remains.**
   - stop ad hoc recovery entirely
   - use the LLP 0106 workflow and the staged `NothingFlashTool` path

Before probing Unit 2, the project should answer:

1. Which exact stock bundle best matches the silver unit's running build?
2. Which host and tool would be used for a fastboot-visible stock restore?
3. Which host and tool would be used if the phone fell to EDL?
4. Are those assets actually on disk now, with paths recorded?

Practical requirement:

- the `NothingFlashTool` / `.ntpi` package discovered in LLP 0106 should be considered a **candidate rescue asset**, not blanket permission for risky writes

Preferred additional work in this phase:

- perform the LLP 0106 read-only Windows-tool validation steps on the pink-unit recovery track, because rescue confidence proven there materially improves the safety case for every later Nothing experiment

**Done when:** the silver track has a written, asset-backed recovery ladder and does not depend on vague memory like "I think we had some unbrick package somewhere."

## Phase 2: Unlock, Then Re-Capture Stock

Once Phase 0 and Phase 1 are complete:

1. unlock the silver unit bootloader
2. complete only the minimal post-wipe setup needed to restore `adb`
3. re-run `./scripts/collect-nothing-phone-device-info.sh`
4. run `./scripts/capture-nothing-phone-bootloader-state.sh --label unlocked`
5. update LLP 0107 with the live build and capture-bundle paths

This phase exists because the locked and unlocked states are materially different and both are useful later:

- the locked state tells us what shipped
- the unlocked state tells us what the probe baseline actually is

If the project later has to reason about AVB, slot metadata, or restore mismatches, this comparison will matter.

**Done when:** the project has both locked and unlocked capture bundles for Unit 2 and can explain the differences between them.

## Phase 3: Transient Probes Only

Once the stock baseline and capture ladder exist, the silver unit can take **transient** risk.

Allowed class of experiments:

- `fastboot boot` with a stock-derived control image
- cmdline-only probes
- stock-kernel probes that keep the vendor boot chain in place
- other reversible boot-time tests that do not write persistent partitions

Preferred ordering:

1. a control probe that should return cleanly to stock Android
2. a single cmdline or breadcrumb probe whose success can be checked through logcat, `pstore`, or another host-visible artifact
3. only after that, a more ambitious transient probe

Required discipline for every transient probe:

- capture a pre-probe bootloader-state bundle
- save the exact input images and command lines used
- save the host transcript
- capture a post-probe stock-state or post-probe bootloader-state bundle depending on the result
- update the working note with whether the phone returned to Android, bootloader, fastbootd, or neither

The first success bar is modest:

- one transient probe that changes something intentionally
- one artifact proving what changed
- a clean return to stock afterward

That is enough progress. More aggressive persistence is not required to learn useful things.

Progress note:

- the first three reversible `boot.img` steps are now complete:
  - transient stock-`boot.img` control
  - footer-aware exact repack control
  - footer-aware cmdline-marker probe with a recovered breadcrumb in Android-visible logs
- the next transient step should therefore change only one thing beyond the proven cmdline breadcrumb path, not jump to any `init_boot` persistence

## Phase 4: Persistence Gate

This gate is **closed by default** for Unit 2.

No persistent boot-chain write should happen on the silver unit until all of the following are true:

1. the LLP 0106 rescue path has been validated read-only and is materially stronger than it is today
2. ideally, that rescue path has been exercised successfully on other hardware before Unit 2 is exposed to the same risk
3. the exact stock boot-chain restore set for Unit 2 is staged and reviewed
4. the dangerous operation is wrapped in a deliberate, reviewable workflow rather than an ad hoc shell command
5. a human explicitly reviews the intended write set and slot target
6. Unit 3 has arrived or the fleet otherwise has a working redundancy story

Until those conditions hold, `fastboot flash init_boot_*` remains disallowed.

## Failure-Handling Rule

If Unit 2 starts showing any of the following:

- unexpected boot loops
- failure to reach Android after a transient probe
- failure to reach ordinary bootloader fastboot
- black-screen behavior
- host-visible Qualcomm `9008`

then the next steps are:

1. stop experimenting
2. capture the exact host-visible state and transcripts
3. update LLP 0107 with the unit status
4. open or extend the incident LLP as needed
5. use the pre-written recovery ladder instead of improvising

The project should treat the first anomalous state transition as evidence to preserve, not as a prompt to click around.

## Recording Requirements

This plan is only useful if the work remains legible afterward.

### Update LLP 0107 for per-unit facts

Add or maintain:

- live capture bundle paths
- build fingerprint
- bootloader version
- HWID / PK hash if captured for Unit 2
- current risk tier and operational status

### Update LLP 0122 only for device-family findings

Record there only things that are broadly true for `FroggerPro`, such as:

- boot-chain behavior that appears device-family-wide
- panel / touch / partition facts
- probe results that are not unit-specific

Do not turn LLP 0122 into a second inventory doc.

### Open a new incident doc if the silver unit ever misbehaves materially

If Unit 2 develops its own failure sequence, do not bury that in chat history. Give it an Issue or Plan LLP that captures:

- exact commands
- exact images
- exact observed transitions
- exact recovery attempts

## Recommended Immediate Next Steps

In order:

1. implement `scripts/capture-nothing-phone-bootloader-state.sh`
2. boot the silver phone stock and collect the locked-state Android bundle
3. collect the locked-state bootloader bundle
4. stage and identify the leading exact-build stock bundle and the current EDL rescue candidate
5. unlock only after those captures exist
6. re-capture the unlocked stock baseline
7. stop there and review before any transient probe

That stopping point is intentional. The project does not need to rush from "new phone arrived" to "custom boot image" in one session.

## Open Questions

1. Which exact stock image bundle matches the silver unit's live build fingerprint?
2. Will fastboot expose HWID / PK-family clues on a healthy silver unit, or will those remain EDL-only facts?
3. Historical: what is the smallest useful transient probe after unlock? Answered by LLP 0114: ordinary `boot.img` ramdisks were ignored, but a source-kernel built-in initramfs successfully ran both shell and native `/expose-init` non-persistently on silver.
4. Can the `NothingFlashTool` candidate package from LLP 0106 be validated read-only on the pink-unit recovery path before Unit 2 ever takes persistent risk?
5. Should the repo grow a guarded Nothing restore wrapper analogous to the Pixel wrapper before any silver-unit experiments advance beyond pure transient boots?
