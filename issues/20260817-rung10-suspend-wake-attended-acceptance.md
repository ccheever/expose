# Rung 10 suspend/wake — recover N-SILVER and complete attended acceptance

**Opened:** 2026-08-17
**Systems:** Power, DRM, Input, Haptics, Device Support
**Related:** LLP 0157 §10, LLP 0126
**Severity:** blocks rung-10 completion, but candidate 328 removed the week-long `-EBUSY` blocker: `mode=none` reaches controller LPM unattended and the phone now truly enters suspend-to-idle. The sole remaining blocker is that rtc0 does not wake `freeze` (s2idle); next candidate uses deep suspend (`mem`). N-SILVER recovered to exact stock; attended acceptance still remains

## Current boundary

Candidate 317 is built, independently inspected, and completed its
software-only run on N-SILVER at
`/home/ccheever/n-silver-rung10-display-kernel-reactivate-317/runs/20260819T150146Z`:

- image: `/home/ccheever/n-silver-rung10-display-kernel-reactivate-317/boot.img`
- runner: `/home/ccheever/n-silver-rung10-display-kernel-reactivate-317/run.sh`
- image SHA-256: `c82b4568bd3ac15887da99c90255856a35754bc6735fcf2284d55484929c9735`
- runner SHA-256: `f5284df0d353bf765af9990af8a1ded5eadec5b48c179878e9c4cbe53ef7ce76`
- replacement kernel SHA-256: `809345e6e69b82cebd6eafe6a0246146aafbe3b3d4e620f3c9edd2242e5c5d3b`
- unstripped static host SHA-256: `a4db82ddd20148676fc4501b77daf0ead26c1976dcda45190f2f6af5f3b1344d`
- stripped static host SHA-256: `e7c7f2499de25a9e9acdc18ae19b2c6d82ddb6fa31a85a0a700cc0bec937c904`
- integrated PID 1 SHA-256: `93252886f60cd6d7252be81af25cbbcb3359a76e109b8195b7b54623aafe8594`
- fixed phone serial: `00339362A000940`
- fixed Minisforum USB path: `usb:3-2`

Candidate 315 supplied the decisive discriminator. PID 1's bounded kernel-log
replay retained `kernel_reactivate=armed`, `submit_begin`, and
`submit_done ... result=0`, proving that the five-second `system_highpri_wq`
worker observed the inactive CRTC and the downstream driver accepted its
minimal nonblocking `ACTIVE=1` submit. The resident Exact host nevertheless
remained trapped in the original blocking connector DPMS-off ioctl until the
600-second lifecycle watchdog killed it. It could not poll the accepted status,
reopen touch, or prove unchanged state, so the run is a classified failure and
earns no rung credit. Evidence is
`/home/ccheever/n-silver-rung10-display-kernel-reactivate-315/runs/20260819T071221Z`.

Candidate 316 changed only ownership of that proven blocking call. The
resident Exact state owner duplicates the same attested DRM file, pre-readies a
sacrificial OS thread, arms the unchanged kernel worker for 5250 ms, and then
dispatches the thread into connector DPMS `3`. The 250 ms dispatch guard keeps
the requested visible interval at about five seconds. The resident owner never
enters the blocking ioctl; it remains scheduled to poll the kernel-owned status
for up to nine seconds, reopen `fts_ts`, and prove the same Count: 0 state. The
sacrificial thread is bounded by the lifetime of the host process and owns no
Exact state.

Its software-only run at
`/home/ccheever/n-silver-rung10-display-kernel-reactivate-316/runs/20260819T134820Z`
passed the exact-stock preflight and reached sacrificial-thread readiness,
kernel arm, and DPMS-off begin. The kernel replay again proved arm,
submit-begin, and submit-done/result-0, but the host emitted no later checkpoint
before PID 1's 600-second watchdog killed it. The acknowledged stage-0 reboot
did not restore stock by `20260819T140500Z`. Candidate 316 is therefore a
classified failure with no rung credit. Because ACM is intentionally disabled
at the display-off boundary and the payload interpreter was killed before its
later file-read commands, that run cannot distinguish a blocked dispatch from
a blocked status read or later host step.

Candidate 317 preserved the exact candidate-316 kernel and host transaction.
It changed only PID 1: after killing a timed-out payload, PID 1 scans at most
131072 bytes from the host's fixed regular output file and replays at most 32
selected `EXACTPHONE suspend=`, `wake=`, interactive-ready, and pass lines
before the existing bounded kernel-log replay. This independently retains the
resident owner's final checkpoint even when neither the host nor payload
interpreter returns. The run replayed 15 selected records and proved the full
software transaction: DPMS dispatch returned to the resident owner; kernel
status was accepted; the five-second retained-route interval completed; display
reactivation was released; touch reopened; exact Count: 0 state was restored;
and the host reached `session=interactive-ready` and
`execution=stage0-noncredit result=passed`. The kernel replay independently
retained arm, submit-begin, and submit-done/result-0. This is the first complete
rung-10 software cycle. It does not award attended credit by itself.

The diagnostic remains in built-in generic DRM core, not the disabled GKI
`CONFIG_DRM_MSM` sources. Candidates 315–317 have byte-identical kernel
source diffs (`8b68ddb1...`), complete `Module.symvers` (`5139c877...`), and
downstream stock `msm_drm.ko`
(`b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`).
The diff touches only `drivers/gpu/drm/drm_debugfs.c`, reverse-applies cleanly,
and the 317 kernel build has no warning/error diagnostic. Both integrated
binaries are static AArch64 ELFs without `PT_INTERP`. Linux backend tests pass
18/18, including a pipe-controlled sacrificial-thread boundary test; integrated
Exact-host tests pass 24/24; image construction and AVB verification pass.

The owner's `20260819T150103Z` recovery restored exact N-SILVER stock and five
consecutive guarded samples released candidate 317 at `20260819T150146Z`.
PID 1 acknowledged the post-run reboot at `20260819T151215Z`, but `usb:3-2`
remained electrically absent through the first follow-up probes while PINK and
CLEAR remained exact on their own pinned ports. The persisted software evidence
is safe; exact stock postflight still must be established before the attended
run.

The runner's guarded `--wait-for-stable-stock-software-only` mode checked
the low-level port, serial, ADB state, physical devpath, product, build,
fingerprint, slot, and completed-boot property, resetting its counter on any
mismatch. Only five consecutive ten-second samples release the hash-pinned
software-only path. Its transcript is
`/home/ccheever/n-silver-rung10-display-kernel-reactivate-317/watcher.log`;
the same process now waits for exact stock return and postflight.

## Why another run is required

Image 288 proved that the display-disable out-fence cannot complete once the
CRTC stops vblank. Image 289's blocking disable completed and reached the full
five-second off interval, but its unhinted fresh wake modeset blocked until the
stage-0 watchdog killed the host. That run is a classified failure, not rung
credit. Its evidence is
`/home/ccheever/n-silver-rung10-suspend-wake-289/runs/20260818T030433Z`.

Image 290 added Qualcomm's stock `DisplayEarlyWakeUp` ioctl. Its software-only
run accepted that ioctl and reached the fresh Count: 0 atomic submit, which
again blocked until the 600-second watchdog killed the host. Its review records
`suspend_wake_software_cycle=no`; evidence is
`/home/ccheever/n-silver-rung10-suspend-wake-290/runs/20260818T045830Z`.
Images 288–290 therefore reject the manual inactive-route KMS strategy.

Images 291–294 then tested real suspend-to-idle. Image 291 reached Linux device
PM but `/sys/power/state=freeze` returned `EBUSY`; image 292 confirmed that a
blocking `wakeup_count` read is unusable in this stage-0 control model. Image
293 disabled the parent USB wake source and isolated the actual PM failure:
`dwc3_core_prepare` returned `-16` because the cable-attached controller
remained in peripheral mode. Image 294 additionally unbound the configfs USB
gadget, but the same `peripheral mode still active` failure remained. The
software reviews for 292–294 record `suspend_wake_software_cycle=no`; 293 and
294 returned exact stock automatically. Their evidence is:

- `/home/ccheever/n-silver-rung10-system-freeze-291/runs/20260818T054105Z`
- `/home/ccheever/n-silver-rung10-system-freeze-retry-292/runs/20260818T055306Z`
- `/home/ccheever/n-silver-rung10-system-freeze-usb-quiesce-293/runs/20260818T061211Z`
- `/home/ccheever/n-silver-rung10-system-freeze-usb-gadget-quiesce-294/runs/20260818T063441Z`

Image 295 pivoted to the state-preserving DPMS transaction. It proved haptic
idle, touch-reader close, a completed blocking DPMS-off commit, preserved KMS
route, and the full five-second interval. Qualcomm's optional
`DisplayEarlyWakeUp` hint then blocked until the 600-second stage-0 watchdog;
its accepted marker appeared only at that boundary, before DPMS-on could run.
Evidence is
`/home/ccheever/n-silver-rung10-display-dpms-preserved-route-295/runs/20260818T065323Z`.
Image 296 removed exactly that unnecessary hint and proved the blocking legacy
DPMS-on commit itself hangs. Its last wake marker was
`wake=display-dpms-on-begin`; the 600-second watchdog killed the temporary host
and acknowledged reboot, but exact stock ADB did not return. Evidence is
`/home/ccheever/n-silver-rung10-display-dpms-preserved-route-296/runs/20260818T072454Z`.

Image 297 kept the route preserved and changed only wake submission semantics:
one `NONBLOCK|ALLOW_MODESET` atomic request set the already-attested CRTC's
`ACTIVE` property to `1`. That request returned accepted, establishing that the
minimal retained-route reactivation itself does not block. The next evidence
write stalled until the watchdog boundary, after which the redundant full
Count: 0 atomic submit reproduced images 289/290's blocking wake failure. The
run is classified `suspend_wake_software_cycle=no`; evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-nonblocking-297/runs/20260818T080728Z`.

Image 298 bounded direct ACM writes but was not executed: image 297's delayed
markers isolated the second full-frame submit as the remaining display bug
before staging completed. Image 299 therefore preserves 297's accepted
`ACTIVE=1` request, makes direct evidence writes bounded and nonblocking, and
replaces the redundant submit with two current-vblank samples. A positive,
bounded sequence delta would have proved that the retained CRTC was scanning
out again. Its software-only run instead showed that the first legacy
`WAIT_VBLANK` query blocked until the 600-second watchdog, after the minimal
reactivation was accepted. Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-vblank-proof-299/runs/20260818T141617Z`.

Image 300 adds the standard CRTC `OUT_FENCE_PTR` to that same minimal
`ACTIVE=1` request and polls the returned fence for three seconds. It performs
no second KMS submit and no separate vblank ioctl. Its run proved that the
submit returned an issued fence, then wrote the bounded fence-wait marker to
the child output file. The direct ACM copy of that marker nevertheless blocked
before the three-second poll began; the 600-second watchdog replayed the file
marker, killed the host, and acknowledged reboot. Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-out-fence-300/runs/20260818T144647Z`.

Image 301 kept the exact same display transaction and removed only that
post-submit transport dependency. Its run reached
`wake=display-reactivate-begin` but never recorded acceptance: the nominally
nonblocking `DRM_IOCTL_MODE_ATOMIC` itself slept inside the kernel until the
600-second watchdog killed the host. This timing-dependent result supersedes
image 297's one returned submit and proves that a userspace wait after the
ioctl cannot bound this device path. Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-out-fence-301/runs/20260818T150706Z`.

Image 302 isolated exactly that one-property wake ioctl in the short-lived
helper described above, but still attempted one direct ACM marker after the
completed five-second off interval and before calling the helper. That marker
blocked; the watchdog replayed only `wake=display-reactivate-begin`, proving
that the helper never ran. Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-302/runs/20260818T153655Z`.

Image 303 moved the file-only boundary before that wake-begin marker. Its run
completed DPMS-off, but the owner observed that the panel remained black and
the watchdog replay contained no post-interval marker at all. The host never
returned from the five-second `thread::sleep`; it therefore never reached the
wake helper. Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-303/runs/20260818T195625Z`.

Image 304 replaced only that kernel sleep with an absolute monotonic busy-wait.
Its run again recorded nothing after completed DPMS-off before the watchdog:
the submitting task stopped progressing before it could reach the wake helper.
Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-304/runs/20260818T201927Z`.

Image 305 pre-armed the independent raw-cloned helper before DPMS-off and sent
its trigger as the first operation after the completed disable. At the
600-second boundary, the watchdog replayed
`suspend=display-quiesced` but no helper-result or post-interval marker. The
owner saw Count: 0 for only about 50 ms followed by a persistently black panel;
that is not accepted wake restoration. Evidence is
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-305/runs/20260818T211526Z`.

Image 306 moves the helper trigger to immediately before the DPMS submit, after
disabling direct ACM transport. The helper can therefore start its interval
without depending on the disabling ioctl's return or any post-off userspace
operation. It was built but not executed because it did not prove the raw child
had actually been scheduled before the parent entered DPMS.

Image 307 adds a dedicated child-to-parent readiness pipe. The parent does not
enter DPMS-off until the child has sampled the monotonic start time and
acknowledged that it is running the five-second deadline. The later attended
observation remains the authority for unchanged visible pixels and absence of
a different-state flash. Its software-only run at
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-307/runs/20260818T213946Z`
reached `suspend=display-dpms-off-begin` but never retained the readiness marker
or a later wake result before the 600-second watchdog. It therefore failed
before proving that the parent could resume from the readiness handoff. The
watchdog reboot eventually returned exact stock Android automatically at
`20260818T215418Z`; ten further serial-pinned probes were clean.

Image 308 replaces the child's post-readiness busy loop with an absolute
`CLOCK_MONOTONIC` kernel sleep and bounds the parent's readiness wait to three
seconds. This both yields the inherited execution class back to the parent and
fails with a classified timeout instead of consuming the lifecycle watchdog if
the child cannot acknowledge. Its software-only run at
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-308/runs/20260818T220947Z`
produced the same boundary as image 307: `helper-prepared` and the pre-submit
marker, but no child readiness or later wake result before the 600-second
watchdog. The sleep therefore was never proven to start, narrowing the next
candidate to the raw child's pre-ACK operations. The watchdog reboot did not
return ADB through the runner's complete window, fifteen rapid probes, or five
further ten-second probes; all also found fastboot and low-level `usb:3-2`
absent. Native integration passes 24/24 and the local DRM adapter suite passes
17/17.

Image 309 removes libc/vDSO wrappers from every raw-child operation before and
after readiness: descriptor close, trigger read, monotonic sampling, readiness
write, absolute sleep, DRM ioctl, and result write all use direct syscalls.
This specifically tests whether candidate 307/308 inherited a locked or
otherwise unusable libc runtime state after raw clone. Native integration
passes 24/24, the local DRM adapter suite passes 17/17, and the static AArch64
image was hash-verified on the Minisforum. Its software-only run at
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-309/runs/20260819T014939Z`
again reached `helper-prepared` and `display-dpms-off-begin`, but recorded no
readiness, DPMS completion, or wake result before the 600-second watchdog. The
full return window and repeated rapid/delayed probes found no stock ADB,
fastboot, or low-level `usb:3-2`; the owner physically restored exact stock and
five follow-up probes passed.

Image 310 replaced the raw-cloned child with a fresh `posix_spawn` plus exec
process. Its run at
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-310/runs/20260819T051234Z`
proved the new startup acknowledgment on the real phone before the pre-DPMS
marker. It still recorded no parent-side trigger marker or later display result
before the 600-second watchdog. This disproves failure to create or initialize
the helper and isolates the remaining unproven sequence to the trigger handoff,
the marker immediately after it, and DPMS submission. The reboot did not return
through the runner window, fifteen rapid probes, or five ten-second probes; all
found ADB, fastboot, and low-level `usb:3-2` absent.

Image 311 removed the marker from between trigger acknowledgment and DPMS-off.
After that boundary, all marker output bypasses both ACM and Rust's stdout mutex
with direct append writes to stage0's already-open regular evidence file. Its
static host SHA-256 is
`3f714d36f5aa79c06fa372f4fdd1c2c761f204189a0fc181f2d9040e029c27f4`;
native integration passes 24/24, the local DRM adapter suite passes 17/17, and
the image was hash-verified and staged. Its software-only run at
`/home/ccheever/n-silver-rung10-display-crtc-reactivate-isolated-311/runs/20260819T053943Z`
proved exact stock preflight, Count: 0, helper startup, and entry into DPMS-off,
but retained no trigger, DPMS completion, or wake result before the 600-second
watchdog. The acknowledged reboot did not return stock ADB through the full
runner window. This rules out the parent-side marker and Rust stdout lock as
the 310 boundary; another candidate must distinguish or replace the overlapping
DPMS-off and wake submissions.

Image 312 was rejected before staging or execution. It moved the delayed wake
submit into a kernel worker, but patched `drivers/gpu/drm/msm/*` in the GKI
tree. The pinned config has `CONFIG_DRM_MSM` unset because the real display
driver is the downstream prebuilt `msm_drm.ko`; inspection found none of the
new symbols or strings in `vmlinux`. Its boot image SHA-256 was
`cf8946aa6daf5d2905f9e021536307c53185c8677f01a4297f539731d2145b31f`.

Image 313 corrected that integration boundary by putting the private diagnostic
file and worker in built-in generic DRM core. It compiled cleanly, its source
diff touched only `drivers/gpu/drm/drm_debugfs.c`, and the symbols and kernel
markers were present in the packed Image. Pre-stage host review then rejected
it: the status loop allowed only three seconds although the worker was
intentionally delayed five seconds, so a prompt DPMS-off return would time out
before a correct worker ran. It was never staged or executed; its boot image
SHA-256 was
`942a9a484ec403df215771d9b641625f4968c82824cfda7ccf966926614ab172`.

Image 314 keeps 313's verified built-in DRM worker and expands only the bounded
status window to eight seconds: the required five-second off interval plus a
three-second submit margin. It also corrects the retained JSON completion name
to `kernel-highpri-nonblocking-submit-plus-owner-visual-observation`. Native
integration passes 24/24; the unstripped static host SHA-256 is
`875e06025c2b3292ba0ce3d7b6cd111ddb9b735cae0fcc2f422b46b103e57025`;
the final boot image SHA-256 is
`06b155c1d3e3150e29a1436de3e43ecd6e7357c3efa12b65779c03a49d389d4f`.
The image and hash-pinned runner are staged at
`/home/ccheever/n-silver-rung10-display-kernel-reactivate-314` on the
Minisforum. They remain unrun while N-SILVER's pinned USB path is absent.

Image 315 added a bounded PID 1 `/dev/kmsg` replay so the kernel-owned result
survives even when the payload host is killed. Its software-only run at
`/home/ccheever/n-silver-rung10-display-kernel-reactivate-315/runs/20260819T071221Z`
replayed the exact arm, submit-begin, and submit-done/result-0 records. This
proves the delayed kernel worker completed its nonblocking submit call, but it
does not prove that the queued commit reached the panel. The resident host
never returned from its earlier DPMS-off ioctl and therefore did not restore
touch or prove Count: 0. The run is classified
`suspend_wake_software_cycle=no`; its acknowledged reboot did not restore the
pinned USB identity.

Image 316 preserves that kernel path and moves only the blocking DPMS-off ioctl
to a pre-readied sacrificial thread on a duplicate of the same DRM file. The
resident state owner arms the worker for 5250 ms, triggers that thread, and
polls the kernel-owned result for up to nine seconds without entering the
blocking ioctl. Linux backend tests pass 18/18 and integrated host tests pass
24/24. The audited image SHA-256 is
`e401741ace5c54729f8d46a7799df1b34829a6331558a83ef2f88703539f63a6`;
the unchanged kernel source diff, `Module.symvers`, and stock `msm_drm.ko`
prove the new variable is userspace ownership. It is staged at
`/home/ccheever/n-silver-rung10-display-kernel-reactivate-316`. Its
`20260819T134820Z` software-only run reached the DPMS-off begin marker and the
kernel replay again proved submit-done/result-0, but no later host checkpoint
survived before the 600-second watchdog. It is a classified failure with no
rung credit, and exact stock did not return inside the postflight window.

Image 317 keeps candidate 316's host and kernel byte-for-byte and adds bounded
PID 1 replay of selected lines from the host's fixed regular output file. The
replay is capped at 131072 input bytes and 32 matches, uses a fixed path with
`O_NOFOLLOW`, and runs before the existing bounded kernel-log replay. This will
retain the last resident-owner checkpoint when the payload interpreter is
killed. The PID 1 SHA-256 is `93252886...`; candidates 316 and 317 have
byte-identical kernel source diffs, `Module.symvers`, and stock `msm_drm.ko`.
The audited image SHA-256 is
`c82b4568bd3ac15887da99c90255856a35754bc6735fcf2284d55484929c9735`.
Its `20260819T150146Z` run replayed 15 selected host records plus the three
kernel records. They prove dispatch returned to the resident owner, accepted
kernel status, the full five-second interval, released display reactivation,
reopened touch, exact Count: 0 restoration, interactive-ready, and final host
pass according to software markers. The attended run at
`/home/ccheever/n-silver-rung10-display-kernel-reactivate-317/runs/20260819T210021Z`
invalidated that interpretation: the owner saw Count: 0 for only about 50 ms,
then the panel remained black. PID 1 later replayed the same 15 host records
and submit-done/result-0 sequence. The kernel result therefore recorded queue
acceptance behind the still-blocked DPMS-off transaction, not completed panel
reactivation. Candidate 317 is a classified attended failure and the markers
are retained as false-positive evidence, not a completed software cycle.

Image 318 returned to real Linux suspend-to-idle. It kept Count: 0 resident,
asked the owner to unplug only N-SILVER's USB cable, verified DWC3 reached `not
attached`, disabled USB wake, unbound the gadget, armed rtc0 for five seconds,
and intended to write `freeze` to `/sys/power/state`. Linux device PM would
then own panel quiesce and resume. After wake the same process was intended to
redraw and out-fence-prove Count: 0, reopen touch, accept the first Count: 1 tap
and haptic, wait for DONE, and require the same USB tether to return as
`configured`. PID 1 replayed only the bounded success/failure checkpoint set
after reconnection.

Integrated host tests pass 25/25. The unstripped/stripped host SHA-256 values
are `1b2afcf9...` and `0f807955...`; PID 1 is `2a64a049...`. The kernel source
diff is empty, `Module.symvers` remains `5139c877...`, stock `msm_drm.ko`
remains `b40f4f88...`, and the kernel build has no fatal diagnostic. The final
boot-image SHA-256 is
`9ed403525d5d7dd847e4bb05151d8769788041d9d6ce4bb6291e4c0c17f46b59`.
The audited image and attended-only runner are staged at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-318` on the
Minisforum.

The unattended timeout exercise at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-318/runs/20260820T042021Z`
received no physical disconnect, timed out its 60-second request, and returned
exact stock; it is a harness result with no power-mechanism or rung credit. In
the attended run at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-318/runs/20260820T203443Z`,
the owner saw the display turn black after unplugging and then saw the phone
reboot without restoring Count: 0. The runner saw temporary-OS fastboot at
`20260820T203650Z` and exact stock Android at `20260820T203723Z`. Its review is
all `no` except exact-stock postflight, so candidate 318 is a classified
failure with no rung credit.

The privileged post-failure Android bugreport is
`candidate318-postfailure-bugreport.zip` (SHA-256
`111f2b1bd000bbfe63e6ed91254d41d56ce2557537ffde22e96c854f35857ffd`)
in that run directory. Its recovery `last_kmsg` (SHA-256
`f4a7938262d734fc522a06a054f95ac594ae991f4f44126325cef91d0f7cdb7e`)
proves the exact candidate-318 kernel, contains neither a panic/Oops nor a
`PM: suspend entry`, and ends at kernel time 10.593 seconds after the Exact
host launched. Because the physical disconnect definitely completed before
fastboot returned, this localizes the failure to candidate 318's unnecessary
post-disconnect USB-wake/configfs/RTC preparation before its
`/sys/power/state` write.

Image 319 removes that pre-PM ownership change. After the owner disconnects
the cable it verifies DWC3 is `not attached` while deliberately retaining the
already-bound gadget and enabled USB-wakeup policy, clears rtc0 only if an old
alarm is armed, arms the five-second alarm, and proceeds directly to the real
`freeze` write. Every host checkpoint is also best-effort mirrored to
`/dev/kmsg`, so a recovery `last_kmsg` can identify the exact post-disconnect
boundary even when regular-file replay is unavailable. Successful wake still
requires Count: 0 redraw/out-fence, Count: 1 plus haptic, DONE, physical USB
reconnection, bounded PID 1 replay, and exact-stock postflight.

Candidate 319 passes all 25 integrated host tests and formatting/patch gates.
Its host source SHA-256 is
`9907e97caea64ab0071302fe0ae6bc365335456672e3b43de0e5e81668c1dd2a`;
the unstripped/stripped host values are
`9a4682b0d4c9fb5c8a43eceb1e4978543864b70f9594ff899a73861618efbb6f`
and `9f6ff2813f45f040f30b072e627f4f29cf44c6f4973564c5b94eb62cb33c0f60`.
The payload, PID 1, and replay-patch SHA-256 values are respectively
`04673e5b28cbac14f0d0215e22aa63921b13ce289b76448274b0cee1d13ab12c`,
`f8cdfa96cfcdbeb40338d4d3b72fbe4a4f1c4d22f62bce3ef0fc38eef881712e`,
and `07c56eb61e64573fd5cec27c39f35d54da8fbbfc0c776d4216a9dcf80b1cc541`.
The kernel source diff remains empty, `Module.symvers` remains
`5139c8777949c23c5b7ccc5624099bb6d7ead4275f8515df8db81c1c2228d490`,
stock `msm_drm.ko` remains
`b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`,
and the kernel build has no fatal diagnostic. The final `boot.img` SHA-256 is
`2a87fbbe9357fb57dc3116bce3e7c77f5950f32a70fe4d1a57689511159ce1c3`.
The audited image and attended runner are staged at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-319` on the
Minisforum.

Candidate 319's first attended control at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-319/runs/20260820T210248Z`
received no physical disconnect before the bounded 60-second request expired.
The host therefore emitted no `usb-link-quiesced` or PM-entry checkpoint, PID 1
replayed only the four pre-disconnect markers, and the runner returned exact
stock. This is a safe harness timeout: candidate 319's suspend mechanism was
not exercised and the run has neither failure attribution nor rung credit.

Two later candidate-319 controls on 2026-08-21 exposed the same coordination
limit. In `runs/20260821T070555Z`, the Minisforum registered cable removal at
`20260821T070726Z`, but recovery `last_kmsg` placed the disconnect request at
kernel time 10.795 and teardown at 70.816: exactly the 60-second deadline,
with no `usb-link-quiesced` or PM-entry checkpoint. The post-failure bugreport
and extracted `last_kmsg` SHA-256 values are
`d16e0716a9326ce15c81dddba17445d0bbfa3ce595e348a3a8b7b888b20ad11b`
and `024bc194120e1884ee44b9fd27f92da7e1ce4f2545ab0dbad60e2e9b5ad309fa`.
In `runs/20260821T071212Z`, the marker watcher reported ready at
`20260821T071250Z`, while cable removal registered at `20260821T071352Z`
after the same fail-closed replay and reboot. Neither control entered suspend,
so neither attributes a failure to candidate 319's power mechanism or earns
rung credit.

Candidate 320 changes only that attended coordination bound from 60 to 300
seconds. The real rtc0 suspend interval remains five seconds and the 600-second
stage-0 watchdog remains the outer fail-closed lifetime. All 25 host tests pass.
The host source used for the isolated build is SHA-256
`bc654e552ca69e4cb7d073154f0f3e1599a0967ab9bd2562067f8b75038b00d3`;
the unstripped/stripped host values are
`6dc78b5edffaea423fa21c9eebfd6cb034fce890918ba8d2f57d9845d8a5f1a9`
and `a224b2d01be5235b6cf07602ba8d3d9f05feda1a110fc23f87ab77fda40d8b2a`.
PID 1 is `3a77da02815f349fb9641e3fc2a5760583e1db77570b9915e4e054dde5a6cca7`;
the payload remains `04673e5b...`; the kernel source diff is empty,
`Module.symvers` remains `5139c877...`, and the build has no fatal diagnostic.
The kernel Image and final boot-image SHA-256 values are
`5709374621fc302fc3bc65f649f0cfd958572f5bcf47d1c4841fbccf32724958`
and `b787d97c7f0fc125d27e33d4a9a3b6ab10580e7807ac2e60a315c1941fc66d78`.
The verified image and runner are staged at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-320` on the
Minisforum.

Candidate 320's attended run is
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-320/runs/20260821T083052Z`.
The owner observed Count: 0 throughout: removing the cable at
`20260821T083203Z` did not blank the panel, and reconnecting it at
`20260821T083332Z` did not make DONE responsive. The five-minute bound then
failed closed, replayed only the four pre-disconnect markers, and returned
fastboot and exact stock automatically. There is no
`physical-usb-disconnected`, `usb-link-quiesced`, PM-entry, or wake marker, so
this localizes the failure before Linux PM to the overly narrow requirement
that the phone-side UDC report exactly `not attached`. The ACM log, review,
and post-failure bugreport SHA-256 values are respectively
`27d990294d16b2e600a7d99b5c31faf434b7a01dce4ea3e028a838ba953a9b7c`,
`85c9f1ea3bb2d56bcf8a411f3e581430f8ed48f9d25563653808f9ff90a5f197`,
and `a80d4dcafa06363d85081aba7aa684c385899c0200810514d13254d7cb2a0092`.
The bugreport's newest recovery `last_kmsg` is stale candidate-319 data (SHA-256
`f6a42b04...`), so it is not used as candidate-320 evidence. This run earns no
rung credit and does not attribute a failure to suspend itself.

Candidate 321 admitted both `not attached` and `suspended` only after a stable
500 ms phone-side observation, logged every UDC transition durably, and added
independent Minisforum ACM-close/reopen requirements. Its
`20260821T085319Z` control received no cable removal because the phone-side
disconnect-request marker was buffered until the 300-second bound returned.
It therefore replayed only the pre-disconnect markers and returned exact stock;
the mechanism was again unexercised. The run's ACM and review SHA-256 values
are `45efa1dc...` and `e384f499...`.

Candidate 322 removes the unnecessary pre-prompt UDC read and uses the already
live Count: 0 readiness marker as the operator cue. It retains the sustained
`not attached`/`suspended` admission plus independent Minisforum ACM-cycle
proof. All 25 host tests and formatting checks pass. Its host-source,
unstripped-host, stripped-host, PID-1, kernel-Image, and `boot.img` SHA-256
values are respectively
`aaa4ff039fcd3b1b664d39a1cc47a8a01b5257baa9c988c2e280de712e052180`,
`9c8390c8e81be1643f1d951303c6a964143aea09a9a7c3d005bd4e29de365286`,
`159a135d9e471b1a6375798bbaf91d6dfac3a6d9a21ec29a727a815d86d5e9a4`,
`6f6d491598b9c70e707ad18fccb3f36eb3cb62d32b44f1f9932f2a2cd9ae9f7f`,
`f07d4aa08cb90624a0e9eee809bca3700f6fc9f53e0d241820778165f7d8756e`,
and `0f1f9f3a4506bb83db4c5dc43d2e6b140f312926c1883f35237b1a3581d20c03`.
The payload remains `04673e5b...`, the kernel source diff is empty,
`Module.symvers` remains `5139c877...`, and the build has no fatal diagnostic.
The image and runner (SHA-256 `72c71affe3c351a7...`) were staged at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-322`.

Candidate 322's attended run is
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-322/runs/20260821T102538Z`.
The live Count: 0 cue was delivered before the five-minute bound, and the
Minisforum independently registered ACM close on pinned `usb:3-2` at
`20260821T102730Z`. The owner kept the cable absent and observed Count: 0
continuously; the panel never blanked. At the bound, the phone had still
emitted no disconnect-admission, PM-entry, or wake marker. Reconnection at
`20260821T103112Z` allowed fail-closed output replay, temporary-OS return, and
exact stock Android by `20260821T103200Z`. The ACM, review, postflight, and
timeline SHA-256 values are respectively `cc636f6c...`, `85c9f1ea...`,
`0f83f7cf...`, and `f3655c27...`. Five spaced follow-up samples through
`20260821T104039Z` confirm serial `00339362A000940`, build `2601281407`, slot
`_a`, completed boot, and pinned `usb:3-2`.

This run proves the phone-side UDC state is not a usable physical-removal
oracle on this lane: it remains `configured` even while the independently
pinned host loses the ACM device. Candidate 323 therefore replaces both UDC
admission gates with causal endpoints that can cross the absent-link window.
After unplug, the phone requires a real local DONE tap before it closes touch
and enters PM; after post-wake DONE and physical reconnection, the Minisforum
sends a serial-bound token through the reopened ACM endpoint. Credit still
requires independent host ACM close/reopen, the complete freeze/wake replay,
the owner's visual and haptic observations, and exact-stock postflight.

Candidate 323's attended run is
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-323/runs/20260821T104821Z`.
It delivered the already-live `session=initial-frame-ready` cue and displayed
Count: 0, but the following disconnect prompt did not arrive live. No attended
cable removal or local DONE confirmation occurred before the 300-second bound.
The prompt appeared only in bounded replay, ACM closed at
`20260821T105402Z` during the automatic return, and no disconnect-confirmed,
PM-entry, wake, touch, or haptic evidence exists. The review, postflight, and
timeline SHA-256 values are respectively `e384f499...`, `0f83f7cf...`, and
`0a2ea48b...`. This is an unexercised coordination attempt, not a suspend
failure, and earns no rung credit.

Candidate 324 changes only the final live-marker boundary: it disables direct
stage-0 ACM marker transport immediately after `session=initial-frame-ready`,
before emitting the disconnect prompt to file and kmsg. The already-visible
Count: 0 readiness cue is therefore the sole operator trigger, and a blocked
post-cue write cannot consume the attended window. All 25 host tests and
formatting checks pass. Its host-source, unstripped-host, stripped-host, PID-1,
kernel-Image, and `boot.img` SHA-256 values are respectively
`929ca36e1fa9064ed7e4a82e8ece0f398a9d50f2e1e94e7de1353136289ad511`,
`69d320e63f92c6e0e07d8834cdef9647b0c45e208e31bc36d1bdbf9dbe9a7782`,
`6ac13cf85b8edb0cf65fe8d36a897f34331d920990130235c3084281ab9fc173`,
`52aa5ed5e6d3a8ba8b64dd8669b85988bd1d63e8c0fda48dd93d4af315e40111`,
`a0f6cfbe764621eba6451327eea750bbfa7b5604fbeb802f8a59b75bf60b4b5a`,
and `c8fd23d5881697ff18751d02ea944fc61dc22996a7aac8542035774a10da6504`.
The payload remains `04673e5b...`, the kernel source diff is empty,
`Module.symvers` remains `5139c877...`, and the build has no fatal diagnostic.
The image and runner (SHA-256 `6fa3cb12778b3015...`) are staged at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-324`.

Candidate 324's attended run is
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-324/runs/20260821T225454Z`.
The owner observed Count: 0, unplugged N-SILVER, and tapped local DONE. About
five seconds later the display went fully black; it remained black for about
15 seconds, never restored Count: 0, and the phone rebooted. The Minisforum
recorded pinned ACM close at `20260821T225553Z`, temporary fastboot at
`20260821T225637Z`, and exact stock at `20260821T225709Z`. The run therefore
records screen-off `yes`, state-restored `no`, touch/haptic `no`, no software
cycle, no tether cycle, and no output replay. ACM, review, postflight, and
timeline SHA-256 values are respectively `9a087adc...`, `2c14a6fd...`,
`0f83f7cf...`, and `ef210887...`. The post-failure bugreport SHA-256 is
`1d333f8d...`; its newest recovery `last_kmsg` is stale candidate-323 data
(SHA-256 `91e0ef34...`), so it cannot localize candidate 324's last completed
PM operation. This is an attended wake failure with no rung credit.

Candidate 325 preserves the same power mechanism and repairs the missing
failure evidence. After a real local DONE, any error before the successful
reconnect token now keeps the resident host alive for 120 seconds, waits for
the serial-pinned Minisforum token on the reopened ACM endpoint, and only then
lets PID 1 replay and exit. The replay allowlist now includes the current
`physical-usb-disconnect-confirmed`, `usb-link-quiesce-admitted/ready`, exact
failure, and failure-rendezvous markers; candidate 324's older allowlist had
retained stale predecessor spellings. All 26 host tests and formatting/patch
gates pass. Candidate 325's host-source, unstripped-host, stripped-host, PID-1,
kernel-Image, and `boot.img` SHA-256 values are respectively
`d5fb9bcfd3330a87b254584b69c9ceacfa9f38af71a4e1475a98da4eef1dcd81`,
`a9aef7c1beb98c4c888f502453941b30883cb53fcb5eeb8bdc6dccb92365d147`,
`bc2fa1ddb4753d0fef7b0e5fdcf9f752464a99498973451d4fa8c61280526a7e`,
`423cde0a36f69a4c36fae56f37681e21b1913a45f87b1b27e9a1e4ed60f80a3b`,
`ec4bb2256a70863daf0c52331ab2a4f62fc5d59c47b53fcc17fc61939088454a`,
and `381beeb4924047d010046c5e2d5db192444b1dd27bc84add7191fcbd3ac61d02`.
The output-replay patch is `46d713e0...`; the payload remains `04673e5b...`,
the kernel source diff is empty, `Module.symvers` remains `5139c877...`, and
the build has no fatal diagnostic. The image and runner (SHA-256
`e540f7892deab9e9...`) are staged at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-325`.

Candidate 325's attended run is
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-325/runs/20260821T232218Z`.
The owner observed Count: 0, unplugged N-SILVER, tapped DONE, and saw the panel
turn black without restoring Count: 0. Reconnecting the same cable reopened
the pinned ACM endpoint and accepted the serial-bound token, but the temporary
OS then rebooted. The Minisforum recorded ACM close at `20260821T232330Z`,
reopen/token-send at `20260821T232417Z`, a second close at
`20260821T232427Z`, temporary fastboot at `20260821T232431Z`, and exact stock
Android at `20260821T232504Z`. The review records screen-off `yes`; restored
state, touch/haptic, software cycle, physical-tether cycle, and checkpoint
replay are all `no`. ACM, review, postflight, and timeline SHA-256 values are
respectively `33727ef5...`, `2c14a6fd...`, `0f83f7cf...`, and `bf315522...`.
The post-failure bugreport is `7958fa7b...`; its newest recovery `last_kmsg`
is still stale candidate-323 data (`91e0ef34...`) and does not localize the
candidate-325 failure. Three spaced stock samples through
`20260821T234200Z` reconfirmed serial `00339362A000940`, build `2601281407`,
slot `_a`, completed boot, and pinned `usb:3-2`.

Candidate 326 makes the minimum diagnostic correction exposed by that run.
Direct tty markers remain disabled throughout the absent-link window. Only
after the resident host consumes the serial-pinned reconnect token does it
reenable the bounded nonblocking ACM marker path and transmit the exact
original post-freeze error before exit. This does not relax any rung-10
acceptance condition or treat the reconnect as wake proof; it makes the next
failure attributable even if PID 1's later file replay is lost during the
return to fastboot. All 26 host tests pass. Candidate 326's host-source,
unstripped-host, stripped-host, PID-1, kernel-Image, and `boot.img` SHA-256
values are respectively `89bb137f...`, `79d5bd40...`, `b9e87a3d...`,
`2d8e5626...`, `cf8a5260...`, and `cf9b9707...`. The output-replay patch
remains `46d713e0...`; the payload remains `04673e5b...`; the kernel source
diff is empty; `Module.symvers` remains `5139c877...`; and the build has no
fatal diagnostic. The hash-pinned runner is `9b8853c2...`. The verified image
and runner are staged at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-326`.

A pre-run success-path audit superseded candidate 326 without executing it.
Although it would send an exact failure marker after reconnect, a successful
run still depended on the PID-1 file replay that candidate 325 had already
shown could disappear during the return to fastboot. Candidate 327 closes
that remaining proof gap. After the serial-pinned reconnect token, the
resident host reenables bounded nonblocking ACM output and replays only the
selected rung-10 checkpoint namespace from a 131072-byte snapshot, with a
64-record hard cap and explicit truncation result. A success then sends its
reconnect and final-pass markers directly; a failure sends both the selected
checkpoint replay and exact original error. The runner accepts either this
host replay or PID 1's fallback replay and now fails closed if neither is
present.

All 27 host tests pass. Candidate 327's host-source, unstripped-host,
stripped-host, PID-1, kernel-Image, and `boot.img` SHA-256 values are
respectively `37bc7378...`, `54f08898...`, `f14093b7...`, `996c90f0...`,
`8d384848...`, and `338ed229...`. The output-replay patch remains
`46d713e0...`; the payload remains `04673e5b...`; the kernel source diff is
empty; `Module.symvers` remains `5139c877...`; and the build has no fatal
diagnostic. A final handshake audit also moved the Minisforum reader before
the reconnect-token write on one held bidirectional ACM description, removing
the race in which a fast phone replay could precede `cat`. The build script and
runner are `e7495ce2...` and `380506ff...`.
The verified image and runner are staged at
`/home/ccheever/n-silver-rung10-system-freeze-physical-usb-327`. Three fresh
stock samples through `20260821T235231Z` reconfirmed the exact serial, product,
build, slot, completed boot, and pinned `usb:3-2` path.

During an earlier failed recovery N-SILVER stopped enumerating as ADB,
fastboot, or ACM, and a serial-pinned high-frequency fastboot rescue did not
see it. The following recovery history is retained because any future physical
recovery must still be verified against this serial rather than inferred from
either of the other two attached phones.

The owner force-restarted N-SILVER and it returned at `2026-08-18T04:31:53Z`
with exact serial, stock build `2601281407`, slot `_a`, `sys.boot_completed=1`,
100% battery, and pinned `usb:3-2`. That clean state allowed the image-290 run.
After the temporary OS watchdog result, however, N-SILVER did not return to
stock and was again absent from ADB, fastboot, low-level USB, and ACM at
`2026-08-18T05:33:50Z`. N-PINK remained healthy on the same Minisforum, so a
second physical restart/reseat of N-SILVER was required before image 291 ran.
The owner later recovered it again and enabled runs 291–295. After image 295's
watchdog acknowledged a reboot at `2026-08-18T07:03:52Z`, N-SILVER did not
return to ADB, fastboot, ACM, or low-level USB; candidate 296 therefore again
waited on the same physical recovery action. The owner restarted N-SILVER,
exact stock preflight passed, and image 296 then produced the classified
blocking-wake failure above. Its reboot acknowledgement likewise did not
return the phone to stock ADB, so candidate 297 again required physical
recovery before execution. The owner then recovered exact stock and enabled
the image-297 run. Its watchdog acknowledged reboot, but the phone again did
not return to stock. A later recovery restored exact stock for image 299; that
classified failure likewise did not return automatically. The runner's full
recovery window plus two separate five-probe follow-up series found neither
ADB nor fastboot. The owner then force-restarted the phone, whose exact serial
first appeared as Qualcomm `05c6:f000` charge-only mass storage; Power alone
started Android and exact stock preflight passed for image 300. Its watchdog
acknowledged reboot at `2026-08-18T14:57:17Z`, but fifteen follow-up probes over
50 seconds found no ADB, fastboot, or low-level USB identity. A second normal
Power-only boot restored exact stock for the image-301 software run. That run's
watchdog acknowledged reboot at `2026-08-18T15:17:36Z`, but a further fifteen
spaced probes found no ADB, fastboot, or low-level USB identity. The owner
recovered exact stock for image 302; after its watchdog reboot, its runner's
full return window plus another fifteen spaced probes again found no N-SILVER
USB identity. The owner recovered exact stock for image 303; after its
classified black-screen run and watchdog reboot, the full runner window plus
another fifteen spaced probes again found no N-SILVER USB identity. The owner
recovered exact stock for image 304; its watchdog reboot likewise failed to
return the serial through the full runner window and repeated spaced ADB,
fastboot, and low-level USB probes. Image 305 therefore waited for
serial-pinned stock recovery. The owner recovered exact stock for image 305;
after that classified black-screen run and watchdog reboot, another fifteen
spaced probes found no ADB, fastboot, or `usb:3-2` identity. The owner restored
exact stock for image 307. Its watchdog reboot returned exact stock without a
further physical action after about three minutes, and ten follow-up probes
confirmed the pinned serial and `usb:3-2`. Image 308's watchdog reboot did not
return through the longer runner window or twenty additional spaced probes, so
it again required physical recovery; image 306 was superseded unrun. The owner
restored exact stock for image 309, whose reboot likewise remained absent after
the full runner and follow-up windows. After the next force restart, five
spaced probes confirmed exact stock before image 310 ran. Image 310's reboot
again failed to expose ADB, fastboot, or any low-level device on `usb:3-2`
through the runner, fifteen rapid probes, and five delayed probes. The owner
then restored exact stock for image 311; five spaced probes passed before its
software-only run. Candidate 311's acknowledged reboot likewise ended
`stock_adb_not_seen` after the complete runner window. The owner's subsequent
restart still left the pinned `usb:3-2` path electrically absent through two
multi-probe recovery windows and another three-way USB/ADB/fastboot series
ending `20260819T064102Z`. A later physical recovery enabled the candidate 315
run. Its acknowledged reboot again ended `stock_adb_not_seen`; the owner's next
reboot restored the other two FroggerPro phones but not N-SILVER. Repeated
probes through `20260819T074356Z` still found low-level `usb:3-2`, exact ADB,
and exact fastboot absent. The owner's later reset returned exact stock at
`20260819T134726Z`; five guarded follow-up samples released candidate 316 at
`20260819T134820Z`. Its acknowledged watchdog reboot again left the pinned
port absent through `20260819T140500Z`. The owner later recovered candidate
317 for both its software-only and attended runs. The attended watchdog replay
and reboot were acknowledged at `20260819T211049Z`, but five spaced follow-up
probes through `20260819T211244Z` again found the pinned serial absent. The
owner subsequently recovered exact stock for candidate 318. Its attended
failure returned exact stock automatically at `20260820T203723Z`; five spaced
samples through `20260820T205759Z`, then another five after the owner's cable
reconnection through `20260820T205940Z`, all confirmed serial
`00339362A000940`, build `2601281407`, completed boot, and pinned `usb:3-2`.
Candidate 319's unexercised control run also returned exact stock, followed by
five more healthy pinned samples through `20260820T210541Z`. N-SILVER also
returned exact stock after both 2026-08-21 coordination timeouts; five more
healthy pinned samples through `20260821T072146Z` confirm it remains on serial
`00339362A000940`, build `2601281407`, completed boot, and `usb:3-2`.
Candidate 320's classified pre-PM gate failure and candidate 321's unexercised
coordination control both returned exact stock automatically. Five spaced
samples after each recovery, most recently through `20260821T090039Z`, again
confirmed serial `00339362A000940`, build `2601281407`, slot `_a`, and
`usb:3-2`. Candidate 322's classified stale-UDC result and candidate 323's
unexercised coordination timeout also returned exact stock. After the owner's
late reconnection, three further serial/port-pinned samples through
`20260821T110314Z` confirmed build `2601281407`, slot `_a`, completed boot,
and `usb:3-2`. Candidate 324's attended wake failure also returned exact stock;
three further samples through `20260821T230818Z` confirmed the same exact
identity and pinned path. Candidate 325 awaits the next explicitly coordinated
attended start.

### Candidate 328 — phone-driven self-disconnect (unattended, no rung credit)

Candidates 318–327 all foundered on the *coordination* of the attended cable
removal, not on the freeze itself. The `-EBUSY` that candidates 293/294
isolated comes from the vendor `dwc3_msm` module's PM `prepare` hook
(`dwc3_core_prepare`: "peripheral mode still active"), which admits
suspend-to-idle only once its controller is in LPM; the only thing that
reached LPM (candidates 324/325) was a physical VBUS removal, because it
cleared the driver's session inputs. Candidate 328 makes the phone drop **its
own** USB session with no operator: the resident Exact host writes `none` to
`/sys/devices/platform/soc/a600000.ssusb/mode`, which clears the same
`vbus_active`/ID inputs the driver's state machine consumes, so it stops
peripheral mode, idles, and runtime-suspends the controller into LPM. It then
runs the unchanged haptic/touch quiesce, rtc0 arm, and `freeze`, and after the
out-fence Count: 0 redraw writes `peripheral` to restore the session; the
pinned Minisforum re-enumerates the same ACM function and sends its
serial-bound token. The image, not the payload interpreter, selects the
behaviour through a new `/expose-rung10-usb-link-policy` file
(`phone-self-disconnect`; the default when absent is the attended
`attended-physical` path). Any failure after the drop reattaches first so the
rendezvous and the exact original error can still cross the restored link.

The host keeps candidate 327's kernel, PID 1, payload (`04673e5b...`), and
checkpoint-replay behaviour and adds only the policy read, the
self-disconnect/reattach transactions, and policy-parametrized markers. Native
integration tests pass 29/29 (two new: policy parsing and self-disconnect
replay-needle selection). Candidate 328's host-source, unstripped-host,
stripped-host, PID-1, PID-1 output-replay patch, kernel-Image, `boot.img`, and
USB-link-policy SHA-256 values are respectively
`5c3fd3114b38d607348c57aca20848a0817c07bf56ea4dd0d49186b0626c019e`,
`3d2cb114de5478868e969c6d5ff2c0ff6b5db10d26e838bd829e1cf505526bb8`,
`2abf48314f8a74d66de611047b833b0dc84df153a8c0275fcc78234651881a5e`,
`a40747ec15f3132245a0ab7947c66ddc54d56941fbb13e2ef47aa1028ed82447`,
`8e36da65d0fe2dc21deddea31856b003f06dcc8763ae1f3467038a1543c1f7c8`,
`da36125d4bbaa6c269b8200068f5a2b17bc80c192de57425c280bfcc919d44e6`,
`5ce68e7405e246b0d218f1fdce236f3c571ec678c904eb50c1fca0d5c472f72a`,
and `64f84a1cc41b7ebbef4036f77e1217c86512cd1ab96da904d7c94bfc51e29093`.
The kernel source diff is empty, `Module.symvers` remains `5139c877...`, stock
`msm_drm.ko` remains `b40f4f88...`, and the build has no fatal diagnostic. The
build script is
`scripts/build-nothing-phone-exact-rung10-system-freeze-self-disconnect-from-291.sh`
(builder copy `/home/ccheever/expose-build/rung10/build-candidate-328.sh`);
the runner is
`scripts/run-n-silver-rung10-system-freeze-self-disconnect.sh`, staged with the
image at `/home/ccheever/n-silver-rung10-system-freeze-self-disconnect-328` on
the Minisforum. The runner adds an `--execute-software-only` mode that is
unattended and by design earns no rung credit; `--execute-attended` keeps the
owner's visual/touch/haptic observations with no cable action.

Candidate 328's software-only run is
`/home/ccheever/n-silver-rung10-system-freeze-self-disconnect-328/runs/20260823T080330Z`.
It passed exact-stock preflight, reached Count: 0 and
`session=initial-frame-ready`, and performed the phone-driven self-disconnect:
the Minisforum registered ACM close on pinned `usb:3-2` at `20260823T080407Z`,
immediately after the host wrote `mode=none`. N-SILVER then did **not** return
on `usb:3-2`, fastboot, or ADB through the runner's full window; the runner
recorded `stage0_control_done_not_seen` at `20260823T081842Z` and
`stock_adb_not_seen` at `20260823T082008Z`. Because direct ACM is disabled
across the absent-link window by design, no `usb-link-self-disconnected`,
`system-freeze-enter`, `system-freeze-returned`, or reattach marker crossed the
live link, and the 600-second stage-0 watchdog did not restore an enumerable
device. This is a classified failure with no rung credit: the self-disconnect
step worked (proving no operator is needed to drop the link), but the
freeze/wake or the `mode=peripheral` reattach did not return a usable USB link,
and the phone stopped enumerating entirely — the same electrical-absence
symptom this ticket documents after prior watchdog reboots, here likely a
stuck s2idle with no honored wake or a controller that did not re-init.

**Host-side escalation (2026-08-23 ~08:25Z):** shortly after this run wedged
N-SILVER, the Minisforum build host itself went offline on Tailscale
(`ccheever-minisforum-ai-series`, last seen ~08:25Z; unreachable over both
Tailscale `100.126.225.7` and LAN `192.168.1.24`, ICMP included). The three
Hetzner builders stayed reachable from the control Mac, so this is the
Minisforum, not the control network. The likely cause is that N-SILVER's
`mode=none` teardown left its USB device in a state that hung the Minisforum's
xHCI host controller and cascaded to a host hang (a coincidental host crash is
also possible). This is a strong reason **not** to retry the
`phone-self-disconnect` policy until the mechanism is proven safe for the host:
a future candidate must bound or avoid the raw `mode=none` teardown, or run it
behind a hardware USB switch that isolates the host. The owner must physically
recover the Minisforum (and confirm it re-enumerates all three pinned Nothing
units) in addition to power-recovering N-SILVER.

**Recovery and decisive last_kmsg (2026-08-23 ~08:37Z).** The owner rebooted
the LAN router (the Minisforum offline was the router, not a USB-host cascade)
and power-recovered N-SILVER; it returned to exact stock (serial
`00339362A000940`, build `2601281407`, slot `_a`, boot completed, `usb:3-2`,
100%). A post-recovery bugreport
(`post-recovery-bugreport.zip`, SHA-256
`361ced29c0a00d93778ef5ba22aa498bcdfb02012678ad0cf0335b1995f1f67b`) preserved
the candidate-328 boot's warm-reboot `last_kmsg` (SHA-256
`e50534628647ba0e91385e3d520b196ce199ecd93ddef5da34ea8b2cd0c5790a`) at
`.../runs/20260823T080330Z/post-recovery-bugreport.zip`. It is the decisive
evidence and it re-scopes the whole rung:

- `mode=none` drove the vendor `dwc3_msm` controller into **LPM in 250 ms**:
  `suspend=usb-link-self-disconnected ... mode_readback=none
  ssusb_runtime_status=suspended dwc3_runtime_status=suspended
  phone_udc_state=not_attached elapsed_ms=250 polls=2`. This is the first time
  the controller reached LPM without a physical unplug and it solves,
  unattended, the exact `-EBUSY` "peripheral mode still active" blocker that
  candidates 293/294 hit.
- The dwc3 `prepare` hook then **admitted suspend-to-idle**:
  `suspend=system-freeze-enter ... rtc_alarm_epoch=9860811
  requested_off_seconds=5`, followed by `PM: suspend entry (s2idle)`, user-space
  freeze, and `printk: Suspending console(s)` — **no `-EBUSY`**. Candidates
  293/294 were aborted at `prepare` and therefore never actually tested rtc0 as
  a wake source; candidate 328 is the first true s2idle entry on this device.
- **The log ends at `Suspending console(s)`. There is no resume, no rtc wake,
  no `wake=system-freeze-returned`.** The phone hung in s2idle until physical
  recovery. `/proc/interrupts` on the recovered phone shows a real
  `pm8xxx_rtc_alarm` IRQ (via `pmic_arb`), count 0.

**The remaining blocker is now precisely: rtc0 does not wake s2idle (`freeze`)
on this platform.** The mechanism up to and including entering suspend works.
The most likely fix is deep suspend (`mem`/S3), which on Qualcomm wires the
PMIC RTC alarm through the PDC wake path that s2idle apparently does not use
here; `mem` still needs the proven `mode=none` self-disconnect to pass the
dwc3 `prepare` hook. Note the safety asymmetry: a suspend that *aborts* (a
device fails to suspend) returns and leaves the phone alive, but a suspend that
*enters and is never woken* hangs the phone and requires physical recovery.

### Candidate 329 — deep suspend (`mem`/S3), same self-disconnect (no rung credit)

Candidate 329 keeps candidate 328's proven `mode=none` self-disconnect and
changes only the `/sys/power/state` string to `mem` (deep/S3), selected by a new
image file `/expose-rung10-suspend-state` (`freeze` default | `mem`); the host
forces `/sys/power/mem_sleep=deep` and emits `suspend=mem-sleep-selected`. The
hypothesis was that deep suspend's Qualcomm PDC wake path would honor the PMIC
RTC alarm where s2idle did not. Host source `8b33cc2d...` (builder
reconstruction) / repo `main.rs` at commit `0faaa139`; static host
`173d5bd13cd7aa9734aa8d28390fbe9c1915195f82b2480edeab5249e2836922`; PID-1
`2c6fd8bacd32ea971331218b9ad379db04c9e39c1be0f52902c7eee47377a88f`; PID-1
output-replay patch `1fbde53a...`; `boot.img`
`4ad96ec0e93c7e6142ac516c28bd8d9d32a8232237a4f2d65ae8b88be0e31e89`; empty
kernel diff, `Module.symvers` `5139c877...`, stock `msm_drm.ko` `b40f4f88...`,
AVB verified. Native tests 29/29.

Candidate 329's software-only run
(`.../runs/20260823T085600Z`) reached Count: 0 and `session=initial-frame-ready`
and performed the self-disconnect — ACM closed on pinned `usb:3-2` at
`20260823T085635Z` — then N-SILVER never returned; `stage0_control_done_not_seen`
at `20260823T091109Z`. **Same wedge as 328.** This is a decisive negative
result: **rtc0 wakes neither s2idle (`freeze`, 328) nor deep suspend (`mem`,
329) on this platform** — the blocker is the wake source itself, not the
suspend depth. Whether `mem` truly reached deep/S3 (vs. degrading to s2idle or
aborting) is to be confirmed from candidate 329's post-recovery `last_kmsg`.
N-SILVER requires another physical recovery.

**Next (candidate 330) must fix the wake source, not the suspend depth.** Before
another wedge-risk run, use candidate 329's deep-suspend `last_kmsg` (which
logs far more than s2idle: `Disabling non-boot CPUs`, syscore ops, and any wake
IRQ/RTC arming) to determine why the `pm8xxx_rtc_alarm` IRQ does not break
suspend — likely candidates: the alarm IRQ is not `enable_irq_wake`-armed for
suspend, the sysfs `wakealarm` path does not arm the hardware alarm the way the
`/dev/rtc RTC_WKALM_SET` ioctl does, or the bogus 1970 RTC time base makes the
`+5` alarm invalid. Do not fire another blind suspend run until the wake path
is understood; each entered-but-unwoken suspend wedges the phone and needs the
owner.

### Candidate 330 — safe `pm_test` suspend probe (no rung credit; wedged on resume)

Because 328/329 wedged the phone (enter-but-no-wake), candidate 330 used
`/sys/power/pm_test` (`CONFIG_PM_DEBUG=y`) to run the suspend path to the
`devices` level and auto-resume after ~5 s with no wake source. A new image
file `/expose-rung10-pm-test` (none | freezer | devices | platform |
processors | core) selects it; the host arms it before the `mem` write, emits
`suspend=pm-test-armed`, restores `none` after, and labels the returned marker
`wake_source=pm-test-auto-resume`. Static host
`455399c43ed3aa38e1c16f1e0bcf05e3aec84ddbd5a565845c0cfda230723fc0`; PID-1
`71e88448d601f607911823fc72addd05f711506bc593990a98946334c500c5da`; PID-1
output-replay patch `a10d19e7...`; `boot.img`
`fc625ea48b764946fe2e6fe8dff954251da50a6fc7bdc9e2d470fbb1dfc49c4d`; empty
kernel diff, `Module.symvers` `5139c877...`, stock `msm_drm.ko` `b40f4f88...`,
AVB verified. Native tests 29/29. Built with `PM_TEST=devices SUSPEND_STATE=mem`.

The intent was a non-wedging probe. It **still wedged**: the run
(`.../runs/20260823T101639Z`) reached Count: 0 and self-disconnected (ACM close
on `usb:3-2` at `20260823T101716Z`), then N-SILVER never returned; the 600 s
stage-0 watchdog boundary (~10:27Z) passed with **no fastboot**, and
`stage0_control_done_not_seen` was recorded at `20260823T103150Z`. Because the
userspace watchdog cannot fire while tasks are frozen, a no-fastboot outcome
means the kernel hung inside the suspend/resume path itself, not merely a
missing wake. Since 328/329 completed device *suspend* (they reached deep sleep
and only failed to wake), `pm_test=devices` — which forces a device *resume*
right after suspend — implicates a device **`.resume`** hang (most likely the
`msm_drm` display resume, echoing the old candidate-317 "Count: 0 for ~50 ms
then black"). Correction to the earlier framing: `pm_test` removes the
no-wake-source wedge but is **not** wedge-proof — a blocking device suspend/resume
callback still hangs the phone. Candidate 330's post-recovery `last_kmsg` (bugreport SHA-256
`7956a5f850f1a206b979b40dba49def9fb1bfd52519185c52a0117ad807ccec7`) turned out
to be a **blind spot, not a localization**: like 328/329 it ends at
`printk: Suspending console(s)` with nothing after. The console suspends before
the device suspend/resume detail and before `pm_test`'s auto-resume
`suspend debug: Waiting ...` marker, so ramoops cannot distinguish a
suspend-hang from a resume-hang. Seeing past that point requires booting with
`no_console_suspend` on the kernel cmdline — but that is itself another
wedge-risk run. All three suspend candidates (328/329/330) therefore hang
somewhere after console-suspend with no ramoops visibility, and further
localization costs another owner recovery.

**Decision point (2026-08-23):** three consecutive suspend candidates (328/329/330)
have each wedged N-SILVER and required an owner physical recovery. The real-
system-suspend path now shows two independent hard gaps — no working rtc0 wake
(328/329) and a probable display/device resume hang (330) — on top of the
already-hard display-quiesce family (288–317). Before spending more owner
recovery cycles, pause blind wedge-risk runs: recover, read candidate 330's
`last_kmsg` to localize the suspend-vs-resume hang, then decide with the owner
whether to keep grinding real suspend or change approach. The milestone stands:
`mode=none` reaches controller LPM unattended and the phone truly enters s2idle
and deep S3 (the week-long `-EBUSY` blocker is gone).

### Builder environment loss (2026-08-23 ~21:30Z) — blocks new candidates

While preparing candidate 331 (`no_console_suspend` diagnostic), the shared
`expo-build-1000` builder hit 98% disk and its cleanup deleted the rung-10
initramfs template chain: `initramfs/nothing-bootimg-exactphone-n-silver-rung10-*/root`
are all gone, including the shared source
`...-system-freeze-from-290-291/root`. Because every candidate root is a
`cp -a` of the previous one back to a base whose root is also deleted, the
template is not directly recoverable. Freed ~40 GB of my old rung-10 kernel
`out/`+`worktrees/` (328/329 and 320–327) to 96% used / 80 GB free. Durable
inputs that survive: the SGM-force vendor modules
(`probes/nothing-4a-pro/vendor-modules-with-sgm-force-060c`, `msm_drm.ko`
`b40f4f88` ✓, `dwc3-msm.ko`, `modules.load` `182bf322`, 183 files) and the
base boot images (initramfs baked into the kernel Image, so not extractable).
NOT recovered to matching hashes: base `expose-tool` (`a9ee3ff4`; artifacts has
a different `2ab6741b`), `expose-modules.load` (`98cd850a`), and the 291 base
host (`6d7b1595`). Since the build overwrites `expose-init`/host/`expose-rc`
anyway, a fresh image only needs `lib/modules` + `expose-tool` +
`expose-modules.load` + the noncredit JSON from the template, so a **re-baseline**
onto a newly assembled root (060c modules + a current `expose-tool` + recompiled
`expose-init` + a rung-10 host) is feasible but changes several `SOURCE_*_SHA256`
pins and the provenance lineage. It should also be tarball-backed-up outside the
auto-cleaned `initramfs/` tree (e.g. under `rung10/`) and the build made
self-healing, or the next disk cleanup will wipe it again. Blocking question for
the owner: free/allocate builder disk (the box is shared and actively cleaned),
accept the re-baseline, or move rung-10 builds to a dedicated Hetzner lane
(`expo-build-450a/b`).

### Builder disk recovered + boot.img repack path (2026-08-23)

Per owner direction, cleared safe build artifacts on `expo-build-1000`: removed
618 stale `kernel/worktrees/*` + 48 `kernel/out/*` (older than 2 days, keeping
the `acm-163` base config seed and all 08-22/23 active other-session builds).
Disk went 79 GB → 1.1 TB free (96% → 33%) after the deletion and `git worktree prune` completed. `kernel/` was the hog (1.2 TB).

Rather than fully re-baseline the deleted initramfs template (needed only for
host/PID-1 changes), candidate 331 — which changes **only the cmdline**
(`no_console_suspend`) — was produced by **repacking candidate 330's boot.img**:
`unpack_bootimg` (header v4, ramdisk size 0 — the initramfs is builtin to the
kernel Image), `tools/bin/mkbootimg --header_version 4 --kernel <extracted> --cmdline "<330 cmdline> no_console_suspend"`, then `avbtool add_hash_footer`
with the exact stock params (`--algorithm NONE --partition_size 100663296
--rollback_index 1757030400 --salt 11bf8868... --prop ...`). Result:
`boot-331.img` SHA-256
`23018bb0521a4d0e04b7cf7e202f8a9e440e6bea5c8480e156ce3d65a99f06ce`, size
100663296, AVB footer valid, `no_console_suspend` present. This is the general
recipe for any cmdline-only rung-10 candidate; it needs no initramfs template
and no kernel rebuild. (A host/PID-1 change still needs the template, i.e. a
re-baseline; deferred until the diagnostic shows a host change is required.)

Candidate 331 (= 330's pm_test=devices + `no_console_suspend`; baked-in tag
remains 330) is staged at
`/home/ccheever/n-silver-rung10-system-freeze-self-disconnect-331` on the
Minisforum. It is expected to wedge like 330, but with the console alive its
ramoops will finally show which device suspend/resume callback hangs. **Blocked
before launch:** the Minisforum `n-silver-phone.lock` is held by another
session's live process (PID 369544, `run-n-clear-rung17b-stage2-step2.sh`), so
the runner correctly refuses. Coordinating with that session; the 331 run is
queued for when the lock frees and the owner is available to recover the
expected wedge.

### Candidate 331 root cause — resume hangs in the msm DSI panel re-init

Candidate 331 (330 + `no_console_suspend`) ran `20260823T220935Z`, wedged as
expected, and — with the console kept alive — its recovery `last_kmsg` finally
shows the whole suspend/resume path. Post-recovery bugreport SHA-256
`9096944a3ded0033b0030486...`; `last_kmsg` SHA-256 `70115e97ee87fea1617db916...`
at `.../runs/20260823T220935Z/post-recovery-bugreport.zip`. Decisive sequence:

- **Suspend completes.** `mode=none` self-disconnect, `PM: suspend entry (deep)`,
  user-space + freezable tasks frozen, `fts_ts_suspend` (touch) powers off
  cleanly, one benign `cesata:0 mode2 entry failed ret:-16` warning, then
  `PM: suspend debug: Waiting for 5 second(s).` — the pm_test=devices
  auto-resume checkpoint. So the entire device **suspend** side works.
- **Resume hangs in the display.** After the 5 s wait, devices resume; when the
  DSI display controller re-inits (`dsi-ctrl-0: IRQ 225 registered`) it then
  emits `*ERROR* dsi-ctrl-0: Command transfer failed` (from
  `dsi_ctrl_dma_cmd_wait_for_done`) **47+ times in a row** and never finishes:
  no `PM: suspend exit`, no `Restarting tasks`. The panel re-initialization
  DMA command transfers time out, so resume never completes and the phone
  hangs.

**This is the true rung-10 blocker: the msm DSI panel resume, not the wake
source.** Earlier reads (328/329/330) were blind because the console suspends
before this point. It is the same wall as candidate 317 (Count: 0 for ~50 ms
then black): bringing the DSI panel back up fails. The wake-source questions
(rtc0/ioctl, deep vs s2idle) are moot until the panel can be re-initialized on
resume. Likely contributors to investigate: DSI PHY/link or panel-reset
sequencing on resume while Exact holds the DRM device resident; whether the
driver's own `sde_kms_pm_resume` modeset restore can run at all with a resident
external DRM master; or a panel power/regulator ordering gap. A fix is
display-driver-level (or a resume strategy that avoids powering the DSI panel
down), not a host/cmdline tweak — so the next step is analysis of the msm DSI
resume path, and a candidate there will need the re-baselined initramfs
template (builder now has 1.1 TB free).

**Cross-session coordination (agreed 2026-08-23):** N-SILVER is shared with the
rung-17b Stage-2 native call-audio session (supervisor **expose-c3**), which
needs N-SILVER as the consenting call peer + TX acoustic recorder for armed
two-way runs — stock, booted, ringing-capable, unwedged. rung-10 wedge-risk runs
drop N-SILVER off USB (needing owner re-plug) and stalled an authorized rung-17b
armed run ~1 hour twice today. Agreed protocol: hold `n-silver-phone.lock` for
the full run; ping expose-c3 before a wedge-risk N-SILVER run and again once
N-SILVER is confirmed back to stock (the "recovered-to-stock" ping, not
lock-free, is the all-clear — the runner releases the lock on wedge-exit while
the phone stays wedged); never run during their armed windows
(N-SILVER+N-PINK+N-CLEAR, ~15 min); the owner arbitrates who goes first.
**rung-10 N-SILVER runs are ON HOLD** pending rung-17b's IMS blocker resolution
or owner arbitration.

### Constraint: the DSI driver is source-less; the fix must be host-side

`CONFIG_DRM_MSM is not set`; there is no in-tree `drivers/gpu/drm/msm/dsi`
source and no vendor/techpack display source on the builder. `msm_drm.ko` is a
stock prebuilt (`b40f4f88`). So the failing `dsi_ctrl_dma_cmd_wait_for_done`
resume path **cannot be patched in the driver** — there is no source. The fix
must therefore be one of:

1. **Exact-driven post-resume panel re-init (most promising).** Now that system
   suspend/resume is proven to run up to the DSI step, have the resident Exact
   host perform a full atomic modeset after `PM: suspend exit` — disable then
   re-enable the connector/CRTC — to force a clean panel re-init instead of
   relying on the driver's automatic restore (which hangs while Exact holds the
   DRM device resident). Candidates 297–317 tried atomic `ACTIVE=1` wake submits
   and blocked, but those were *without* a completed system suspend/resume; this
   is a materially different starting state. This is a host change (needs the
   re-baselined initramfs template) plus more N-SILVER wedge-risk runs.
2. **A suspend that never powers the DSI panel down.** Rejected as a rung-10
   solution: the rung explicitly requires the screen to go off, so keeping the
   panel powered does not satisfy it.
3. **Obtain the Nothing/Qualcomm vendor display source** to patch the DSI resume
   directly — an external dependency, out of scope for autonomous work.

Path 1 is the recommended next direction. Prerequisites before it can run:
(a) re-baseline the deleted initramfs template (builder now has 1.1 TB free) so
a host change can be built; (b) coordinate N-SILVER access with the rung-17b
VOICE session (expose-68), which also needs N-SILVER (auto-answer) and whose
runs contend for the same phone.

### Build-env RECOVERED (2026-08-24) — template extracted from the boot.img

The deleted rung-10 initramfs template was recovered **exactly** from the
candidate-330 boot.img (the initramfs is a gzip CPIO baked into the kernel
Image: `unpack_bootimg` → find gzip magic → `zlib` decompress the blob starting
`070701` → `cpio -idmu`). This recovered every file including the 3 FocalTech
touch modules (`ft3683g`, `spi-msm-geni`, `touchpanel_event_notify`) that
existed nowhere else on the builder, plus `expose-tool` `a9ee3ff4` and
`expose-modules.load` `98cd850a` (both matching the original pins). Backed up
durably at `~/expose-build/rung10/rung10-initramfs-template-recovered.tgz` and
placed at source label `bootimg-exactphone-n-silver-rung10-rebaseline-recovered`
(SOURCE_ROOT + the 330 boot.img `fc625ea4`). The re-baselined build script is
`scripts/build-nothing-phone-exact-rung10-system-freeze-rebaseline.sh` (SOURCE_*
pins set to the recovered root: init `71e88448`, host `b7153014`, tool
`a9ee3ff4`, payload `04673e5b`, modules `98cd850a`, boot `fc625ea4`). rung-10
candidates can be built again. Method recorded for reuse. Superseded recipe
below (kept for reference):

### Re-baseline recipe (superseded by the exact recovery above)

The deleted rung-10 initramfs template is fully reconstructable on
`expo-build-1000` — every input survives or is extractable:

- **Base root (lib/modules + expose-modules.load):** the shared ancestor
  `initramfs/nothing-bootimg-exactphone-n-silver-rust-drm-sgm-force-45s-acm-163/root`
  survives and has `expose-modules.load` = `98cd850a` (the exact rung-10
  `SOURCE_MODULE_LIST_SHA256`) plus the vendor `lib/modules/*.ko` set and
  `expose_sgm_force_regulators.ko` in `expose-extra-modules/`.
- **expose-tool:** `rung10/artifacts/expose-tool-291` = `a9ee3ff4` (the exact
  rung-10 `SOURCE_TOOL_SHA256`).
- **expose-init:** regenerate by compiling git `c2b5bcec` (the build already
  does this → `c8d70683`); overwritten by the integrated PID-1 anyway.
- **expose-exact-native-host-gate / expose-rc:** overwritten by the build from
  `HOST_BINARY` / `PAYLOAD`, so the template copies are placeholders.
- **expose-noncredit-image.json:** present in surviving sibling roots
  (`nothing-bootimg-npink-rung20-sensor-ui-from-acm163-033/root`).
- **3 touch modules (`ft3683g.ko`, `spi-msm-geni.ko`,
  `touchpanel_event_notify.ko`):** not on disk anymore, but extractable from
  the stock `firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs`
  (or `.../ota-extract/.../vendor.img`) via erofs-utils; match by the sizes in
  the 330 `builtin-initramfs.manifest` (spi-msm-geni 119192, touchpanel 12608,
  ft3683g …). rung-10 needs these for FocalTech touch (`fts_ts`) over SPI.

Recipe: copy the acm-163 base root → add the 3 touch modules to
`expose-extra-modules/` → install `expose-tool-291` → set the rung-10 build's
`SOURCE_LABEL`/`SOURCE_*_SHA256` to this reconstructed root → the existing
self-disconnect build script does the rest (recompiles `expose-init`, installs
the host + payload). Validate via a clean kernel build + AVB (bootability itself
can only be confirmed on N-SILVER, which is on hold for the voice session).
Because re-baselining only adds value once the host fix exists (a re-baselined
image without the fix just reproduces 330), the logical order is: design the
Exact-driven post-resume re-init host change first, then re-baseline + build it.

### Source analysis of NothingOSS display-drivers (2026-08-25) — mechanism confirmed, no host fix

Read the published Nothing display driver source (NothingOSS
`android_kernel_msm-6.1_nothing_sm7635`, branch `sm7635/b/mr_Frogger`,
"Frogger-B4.1"; kernel 6.1.157 — OLDER than our device's 6.6.92-android15/SM7750
`sun`, so informative-not-matching). Findings:

- Our builds do NOT use this repo: our kernel base is Google AOSP GKI
  `android.googlesource.com/kernel/common` (android15-6.6, commit 3637f4904) and
  the vendor modules are the device's own stock prebuilts (`vermagic
  6.6.92-android15-8`, build 2601281407). The problematic `msm_drm.ko` is the
  current shipped binary; no matching source is published (only this 6.1/sm7635).
- `sde_kms_pm_resume()` already restores the display by replaying the saved
  pre-suspend state via `drm_atomic_helper_commit_duplicated_state()` — a full
  modeset that re-enables the panel. So candidate 332's Exact-driven full-modeset
  re-init was redundant AND unreachable (the kernel does it first, inside
  `dpm_resume`, and hangs there before returning to userspace).
- `dsi_ctrl_dma_cmd_wait_for_done()` waits on the `cmd_dma_done` completion; on
  timeout it checks hardware status. Our device takes the else branch
  ("Command transfer failed") = the DMA-done bit is NOT set in hardware, i.e.
  the DSI command engine's clocks/PHY are not operational when the resume's
  modeset sends panel-init commands. First enable at boot works; the RE-enable
  after power-down fails to re-init the DSI clocks/PHY — a driver-internal
  clock-ordering defect.
- Only in-tree bypass is `cont_splash`: both `sde_kms_pm_suspend`/`_resume`
  early-exit when an encoder is in continuous-splash. That keeps the panel ON
  (no screen-off, fails the rung) and needs a bootloader splash handoff we do
  not drive. Every path that truly powers the panel down hits the same broken
  re-enable. Keeping DSI clocks force-voted across the off/on would need a driver
  clk handle (not available to userspace) and would mean the panel is not truly
  powered down anyway.

**Net:** confirmed there is no host-side (userspace or GKI-base kernel) fix. The
fix is a change in the source-less vendor `display-drivers` DSI resume/clock path
for OUR build. This SHARPENS the Nothing request: we can now name the exact
defect — "after a display power-down the DSI command DMA does not complete on
re-enable (`dsi_ctrl_dma_cmd_wait_for_done` HW timeout in the
`sde_kms_pm_resume` restore commit); first boot enable works, re-enable fails —
DSI clock/PHY re-init on resume." Request the `display-drivers` source (or a
fixed `msm_drm.ko`) for build 2601281407 (6.6/android15/SM7750 `sun`), which
Nothing has not published (only the older 6.1/sm7635 tree).

### DECISIVE: the resume hang is IN-KERNEL and unreachable from userspace (2026-08-25)

Candidate 332's recovery `last_kmsg` is blind (ends at `Suspending console(s)`;
332 lacked `no_console_suspend`), but combined with candidate 331 it settles the
architecture. In 331 (console alive) the resume flooded
`dsi-ctrl-0: Command transfer failed` and NEVER reached `PM: suspend exit` /
`Restarting tasks` — i.e. the kernel hangs inside `dpm_resume` at the msm_drm
DSI device `.resume` callback and **never returns control to userspace**.
Therefore candidate 332's Exact-driven re-init **could not run at all**: that
code executes only after `fs::write("/sys/power/state","mem")` returns, and the
kernel resume never returns. **No userspace/Exact fix can address an in-kernel
resume hang in a source-less driver.** This retroactively explains why the
full-modeset re-init wedged identically — it was architecturally unreachable.

**Bottom line for rung 10 via real system suspend:** blocked by an in-kernel,
source-less (`CONFIG_DRM_MSM` unset; `msm_drm.ko` prebuilt) DSI panel-resume
hang that neither a kernel patch (no source) nor a userspace fix (control never
returns) can reach. The sibling userspace-DPMS family (288-317) hits the same
wall from the other side — the DSI panel can be enabled once at boot but not
reliably re-enabled after a disable (317: Count: 0 for ~50 ms then black; the
315-317 kernel-worker got `ACTIVE=1` accepted yet the panel still died). So the
fundamental blocker is the source-less DSI driver's inability to reliably
re-enable the panel after it is powered down, by ANY trigger.

**Viable paths (all external/hard), recommendation:**
1. Obtain the Nothing/Qualcomm vendor display (techpack) source and patch the
   DSI resume/re-enable — the only real fix, an external dependency.
2. A screen-off that never powers the DSI panel down — rejected (rung requires
   the screen to go off).
3. **Bank the milestone and pause rung 10** (recommended): the `-EBUSY` blocker
   is solved and real suspend entry is proven; the remaining blocker is a
   source-less driver defect. Resume when vendor display source is available.

Do NOT spend more owner recovery cycles on userspace-side suspend/resume
candidates for this device — the ceiling is proven. (The pre-built `333-nocon`
repack was NOT run for this reason: it would only re-confirm the in-kernel hang.)

### Candidate 332 (fix attempt 1: Exact-driven full-modeset re-init) — wedged

First fix attempt: image flag `resume-reinit=full-modeset` makes the post-resume
wake drive ACTIVE=0 (`deactivate_crtc_nonblocking`) then a full ACTIVE 0->1
atomic modeset (`present_with_cadence(Full)`) to force `dsi_display_disable`->
`enable`. Built on the recovered template (host `6147e71a`, PID-1 `d21e44ce`,
boot.img `2cd75822`, pm_test=devices + mem + resume-reinit=full-modeset), native
tests 29/29. Run `20260824T232040Z` reached Count: 0 and self-disconnected
(ACM close 23:21:17Z) then wedged — no reattach, `stage0_control_done_not_seen`
23:35:52Z. So the full-modeset re-init did NOT cleanly recover the display,
consistent with the clock/regulator/power-domain hypothesis (a modeset alone
doesn't fix a DSI whose clocks/power weren't re-established by pm_resume).
MISTAKE: 332 was built WITHOUT `no_console_suspend`, so its ramoops may be blind
past console-suspend again; the post-resume reinit markers go to `/dev/kmsg`
(console resumes after the pm_test auto-resume) so they MAY still be captured.
Next: read 332's recovery `last_kmsg` (did `wake=display-reinit-modeset-accepted`
appear, or did the modeset hang?); if blind, cheaply REPACK 332 with
`no_console_suspend` (cmdline-only, no rebuild) for a fully-visible re-run. If
the modeset confirms it hangs on the DSI, the fix must address the DSI
clock/power state (not just a modeset) — the harder direction. N-SILVER needs
physical recovery.

### Deeper resume analysis (331) — likely a clock/regulator/power-domain issue

Reading the 331 resume window between the pm_test `Waiting for 5 second(s)` and
the DSI failures: resume DOES reach the display — the touch driver gets a panel
resume notification (`fts_panel_notifier_callback: Notification type:2 ...
resume notification pre commit`) and `dsi-ctrl-0: IRQ 225 registered` — then
the `Command transfer failed` flood begins. But that window is dominated by a
large flood of `sync_state() pending` and `deferred probe pending` for clock
controllers, rpmh-regulators, remoteprocs (adsp/cdsp/mss/wpss), cameras, etc.
The minimal stage-0 boot never completes those probes/sync_state, so
clock/regulator state is likely conservative. The panel came up fine at *boot*
(Exact's initial modeset), so the DSI clocks/power were available then; after
`pm_suspend` powers them down, `pm_resume` cannot re-establish the DSI command
path — most plausibly because the display power-domain/clock/regulator votes
that a full Android userspace would have finalized (via sync_state) are absent
in the minimal environment.

Implication for the fix: a pure Exact-driven post-resume atomic modeset may
NOT be sufficient — if the DSI's clocks/regulators aren't voted up, the modeset
commands fail the same way. Candidate fix directions to weigh (all need
N-SILVER validation, currently on hold):
1. Before suspend, ensure the display power-domain/clock/regulator votes are
   held (e.g., keep a runtime-PM/clk reference on the DSI/MDSS path) so resume
   restores them — may require driver cooperation not available (source-less).
2. Complete the relevant sync_state/probe (bring up the MDSS/DSI consumers)
   before the suspend so resume has a fully-established power state.
3. Exact-driven full modeset after resume (original plan) — try it, but the
   analysis above lowers confidence it alone fixes the clock/power gap.
This deserves focused investigation as the next work block; it is not a
one-line change.

The inline N-SILVER Cynthion is still present on the Minisforum as USB
Analyzer `1d50:615b`, flash UID `2a3a4adf30c460de`, on `usb:7-1`. Its gateware
currently exposes analyzer protocol 0, however, and `/dev/bus/usb/007/003` is
write-enabled only for the active physical-console identity (`gdm-greeter` at
the last check). The installed `TAG+="uaccess"` rule intentionally does not
grant an SSH session control-transfer access. Although the r1.4 analyzer can
disconnect TARGET-A VBUS and reconnect it to TARGET-C, there is therefore no
legitimate SSH-only VBUS recovery path in the current console state. Do not
run an unqualified Cynthion command or weaken the host-wide USB permissions.
This was rechecked while preparing candidate 316: `gdm-greeter` still owns the
only added read/write ACL, while the SSH user has read-only access.

Nothing's supported frozen-phone recovery is to hold the power button for at
least 15 seconds; its alternative force-restart instruction is to hold Power
and Volume Up together until the Nothing logo appears. See Nothing Support's
[turn-on/restart](https://support.nothing.tech/hc/en-us/articles/43227867507089-How-do-I-turn-on-restart-the-Phone)
and [force-restart](https://support.nothing.tech/hc/en-us/articles/33944056907793-How-do-I-force-restart-Nothing-Phone)
instructions. Start with the power-only action on N-SILVER, then wait for its
exact ADB or fastboot serial before doing anything else.

## Completion procedure

**Immediate blocker (2026-08-23):** N-SILVER is electrically absent after
candidate 328's phone-self-disconnect run and requires the owner's physical
recovery before anything else. Hold Power for at least 15 seconds (or Power +
Volume Up until the Nothing logo), then wait for the exact ADB or fastboot
serial `00339362A000940`.

0. DONE 2026-08-23: candidate 328's `last_kmsg` was captured
   (`.../runs/20260823T080330Z/post-recovery-bugreport.zip`) and localized the
   failure — `mode=none` reached LPM, s2idle entered, but rtc0 never woke it.
   The next candidate (329) therefore uses deep suspend (`mem`/S3) with the same
   `mode=none` self-disconnect; it is a smaller wake-source change, not a
   redesign.
1. Reconfirm N-SILVER serial `00339362A000940`, stock build `2601281407`, slot
   `_a`, completed boot, and `usb:3-2` over several spaced ADB probes.
2. Retain candidate 317's `20260819T150146Z` and `20260819T210021Z` evidence as
   the classified software-marker false positive; do not rerun 311–317.
   Candidate 328 is a classified failure with no rung credit, but keep its
   `mode=none` self-disconnect: it is the proven way past the dwc3 `-EBUSY`.
   Candidate 329 changes only the suspend state to `mem` (deep) to get a working
   rtc0 wake. Remember the safety asymmetry: an aborted suspend leaves the phone
   alive, but an entered-and-unwoken suspend hangs it and needs physical
   recovery — run wake experiments only with the owner present.
3. **Attended acceptance remains the credit path.** Start candidate 327 with
   `--execute-attended` (physical-unplug policy), or a self-disconnect
   successor with `--execute-attended` once step 0 proves the freeze/wake
   completes. After the live Count: 0 readiness marker, follow the runner's
   on-screen instructions for that policy. Count: 0 is the final live cue.
4. Directly observe a fully off display for about five seconds and the same
   Count: 0 on wake without another-state flash. Tap Increment once and require
   Count: 1 plus one short physical haptic click, then tap DONE.
   If Count: 0 has not returned within 20 seconds, or the phone starts to
   reboot, the runner retains the failed host, waits for the pinned token,
   replays the selected checkpoint set, and sends the exact original error over
   the restored bounded ACM path before PID 1 exits.
5. Require bounded replay of the real `freeze`/rtc0 return, retained
   gadget/USB-wakeup policy, out-fence Count: 0 redraw, first post-wake
   transaction, the policy-specific link drop/restore proof (physical unplug +
   local DONE, or phone-self-disconnect), independent Minisforum ACM
   close/reopen and serial-bound reconnect token, candidate identity, and
   exact stock Android postflight. Treat the phone-side UDC string as
   diagnostic-only; it is not the physical-link admission authority.
6. Record those observations in the run's `review.txt`, update LLP 0157 §10,
   and move this ticket to `issues/closed/` only after exact stock postflight.

The runner accepts ACM only on physical port `3-2`; this preserves the device
pin across temporary boots and recovery.
