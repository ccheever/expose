# LLP 0153: Storage in the Trusted Base for Item 12 Sinks

**Type:** Decision
**Status:** Active
**Systems:** Kernel, Stock-KMI Qualification, Evidence, Nothing Phone
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-04
**Related:** LLP 0122, LLP 0134, LLP 0137, LLP 0138, LLP 0151

## Summary

Charlie decided on 2026-08-04 to build storage into the trusted base kernel so
that a predeclared storage-backed record can serve as the second pre-insertion
evidence sink for the item-12 stock-KMI qualification. This is a direct owner
Decision recorded by an agent as editor; the source authority is Charlie's
instruction in the retained project conversation on 2026-08-04
("build storage into the trusted base").

LLP 0137 already admits this route. It is not an amendment.

## Why

Three of the six open item-12 engineering preconditions plausibly collapse
into this one move:

1. **No N-CLEAR physical memory range proven safe** for the reserved-memory
   emergency record.
2. **Retained-memory persistence unproved** — whether an arbitrary DRAM range
   survives an SM7750 warm reset without the bootloader scribbling it. This is
   the precondition with a genuine chance of simply failing, and it is an
   empirical property of the SoC boot path that no amount of host work
   resolves.
3. **Sink independence unproved.** The standing objection is structural: pmsg
   and the reserved-memory record are *both retained DRAM*, sharing reset
   semantics and the same bootloader-non-overwrite assumption. "Two separate
   retained-DRAM regions do not by themselves prove independent failure
   domains."

A storage-backed sink is a manifestly different failure domain from retained
DRAM. It dissolves the independence objection on its merits rather than by
argument, and it removes the need to find and prove a safe physical range at
all.

## The authorizing text

LLP 0137 rules out the *current* UFS-backed path as a pre-insertion sink, but
names this exact alternative in the same breath:

> a qualifying second sink must be genuinely pre-transaction (a
> bootloader/UART or reserved-memory channel), **or storage is built into the
> trusted base and requalified**, else Tier 3 is mechanically ineligible and
> the pivot applies — `llp/0137…:549-557`

The disqualifier for `/metadata` today is circularity, not storage as such:
Nothing storage appears only after `qcom_ice.ko`, `ufshcd-crypto-qti.ko`, and
`ufs-qcom.ko` load, and those modules are inside the closure under test. LLP
0137 requires both sinks to be operational *before* the module transaction
begins and to depend on no module from that closure (`:543-546`). Compiling
UFS into the base removes the circularity; it does not weaken the rule.

## What this decision authorizes

Building the qualification kernel with UFS/storage support compiled in, and
developing a predeclared storage-backed sink-1 record against it.

**It needs no flashing.** The qualification kernel is delivered by
`fastboot boot`. Per `llp/0137…:557-559` and the checked-in capsule template,
the item-12 qualification run remains no-flash regardless of the separate
flash authority recorded in the Gate A-0 determination.

## What must still be resolved

This decision picks the direction. It does not pretend the work is free.

1. **"And requalified" is undefined here.** LLP 0137 attaches that phrase to
   the storage route without specifying what it demands. Gate A item 8's
   config-delta requalification (`llp/0137…:683-687`) is the obvious
   candidate. Settle this before building, because it sets the evidence bar.

2. **KMI risk is real and has bitten before.** Enabling configuration has
   broken stock-module symbol-version compatibility on this device: the
   fbcon/VT/DRM-fbdev case at `llp/0137…:146`. Compiling in UFS changes the
   config, so stock-module KMI compatibility must be re-proved, not assumed.
   If it breaks the display closure, this route costs more than it saves.

3. **The audit compiler forbids storage sinks today.** `FORBIDDEN_SINK_PREFIXES`
   in `tools/stock-kmi-check/stock_kmi_check.py` rejects `/metadata` and
   friends, and `ALLOWED_SINK_KINDS` admits only `pmsg` and `reserved_memory`.
   Both need widening, together with the sink-1 provisioning schema. The
   widening must encode the *reason* the old rule existed — that the sink must
   not depend on a module from the closure under test — rather than simply
   deleting the check.

4. **The reserved-memory work is not wasted.** The emergency-record driver,
   provisioning generator, canonical slot format, and fixtures stay valid. If
   the storage route fails on KMI grounds, the reserved-memory path is the
   fallback and its remaining gap is still just two numbers.

## Consequences worth naming

Building storage into the trusted base also gives a lawful on-device route to
read `super`, which is the single artifact whose absence hard-blocks the
170-module necessity audit. That is a second, independent reason to do this,
noted in `issues/20260731-device-sourced-2601281407-acquisition-probe.md`
under route B.

This decision does not retire preconditions 2 (ramoops retrieval) or 4
(recovery-reader image and transport), which remain open on their own terms.
Precondition 4 is the largest remaining build and is unaffected.

## Status

`Active` records Charlie's decision. It is not an agent accepting a proposal
on the owner's behalf. No implementation is authorized to skip the four
resolution items above.
