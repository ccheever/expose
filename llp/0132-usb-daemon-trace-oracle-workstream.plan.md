# LLP 0132: USB Daemon Trace Oracle Workstream

**Type:** Plan
**Status:** Draft
**Systems:** USB, Input, Stage0, Reverse Engineering, Tooling, D6
**Author:** Charlie Cheever / Claude
**Date:** 2026-05-01
**Related:** LLP 0114, LLP 0116, LLP 0118, LLP 0120, LLP 0122, LLP 0126, LLP 0128, LLP 0129, LLP 0130, LLP 0131, LLP 0133, docs/pixel-display-path-decision.md, docs/nothing-phone-4a-pro-display-path-decision.md, docs/pixel-usb-host-static-findings.md, docs/nothing-phone-usb-host-static-findings.md

## Summary

This LLP defines a third lane for the D6 USB keyboard blocker: capture the stock vendor USB daemon's runtime behavior under stock Android and use those captures as a deterministic oracle that drives clean stage0 payload deltas. The daemon does not run inside Expose. We treat it as a black-box oracle, not as a runtime dependency.

This is the same pattern that the Pixel/Nothing display work used with the stock SDM (Snapdragon Display Manager) oracle: capture the stock-side state and behavior under conditions where it works, decode the smallest reproducible side effects, then replay those side effects from stage0 with no Android scaffolding underneath.

This lane runs in parallel with LLP 0128 (static decompile) and LLP 0129 (Cynthion bus-side analysis). All three feed the same D4 payload backlog. None of them ships into the Expose runtime.

For background on what the vendor HAL is and why Expose is using these three workstreams to learn its behavior rather than running it directly, see [LLP 0133](./0133-vendor-hal-and-learning-the-dance.explainer.md).

## Motivation

The current USB host blocker is described in LLP 0128 and the two USB host static findings notes. Nothing's UCSI `data_role=host` write reaches the UCSI swap machinery and is rejected with `ECOMM` from the partner/PPM layer. Pixel role-write attempts produce no xHCI child, no HID, and no Caps Lock LED. Static decompile has narrowed candidates but has not yet named a single side effect that flips the outcome.

The stock vendor USB daemon does flip the outcome on both phones. On Nothing it is `vendor/bin/hw/android.hardware.usb-service.qti` (and the gadget-service variant). On Pixel it is `vendor.usb` HAL services backed by Google + Qualcomm USB libraries. Both have already been pulled out of the stock OTA and listed in the static findings docs.

A black-box trace oracle answers questions that pure static analysis cannot:

- **Exact ordering and timing** of sysfs writes, ioctls, property updates, and binder calls during a successful gadget-to-host transition.
- **Conditional reads.** Which `/sys` files does the daemon read first and what does it gate on? Stage0 has been guessing at readiness; the trace will name the actual gate.
- **Hidden writes.** Files we have not yet written to that the daemon does write to under load.
- **Property and uevent dependencies.** Which `setprop`/uevent the daemon waits on, in what order.
- **Retries and timing windows.** Whether the daemon polls, sleeps, or reacts to async kernel events.

The point is not to learn the daemon's algorithm in the abstract. The point is to produce a **concrete, ordered, reproducible action list** that stage0 can replay, and to do it with less ambiguity than a sysfs ladder probe.

## Boundaries

### In scope

- Boot stock Android, or an admitted stock-equivalent observability image, on a target phone with sufficient root/debug to attach observability tooling.
- Capture USB daemon behavior during four scripted scenarios per phone: idle no-hub, hub-attach, key press, gadget-to-host transition.
- Capture both kernel-side and userspace-side traces with timestamps that line up.
- Decode captures into clean, ordered action lists (sysfs writes/reads, ioctl numbers, property keys, binder method names without payloads).
- Use the action list to write small bounded D4 stage0 payloads that replay the deterministic subset.
- Compare replay results against (a) the original stock trace, (b) static decompile candidates from LLP 0128, and (c) bus-side evidence from LLP 0129 once Cynthion lands.
- Identify which actions are deterministic (always run in the same order) versus conditional (depend on state we cannot reproduce in stage0).

### Out of scope

- Running the vendor USB daemon inside Expose at runtime. Not in stage0, not in a sandbox, not behind a binder shim. If that ever becomes the chosen architecture it is a separate decision and a separate LLP.
- Running `hwservicemanager`, `servicemanager`, `vndbinder`, the property service, or any other Android HAL infrastructure inside Expose.
- Shipping the daemon binary, its libraries, decompiler databases, or pseudocode to the repo.
- Replacing or shimming Cynthion or static decompile. Those lanes continue.
- Persistent-storage modifications. Trace captures live under `expose-build/` like other oracle bundles, not under repo paths.

## Provenance Rules

LLP 0118 applies in full. Treat the daemon binary, its libraries, captured traces that include proprietary symbol output, and any decompiler output as local-only tainted artifacts.

The repo may contain:

1. The capture recipe (which tools, which trace points, which scenario script).
2. Capture artifact hashes and source paths under `expose-build/`.
3. Clean summaries: ordered action lists with sysfs paths, ioctl numbers, property keys, file open paths, and durations. No symbol dumps, no decompiled function bodies, no large grep windows from proprietary binaries.
4. Stage0 payload deltas derived from the action list.

When a finding comes from the daemon binary's symbols or strings, record it as an observation against an upstream open-source counterpart wherever possible (CodeLinaro Qualcomm USB HAL for Nothing, AOSP USB HAL for Pixel-shaped paths). The Nothing static findings note already does this for `Usb.cpp`; do the same here.

## Capture Stack

### Stock-equivalent observability gate

The trace oracle is useful only when the captured software path is equivalent to
stock Android's working USB host path. Before a phone enters this lane, record an
observability decision:

- `admitted-stock`: same stock vendor image, same USB HAL/service binary, same
  kernel/modules, same build fingerprint, and enough root/debug access to trace.
- `admitted-stock-equivalent`: a modified image is used only to add
  observability, and the decision records hashes showing the USB daemon, vendor
  libraries, kernel/modules, and relevant init policy match the stock baseline.
- `comparison-only`: useful for learning tooling, but not accepted as a stock
  oracle because GSI/userdebug/root changes may alter the USB daemon, kernel, or
  policy path.
- `deferred`: no acceptable observability path exists; use LLP 0128 and LLP
  0129 for that phone instead.

Pixel observability is therefore a decision spike, not an open-ended task. The
Pixel lane does not start scenario capture until it has an `admitted-stock` or
`admitted-stock-equivalent` decision. If the only available Pixel path is GSI or
another non-stock userspace, that capture is labeled `comparison-only` and cannot
drive a stage0 replay by itself.

### Per-phone preconditions

- A boot of stock Android, or a recorded stock-equivalent observability image,
  with enough access to run the capture tools. Pixel 10 Pro XL on stock
  production is locked down; a GSI/userdebug boot is comparison-only unless the
  observability decision proves the stock USB daemon, vendor libraries,
  kernel/modules, and relevant policy path are preserved. Nothing already runs
  with KernelSU on Pink and has tooling per LLP 0126.
- A serial-pinned ADB session per phone (LLP 0126).
- Known-good USB topology: powered hub plus the same Dell KB216 / NK87 keyboards used in current D4 runs.
- Wallclock-aligned host capture (laptop side) for cross-correlation.

If a target phone cannot be traced through an admitted stock-equivalent path,
that phone defers to the static decompile lane and Cynthion. Trace-oracle lane
is gated on observability access and stock equivalence, not on policy.

### Tooling matrix

Use the smallest tool that answers the question per scenario. Combine when helpful.

- **`atrace` / `perfetto`** with the `usb`, `power`, `binder_driver`, `freq`, `sched`, `disk` categories. Captures kernel trace events plus userspace systrace markers. Stock Android already supports this.
- **`ftrace function_graph`** scoped to `dwc3*`, `xhci*`, `ucsi*`, `typec_*`, `pmic_glink*`, `tcpci*`, `max777*`, `usb_role_*`, `goog_role_sw*`. Gives the kernel-side ordering at function granularity.
- **`kprobe`/`kretprobe`** on the specific entry points named in LLP 0128 candidates: `ucsi_dr_swap`, `ucsi_send_command`, `dwc3_set_mode`, `xhci_plat_probe`, `goog_usb_role_sw_set`, `pmic_glink_send`. Kprobes survive when we want lighter-weight than full function_graph.
- **`strace -ff -e trace=openat,read,write,ioctl,futex,nanosleep -tt`** attached to the USB HAL service PID. Captures the userspace side: sysfs path, fd, ordering, ioctl numbers, sleep durations.
- **`bpftrace`** where available. For tightly-scoped probes that combine kernel and userspace timing without ftrace's scope creep.
- **`logcat -b all`** for the whole window with `vendor.usb`, `qti.usb`, `dwc3`, `tcpc`, `ucsi`, and `pmic_glink` tags.
- **`dumpsys usb` snapshots** at scenario boundaries, plus `/sys/class/typec/`, `/sys/class/usb_role/`, `/sys/class/power_supply/`, `/sys/bus/typec/`, `/sys/devices/.../dwc3/`, `/sys/class/regulator/`.
- **`dmesg --time-format=iso`** for kernel messages aligned to the wallclock used by the userspace traces.
- **A monotonic-clock marker file** written by a tiny shell wrapper at every scenario boundary so we can stitch traces.

### First-capture discipline

The tooling matrix is a menu, not a license to enable everything at once. The
first usable capture for a phone should use one primary dynamic tracer per
scenario plus low-risk boundary logs:

| Scenario | Primary dynamic tracer | Support artifacts |
| --- | --- | --- |
| `idle_no_hub` | none | manifest, `dumpsys usb`, sysfs snapshots, `logcat`, `dmesg` |
| `hub_attach` | `strace` on the USB HAL/service PID | manifest, `dumpsys usb` before/after, `logcat`, `dmesg` |
| `key_press` | `strace` on the USB HAL/service PID | manifest, `getevent -lt` if safe, `logcat`, `dmesg` |
| `gadget_to_host` | `strace` on the USB HAL/service PID | manifest, `dumpsys usb`, sysfs before/after, `logcat`, `dmesg` |

Escalate to ftrace, kprobes, bpftrace, or function graph only when the first
decode leaves a named question that userspace tracing cannot answer. Heavy
kernel tracing is a second pass, not the default first pass.

### Scenario script

A single shell script, run on the phone, parameterized per scenario:

1. **idle\_no\_hub** — phone alone, baseline state. 30s capture.
2. **hub\_attach** — operator plugs the powered hub with keyboards already attached. Capture starts ~3s before plug-in, ends 10s after enumeration completes.
3. **key\_press** — once enumerated, operator presses Caps Lock twice with a 1s gap. Capture starts ~1s before, ends 3s after.
4. **gadget\_to\_host** — phone starts in USB device mode (gadget bound, MTP-style), operator forces a role swap by attaching the hub. Capture covers the full transition window. This is the scenario that maps to the actual D4 payload shape.

Each scenario writes a manifest with: scenario name, start/end monotonic timestamps, hashes of all capture artifacts, kernel build, vendor build fingerprint, hub identity, cable identity.

Control path is part of the scenario, not an implementation detail. Because the
phone has one primary USB-C port, each scenario must say whether control remains
available through Wi-Fi ADB, a pre-started on-device capture script with
post-run retrieval, a dual-channel dock, or attended reconnect after the window.
If the scenario needs cable movement, a keyboard press, or visual confirmation,
it is attended until LLP 0131 provides validated automation for that exact
physical step.

LLP 0131 is especially relevant to `hub_attach` and `key_press`: once its
camera/button phases are validated, the rig can provide precise scenario
boundary screenshots and repeatable button/chord recovery. It does not make USB
role or hub movement unattended unless its USB-switch design has also been
validated for the topology in the run capsule.

## Decode Pipeline

For each capture, produce a single text artifact named `actions.txt` with one line per observable action, in monotonic order:

```text
+0.000   sysfs.read   /sys/class/typec/port0/data_role
+0.001   sysfs.read   /sys/class/typec/port0-partner/supports_usb_power_delivery
+0.012   property.set sys.usb.controller=c400000.dwc3
+0.014   sysfs.write  /sys/class/typec/port0/preferred_role  source
+0.041   ioctl        fd=23 cmd=0xc008551b   /dev/ucsi  (cmd_name=UCSI_SET_UOR if upstream-named)
+0.062   sysfs.write  /sys/class/typec/port0/data_role     host
+0.103   kernel.func  ucsi_dr_swap          (entry, cpu=4)
+0.140   kernel.func  ucsi_send_command     (entry, cpu=4)
+0.187   kernel.func  ucsi_send_command     (return, ret=0, cpu=4)
+0.188   kernel.func  ucsi_dr_swap          (return, ret=0, cpu=4)
+0.412   sysfs.read   /sys/class/typec/port0/data_role  -> host [host]
```

`actions.txt` is the deliverable. It must:

- Use upstream symbol names where they exist (UCSI commands, dwc3 functions, kernel typec class).
- Strip vendor symbols that contain proprietary information; use opaque labels (`vendor.usb.policy.transitionA`) where the operation is observable but the symbol is taint.
- Round timestamps to milliseconds for clarity, but keep microsecond precision available in a sibling `actions.raw.txt` for diff work.
- Be diffable. A successful `gadget_to_host` and a stage0 attempt at the same scenario should produce two `actions.txt` files that can be read side by side.

A second artifact, `gates.txt`, lists every conditional read with its observed value and which subsequent action depended on it. Stage0 needs this to know what to wait on, not just what to write.

## Replay Into Stage0

For each scenario that produces a usable `actions.txt`:

1. Identify the **deterministic core**: actions that always appear in the same order across multiple captures of the same scenario. These are mandatory.
2. Identify the **conditional core**: actions whose presence depends on a state read. These become wait-then-write blocks.
3. Identify the **noise**: actions that vary run to run and are not mirrored in kernel state changes (logging, telemetry, internal locks). Drop.
4. Translate the deterministic + conditional core into a single bounded RC under `src/phase0/nothing-builtin-init/payload/` (or the Pixel equivalent), named with the scenario and capture date.
5. Run that RC under the LLP 0120 evidence channel, with the same durable-marker discipline as current D4 runs.
6. If the result diverges from the stock action list, the diff names the next investigation target. Examples: a sysfs write that returns `ECOMM` in stage0 and `0` in stock means the gate state is different, not that the write itself is wrong.

This loop ratchets: each replay produces a more detailed gate map, which produces a tighter replay, which feeds back into LLP 0128's candidate list and LLP 0129's bus-side validation.

## Cross-Lane Calibration

Trace-oracle work feeds and is fed by the other two USB lanes:

- **vs LLP 0128 (static decompile):** when static decompile names a function, the trace oracle confirms whether that function actually runs in the success path and what arguments it sees. When the trace oracle observes an opaque vendor symbol, static decompile decides whether to spend effort decoding it.
- **vs LLP 0129 (Cynthion):** when stage0 replays the action list and Cynthion sees the same bus-side packet sequence as stock, the replay is correct. When Cynthion sees a divergence, the replay missed an action or got an order wrong.
- **vs LLP 0120 D4 runs:** trace-oracle deltas land in the D4 payload backlog, not as a separate execution path. The phone validation lane runs at most one new action group per run.

## Pixel Lane Plan

1. Complete the stock-equivalent observability decision spike for Pixel 10 Pro XL. Options include a rooted/unlocked production image whose USB path hashes match stock, a temporary stock-equivalent image that changes only observability, or a separate Pixel test phone. A GSI/userdebug path is `comparison-only` unless it preserves the stock USB daemon, vendor libraries, kernel/modules, and relevant policy path. Without an admitted path, this lane defers to LLP 0128 and LLP 0129 for Pixel.
2. Capture the four scenarios with the powered hub plus Dell KB216. Pixel HAL is `vendor.usb` plus Google role-switch glue plus Qualcomm USB modem glue; capture targets are listed in `docs/pixel-usb-host-static-findings.md`.
3. Decode. Particular attention to: `goog_usb_role_sw` write timing, MAX77779 PMIC SPMI register writes (the modules stage0 omits today), `dwc_dptx` / DisplayPort altmode clear sequence, `desired_role` writes on `c450000.usb3`.
4. Replay into a single new D4 RC. Compare result to current `expose-drm-pixel-card0-typec-ladder-screenonly-display-first.rc` family.

## Nothing Lane Plan

1. Capture on Pink first (KernelSU root already), Clear second once observability is verified. Use the existing run 163 baseline as the starting state for the gadget-to-host scenario.
2. Capture targets are listed in `docs/nothing-phone-usb-host-static-findings.md`. Particular attention to: `pmic_glink` IPC traffic, UCSI command sequence around `UCSI_SET_UOR`, FSA4480 mux state, `dwc3-msm` host-mode entry, EUD detach behavior, and any vendor.usb HAL reads that gate the role swap that we have not yet captured.
3. Decode. Diff the action list against the upstream `Usb.cpp` actions already mapped in the static findings note. Anything in the binary trace that does not appear in upstream is the proprietary portion worth investigating.
4. Replay into a single new D4 RC. Compare result to runs 168/178 (the most recent ECOMM ladder). The replay should explain why those writes return `ECOMM` from the partner/PPM layer.

## Known Risks

- **Timing variance.** A daemon trace may include in-process retries, internal timers, or jitter that does not survive replay. Mitigation: capture the same scenario multiple times and only treat actions as deterministic when they recur with the same ordering.
- **Hidden state.** Some daemon decisions key off Android-side state we cannot reproduce in stage0 (property values from other services, binder callbacks, in-memory state from earlier calls). Mitigation: gates.txt makes those visible; either reproduce the precondition or accept the action as conditional.
- **Selinux / permission asymmetry.** A trace captured under stock Android with SELinux enforcing will include actions that succeed for the daemon and would fail from a different context. Stage0 runs without Android SELinux; verify each replay write actually lands.
- **Observer effect.** ftrace, function_graph, and kprobes can change timing enough to mask race conditions. Keep the first capture light, then capture a targeted second pass with and without heavy kernel tracing only when the first decode names a kernel-side question.
- **Replay drift over OTA.** The action list captured today may not match a later vendor build. Each oracle bundle is dated and pinned to a vendor build fingerprint; replay code is annotated with which capture it derives from.
- **Decompile bleed-through.** It is easy to accidentally capture and stash decompiler output if a tool dereferences vendor symbols. Strip vendor symbols at the decode step, not at the publish step, and write clean summaries against upstream counterparts.

## Success Criteria

This workstream has two meaningful milestones. Do not treat M1 as a failure just
because it has not yet improved stage0.

- **M1: capture and decode.** A single scenario is reproducibly captured on a
  target phone with clean `actions.txt` and `gates.txt` deliverables, and the
  manifest is strong enough for another operator to repeat the capture.
- **M2: replay advancement.** A stage0 replay of that scenario reaches at least
  one observable advancement that current D4 runs do not: xHCI child appears,
  key reports flow, Caps Lock LED responds, or `port0/data_role=host` succeeds
  without `ECOMM`.
- The replay artifact is small and reviewable: one RC file, one decode, one
  diff.
- The same approach works on the second phone family without rebuilding the
  toolchain, or the document explains why the second family is deferred.

## Open Questions

- Whether a single capture is enough or whether scenarios should be re-captured after every vendor OTA. Probably only the gadget-to-host scenario needs re-capture; baseline scenarios are stable.
- Whether to invest in `eBPF`-based capture on stock builds. Higher signal-to-noise than ftrace, but availability varies by kernel build.
- How much the oracle captures should be replayed verbatim vs translated through LLP 0128 candidates. Default: prefer the replay; use static decompile to explain why a specific replayed action works.

## Exit Criteria

Mark this LLP `Active` when:

1. At least one phone can produce a stage0 D4 run where a USB keyboard generates input events, with the originating payload directly traceable to a captured oracle action list.
2. The action lists for both Pixel and Nothing have been folded back into LLP 0128's candidate state, closing or moving the relevant candidates.
3. The capture recipe is reproducible enough that a fresh phone OTA can produce a refreshed oracle without re-deriving the tooling.

If after a bounded effort no scenario produces a usable replay, mark `Tombstoned` with a short note explaining why (likely: state hidden inside the daemon process and not visible at the trace boundary). In that case, full daemon-as-runtime becomes the next decision to evaluate, and gets its own LLP.
