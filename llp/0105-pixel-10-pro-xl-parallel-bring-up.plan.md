# LLP 0105: Pixel 10 Pro XL Parallel Bring-Up

**Type:** Plan
**Status:** Draft
**Systems:** Hardware, Boot, Graphics, Security, Device Support
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-12
**Revised:** 2026-04-12
**Related:** LLP 0011, LLP 0012, LLP 0016, LLP 0058, LLP 0059, LLP 0066, LLP 0087, LLP 0091, LLP 0103, LLP 0104, LLP 0106, LLP 0108

## Summary

Yes, working on the Pixel 10 Pro XL (`mustang`) in parallel is reasonable.

It is reasonable for a specific reason, not as a vague "second phone" hedge: the Pixel can keep hardware progress moving while the Nothing Phone path is temporarily blocked, and it is especially valuable for boot-chain, recovery, AVB, and security work where Pixel hardware is stronger and better documented.

It is **not** reasonable to let the Pixel silently become a second schedule-driving device. Per LLP 0058, LLP 0087, and LLP 0091, the Pixel remains a bounded non-primary research track until it clears explicit gates.

This plan defines how to use the Pixel productively without distorting the reference-phone schedule.

## Motivation

The immediate problem is practical: the Nothing Phone path is partially blocked by device-state instability, but hardware work does not need to stop entirely while that is resolved.

The Pixel is a good parallel target because it may offer:

- a cleaner boot / recovery / flashing story
- a better-documented security stack (Trusty, Titan M2, AVB custom key path)
- a useful second hardware reality check so Exposé does not accidentally assume every serious device behaves like the Nothing Phone

The Pixel is still risky in exactly the ways already called out elsewhere:

- GPU path is materially weaker than the Nothing Phone path
- modem path is much riskier
- it should not be allowed to redefine the first-phone milestone

So the correct framing is: **use the Pixel to make bounded, high-leverage progress in parallel, then decide whether it deserves promotion.**

## Known Constraints

The Pixel plan is not starting from a blank slate.

Tensor recovery is materially narrower than the Nothing Phone path described in LLP 0106:

- there is no public Qualcomm-style `9008` / Sahara / firehose / EDL equivalent the project should assume exists for Tensor rescue
- if a failed experiment still leaves the phone presenting a fastboot-capable USB target, the realistic recovery ladder is **Android Flash Tool first**, then the local `flash-all.sh` path as a more operator-heavy secondary route
- if a failed experiment takes the phone below the point where Android Flash Tool or ordinary fastboot can see it, the practical outcomes are much closer to **RMA or vendor service** than to an LLP 0106-style low-level rescue exercise

That is exactly why Phase 0 restore confidence has to be **functionally proven**, not documented.

Per LLP 0058 Step 0b and LLP 0087, the current prior is already pessimistic:

- Pixel 10 uses an **Imagination DXT-48-1536 / PowerVR** GPU path rather than the stronger Qualcomm + Turnip path used by the primary device program
- there is **not** currently a mature open Mesa Vulkan story that the project should assume is ready
- the current Gate 1 job is therefore to **confirm or overturn an existing negative prior**, not to explore an optimistic unknown as if both outcomes were equally likely

Similarly, current mainline Tensor G5 support should be assumed too immature to materially de-risk early bring-up. In practice, the stock factory image, stock partition captures, and the stock `vendor_boot` / `dtbo` path remain the source of truth unless contradictory hardware evidence later appears.

The repo also already contains a local archived Pixel factory bundle, `roms-etc/mustang-bd1a.250702.001-factory-c37e6f51.zip`. That bundle is useful as a reference artifact and local staging target, but because it is a 2025-07-era build it should be treated as **potentially stale** relative to a newly delivered device until the phone's actual build fingerprint, bootloader version, and baseband are compared against it.

## Guardrails

### 1. Keep the Pixel non-primary until it earns promotion

The Pixel starts as a research device, not device #2 in the product promise.

That means:

- no architectural concessions for Pixel-specific weakness
- no slipping Nothing Phone milestones because Pixel work grew fangs
- no pretending "we have two devices" before the Pixel clears its gates

### 2. Optimize for reversible progress first

Early Pixel work should maximize information gained per unit of brick risk.

That means:

- capture stock state before destructive changes
- prove factory-image restore and bootloader recovery early
- prefer temporary boot and probe workflows before persistent flashing where possible
- document exact restore steps before attempting ambitious experiments

### 3. Use the Pixel where it is actually strongest

The highest-leverage Pixel work is not necessarily "boot the whole OS first."

The strongest near-term leverage is:

- boot chain and slot / partition understanding
- AVB and recovery supportability
- Trusty / Titan host-side integration research
- a bounded GPU feasibility probe

Telephony, camera, and broad daily-driver work stay out of scope until the Pixel clears the earlier gates.

### 4. Yield when the primary track returns

While LLP 0106 keeps the Nothing Phone blocked, the Pixel may temporarily be the only active hardware work. That does **not** promote it to the primary program.

If the Nothing Phone regains a stable bring-up path, Pixel work should yield schedule-driving attention within **two working days**, except to:

- finish an already-running restore-proof cycle
- capture evidence from an already-running reversible probe
- close out an explicitly timeboxed Gate 1 checkpoint already in progress

After that, Pixel returns to bounded non-primary status unless it has independently cleared its gates.

## Ownership And Decision Flow

Before Phase 0 execution, name one owner for the Pixel track in the working notes, issue tracker, or session log.

That owner is responsible for:

- running or delegating Phase 0 safely
- recording the Gate 1 `Advance` / `Park` / `Drop for now` result
- propagating that result back into LLP 0058 Step 0b and LLP 0087's target-selection logic
- opening or nominating the replacement-candidate work if this track ends in `Drop for now`

If no owner is named, the track remains planning-only rather than silently becoming communal background work.

## Known Imperfections

Two parts of this plan are unavoidably imperfect and should be treated honestly:

1. **A full host-side restore proof cannot happen while the bootloader is still locked.** The locked phase can prove artifact integrity, exact factory-image contents, and the documented restore commands, but the first real `flash-all` proof must happen immediately after unlock and minimal setup because that is the earliest point the device security model allows host flashing.
2. **Observability is incomplete until a real fallback path is proven on hardware.** `adb`, `fastboot`, `pstore`, and bootloader-visible failures are useful, but they are not a substitute for a verified serial/debug-accessory path if probes start failing silently. Until that fallback is known, the plan should cap itself at transient probes and avoid persistent writes.

## Phase 0: Stock Capture and Restore Confidence

Before any meaningful bring-up work, establish a clean stock baseline and a reversible restore path.

Required artifacts:

- exact device codename / board identity (`mustang`) and stock build fingerprint / build number
- full `fastboot getvar all` capture
- partition inventory for `boot`, `init_boot`, `vendor_boot`, `vbmeta*`, `super`, `misc`, `metadata`, and recovery-relevant partitions
- stock boot images and **checksum-verified** factory image bundle
- `adb shell getprop`, relevant `dumpsys`, service inventory, and readable hardware facts

Recommended storage layout for captured artifacts:

```text
$HOME/expose-build/firmware/pixel-10-pro-xl/stock-state/<timestamp>/
$HOME/expose-build/firmware/pixel-10-pro-xl/factory-images/
$HOME/expose-build/firmware/pixel-10-pro-xl/bootloader-state/<timestamp>/
```

Phase 0 goals:

1. Confirm the exact restore path from host to fully bootable stock Android.
2. Confirm bootloader unlock behavior and what it wipes.
3. Confirm whether the documented custom AVB key path is actually exposed on this device.
4. Preserve the exact stock artifacts needed to get back to a known-good state.

Operational note:

- while the bootloader is still locked, the project can only validate the restore path **up to** artifact verification, exact command review, and bootloader-state capture
- the first full proof-of-restore cycle should happen **immediately after unlock and minimal setup**, before any custom probe boot, because that is the earliest point host flashing is actually possible
- the preferred official restore proof is **Android Flash Tool**, because it is Google's maintained Tensor/Pixel recovery path; the staged local `flash-all.sh` path remains important as the secondary automation-oriented restore path
- when the local `flash-all.sh` path is used, it should be run through a guarded wrapper that checks the staged bundle's full checksum-verification status, asserts `mustang` over `adb` / `fastboot`, records the preflight and flashing transcript, and refuses obvious bootloader / baseband mismatches

**Done when:** the project can say, honestly, "we know how to get back to stock on this Pixel, and we have already executed a full round-trip of stock capture -> unlock -> stock restore -> re-capture with no unresolved diffs." That includes:

- a checksum-verified official factory-image archive
- one locked-state stock Android bundle
- one unlocked-state stock Android baseline bundle
- locked and unlocked bootloader-state bundles
- one successful proof-of-restore cycle using Android Flash Tool or the staged `flash-all.sh` path
- one reviewable proof artifact for that restore cycle, such as an Android Flash Tool note naming the flashed build or the local `flash-all.sh` transcript bundle
- any differences between locked, unlocked, and post-restore captures are explained and recorded rather than left ambiguous
- explicit inspection of the bootloader-state bundle for `avb_custom_key` or equivalent evidence, recorded as `present`, `absent`, or `unclear`

If the stock round-trip is not repeatable, record the track as **`Blocked on restore path`** and stop before Phase 1 probes. Restore ambiguity is a blocker, not a paper cut.

## Phase 1: Boot Chain and Observability

Once restore confidence exists, the next job is to understand the boot chain well enough to run harmless probes.

Key questions:

- how are `boot`, `init_boot`, `vendor_boot`, and `vbmeta` actually used on this device?
- what survives a temporary boot versus a flashed boot image?
- what observability paths are available if the screen stays black?
- is there a practical combination of `pstore`, `ramoops`, `adb`, `fastboot`, and any serial path that gives reliable evidence?

Observability fallback rule:

- before any experiment more aggressive than a transient `fastboot boot`, identify at least one fallback evidence path beyond ordinary `adb`
- candidate paths include `pstore` / `ramoops`, bootloader-visible failure modes, and any real Pixel 10 serial/UART/debug-accessory path that can be demonstrated on hardware
- if no practical serial/debug path can yet be confirmed, record that explicitly and treat observability as imperfect rather than pretending the gap is solved
- if repeated transient probes fail silently with no evidence, the next step is observability work, not persistent flashing

The first boot experiments should be deliberately modest:

- a probe kernel that changes as little as possible
- a minimal initramfs or boot-argument probe
- a stock-derived scripted probe-image builder rather than ad hoc image surgery; until that exists, treat probe-image construction itself as an explicit subtask and keep the first probe maximally conservative
- on recent Pixels, remember that `fastboot boot` still has to satisfy the device's AVB expectations; if a probe requires flashed `vbmeta` changes such as `--disable-verity` / `--disable-verification`, that is no longer a pure transient probe and should be treated as a higher-risk step
- explicit breadcrumbs in `kmsg` / `pstore`
- no irreversible repartitioning or user-data assumptions

Minimum success bar before Phase 2:

- at least one reversible probe boot has produced a kernel-command-line change or early-init breadcrumb that is recoverable from `pstore`, `last_kmsg`, filtered `logcat`, or equivalent evidence
- that probe used **no persistent partition writes**
- the device still returns cleanly to stock afterward

Preferred order:

1. stock capture
2. factory-image checksum verification and restore-command review
3. locked bootloader-state capture
4. bootloader unlock
5. prove stock restore on the now-unlocked device
6. re-capture restored stock Android and bootloader state
7. temporary probe boot
8. only then consider flashed experiments

**Done when:** the project can boot a controlled probe, recover evidence from it, and still restore the phone cleanly.

## Phase 2: GPU Gate 1 Feasibility

This is the real decision point for whether the Pixel remains worth active graphics bring-up effort.

Per LLP 0058 and LLP 0087, the question is not "can we eventually make this work somehow?" It is:

> **Is there a credible, maintainable graphics path that justifies continued investment now?**

Timebox:

- give Phase 2 **two focused weeks** from Phase 0 completion to produce one official result: `Advance`, `Park`, or `Drop for now`
- if the timebox expires without overturning the current negative prior, record `Park` or `Drop for now` explicitly instead of letting the track remain vaguely alive

Interpretation:

- the starting assumption is that the open Pixel / PowerVR Vulkan path is **probably not good enough**
- the Gate 1 matrix exists to confirm or overturn that prior with real hardware evidence

Minimum Gate 1 matrix:

1. boot a kernel/userspace stack that reaches a controlled probe environment
2. if and only if the driver stack loads far enough to make Vulkan probing meaningful, run `vulkaninfo`
3. if and only if `vulkaninfo` works, run a simple triangle demo
4. if and only if the triangle works, run a minimal repeated present loop
5. if and only if repeated present remains stable, run a simple Skia/Vulkan sanity check
6. at the earliest failing step, record corruption, hangs, resume failures, driver-load failure, or obvious thermal instability and make the `Advance` / `Park` / `Drop for now` decision there rather than pretending later steps still need to run

Possible outcomes:

- **Advance**: the graphics path is credible enough to justify compositor-level follow-on work
- **Park**: the device is still useful for boot, AVB, or security work, but the graphics path is not currently strong enough to justify active promotion
- **Drop for now**: the graphics path is not credible and the slot should be freed for a better non-primary candidate, per LLP 0087's fallback ladder rather than left conceptually occupied forever

Rules:

- a proprietary GPU path may be used only as a tightly bounded feasibility probe, not silently adopted as the default Exposé answer
- if the GPU path is blocked, do not contort the compositor architecture around it
- if the result is `Park` or `Drop for now`, record that explicitly rather than leaving the device in roadmap limbo
- if the result is `Drop for now`, update LLP 0058 Step 0b, update LLP 0087's fallback-ladder state, and either open or nominate the replacement candidate rather than leaving the non-primary slot conceptually occupied

**Done when:** the Pixel has one official state: `Advance`, `Park`, or `Drop for now`.

## Phase 3: Security and Verified-Boot Leverage

Independent of whether the Pixel advances as a graphics target, it is likely the best device for early Exposé security integration work.

Per LLP 0012 and LLP 0066, Pixel-specific leverage includes:

- Trusty host-side transport research
- Titan M2 / StrongBox-class capability validation
- custom AVB key enrollment behavior
- truthful attestation-state inspection on a non-stock OS path
- recovery and supportability experiments that match LLP 0103 better than many OEM devices do

This work should proceed as a **parallel subsystem program**, not as proof that the Pixel is ready to become a supported Exposé phone.

The main value here is architectural, not just exploratory:

- per LLP 0058 Step 8, the Nothing Phone path needs a QTEE-backed adapter while Pixel needs Trusty
- doing the Pixel work is useful because it forces the shared keystore / TEE abstraction boundary into reality early, not because Pixel security work is extracurricular research

Recommended security-focused outcomes:

- document the minimum host-side pieces needed to reach the Pixel security stack
- verify how Exposé should report verified-boot state on unlocked and custom-key paths
- map what can be reused across devices versus what is Pixel-specific
- capture the differences between Pixel Trusty integration and Nothing/QTEE integration early so the service boundary stays honest

**Done when:** the repo has a concrete picture of what a real Pixel security adapter would need, even if the Pixel is still parked as a graphics target.

## Promotion Decision

The Pixel should be promoted only if it proves useful in the way Exposé actually needs.

### Promote to active non-primary validation track only if:

- stock capture and restore are repeatable
- boot probes are observable and recoverable
- Gate 1 graphics result is strong enough to justify continued compositor work
- the device is teaching Exposé something general rather than only consuming attention

### Keep parked if:

- boot / AVB / security work is valuable
- GPU or modem reality still blocks honest second-device claims
- the repo benefits from continued research but not from active schedule weight

### Drop for now if:

- graphics feasibility is not credible
- the phone is not providing unique leverage versus a better candidate
- keeping it around would mainly preserve emotional attachment rather than engineering value

## Immediate Checklist

Once a new Pixel is physically in hand **and enumerates reliably over USB**, the first burst of work should be:

1. Capture stock-state metadata and archive the exact factory image.
2. Verify the factory-image checksum and inspect the exact restore commands and boot-critical images.
3. Record locked bootloader state, partition shape, and AVB hints.
4. Unlock the bootloader and re-establish `adb` / `fastboot` trust.
5. Run one real host-side proof-of-restore cycle back to stock, then re-capture the restored state.
6. Decide what the observability story actually is on real hardware, including whether any serial/debug-accessory fallback exists.
7. Run a first reversible boot probe with explicit breadcrumbs.
8. Only then spend time on GPU feasibility.

This ordering matters. A fast but sloppy GPU experiment that loses the restore path is negative progress.

## Deliverables

If the plan proceeds, the expected repo artifacts are:

- a Pixel stock-findings LLP, equivalent in spirit to LLP 0122 for the Nothing Phone
- a Pixel Phase 0 guide in `docs/`
- a dedicated recovery guide at `docs/pixel-10-pro-xl-recovery.md` covering bootloader fastboot, fastbootd, Android Flash Tool, local `flash-all.sh`, and the point where recovery realistically becomes RMA/service territory
- one or more Pixel probe scripts in `scripts/`
- a guarded local restore wrapper in `scripts/` for the secondary `flash-all.sh` path
- a skeleton device-support package under `devices/tensor/pixel-10-pro-xl/`
- a recorded `Advance`, `Park`, or `Drop for now` decision linked from LLP 0058 and LLP 0087, plus replacement-candidate handoff if the result is `Drop for now`

The first LLP should come before a large pile of ad hoc scripts. The point is to document the attack plan and the decision gates clearly enough that later work has shape.

## Open Questions

1. Can the current negative prior on the open PowerVR / Imagination Vulkan path be overturned within the Gate 1 timebox?
2. Which serial/debug-accessory path, if any, is actually practical on `mustang` for black-screen probe evidence?
3. How much Pixel security work can proceed independently of Pixel graphics viability?
4. Does the custom AVB key path materially improve the first usable Exposé supportability story?
