# A real finger tap reaches Exact on the Nothing Phone

**Date:** 2026-08-06T21:24:51Z
**Lane:** N-SILVER (`00339362A000940`), build `2601281407`, slot `_a`
**Image:** `bootimg-exactphone-n-silver-real-touch-from-acm163-169`
**SHA-256:** `d14a2a7a5144a93139a0b281d41d6c5edff347c7f53f9243a3f39b9f5baf06eb`
**Mechanism:** temporary `fastboot boot`; no partition was written

## Result

**Rung 1 is complete.** A bare-finger tap on the physical N-SILVER display
produced a genuine Linux multitouch event from the FocalTech `fts_ts` device,
was decoded into an Expose `PointerEvent`, hit-tested by
`product/exact-adapter`, dispatched through the handler Exact issued, and
produced the receipt-gated `Count: 1` projection. Charlie observed the number
increment under his finger.

The decisive live record is:

```text
EXACTPHONE frame=count-0 atomic_submit=accepted completion=out-fence hold_seconds=45
EXACTPHONE touch=discovered device_name=fts_ts evdev=/dev/input/event1
EXACTPHONE touch=waiting evdev=/dev/input/event1 wait_seconds=90 raw_x=0..1260 raw_y=0..2800 swap_axes=false invert_x=false invert_y=false
EXACTPHONE touch=down logical_x=184.000 logical_y=72.000
EXACTPHONE frame=count-1 atomic_submit=accepted completion=out-fence hold_seconds=45
EXACTPHONE frame=count-1 hold=complete hold_seconds=45
EXACTPHONE execution=stage0-noncredit result=passed ...
EXPOSE payload event=payload_exact_drm_done label=rung1_exact_touch result=ok timed_out=0 status=0 signal=0
EXPOSE payload event=payload_done script=/expose-rc lines=60 failures=0
```

## Why this was a real pointer activation

The 2026-08-04 phone counter run synthesized a pointer at the button center.
This run did not use that fallback. The payload supplied
`EXPOSE_TOUCH_EVDEV_NAME=fts_ts`; the host resolved that exact sysfs input name
to `/dev/input/event1` and entered the real evdev branch. The synthetic branch
is reachable only when neither a device path nor device name is supplied.

The device path then ran through these fail-closed stages:

1. `product/input-evdev` consumed Linux `input_event` records, assembled
   protocol-B `ABS_MT` slots at `SYN_REPORT`, and transformed the physical
   1260x2800 coordinates into the 320x240 Exact viewport.
2. `product/exact-adapter::begin_pointer_activation` routed the resulting
   `InputEvent::Pointer`, hit-tested the live Exact-produced button rectangle,
   and created an action whose source is `Pointer`.
3. The native host required that the routed handler equal the handler Exact
   issued, dispatched that handler into Exact, required the returned projection
   to be `Count1`, bound its authenticated receipt, and only then published the
   update.
4. The strict DRM path accepted the Count:1 atomic commit and completed its
   out-fence. Orderly Exact shutdown and adapter teardown preceded the final
   `result=passed` marker.

Any handler mismatch, missing receipt, wrong projection, unchanged pixel hash,
failed DRM commit, or incomplete teardown would have made the run fail instead
of emitting the passed marker.

## Touch bring-up

The exact-build touch delta loaded without force:

```text
payload_touch_module_result ... module=touchpanel_event_notify result=loaded errno=0 force=0
payload_touch_module_result ... module=spi_msm_geni result=loaded errno=0 force=0
payload_touch_module_result ... module=ft3683g result=loaded errno=0 force=0
payload_touch_chain_done ... result=ok
```

The driver read chip ID `0x5672`, registered IRQ 227, found the DRM panel,
registered its panel notifier, and created `fts_ts` as `input1`. Its attempted
optional firmware upgrade could not find `focaltech_ts_fw_boe.bin`, but the
controller's resident firmware remained usable and the physical tap was
reported normally.

## Known-good lineage, not rung-1

This image is derived from the proven
`bootimg-exactphone-n-silver-rust-drm-sgm-force-45s-acm-163` artifact, SHA-256
`0331cc6c5fd7f63917131ab1ea5e77405152ecbb569cd15295b2b947f88477ee`.
The integration build preserved its kernel source commit
`3637f4904cf55eb3e7eccb9d747d754a4e199740`, produced an empty
`kernel-source.diff`, and preserved `/expose-init` byte-for-byte at SHA-256
`f8311a6e9005f18534cbf2f76a5eb6de2cae8f4ffb49834890bc90c4172d762a`.
Only the payload tool, Exact host, attended recipe, and exact-build touch
modules were added or replaced.

It is explicitly **not** based on the rung-1 boot image. That image's kernel
dies around 0.25 seconds at `Trying to unpack rootfs image as initramfs`, so
userspace never executes; commit `29c293c` correctly classified that as a
build regression rather than touch evidence.

## Honest diagnostic history

Artifacts 164 through 168 reached known-good userspace but stopped before
Exact because the attended recipe exposed previously unchecked phase-0
argument bounds and a module-list format mismatch. Those were integration
failures, not touch failures. The first artifact-169 attended run reached
`touch=waiting` and recorded `node-silent` only because the owner was not at
the device and no finger touched it. The second run used the same image and
succeeded immediately when attended.

## Claim boundary

This is strong developer integration evidence for LLP 0157 rung 1, but it is
still N-SILVER noncredit evidence. It is not LLP 0151 credited N-CLEAR pixels,
not LLP 0147 `DeveloperPixelProof`, and not LLP 0137 item-12 qualification.
The display closure is still the acknowledged `2603231635` archive against
installed build `2601281407`, and the SGM rail helper remains a diagnostic.
No haptic was attempted; that remains rung 1b.

## Evidence

Raw attended evidence is preserved on the Minisforum at:

```text
/home/ccheever/n-silver-real-touch/runs/20260806T212451Z/
```

The completed evidence hashes are:

```text
376d641e16a12d23291b054db547838442137a25b62baaab6956ea0907b0d3e9  acm.log
aa76707632d8e6d9b1245ffe8a747f7d289d1a9f997ecf55f3599ddc074ce667  fastboot-boot.txt
9a34503ab56413408ed7e6dce948003344431b93476ee58458ea272e1e0cee16  fastboot-vars.txt
9bfc03e02965bff8e9cdbb807899083051e1bb68adfbf549d65fae0b0d2ef8ab  preflight.txt
4d026f7923f45f45185b080e7ef0e9bf3a12f61a57202c2862fb78ec9d2174ee  timeline.txt
```

The timeline ends with `stock_adb_returned`; Silver was restored to its
unchanged stock slot after the temporary run.

Builder artifact and integration evidence are preserved at:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-exactphone-n-silver-real-touch-from-acm163-169/
```
