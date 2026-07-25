# LLP 0132: USB Daemon Trace Oracle Workstream

**Type:** Plan
**Status:** Active
**Systems:** USB, Input, Stage0, Reverse Engineering, Tooling, D6
**Author:** Charlie Cheever / Claude
**Date:** 2026-05-01
**Revised:** 2026-05-02
**Related:** LLP 0114, LLP 0116, LLP 0118, LLP 0120, LLP 0122, LLP 0126, LLP 0128, LLP 0129, LLP 0130, LLP 0131, LLP 0133, LLP 0142, docs/pixel-display-path-decision.md, docs/nothing-phone-4a-pro-display-path-decision.md, docs/pixel-usb-host-static-findings.md, docs/nothing-phone-usb-host-static-findings.md

## Summary

This LLP defines a third lane for the D6 USB keyboard blocker: capture the stock vendor USB daemon's runtime behavior under stock Android and use those captures as a deterministic oracle that drives clean stage0 payload deltas. The daemon does not run inside Expose. We treat it as a black-box oracle, not as a runtime dependency.

This is the same pattern that the Pixel/Nothing display work used with the stock SDM (Snapdragon Display Manager) oracle: capture the stock-side state and behavior under conditions where it works, decode the smallest reproducible side effects, then replay those side effects from stage0 with no Android scaffolding underneath.

This lane runs in parallel with LLP 0128 (static decompile) and LLP 0129 (Cynthion bus-side analysis). All three feed the same D4 payload backlog. None of them ships into the Expose runtime.

For background on what the vendor HAL is and why Expose is using these three workstreams to learn its behavior rather than running it directly, see [LLP 0133](./0133-vendor-hal-and-learning-the-dance.explainer.md).

## Motivation

The USB host blocker is described in LLP 0128 and the two USB host static findings notes. The shape of the problem has changed materially during the work that produced this plan and the next revision should be measured against the current state, not the original framing.

On Nothing (Clear), run 190 isolated `/sys/class/usb_role/a600000.ssusb-role-switch/role=host` as the authoritative DWC3 host-mode trigger: the syscall reports `errno=22`, but the role state changes to `host`, `xhci-hcd.1.auto` is created, and `usb1`/`usb2` appear. Run 194 added the powered-hub topology and observed both Dell KB216 and NK87 enumerated as USB HID/input devices under `xhci-hcd.1.auto`, with `/sys/class/hidraw` and `/sys/class/input` populated. The remaining Nothing-side D4 work is no longer "make USB host work"; it is `/dev/input` synthesis from the enumerated event nodes, display retention after the manual cable switch, and an evdev-to-shell or input-counter loop. The public Type-C class path (`/sys/class/typec/port0/data_role=host`) still returns `ECOMM` from the UCSI/PPM layer, but that is now an explanatory question for static decompile, not a blocker for controller-level host transition.

On Pixel, role-write attempts still produce no `xhci-hcd.*.auto` child, no HID, no Caps Lock LED. Static decompile has narrowed candidates but has not yet named a single side effect that flips the outcome.

The stock vendor USB daemon does flip the outcome on both phones. On Nothing it is `vendor/bin/hw/android.hardware.usb-service.qti` (and the gadget-service variant). On Pixel it is `vendor.usb` HAL services backed by Google's role-switch / PHY / eUSB2-repeater modules and Maxim PMIC Type-C/PD drivers wrapping Qualcomm USB controller IP. Both have already been pulled out of the stock OTA and listed in the static findings docs.

A black-box trace oracle answers questions that pure static analysis cannot:

- **Exact ordering and timing** of sysfs writes, ioctls, property updates, and binder calls during a successful gadget-to-host transition.
- **Conditional reads.** Which `/sys` files does the daemon read first and what does it gate on? Stage0 has been guessing at readiness; the trace will name the actual gate.
- **Hidden writes.** Files we have not yet written to that the daemon does write to under load.
- **Property and uevent dependencies.** Which `setprop`/uevent the daemon waits on, in what order.
- **Cross-HAL calls.** Binder traffic to sibling HALs (charger, PMIC, display) that shapes USB decisions but is invisible to a sysfs-only view.
- **Retries and timing windows.** Whether the daemon polls, sleeps, or reacts to async kernel events.

The point is not to learn the daemon's algorithm in the abstract. The point is to produce a **concrete, ordered, reproducible action list** that stage0 can replay, and to do it with less ambiguity than a sysfs ladder probe.

## Boundaries

### In scope

- Boot stock Android, or an admitted stock-equivalent observability image, on a target phone with sufficient root/debug to attach observability tooling.
- Capture USB daemon behavior during four scripted scenarios per phone: idle no-hub, hub-attach, key press, gadget-to-host transition.
- Capture both kernel-side and userspace-side traces with timestamps that line up.
- Decode captures into clean, ordered action lists (sysfs writes/reads, ioctl numbers, netlink uevents, property keys, binder method names without payloads), with each action class-tagged as stage0-replayable, kernel-consequence, observe-only, or requires-runtime-architecture.
- Capture the *failing stage0 trace* of the same scenario for direct diff against the stock action list.
- Use the action list to write small bounded D4 stage0 payloads that replay the stage0-replayable deterministic subset behind verified gates.
- Compare replay results against (a) the original stock trace, (b) static decompile candidates from LLP 0128, and (c) bus-side evidence from LLP 0129 once Cynthion lands.
- Identify which actions are deterministic (always run in the same order across ≥3 captures) versus conditional (depend on state we cannot reproduce in stage0).

### Out of scope

- Running the vendor USB daemon inside Expose at runtime. Not in stage0, not in a sandbox, not behind a binder shim. If that ever becomes the chosen architecture it is a separate decision and a separate LLP.
- Running `hwservicemanager`, `servicemanager`, `vndbinder`, the property service, or any other Android HAL infrastructure inside Expose.
- Shipping the daemon binary, its libraries, decompiler databases, or pseudocode to the repo.
- Replacing or shimming Cynthion or static decompile. Those lanes continue.
- Persistent-storage modifications. Trace captures live under `expose-build/` like other oracle bundles, not under repo paths.

## Provenance Rules

> **Authority note (2026-07-25, LLP 0142 acceptance):** LLP 0142
> (Accepted) classifies this lane's tooling in its `analysis` zone.
> Device-executing entries pin a scoped bench-operation authority
> (project-owner-signed or predelegated in an Accepted Decision) and the
> pre-action rights determination — the lane is no longer gated on
> observability access alone. Running against a modified boot chain (the
> `admitted-stock-equivalent` label, e.g. KernelSU on Pink) additionally
> requires Accepted per-device admission authority going forward; the
> existing captures transition per LLP 0142's legacy-evidence path and
> cannot seed an LLP 0142 policy, lock, observation, or baseline until an
> artifact-specific Accepted record exists. The stage0 replay seam carries
> the `analysis` no-product-edge check.

LLP 0118 applies in full. Treat the daemon binary, its libraries, **and the raw capture outputs themselves** as local-only tainted artifacts. Raw `strace`, `logcat -b all`, `getprop`, `service list`, `dumpsys`, `dmesg`, atrace, ftrace outputs, and the source-clock audit file (`actions.raw.txt`) may contain device identifiers, tokens, account hints, vendor symbols, or other runtime data that must not enter the repo. These map to LLP 0118's "tainted local artifact" bucket; only hashes, manifests, and scrubbed summaries are committed.

The repo may contain:

1. The capture recipe (which tools, which trace points, which scenario script).
2. Capture artifact hashes and source paths under `expose-build/`.
3. Clean summaries: ordered action lists with sysfs paths, ioctl numbers, property keys, file open paths, binder interface/method names, and durations. No symbol dumps, no decompiled function bodies, no large grep windows from proprietary binaries, no binder payload bytes, no logcat snippets longer than a single matched policy keyword line.
4. Stage0 payload deltas derived from the action list.

The repo MUST NOT contain:

- Raw `strace.log`, `logcat.log`, `dmesg.log`, `dumpsys-*.txt`, atrace/perfetto buffers, ftrace ring buffer dumps, or `actions.raw.txt`. These live under `$EXPOSE_BUILD/oracle-bundles/<capture_id>/` only, with hashes recorded in the manifest.
- `getprop` or `service list` output verbatim. Property keys may appear in summaries; values must be scrubbed against an allowlist of non-identifying values (`true`, `false`, build fingerprint, mode names) or replaced with `<value-redacted>`.
- Any sample of binder transaction payload bytes.

When a finding comes from the daemon binary's symbols or strings, record it as an observation against an upstream open-source counterpart wherever possible (CodeLinaro Qualcomm USB HAL for Nothing, AOSP USB HAL for Pixel-shaped paths). The Nothing static findings note already does this for `Usb.cpp`; do the same here.

## Phase 0: Tooling Deliverables

Before any phone bench time, four artifacts must exist. The lane does not move to phone capture without them. The decoder is built and tested against recorded fixtures before the first real capture, so capture #1 is not exposed to decoder bugs.

### Capture ID And Bundle Layout

Each capture gets a stable `capture_id` generated by `scenario.sh` before any tracer starts:

```text
<YYYYMMDDTHHMMSSZ>-<phone>-<scenario>-<seq>
```

Examples: `20260502T184500Z-nothing-pink-gadget_to_host-001`, `20260503T011200Z-pixel-mustang-hub_attach-001`. The `phone` token is a lowercase lane label (`nothing-pink`, `nothing-clear`, `pixel-mustang`); `scenario` is one of this LLP's scenario names; `seq` is a three-digit retry counter for the same phone/scenario/start day. The ID appears in `manifest.yaml`, every decoded artifact header, and any LLP 0128 oracle attestation.

Local-only raw bundles live at:

```text
$EXPOSE_BUILD/oracle-bundles/<capture_id>/
```

Bundle layout:

```text
manifest.yaml
markers.txt
raw/
  strace.log
  logcat.log
  dmesg.log
  trace.dat | ftrace.txt | perfetto.pftrace
  dumpsys-usb.pre.txt
  dumpsys-usb.post.txt
  sysfs.pre/
  sysfs.post/
decoded/
  actions.txt            # scrubbed, commit-eligible summary
  actions.raw.txt        # local-only source-clock audit
  candidate_gates.txt    # scrubbed, commit-eligible summary
  gates.txt              # scrubbed, appears only after promotion
  expected_divergences.txt
  hidden_state.md
  decode-summary.txt
stage0/
  stage0-actions.txt
  stage0-evidence-manifest.txt
cynthion/
  packet-summary.txt
```

Only `decoded/actions.txt`, `decoded/candidate_gates.txt`, `decoded/gates.txt`, `decoded/expected_divergences.txt`, `decoded/hidden_state.md`, `decoded/decode-summary.txt`, `stage0/stage0-actions.txt`, hashes, and clean summaries may be copied into the repo after provenance review. Raw files stay local.

`hidden_state.md` is the Hidden State register for the capture. Each entry uses:

```text
Hidden-State:
Scenario:
Capture:
Action:
Why not replayable:
Observed dependency:
Candidate stage0 gate:
Replay treatment: partial-replay | block-replay | replaced-by-gate
Status: unresolved | replaced | accepted-risk | escalated-to-decision
Notes:
```

The register is owned by this LLP while the lane is active. If a recurring hidden-state pattern suggests a runtime-daemon architecture, the relevant entries are copied into the follow-up Decision/RFC and linked back by `capture_id`.

### `tools/usb-trace-oracle/scenario.sh`

A single shell script that runs on the target phone. Parameterized by scenario name (`idle_no_hub`, `hub_attach`, `key_press`, `gadget_to_host`). Responsibilities:

- Validate preconditions: root, target USB HAL PID resolvable by name, hub topology asserted via `dumpsys usb` when the scenario expects an already-attached hub, output path writable, and at least 2 GiB free (or a larger script-computed estimate for long captures).
- Resolve the USB HAL PID by live service/process lookup and record both the service name and executable path in the manifest. Nothing defaults to service `vendor.usb-hal` with executable `/vendor/bin/hw/android.hardware.usb-service.qti`; trace `vendor.usbgadget-hal` separately only when the scenario is gadget-policy-specific. Pixel service/process names must be resolved from the candidate image's `init/android.hardware.usb-service.rc` and live service list; do not hard-code a Pixel PID pattern.
- Write `manifest.yaml` with: `capture_id`, scenario name, phone serial, vendor build fingerprint, kernel build, hub identity, cable identity, monotonic and wallclock start timestamps, capture tool versions, hashes of all artifacts produced, control path used, operator, and host.
- Write scenario-boundary markers to **three sinks** at each boundary so the decoder can stitch trace clocks (see Tooling Matrix → Cross-clock markers): (a) `markers.txt` containing `<MONO_NS>\t<WALLCLOCK_NS>\t<LABEL>` per line as the ground-truth alignment table; (b) `/sys/kernel/tracing/trace_marker` containing the label, so the same point is timestamped in the kernel ftrace clock; (c) `log -t expose_usb_trace_marker "$LABEL"` so the same point is timestamped in the Android log clock. Each marker is written from a single small wrapper that records the monotonic and wallclock samples *in the same call* before issuing the trace_marker and log writes.
- Start the scenario-appropriate primary tracer attached to the resolved USB HAL PID (see Tooling Matrix and First-Capture Discipline).
- Take sysfs snapshots of `/sys/class/typec/`, `/sys/class/usb_role/`, `/sys/class/power_supply/`, `/sys/bus/typec/`, `/sys/devices/.../dwc3/`, `/sys/class/regulator/` at scenario start and end.
- Capture `dumpsys usb` at boundaries.
- Run `logcat -b all` and `dmesg --time-format=iso` for the full window.
- Produce the bundle layout defined above under `$EXPOSE_BUILD/oracle-bundles/<capture_id>/`.

### `tools/usb-trace-oracle/decode.py`

A Python tool that consumes the scenario.sh output directory and produces `decoded/actions.txt`, local-only `decoded/actions.raw.txt`, `decoded/candidate_gates.txt`, `decoded/hidden_state.md`, `decoded/expected_divergences.txt`, and `decoded/decode-summary.txt`. Responsibilities:

- Parse strace output captured with the full first-pass profile (see Tooling Matrix), maintaining a running fd→path map across the trace lifetime. The profile must cover socket setup and netlink uevents in addition to file I/O; the decoder consumes whatever the profile produces and labels what it cannot identify.
- Decode ioctl numbers against a known header set (UCSI, USB role, typec, evdev, configfs gadget). Unknown ioctls are recorded with raw cmd number plus the device node and the ioctl direction/size flags decoded from the cmd word.
- Decode netlink uevent traffic from `recvmsg` on `AF_NETLINK` sockets bound to `NETLINK_KOBJECT_UEVENT`. Output `uevent.recv ACTION=<add|change|remove> SUBSYSTEM=<...> DEVPATH=<...>` lines.
- Decode binder traffic from two sources: (a) when atrace `binder_driver` data is present, prefer those events for kernel-side ordering; (b) from `ioctl(BINDER_WRITE_READ)` calls in strace, extract the binder transaction header (target handle and code). Interface/method names are best-effort and may be emitted only when the build's binder service map and handle history are known without retaining payload bytes. Otherwise emit `vendor.binder.<handle>::<code>`. The binder interface name is taint-checked against an allowlist of upstream-known interfaces; vendor-only interfaces stay opaque.
- Apply the noise filter (see Decode Pipeline → Noise Filter).
- Tag each line with an **action class** (see Decode Pipeline → Action Classes): `stage0-replayable`, `kernel-consequence`, `observe-only`, or `requires-runtime-architecture`.
- Map vendor symbols to upstream counterparts where the LLP 0128 findings note has done the mapping; otherwise emit the opaque label `vendor.usb.policy.<short-tag>`.
- Use a single source clock for `actions.txt`. Strace is captured with `-ttt -T` (epoch seconds + duration); ftrace and perfetto are captured in their native clock; the decoder converts everything to monotonic-ns using the cross-clock samples in `markers.txt` (see Tooling matrix -> Cross-clock markers) and emits `actions.txt` in monotonic ms relative to the first scenario marker. `actions.raw.txt` preserves each line's source clock and original timestamp and is local-only.
- Compute `candidate_gates.txt` (not `gates.txt`) from sysfs reads whose result was followed by a same-port write within 50 ms, plus binder/netlink events whose timing precedes a sysfs write within 50 ms. **These are candidate causal gates only; promotion to a confirmed gate requires the determinism rule plus, where possible, a perturbation test (skip the read in stage0 and observe whether the write fails).** Confirmed gates promote per-scenario into `gates.txt` once that scenario has at least three captures and any low-cost perturbation tests.
- Emit `decode-summary.txt`: raw line count, curated line count, noise ratio, unknown-ioctl count, opaque-vendor-symbol count, opaque-binder-handle count, netlink-uevent count, action-class histogram, decode wallclock duration.

### `tools/usb-trace-oracle/stage0-capture.md`

Stage0 cannot run `dumpsys`, `logcat`, Android service lookup, or the stock USB HAL. The negative capture therefore uses a separate backend with the same decoded output schema:

- Instrument the relevant RC/expose-tool path to emit `stage0-events.tsv` lines for every sysfs read/write, ioctl, sleep, wait loop, and observed path appearance used by the replay.
- Preserve the same action-class vocabulary: stage0 emits `[R]` actions it attempts and `[O]` waits it observes; `[K]` lines come only from kmsg/ftrace evidence if that channel exists; `[A]` lines are copied from `expected_divergences.txt` as expected stock-only dependencies, not attempted stage0 work.
- Capture stage0 sysfs snapshots and kmsg excerpts through the LLP 0120 evidence channel, with hashes recorded in `stage0/stage0-evidence-manifest.txt`.
- `decode.py --stage0 <bundle>/stage0/` converts `stage0-events.tsv` plus evidence manifests into `stage0/stage0-actions.txt`.

This is a required Phase 0 artifact because the stock decoder cannot simply be "pointed at stage0."

### `tools/usb-trace-oracle/test-capture/`

A recorded synthetic capture used to develop and regression-test the decoder *without consuming phone bench time*. It includes fd reuse, sysfs-like reads/writes against `/tmp` test files, ioctl fixtures, anonymized netlink-uevent `recvmsg` fixtures, binder `BINDER_WRITE_READ` header fixtures without payload bytes, property-service socket connect/write fixtures, and noisy poll loops. The expected `actions.txt` is hand-labeled. The decoder ships with a `pytest` that diffs decoder output against the labeled expectation; passing the test is recorded in Phase 0 exit evidence and re-run before any new capture decode.

The decoder must pass against the test capture *before* the first phone capture.

### Phase 0 Exit Evidence

Phase 0 completed on 2026-05-02:

- `tools/usb-trace-oracle/scenario.sh` exists and creates the capture bundle layout in dry-run mode.
- `tools/usb-trace-oracle/decode.py` exists and decodes the stock synthetic fixture plus `stage0/stage0-events.tsv`.
- `tools/usb-trace-oracle/stage0-capture.md` defines the negative-capture event schema.
- `tools/usb-trace-oracle/test-capture/` contains the synthetic fixture and expected stock/stage0 action lists.
- Validation run: `PYTHONPATH=/tmp/expose-pytest python3 -m pytest tools/usb-trace-oracle/test_decode.py -q` passed (`6 passed`) with pytest installed into a temporary `/tmp` target because the repo does not yet carry a Python test environment. The added regression coverage drops empty sysfs EOF reads, drops unrelated non-policy sysfs reads, and collapses repeated runtime-PM housekeeping.
- Additional validation: `python3 -m py_compile tools/usb-trace-oracle/decode.py tools/usb-trace-oracle/test_decode.py`, `sh -n tools/usb-trace-oracle/scenario.sh`, and a local `scenario.sh --dry-run` invocation passed.

### Phase 1 Initial Capture Evidence

Phase 1 initial `idle_no_hub` capture completed on 2026-05-02 against Nothing Pink on the Windows bench:

- `capture_id`: `20260502T100527Z-nothing-pink-idle_no_hub-001`
- Local raw bundle: `/Users/ccheever/expose-build/oracle-bundles/20260502T100527Z-nothing-pink-idle_no_hub-001`
- Control path: Windows bench ADB, serial `003163628001520`, root via KernelSU.
- Decoded result: clean `actions.txt` with zero actions, which is expected for `idle_no_hub` because the first-capture discipline uses no primary dynamic tracer for this scenario.
- Stock state summary: `dumpsys usb` reported `port0` connected as `ufp`, `power_role=sink`, `data_role=device`, with role combinations limited to `source/host` and `sink/device`; sysfs pre/post snapshots were identical.
- Target limitation surfaced: `strace` is not installed on Pink by default. This does not invalidate the idle baseline, but Phase 2+ needs a pushed static `strace` binary, a rooted observability image that includes it, or a different first-pass userspace tracer before `hub_attach` and `gadget_to_host` can produce syscall action lists.

Follow-up tracer smoke on 2026-05-02 unblocked that limitation:

- Static `strace` 5.19 for aarch64 was built locally from the official strace source with bundled Linux headers and Zig's ELF archive tools, then pushed to Pink at `/data/local/tmp/strace`.
- `capture_id`: `20260502T102642Z-nothing-pink-idle_no_hub-002`
- Local raw bundle: `/Users/ccheever/expose-build/oracle-bundles/20260502T102642Z-nothing-pink-idle_no_hub-002`
- Manifest records `strace_path: /data/local/tmp/strace`, `strace_version: strace -- version 5.19`, and `usb_hal_exe: /vendor/bin/hw/android.hardware.usb-service.qti`.
- `raw/strace.attach.log` shows the static tracer attached to USB HAL PID `1612` with two threads and detached cleanly.
- Decoder update: `decode.py` now reads all `raw/strace.log*` thread files emitted by `strace -ff`, de-duplicates the copied main-thread file, sorts by timestamp, and records the source file in local-only `actions.raw.txt`.
- Decoded smoke result: `raw_lines: 2`, `curated_lines: 0`, `missing_strace: false`, `strace_unavailable: false`. Zero curated actions is still expected for an idle 5-second no-hub smoke capture; the point of this capture is attach viability, not oracle content.

### Phase 2 Initial Capture Evidence

Phase 2 `hub_attach` capture began on 2026-05-02 against Nothing Pink moved onto the powered USB hub, controlled through Windows bench TCP ADB (`192.168.1.21:5555`) while tracing `/vendor/bin/hw/android.hardware.usb-service.qti` PID `1612` with `/data/local/tmp/strace`.

Captures recorded so far:

- `20260502T103330Z-nothing-pink-hub_attach-001`: quiet already-attached control; `raw_lines: 2`, `curated_lines: 0`.
- `20260502T103427Z-nothing-pink-hub_attach-002`: real transition capture; `raw_lines: 6438`, `curated_lines: 43`, action histogram `A=8, R=35`.
- `20260502T103942Z-nothing-pink-hub_attach-003`: quiet control; `raw_lines: 2`, `curated_lines: 0`.
- `20260502T104047Z-nothing-pink-hub_attach-004`: quiet control; `raw_lines: 4`, `curated_lines: 0`.
- `20260502T104308Z-nothing-pink-hub_attach-005`: real transition capture; `raw_lines: 11260`, `curated_lines: 38`, action histogram `A=5, R=33`.
- `20260502T104501Z-nothing-pink-hub_attach-006`: quiet control; `raw_lines: 2`, `curated_lines: 0`.
- `20260502T104639Z-nothing-pink-hub_attach-007`: quiet control; `raw_lines: 4`, `curated_lines: 0`.

The two transition captures agree on the high-level stock HAL observation sequence: UCSI/typec state reads move through `power_operation_mode=1.5A`, `power_role=[source] sink`, `data_role=[host] device`, `supports_usb_power_delivery=no`, then `power_operation_mode=usb_power_delivery` and `supports_usb_power_delivery=yes`; opaque binder calls follow the policy reads; enumeration then reads the root hub, the Dell keyboard HID interfaces, other hub devices, and applies runtime-PM defaults (`power/control auto`, `power/wakeup enabled`, `autosuspend_delay_ms`). The traces do **not** yet show a replayable HAL write to `/sys/class/typec/port0/data_role` or `/sys/class/usb_role/a600000.ssusb-role-switch/role`; the observed stock HAL surface in these captures is mostly policy reads, opaque binder calls, and post-enumeration device power management.

This is not enough to promote `gates.txt`. Phase 2 still needs one more real transition capture, then a determinism pass over captures 002/005/<next-transition>. The quiet controls are retained as useful negative evidence that a stable already-attached hub produces almost no USB HAL syscall surface under this tracer.

## Capture Stack

### Stock-equivalent observability gate

The trace oracle is useful only when the captured software path is equivalent to stock Android's working USB host path. Before a phone enters this lane, record an observability decision:

- `admitted-stock`: same stock vendor image, same USB HAL/service binary, same kernel/modules, same build fingerprint, and enough root/debug access to trace.
- `admitted-stock-equivalent`: a modified image is used only to add observability, and the decision records the **admissibility manifest** (below) showing the USB daemon, vendor libraries, kernel/modules, init policy, and runtime context match the stock baseline closely enough that the traced USB host transition still works end-to-end.
- `comparison-only`: useful for learning tooling, but not accepted as a stock oracle because GSI/userdebug/root changes may alter the USB daemon, kernel, or policy path.
- `deferred`: no acceptable observability path exists; use LLP 0128 and LLP 0129 for that phone instead.

#### Admissibility manifest

Hashing binaries and modules is necessary but not sufficient. A claimant for `admitted-stock` or `admitted-stock-equivalent` must record:

- **Static identity.** Hashes of the USB daemon binary, vendor USB libraries, kernel image, USB-related kernel modules, init/RC fragments naming the USB service, and verified-boot state.
- **Runtime context.** SELinux mode (`getenforce`), SELinux policy hash, the USB service's `seinfo` and `getfilecon` of the daemon, A/B slot, root/KernelSU presence and version, kernel command line, list of services started under the same context (`service list`), and full property-context fingerprint via a hash of `getprop` keys (values redacted per Provenance Rules).
- **Working-outcome proof.** A captured `gadget_to_host` scenario performed *in this exact image* whose post-state shows the working stock USB host outcome: `xhci-hcd.*.auto` present, root hubs present, the test keyboards enumerated as USB HID, and `getevent` records key reports. If the image cannot demonstrate the working outcome, it is not admitted regardless of how the hashes look.

Pixel observability is therefore a decision spike, not an open-ended task — see Pixel Observability Decision Spike below for the spike's required output.

### Per-phone preconditions

- A boot of stock Android, or a recorded stock-equivalent observability image, with enough access to run the capture tools. Pixel 10 Pro XL on stock production is locked down; a GSI/userdebug boot is comparison-only unless the observability decision proves the stock USB daemon, vendor libraries, kernel/modules, and relevant policy path are preserved. Nothing already runs with KernelSU on Pink and has tooling per LLP 0126.
- A serial-pinned ADB session per phone (LLP 0126).
- Known-good USB topology: powered hub plus the same Dell KB216 / NK87 keyboards used in current D4 runs.
- Wallclock-aligned host capture (laptop side) for cross-correlation.

If a target phone cannot be traced through an admitted stock-equivalent path, that phone defers to the static decompile lane and Cynthion. Trace-oracle lane is gated on observability access and stock equivalence, not on policy.

### Tooling matrix

Use the smallest tool that answers the question per scenario. Combine when helpful.

- **`atrace` / `perfetto`** with the `usb`, `power`, `binder_driver`, `freq`, `sched`, `disk` categories. Captures kernel trace events plus userspace systrace markers. Stock Android already supports this.
- **`ftrace function_graph`** scoped to `dwc3*`, `xhci*`, `ucsi*`, `typec_*`, `pmic_glink*`, `tcpci*`, `max777*`, `usb_role_*`, `goog_role_sw*`. Gives the kernel-side ordering at function granularity.
- **`kprobe`/`kretprobe`** on the specific entry points named in LLP 0128 candidates: `ucsi_dr_swap`, `ucsi_send_command`, `dwc3_set_mode`, `xhci_plat_probe`, `goog_usb_role_sw_set`, `pmic_glink_send`. Kprobes survive when we want lighter-weight than full function_graph.
- **strace first-pass profile.** Attached to the USB HAL service PID with `-ff -ttt -T -y -yy -s 256 -e trace=%file,%desc,%network,%ipc,ioctl,futex,nanosleep,poll,ppoll,epoll_wait,epoll_pwait,select,pselect6,clock_nanosleep,prctl,setpriority,sched_yield`. This covers file I/O, fd-based reads/writes (including socket I/O via `%desc` + `%network`), netlink uevents (`recvmsg` on `AF_NETLINK`), binder transactions (`ioctl(BINDER_WRITE_READ)`), property-service socket traffic, and the timer/poll surface a daemon uses to wait. `-ttt` gives epoch seconds (alignable with `dmesg --time-format=iso`); `-T` gives per-syscall duration; `-y`/`-yy` print fd→path and socket addresses so the decoder does not have to reconstruct them. The narrower `openat,read,write,ioctl,futex,nanosleep` filter is insufficient — it drops the binder, netlink, and poll surface that the daemon's gating logic lives in. This is intentionally broad; `gadget_to_host` may produce hundreds of thousands of raw lines, and the volume budget below is sized accordingly.
- **`bpftrace`** where available. For tightly-scoped probes that combine kernel and userspace timing without ftrace's scope creep.
- **`logcat -b all`** for the whole window with `vendor.usb`, `qti.usb`, `dwc3`, `tcpc`, `ucsi`, and `pmic_glink` tags.
- **`dumpsys usb` snapshots** at scenario boundaries, plus `/sys/class/typec/`, `/sys/class/usb_role/`, `/sys/class/power_supply/`, `/sys/bus/typec/`, `/sys/devices/.../dwc3/`, `/sys/class/regulator/`.
- **`dmesg --time-format=iso`** for kernel messages aligned to the wallclock used by the userspace traces.
- **Cross-clock markers.** scenario.sh writes scenario-boundary markers to *three* sinks at each boundary: `markers.txt` (monotonic-ns + wallclock-ns + label), `/sys/kernel/tracing/trace_marker` (kernel ftrace clock), and `log -t expose_usb_trace_marker "$LABEL"` (Android log clock). The decoder uses `markers.txt` as the ground-truth cross-clock alignment table and verifies that the trace-marker and logcat instances of each label fall within ±5 ms of the recorded sample. A drift larger than that flags the capture in `decode-summary.txt` rather than silently mis-aligning traces.

**All dynamic tracers, including strace, perturb timing.** strace pauses every traced syscall; on a daemon doing high-frequency I/O during a USB-PD transition (which has tens-of-ms timing requirements), strace overhead can mask or invert a race. After the strace decode names a candidate sub-sequence, capture once with a lighter tracer (kprobe on the named entry points only) to verify timing. Heavy kernel tracing is a third pass, not a first or second pass.

### First-capture discipline

The tooling matrix is a menu, not a license to enable everything at once. The first usable capture for a phone uses one primary dynamic tracer per scenario plus low-risk boundary logs:

| Scenario | Primary dynamic tracer | Support artifacts |
| --- | --- | --- |
| `idle_no_hub` | none | manifest, `dumpsys usb`, sysfs snapshots, `logcat`, `dmesg` |
| `hub_attach` | `strace` first-pass profile on the USB HAL/service PID | manifest, `dumpsys usb` before/after, `logcat`, `dmesg` |
| `key_press` | `getevent -lt` plus an HID/input ftrace probe (`hid_*`, `input_*`); USB HAL strace is secondary | manifest, `dumpsys usb`, `dmesg`, `logcat`, optional Cynthion bus capture once available |
| `gadget_to_host` | `strace` first-pass profile on the USB HAL/service PID | manifest, `dumpsys usb`, sysfs before/after, `logcat`, `dmesg` |

After enumeration, key-press behavior is mostly kernel HID/input and Android input-stack work, not USB HAL policy; the USB HAL strace contributes little signal in `key_press` and is recorded only as a secondary stream when capacity allows.

Escalate to ftrace, kprobes, bpftrace, or function graph only when the first decode leaves a named question that userspace tracing cannot answer.

### Scenario script

The script is `tools/usb-trace-oracle/scenario.sh` (see Phase 0). The four scenarios:

1. **idle\_no\_hub** — phone alone, baseline state. 30s capture.
2. **hub\_attach** — operator plugs the powered hub with keyboards already attached. Capture starts ~3s before plug-in, ends 10s after enumeration completes.
3. **key\_press** — once enumerated, operator presses Caps Lock twice with a 1s gap. Capture starts ~1s before, ends 3s after.
4. **gadget\_to\_host** — phone starts in USB device mode (gadget bound, MTP-style), operator forces a role swap by attaching the hub. Capture covers the full transition window. This is the scenario that maps to the actual D4 payload shape.

Each scenario writes a manifest with: scenario name, start/end monotonic timestamps, hashes of all capture artifacts, kernel build, vendor build fingerprint, hub identity, cable identity, control path used.

### Control path

The phone has one primary USB-C port. Each scenario commits to a single control path with a fallback. Defaults per phone:

- **Nothing Phone (4a) Pro (Pink, Silver, Clear).** Primary control via Wi-Fi ADB during the capture window. Fallback: pre-started on-device script with post-run retrieval over Wi-Fi after attended cable reattach. Cable-attached ADB is *not assumed available* during `gadget_to_host` because the role swap removes the gadget channel.
- **Pixel 10 Pro XL.** Same defaults, contingent on the observability decision providing a Wi-Fi ADB-capable image.

`hub_attach` and `key_press` may use cable ADB if the hub is attached through a separate dock or pass-through that preserves the data channel; this must be asserted in the run capsule and the topology recorded in the manifest.

LLP 0131's camera/button capability, when validated for the target phone, supplies scenario-boundary screenshots and chord-button recovery. Until then, attended physical presence is required for cable-movement steps. LLP 0131 is a hard prerequisite only for **unattended** `gadget_to_host`; attended `gadget_to_host` runs are allowed before the rig exists, but the first control-path failure that costs a phone-day reopens this choice and may promote the rig to a hard prerequisite for all future `gadget_to_host` captures.

## Decode Pipeline

For each capture, produce a single text artifact named `actions.txt` with one line per observable action, in monotonic order. Each line is tagged with an action class (see Action Classes below):

```text
+0.000  [R]  sysfs.read    /sys/class/typec/port0/data_role
+0.001  [R]  sysfs.read    /sys/class/typec/port0-partner/supports_usb_power_delivery
+0.012  [A]  property.set  sys.usb.controller=c400000.dwc3
+0.014  [R]  sysfs.write   /sys/class/typec/port0/preferred_role  source
+0.020  [A]  binder.call   vendor.qti.charger ICharger::getSourceCapabilities() -> ok
+0.041  [R]  ioctl         fd=23 cmd=0xc008551b /dev/ucsi  (UCSI_SET_UOR)
+0.045  [O]  uevent.recv   ACTION=change SUBSYSTEM=typec DEVPATH=/devices/.../typec/port0
+0.062  [R]  sysfs.write   /sys/class/typec/port0/data_role  host
+0.103  [K]  kernel.func   ucsi_dr_swap (entry, cpu=4)
+0.187  [K]  kernel.func   ucsi_send_command (return, ret=0, cpu=4)
+0.412  [R]  sysfs.read    /sys/class/typec/port0/data_role -> host [host]
```

Class tags: `[R]` stage0-replayable, `[K]` kernel-consequence, `[O]` observe-only, `[A]` requires-runtime-architecture. See Action Classes for definitions and replay treatment.

`actions.txt` is the deliverable. It must:

- Use upstream symbol names where they exist (UCSI commands, dwc3 functions, kernel typec class).
- Strip vendor symbols that contain proprietary information; use opaque labels (`vendor.usb.policy.transitionA`) where the operation is observable but the symbol is taint.
- Strip binder payload bytes; record only the interface name, method name, and result classification (`ok`, `error`, opaque struct).
- Round timestamps to milliseconds for clarity. Keep microsecond precision in local-only `actions.raw.txt` for audit work. `actions.raw.txt` also records each line's source clock (strace epoch, ftrace clock, logcat clock) so disagreements after stitching can be audited.
- Be diffable. A successful `gadget_to_host` and a stage0 attempt at the same scenario should produce two `actions.txt` files that can be read side by side.

A second artifact, `candidate_gates.txt`, lists every read whose value was followed within 50 ms by a same-port write or by a binder call whose result shaped a later write. It is named `candidate_gates.txt` (not `gates.txt`) because a single trace cannot prove causality from co-occurrence — it is a starting set for the determinism rule and for perturbation tests in Phase 2 onward. Confirmed gates promote into a separate `gates.txt` only after they pass the determinism rule and, where the cost is low, a perturbation test (skip the read in stage0 and observe whether the dependent write fails or stalls).

A third artifact, `decode-summary.txt`, records the noise ratio and decoder health metrics so an unhealthy capture is visible before any replay work starts. `actions.raw.txt` is an audit artifact for local debugging only; it is not a clean deliverable.

When a stock capture enters replay work, its reviewed `decoded/actions.txt` may be copied or symlinked within the bundle as `stock-actions.txt` so the stock-vs-stage0 diff has stable names. `stock-actions.txt` is not a new schema; it is the scrubbed stock `actions.txt` under a role-specific name.

### Action Classes

Every line in `actions.txt` is classified into exactly one of four classes. The class drives whether and how stage0 replays the action.

- **`[R]` stage0-replayable.** Sysfs reads/writes, ioctls against device nodes that exist in stage0 (UCSI, USB role, typec, evdev, configfs gadget, regulator), file opens against paths that exist in stage0, and timed waits. These are the actions stage0 should consider replaying directly.
- **`[K]` kernel-consequence.** ftrace/kprobe entries showing kernel functions executing as a consequence of replayable actions or partner state (`ucsi_dr_swap`, `dwc3_set_mode`, `xhci_plat_probe`). These are observation-only; stage0 does not call them. They are valuable in the diff because their absence in a stage0 trace points at a missing replayable action upstream.
- **`[O]` observe-only.** Netlink uevents, kernel bind events, sysfs path appearance/disappearance, async results that the daemon waits for but does not generate. Stage0 may need to wait for these (the equivalent of the daemon's poll/epoll), but it cannot replay them directly. They appear in `candidate_gates.txt` when something downstream depends on them.
- **`[A]` requires-runtime-architecture.** Property-service transactions, binder calls, hwservicemanager interactions, vndbinder traffic, and anything else that requires Android userspace infrastructure that Expose explicitly does not run (Boundaries → Out of scope). These are observation-only. Their presence in the stock trace is not a stage0 instruction; it is an architectural finding that may indicate a hidden state requirement (see Hidden state risk).

The decoder labels each line. The replay step consumes only `[R]` lines and `[O]` gates; `[K]` and `[A]` lines are diff-only signal.

### Noise filter

The decoder drops or collapses the following before emitting `actions.txt`:

- `futex(*)` — drop entirely.
- `nanosleep` < 1 ms — drop. ≥ 1 ms — keep as `sleep`.
- `clock_gettime`, `gettimeofday` — drop.
- `prctl`, `setpriority`, `sched_yield` — drop unless immediately adjacent to a kept policy fd event.
- `socket`, `bind`, `connect`, `getsockopt`, `setsockopt`, `sendmsg`, `recvmsg`, `poll`, `ppoll`, `select`, `pselect6`, and IPC-family syscalls — keep only when the fd maps to a known policy surface (`NETLINK_KOBJECT_UEVENT`, binder, property service socket, `/dev/ucsi`, `/dev/usb*`, typec/role/power sysfs, HID/input, or a candidate path named by LLP 0128). Drop or collapse the rest.
- Sysfs reads returning an empty string after stripping — drop as EOF/no-value reads.
- Sysfs paths outside the USB/typec/UCSI/HID/input/power policy surface — drop by default. Example: display backlight reads are not part of `hub_attach` unless a display-retention scenario explicitly admits them.
- Unchanged repeated sysfs reads from the same path — collapse until the value changes.
- Repeated runtime-PM maintenance writes on enumerated USB devices — keep the first per path/value pair and collapse repeats for default values such as `autosuspend_delay_ms=60000`, `power/control=auto`, and `power/wakeup=enabled`.
- Repeated `read` from a `logcat` or perfetto fd — collapse to single line.
- `write` to `/dev/log/*` or vendor log fds — drop unless the message contains a recognized policy keyword (`role`, `swap`, `host`, `device`, `vbus`, `partner`, `ucsi`, `dwc3`).
- `epoll_wait` returning no fds of interest — drop. Keep when followed by a fd that maps to a known policy file.

The local-only raw artifact (`actions.raw.txt`) preserves everything for audit; only the curated artifact is filtered and potentially commit-eligible after review. The noise ratio (`raw_lines / curated_lines`) is recorded in `decode-summary.txt` as a sanity check — sustained high ratios indicate a daemon spinning on something the filter is hiding.

### Capture volume budget

Expected `actions.raw.txt` size for `gadget_to_host` on Nothing Pink: 50K-500K lines. The decoder must process this in under 2 minutes on `build-machine`. If a capture exceeds 500K raw lines, the decoder rejects it with a flagged reason — the scenario script may have run with too long a window or the noise filter may need tightening before re-decode. A flagged capture is not a failed lane; it is a signal to revisit the scenario script's window or the filter spec.

### Determinism rule

An action is classified as deterministic only if it appears in **at least three independent captures of the same scenario** at the same relative position, with timing within ±20% of the median. Two-of-three counts as conditional — the action is included in the replay only behind a verified gate. One-of-three is noise unless it can be explained by a state read in `candidate_gates.txt` (or, after promotion, `gates.txt`).

This rule also catches scenarios that are too sensitive to environment for replay to be useful: if no actions are 3-of-3 deterministic, the scenario as captured is not a stable oracle and either the scenario shape needs tightening or the lane is not the right tool for that scenario.

## Replay Into Stage0

For each scenario that produces a usable `actions.txt`:

1. **Filter by action class.** Replay considers only `[R]` (stage0-replayable) lines as candidate writes/reads, and only `[O]` (observe-only) lines as candidate waits. `[K]` (kernel-consequence) and `[A]` (requires-runtime-architecture) lines are diff-only signal and never appear directly in a stage0 RC.
2. Identify the **deterministic core** within `[R]` (≥3-of-3 rule). Mandatory replay actions.
3. Identify the **conditional core**: `[R]` actions whose execution is gated by an entry in the confirmed `gates.txt` (or, for early phases, in `candidate_gates.txt` flagged as needing perturbation test). Each becomes a wait-then-write block in stage0, where the wait is a sysfs read loop or a uevent (`[O]`) wait, never a binder or property wait.
4. Identify the **noise** (drop).
5. **For each deterministic `[A]` line in the stock trace, decide explicitly.** A property write or binder call cannot be replayed by stage0. Either (a) name a stage0-equivalent gate that achieves the same precondition (e.g., a sysfs read that observes the same kernel state the binder call's return reports on), or (b) record the action as an unresolved architectural dependency in `hidden_state.md`. If (b), still build the RC as a `partial-replay`, add an `expected_divergences.txt` entry at that action's position, and mark the later stock-vs-stage0 diff as knowingly divergent there. Do not silently drop `[A]` lines from the trace; if they are deterministic, they are load-bearing even when stage0 cannot reproduce them.
6. Translate deterministic + conditional `[R]` core into a single bounded RC under `src/phase0/nothing-builtin-init/payload/` (or the Pixel equivalent), named with the scenario and capture date. The RC contains no property writes, no binder calls, no hwservicemanager interactions; it contains only sysfs writes/reads, ioctls, and bounded waits.
7. **Run that RC under the LLP 0120 evidence channel with the Phase 0 stage0 capture backend.** Produces `stage0/stage0-actions.txt` for the same scenario shape. This is the negative capture — the failing or partially-working stage0 path, decoded into the same action schema, so the diff against stock is mechanical instead of narrative.
8. Diff `stock-actions.txt` against `stage0-actions.txt`. The diff is the deliverable. Each missing `[R]`, missing `[K]` consequence (often the real signal), missing or out-of-order `[O]` event, or extra error-returning `[R]` is a named investigation target.
9. If the result diverges, the diff names the next investigation. Examples: a sysfs write that returns `ECOMM` in stage0 and `0` in stock means the gate state is different, not that the write itself is wrong. A `[K]` `dwc3_set_mode` line present in stock and absent in stage0 means an upstream `[R]` action did not produce its kernel consequence. A `[A]` binder call present in stock with no equivalent stage0 gate is a Hidden State entry, not a stage0 bug.

This loop ratchets: each replay produces a more detailed gate map, which produces a tighter replay, which feeds back into LLP 0128's candidate list and LLP 0129's bus-side validation.

## Cross-Lane Calibration

Trace-oracle work feeds and is fed by the other two USB lanes. The bookkeeping is explicit so cross-lane updates actually happen.

- **vs LLP 0128 (static decompile).** LLP 0128's Candidate Record Format includes an `Oracle:` field for this lane. When the trace oracle confirms or refutes a candidate, update that field with one line: `confirmed | refuted | partial — <date> — <capture_id>`. Confirmed candidates remain in the candidate set with `Confidence: high`. Refuted candidates move to a "ruled out" subsection with the `capture_id`. Partial = the action was observed but the gate or arguments differ from the candidate's hypothesis.
- **vs LLP 0129 (Cynthion).** When stage0 replays the action list and Cynthion sees the same bus-side packet sequence as stock, the replay is correct. When Cynthion sees a divergence, the replay missed an action or got an order wrong. Cynthion captures land alongside the matching `actions.txt` under the same `capture_id` so the bus and software views are co-located.
- **vs LLP 0120 D4 runs.** Trace-oracle deltas land in the D4 payload backlog as candidate RCs, not as a separate execution path. The phone validation lane runs at most one new action group per run.
- **vs LLP 0131 (rig).** Camera-and-buttons capability promotes attended scenarios to semi-attended. Trace oracle is the lane that benefits most: each scenario boundary becomes a precise screenshot, and the gadget_to_host control path becomes recoverable without a human at the bench.

## Sequencing

Phases run in this order unless explicitly marked parallel. Estimates are working time, not calendar time. Ownership is Charlie plus the assisting agent by default; bench phases require Charlie or a validated LLP 0131 rig at the device, and any contractor/second-operator work must preserve the same manifest and `capture_id` discipline.

**Phase 0 — Tooling and Active gate.** scenario.sh, decode.py, stage0-capture.md, and test-capture all exist; decoder passes against test fixtures; LLP 0128 has an `Oracle:` field in its candidate template. No phone bench time is required. Exit: this LLP can move from `Draft` to `Active`. Estimate: 1 week.

**Phase 1 — Nothing Pink, idle\_no\_hub.** Smallest scenario; validates capture + decode against a real phone. Exit: clean `actions.txt` reviewable side-by-side with the manifest. Estimate: 1-2 days after Phase 0.

**Phase 2 — Nothing Pink, hub\_attach.** Adds the role-stable side-effect chain. Exit: deterministic core identified across ≥3 captures. Estimate: 2-3 days. If the available physical topology cannot preserve an ADB/control path while the powered hub is attached, do not burn bench time trying to force this on Pink; move to an attended or LLP 0131-assisted capture shape and record the deferral. Current status on 2026-05-02: two real transition captures exist (002 and 005), plus quiet controls; one more real transition capture is required before gate promotion.

**Phase 3 — Nothing Pink, gadget\_to\_host.** The scenario that maps to D4. Exit: M1 (clean `stock-actions.txt` and `candidate_gates.txt`, with at least three captures so the determinism rule can run and the first set of gates can be promoted into `gates.txt`) plus M1.5 (stage0 negative capture and side-by-side diff). Estimate: 3-5 days. This phase is most likely to expose control-path issues.

**Phase 4 — First Nothing replay.** Build a single bounded RC from the Phase 3 diff only if the diff names a still-open D6 gap. Run on Pink, then on Clear under the post-196 manual-switch topology. Exit: M2 — at least one observable advancement that the post-196 baseline does not already produce: stock's named pre-`ssusb-role-switch` action sequence reproduces in stage0 with kernel `[K]` confirmation and reduces the manual-switch dependency, Caps Lock LED responds to a stage0 write, display retention improves after the handoff, or the trace identifies a missing action needed by the interactive shell/control path. Note: `xhci-hcd.1.auto` creation, HID enumeration, synthesized `/dev/input/event*` nodes, and key-sequence stage0 control are *baseline* on Clear post-196; an M2 advancement on Nothing must move beyond those. Estimate: 1-2 weeks. This is where the lane either pays off or names a hidden-state problem.

**Phase 5 — Pixel observability decision spike.** Runs in parallel with Phases 1-4 starting after Phase 0. Exit: `docs/pixel-usb-trace-oracle-observability-decision.md` exists with chosen label. Hard 5-day budget; if no decision in 5 days, the lane defaults to `deferred` for Pixel and may be reopened later.

**Phase 6 — Pixel scenario capture.** May begin as soon as Phase 5 exits with `admitted-stock` or `admitted-stock-equivalent`; it does not wait for Nothing Phase 4 if operator/device time is available. Same scenario sequence as Nothing, with Pixel-specific observability gates. Estimate: 2-4 weeks, depending on whether the admitted observability path already has Wi-Fi ADB and root.

If Phase 4 enters M2-stuck (replay does not produce an observable advancement after two iterations or after 4 weeks of Phase 4 bench time, whichever comes first), invoke Kill Criteria.

## Pixel Observability Decision Spike

A bounded sub-task that produces one document and nothing else. Output: `docs/pixel-usb-trace-oracle-observability-decision.md` containing:

- Chosen label: `admitted-stock`, `admitted-stock-equivalent`, `comparison-only`, or `deferred`.
- Hashes of the candidate path's USB daemon binary, vendor USB libraries, kernel image, USB-related kernel modules, and relevant init.rc fragments.
- Diff result against the same set captured from stock production (per-file: identical / cosmetic / divergent).
- If `admitted-stock-equivalent`, the named modifications and an argument for why none of them affect the USB host path.
- If `deferred`, the named alternatives (defer to LLP 0128 + LLP 0129 for Pixel; or pursue rooted secondary Pixel; or wait for OEM unlock route).

Spike budget: 5 working days. If the spike has not produced a decision by then, the Pixel lane is `deferred` by default. The decision document still gets written to record what was tried.

## Pixel Lane Plan

1. Phase 5 observability decision spike. If `deferred`, this lane stops for Pixel and Phase 6 is skipped.
2. Capture the four scenarios with the powered hub plus Dell KB216. Pixel HAL is `vendor.usb` backed by Google's role-switch / PHY / eUSB2-repeater modules and Maxim PMIC Type-C/PD drivers wrapping the Qualcomm USB controller IP (per LLP 0133); capture targets are listed in `docs/pixel-usb-host-static-findings.md`.
3. Decode. Particular attention to: `goog_usb_role_sw` write timing, writes to the MAX77779 PMIC sysfs/ioctl surface that drive SPMI transactions (SPMI-level visibility requires escalating to ftrace `regmap_*` / `spmi_*` probes), `dwc_dptx` / DisplayPort altmode clear sequence, `desired_role` writes on `c450000.usb3`, and any binder calls into Google charger or Tensor power services. Tag binder/property activity as `[A]` and resolve to stage0-equivalent gates per Replay Into Stage0 step 5.
4. Replay into a single new D4 RC. Compare result to current `expose-drm-pixel-card0-typec-ladder-screenonly-display-first.rc` family.

## Nothing Lane Plan

The Nothing lane has shifted because runs 187-196 closed several earlier questions. The plan below reflects the post-196 state, not the run 163/168/178 baseline that earlier drafts assumed.

**Current Nothing baseline (Clear, manual-switch topology, post run 196).**
- Build closure: smp2p plus PAS in dependency-expanded order, ADSP/CDSP firmware staged, recovery eUSB2/QMP PHY suppliers loaded, vendor_dlkm modules loaded from extra source directory at requested positions.
- Pre-state has `a600000.ssusb-role-switch=device`, `port0` typec class present, PMIC GLINK UCSI/altmode/charger children present, UCSI source power supply present.
- Authoritative host trigger is `/sys/class/usb_role/a600000.ssusb-role-switch/role=host`. Public Type-C class write at `/sys/class/typec/port0/data_role=host` still returns `errno=70` (`ECOMM`) and is no longer the path under test for host-mode entry.
- Run 194 closes downstream USB/HID enumeration: `/sys/class/hidraw` populated, `/sys/class/input` populated, kmsg shows hub plus both keyboards enumerated.
- Run 195 closes stage0 evdev visibility: the payload synthesized `/dev/input/event*`, opened eight devices, and captured real keyboard `EV_KEY` traffic including A, S, D, Enter, and Caps Lock-related codes.
- Run 196 closes key-sequence stage0 control: A, S, D, Enter triggered a durable action proof while the phone was on the powered hub topology.
- Outstanding Nothing-side D6 gaps after 196: turn key-event/control proof into an interactive on-screen shell path, retain or recover display after the manual cable switch, and land the metadata-backed rootfs/persistence proof. The trace oracle is no longer the primary path to "keyboard reaches stage0" on Nothing.

**What the trace oracle adds against this baseline.**

1. Capture on Pink first (KernelSU root already), Clear second once observability is verified. The stock baseline for `gadget_to_host` is the working stock Android transition, not any specific stage0 run; the stage0 negative capture comes from a fresh run that uses the post-196 baseline build.
2. Capture targets are listed in `docs/nothing-phone-usb-host-static-findings.md`. Particular attention to:
   - The full ordering between UCSI activity (`SET_UOR`, `UCSI_GET_*`) and the direct `a600000.ssusb-role-switch` write — does stock use both, only one, or sequence them in a specific order?
   - Whether stock writes the `[R]` role-switch path at all, or whether its host transition is driven entirely through UCSI plus partner-state notifications.
   - FSA4480 mux state changes around the role swap.
   - `dwc3-msm` host-mode entry (`[K]`).
   - EUD detach behavior.
   - Binder calls into the charger and PMIC HALs (`[A]`) and any sysfs reads they cause as side effects (`[O]`).
3. **Use `key_press` and post-enumeration scenarios only where they answer a still-open question.** With HID/input nodes and key-sequence control already proven on Clear, do not duplicate run 195/196 with stock tracing just to reconfirm key traffic. Stock `getevent` plus HID/input ftrace is still valuable if Caps Lock LED behavior, input repeat semantics, or shell/control dispatch diverges from the stage0 path.
4. Treat `gadget_to_host` as an optimization/explanation lane for Nothing, not the critical path. It is useful if stock's ordering can reduce the manual-switch dependency, explain display loss, or name a hidden `[A]` dependency. If it does not name one of those, keep D6 moving through the already-proven Clear keyboard-control path and use this LLP for Pixel or for later refresh captures.
5. Decode. Diff the action list against the upstream `Usb.cpp` actions already mapped in the static findings note. Anything in the binary trace that does not appear in upstream is the proprietary portion worth investigating.
6. Replay into a single new D4/D6 RC only if the diff names an action that advances beyond the post-196 baseline. The replay's first goal is no longer "explain ECOMM" or "make key reports flow" — those are closed on Clear. The replay must either improve topology/display/control ergonomics on Nothing or feed a Pixel-side candidate.

## Cross-Phone Learning

Pixel and Nothing have architecturally different USB HALs (Google role-switch / PHY / eUSB2-repeater modules plus Maxim PMIC Type-C/PD drivers wrapping Qualcomm USB controller IP on Pixel, per LLP 0133; QTI USB service on Nothing). Their `actions.txt` files share the kernel-side typec/UCSI/dwc3 vocabulary but diverge above the kernel boundary.

Useful cross-phone learnings are limited to:

- **Kernel-side ordering primitives.** If both phones must wait for the same `port0-partner` read before a role write, that is a real cross-phone gate worth annotating in both LLP 0128 lanes.
- **DWC3 / xHCI registration shape.** Both phones use upstream dwc3; the host-mode entry sequence should look similar even if the role-switch glue differs.
- **Tooling.** scenario.sh and decode.py work on both phones with parameter changes only. A bug in either is a single fix.

Do *not* assume HAL-level patterns transfer. The QTI USB service and the Pixel `vendor.usb` HAL are not architecturally equivalent. Treat each phone's action list as primary evidence for that phone only, with cross-phone observations called out explicitly when they appear.

## Known Risks

- **Timing variance.** A daemon trace may include in-process retries, internal timers, or jitter that does not survive replay. Mitigation: 3-capture determinism rule.
- **Hidden state.** Some daemon decisions key off Android-side state we cannot reproduce in stage0 (property values from other services, binder callbacks from sibling HALs, in-memory state from earlier calls). Mitigation: action classes — `[A]` lines surface `requires-runtime-architecture` dependencies explicitly; `candidate_gates.txt` (and after promotion, `gates.txt`) makes sysfs and uevent gates visible. If a binder call's *return value* shapes the next write and that return came from a sibling HAL we cannot reproduce, the replay must either (a) name a stage0-equivalent sysfs/uevent gate that observes the same kernel state, or (b) record the precondition in `hidden_state.md` as unresolved and continue only as a partial replay with an expected divergence. A recurring pattern of cross-HAL dependence is a signal that the daemon-as-runtime decision needs to be re-evaluated; promote that observation explicitly into a separate decision LLP rather than papering over it.
- **SELinux / context asymmetry.** A trace captured under stock Android with SELinux enforcing includes actions that succeed for the daemon and would fail from a different context. Stage0 runs without Android SELinux as init/PID 1, but a syscall that succeeds at the surface may produce different kernel-side behavior because the calling context's credentials, capabilities, or namespace are different. Mitigation: each replay verifies (a) the write returns success, (b) the kernel-side state observable via the same gate reads (`candidate_gates.txt` / `gates.txt`) matches the stock post-state. A successful write that doesn't change the post-state is a context bug, not a payload bug.
- **strace observer effect.** strace pauses every traced syscall. For a daemon doing high-frequency I/O during a USB-PD transition, this can mask or invert a race. Mitigation: after the strace decode names a candidate sub-sequence, capture once with a lighter tracer (kprobe on the named entry points only) to verify timing. Heavy kernel tracing is a third pass, not a first or second pass.
- **Replay drift over OTA.** The action list captured today may not match a later vendor build. Each oracle bundle is dated and pinned to a vendor build fingerprint; replay code is annotated with which capture it derives from. If an OTA invalidates a capture mid-replay-cycle, re-capture only the gadget_to_host scenario unless other scenarios changed shape; baseline scenarios are stable.
- **Decompile bleed-through.** It is easy to accidentally capture and stash decompiler output if a tool dereferences vendor symbols. Strip vendor symbols at the decode step, not at the publish step, and write clean summaries against upstream counterparts. The `decode-summary.txt` opaque-vendor-symbol count makes accidental bleed-through visible.
- **Capture volume.** A busy daemon during gadget_to_host can produce hundreds of thousands of syscalls in 10s. Mitigation: noise filter spec; decoder rejects captures >500K raw lines until filter or window is reduced.
- **Control-path failure.** Wi-Fi ADB may drop during a USB role swap; cable ADB is unavailable during gadget_to_host. Mitigation: pre-started on-device script with post-run retrieval as fallback; LLP 0131 R0 (camera) supplies independent confirmation of phone state during the blind window. Each scenario records its control path in the manifest so a failure mode is attributable.

## Success Criteria

Tiered. Do not treat earlier milestones as failures because later ones haven't landed.

- **M0: tooling.** Phase 0 complete; scenario.sh, decode.py, stage0-capture.md, and test-capture exist; decoder tests pass against the recorded fixtures.
- **M1: capture and decode.** A single scenario reproducibly captured on a target phone with clean `actions.txt`, `candidate_gates.txt`, `decode-summary.txt`, local-only `actions.raw.txt` hash recorded, and (after the determinism rule + perturbation tests) at least an initial `gates.txt`; manifest strong enough for another operator to repeat the capture; ≥3-capture determinism applied.
- **M1.5: stock-vs-stage0 diff.** The same scenario captured on stock and on stage0 (negative capture), with a side-by-side diff produced and reviewed.
- **M2: replay advancement.** A stage0 replay of the scenario reaches at least one observable advancement that the *current* baseline does not. On Nothing post-194, the baseline already produces `xhci-hcd.1.auto` and HID/input nodes via the manual-switch topology, so an M2 advancement must go further: key reports flow into a stage0-visible input consumer, Caps Lock LED responds to a stage0 write, display retention across the cable switch is achieved by replaying a stock action set, or `port0/data_role=host` succeeds without `ECOMM` after replaying a previously unknown precondition. On Pixel, M2 is `xhci-hcd.*.auto` appears, root hubs present, HID enumeration visible, or `data_role=host` succeeds.
- The replay artifact is small and reviewable: one RC file, one decode, one diff.
- The same approach works on the second phone family without rebuilding the toolchain, or the document explains why the second family is deferred.

## Kill Criteria

The lane is killed (status flipped to `Tombstoned`) if any of the following:

- Phase 0 takes longer than 3 weeks. The decoder is harder than expected; either the strace-only approach is wrong or the lane is mis-scoped. Re-evaluate before continuing.
- Phase 3 (`gadget_to_host` capture on Nothing Pink) takes more than 2 weeks of bench attempts without producing a clean `actions.txt`. The control path is the most likely cause; either solve it or accept that this scenario is not capturable on this phone today.
- Phase 4 enters M2-stuck: two stage0 replays from clean diffs produce no observable advancement, or 4 weeks of Phase 4 bench time elapse without M2, whichever happens first. The gates analysis (`gates.txt` plus unpromoted `candidate_gates.txt` entries) plus `hidden_state.md` identifies hidden-state dependencies that cannot be reproduced from stage0. The lane has named the failure mode (cross-HAL state) and that finding gets promoted to a separate decision LLP about whether to revisit daemon-as-runtime.
- A vendor OTA invalidates a capture mid-replay-cycle and the cost of recapture exceeds the cost of waiting for Cynthion + static decompile to converge.

A killed lane still produces value: the captured `actions.txt` files become the most detailed reference for the daemon's behavior the project has, and feed back into 0128. Raw local bundles are retained under `$EXPOSE_BUILD/oracle-bundles/<capture_id>/` until their hashes and clean summaries have been folded into the relevant finding notes; after that, raw retention is an operator choice, but deletion must be recorded in the bundle manifest or a nearby retention note so future readers know whether the raw trace still exists.

## Open Questions

- Which scenarios should be re-captured after every vendor OTA. The determinism rule already requires at least three captures for gate promotion; the open question is whether only `gadget_to_host` needs OTA refresh or whether baseline scenarios drift enough to refresh too.
- Whether to invest in `eBPF`-based capture on stock builds. Higher signal-to-noise than ftrace, but availability varies by kernel build.
- How much the oracle captures should be replayed verbatim vs translated through LLP 0128 candidates. Default: prefer the replay; use static decompile to explain why a specific replayed action works.
- Whether to expand the LLP 0131 prerequisite from unattended `gadget_to_host` captures to all future `gadget_to_host` captures. Current rule: the rig is hard-required for unattended runs; attended runs are allowed until a control-path failure costs a phone-day.

## Exit Criteria

Mark this LLP `Active` when:

1. Phase 0 deliverables exist (`scenario.sh`, `decode.py`, `stage0-capture.md`, `test-capture/`), the decoder passes its pytest against the test fixtures, and LLP 0128's candidate template has the `Oracle:` field. This intentionally makes `Active` mean "approved and ready for phone bench work"; the first phone capture is Phase 1, not part of the Active gate.

Once Active, mark the workstream complete with a completion note, not `Tombstoned`, when the lane has produced a replay or trace finding that the D4 work explicitly consumes, even if D4 itself is not complete. Mark the lane `Tombstoned` only for the kill criteria or if a newer LLP supersedes this workstream.

Completion note criteria:

1. At least one D4 payload or finding is directly traceable to a captured oracle action list.
2. The action lists for both Pixel and Nothing have been folded back into LLP 0128's candidate state, closing or moving the relevant candidates.
3. The capture recipe is reproducible enough that a fresh phone OTA can produce a refreshed oracle without re-deriving the tooling.

If after a bounded effort no scenario produces a usable replay, mark `Tombstoned` per Kill Criteria with a short note explaining which kill criterion fired. In that case, full daemon-as-runtime becomes the next decision to evaluate, and gets its own LLP.
