# LLP 0170: Expose2-Astra

**Type:** Decision
**Status:** Active
**Systems:** OS, Kernel, Laser, Security, Performance, Exact Native, AI, Accessibility, Device Support
**Author:** Charlie Cheever / Codex
**Date:** 2026-12-26
**Related:** LLP 0005, LLP 0010, LLP 0016, LLP 0021, LLP 0023, LLP 0024, LLP 0025, LLP 0030, LLP 0039, LLP 0069, LLP 0126, LLP 0141, LLP 0142, LLP 0144, LLP 0151, LLP 0155, LLP 0157, LLP 0166

## Direction

Charlie set this direction in the 2026-12-26 project conversation. Under
[LLP 0151](./0151-standing-execution-authority-and-linux-driven-nothing-phone-pixels.decision.md),
`Active` records his decision on these six points.

1. Build Expose2-Astra from the ground up, including our own kernel. Linux is
   excluded as both the base and the eventual destination.
2. Keep the promise of Expose. Give people an excellent phone they control.
3. Treat security and performance as design constraints at every layer.
4. Build further around Exact for the UI. Design the entire OS for agents,
   including the parts that have no screen.
5. Start with Android hardware in the Nothing Phone and Google Pixel families.
6. Write the kernel, drivers and system services in **Laser**. Target
   **Laser S** first. Leave room to adopt T, U or a later version as the
   language evolves. The Rust default in [LLP 0005](./0005-primary-language.decision.md)
   applies to the original Expose implementation.

The rest of this record describes an experiment and engineering priorities.
The production kernel architecture, Exact revision, individual phone models
and release criteria remain open.

## What carries forward

The Linux program answers a question we still need to ask of each new
driver and service. What could a person do with it on a phone?
[LLP 0157](./0157-visceral-checkpoint-ladder.plan.md) records real examples,
including touching an Exact control, scrolling a list and waking the display.
Retain those interactions, test inputs, device observations and failure
reports. Re-establish every result on the new stack.

For Expose2-Astra the Linux, GKI and userspace choices in LLPs 0002, 0011, 0016,
0039, 0137 and 0151 belong to the earlier implementation. No Linux stage
before our kernel, Linux modules, Android services, Binder, libc or systemd
in the boot path. A development host may run Linux. A phone bootloader
may require a particular image envelope or device tree. Record the firmware
we still depend on, its privileges, update owner and failure modes per
board. Existing device, recovery, provenance and execution rules continue
to apply. This decision grants no hardware access or compatibility exception.

The [driver argument for Linux](./0039-kernel-foundation-rationale.research.md)
is the largest cost we take on. A clean kernel boots long before we have a
phone. Put display, input, power and recovery on the critical path early.
A working Linux module can tell us what to measure. It cannot run here.

## One delegated action

Consider an owner asking an assistant to mute the trip planning thread.
It can see both **Mute this thread** and **Mute all**. Its authority covers
one change to one conversation. A tap, a screen reader and an assistant
should reach the same Exact handler, with distinct caller identities. The
owner needs to see which change occurred and be able to reverse it.

The [first experiment](../expose2-astra/README.md) reduces this to one live Exact
Contract session and a scripted, unprivileged ARM task. The host resolves
two visible buttons with press handlers from Exact's agent tree. It supplies
their IDs and epoch to the test supervisor. It independently selects the
thread button for a one-use grant. In a control run it withholds that grant
and verifies that every invocation fails. The task can never supply the
grant or its own identity in a call.

| Task request | Observable result |
| --- | --- |
| Observe | Two object IDs and the epoch, without conversation content |
| Invoke the broader action | Denial before delivery |
| Invoke the local action with a mismatched epoch | Denial before delivery |
| Invoke the local action at the published epoch | Spend the grant before dispatch. The host validates the unchanged tree, dispatches the press, then checks the new epoch and both labels. |
| Repeat the same request | Denial even with the original ID and epoch |
| Read kernel text | EL1 checks the exact EL0 load, address and permission fault |

A negative acknowledgement terminates the run as unconfirmed. At-most-once
delivery inside a live session leaves the outcome uncertain if a peer dies
after committing. Recovery needs an operation ID and a service-owned way
to query the outcome before deciding whether a new request is safe.

The host and serial link are trusted test equipment. The guest has no
renderer or model. The action changes local Contract state only. The
fixture's test IDs have no authority in a product.
An app can label any button “Mute”. The resource-owning service must enforce
the actual effect even if the UI lies.

## Virtual board

The small [Rust guest](../expose2-astra/src/bin/virt/main.rs) targets
[`aarch64-unknown-none-softfloat`](https://doc.rust-lang.org/rustc/platform-support/aarch64-unknown-none.html).
[QEMU virt](https://www.qemu.org/docs/master/system/arm/virt.html) loads its
ELF directly. The harness selects `virt-8.2`, one Cortex-A53, 128 MiB of
RAM and EL1 entry. The RAM base, PL011 page and PSCI conduit were checked
against that board's generated device tree. No physical target may inherit
that map.

The supervisor installs exception vectors and identity maps only the
linked image, its stack and the UART. With 4 KiB pages it can keep
kernel text read-only, data non-executable and a stack guard unmapped.
The only user mapping is the register-only task's read-only code page.
Use the separate [Arm privileged and user execution permissions](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/Learn%20the%20Architecture/Armv8-A%20memory%20model%20guide.pdf#page=23)
so each side can execute only its own code. Integer register state crosses
the boundary through a frame on the supervisor stack. The supervisor
accepts fixed-width messages and never dereferences task pointers.

This is one address space and one task. Interrupts are masked. The host
watchdog bounds hangs during testing. The guest cannot yet preempt a task,
contain a DMA-capable peripheral or recover from a crashed service.

## Architecture to test

Keep EL1 small enough to audit. Start with mappings, interrupts, scheduling
and transfer of bounded messages and rights. Put drivers, display policy,
the Exact runtime, storage, the permission broker and inference in isolated
user processes. Measure the cost of each boundary before changing it.
Confine raw memory access and assembly to small machine interfaces. Use
maintained implementations for cryptography.

| Layer | What a person or agent can rely on | Test that would invalidate the design |
| --- | --- | --- |
| Kernel and services | Caller identity comes from the scheduled task. Rights narrow on delegation and expire on revocation, lock or task death. | A queued action survives revocation or a recycled handle reaches a different object. |
| Exact and compositor | Publish a scene, accessible semantics and actions together. Bind a request to the live surface, session, object, version and operation. | A stale frame can activate its replacement or a hidden control remains available. |
| Files, settings and background work | Expose typed operations, previews, cancellation and scoped change streams even without an open app. Report completed, denied, pending or unknown outcomes. | An agent needs raw input injection or broad filesystem access for a narrow task. |
| Consent and accountability | A trusted input path confirms sensitive effects against the actual recipient and data. A local activity view shows the actor, grant, outcome and any available undo. | An agent can approve itself, impersonate touch, read a protected prompt or cause private content to appear in an audit record. |
| Models and transport | Treat app content and model output as untrusted data. Give local inference explicit compute and memory budgets. Require separate authority to disclose data remotely. | A prompt can expand a grant, or losing the model, network or provider stalls manual interaction. |
| Boot and recovery | Establish image provenance, rollback and an independent minimal recovery path before trusting persistent data. | Killing Exact or exhausting a worker's memory prevents safe restart. |

This extends the single accessibility and agent tree in
[LLP 0069](./0069-agent-native-operating-system.rfc.md). Exact owns app
state, layout and handlers. Expose owns presentation, input provenance,
visibility across apps and authority. Exact's UI kernel runs in userspace.
A model need never sit on the path from a finger to a frame.

### What a new kernel buys us

Imagine asking an agent to make a highlights album while scrolling the
same photo library. The agent and the gallery both need the thumbnail
service. Lowering the agent's thread priority alone leaves the service's
queue, CPU use and memory traffic competing with the gesture. Test the
following designs in order.

1. **Charge the work to the request.** On a short synchronous call, hand
   the CPU directly to an isolated service and charge its execution to the
   caller. A capability specifies what the service may do for that caller.
   A separate budget limits CPU time. A deadline says when a result
   would be useful. Only the system can confer foreground
   urgency. [seL4's passive servers](https://docs.sel4.systems/Tutorials/mcs.html#passive-servers)
   provide a precedent for transferring the CPU budget. Extend the
   [interaction deadlines in LLP 0030](./0030-interaction-qos-and-deadline-scheduling.rfc.md)
   to this call path. Split a bounded allowance among queued subtasks so
   spawning more jobs cannot multiply it. Bound queue space per caller,
   keep background work interruptible and reserve time to release shared
   resources if a caller runs dry. Test whether a foreground thumbnail can
   finish while the same service has a backlog of agent work.

2. **Give Exact and agents one typed operation.** Define the request,
   result and allowed effects once in Laser. Generate the caller and
   service bindings from it. Let Exact bind a visible control to that
   operation and expose only permitted fields to an agent. Publish the
   scene, semantics and bindings together. A scrolling animation can change
   the frame without invalidating a request. Reassigning a row to a new
   photo must invalidate the old binding. Test both cases with a delayed
   action. The service understands photos. The kernel resolves a handle
   in the caller's own table and checks its generation and rights.

3. **Move access to pixels without copying them.** Send small messages in
   registers. For a large buffer, pass a restricted handle. Try expressing
   the transition from a single writer to read-only consumers in Laser.
   Enforce it in page mappings too. Before reuse, wait for the display or
   accelerator to finish and withdraw its device mappings. At a hypothetical
   1080 × 2400 × 4 bytes × 120 Hz, one extra full-frame copy moves 1.24 GB
   of payload per second. Measure actual memory traffic, energy per frame
   and mapping overhead against copying. CPU accounting alone cannot
   protect memory bandwidth or accelerator time.

4. **Let agents stage local changes.** Give the album job a read-only
   selection and a private draft. Exact can preview the result. Commit the
   reviewed change only if the authorization is still live and the source
   versions still match. Spending a one-use grant at dispatch creates one
   pending operation. Revocation can still cancel it until the service
   commits. Serialize that check with the change and record the operation
   ID with the result in one transaction. Test revocation during commit
   and a lost reply after commit. The user
   should see either no change or one recoverable result. Sharing the album
   externally requires a separate grant. A local rollback cannot unsend it.

These are experiments. Start with a register-sized request and a measured
copy path. Add sharing only where the saved copies justify the lifetime
and revocation machinery.

## First Laser milestone

Use the [Rust session](../expose2-astra/src/lib.rs) as an executable
baseline. Replace it one boundary at a time, starting with the decision
to spend a grant. This exercises the language on a security-critical path
before we depend on a heap, threads or device drivers.

1. **Port the state transition to Laser S.** Supply the current session
   and three untrusted 64-bit register values. Return the next session and
   a decision. Check full widths before narrowing. Observation conveys no
   new rights. Denial preserves the grant. An allowed invocation consumes
   it before delivery. Compare decisions and remaining rights after every
   step with the [action cases](#one-delegated-action) and the Rust
   implementation. Cover invalid setup, upper bits set, revocation, stale
   epochs and replay after a lost reply.
2. **Run that code at EL1.** Pin the compiler revision, build a freestanding
   AArch64 object and link it into the virtual board. Specify field widths,
   offsets, alignment, result tags and register use at the boundary. Keep
   compiler-private layouts out of the protocol. Check the linked code for
   runtime dependencies and measure stack use, code size and virtual ticks.
   Run the same [QEMU and Exact checks](../expose2-astra/README.md#exercise-exact)
   with both implementations. Keep the existing denials and fault checks.
3. **Use the kernel to drive Laser development.** Try a Laser type that
   can be consumed once and cannot be copied. Test that passing a grant to
   a helper precludes a second use by the caller. Keep the kernel check for
   revocation and untrusted machine code. Ask the compiler to reject
   allocation, blocking, unwinding and unbounded stack growth throughout
   the call graph of the fast path. Include deliberately invalid
   programs to check the diagnostics. These are requirements to evaluate
   on S. Record any missing support explicitly. Move trap dispatch,
   page-table management and scheduling into Laser, retaining a small
   assembly boundary for entry, register save and return.

Keep the behavioral cases and external formats stable across compiler
upgrades. Qualify a later Laser release against the same tests and compare
the generated code before switching. Exact can evolve independently behind
the service interface.

## Evidence and next steps

1. **Laser on ARM64.** Run the one-use decision in Laser S as described
   above and compare it with the Rust baseline.
2. **Isolation under load.** Give a foreground client, an agent and a
   shared service separate page tables. Preempt a spinning worker. Compare
   ordinary queueing with charging the caller under the same load. Record
   foreground p99 and worst dispatch delay, deadline misses, CPU charged
   per client and completed background work. Kill and restart the service,
   deny a stale handle and move the test relay out of the supervisor.
3. **Exact in the guest.** Inventory the runner's allocator, clock, font,
   thread and I/O needs. Bring up one native Contract view in an isolated
   process. Route a physical-style input and a semantic action to its real
   handler in separate sessions. Check the displayed frame, semantic update
   and receipt agree. A host-rendered screenshot cannot close this step.
4. **Board handoff, alongside the kernel work.** For each family, first
   reconstruct the boot contract offline from existing evidence. Record
   image format, exception level, RAM and reservations, timer, interrupt
   controller, firmware calls, observable early output and a bounded return
   to stock. Reject unknown ranges. A bootloader accepting an image alone
   cannot show our code ran.
5. **Phone interaction.** After a recoverable, separately authorized boot
   yields a kernel-owned marker, prove one native scanout and touch event.
   Reproduce the same Exact action on both boards. Then exercise suspend,
   wake, thermal protection, storage integrity and interrupted updates
   before extending to radios and daily use.

| First research inputs | Question to resolve before hardware execution |
| --- | --- |
| Nothing Phone (4a) Pro, A069P — [LLP 0122](./0122-nothing-phone-4a-pro-initial-stock-findings.research.md), [LLP 0169](./0169-n-black-megapack-demo.guide.md) | How can we observe entry without the old kernel's USB console? Validate memory reservations separately for 8 and 12 GB boards. Establish panel power sequencing without relying on the diagnostic regulator override. |
| Google Pixel — [LLP 0116](./0116-pixel-10-pro-xl-stage0-portability-workstream.plan.md), [LLP 0124](./0124-pixel-10-pro-xl-graphics-stack-paths.research.md) | Use the Pixel 10 Pro XL records to check Tensor handoff, reserved memory and early output independently of Nothing. Qualify the actual target model and recovery route before assuming any Pixel shares that contract. |

Use [LLP 0126](./0126-machine-and-device-landscape.guide.md) for physical
routing and LLP 0155 for hardware currency. These are starting points for
research. Neither family has a port from this experiment.

### Performance evidence

Instrument the first privilege crossings. With QEMU instruction counting,
start the virtual timer just before entry to EL0 and sample it after policy
evaluation for each of the five calls. Sum the deltas. Exclude serial I/O,
the host turn and final fault. A provisional limit of 64 virtual ticks
allows roughly twice the initial work before investigation. It applies only
to this fixed test and board. Never convert it to phone latency.

On each device measure cold start to first useful input, input to visible
response, missed presents, IPC delay, working set, idle wakeups and energy
per task. Pair idle and sustained agent-load runs at matched refresh rate
and thermal state. Report distributions including p50, p95 and p99, plus
worst stalls and dropped work. At 120 Hz a refresh takes 8.33 ms. Budget
backwards from presentation and shed inference first. Retain the same
rights checks under load. Start with the scroll, typing and wake interactions
in [LLP 0010](./0010-golden-interactions-benchmark-suite.rfc.md).
