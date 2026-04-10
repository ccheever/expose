# LLP 0030: Interaction QoS and Deadline Scheduling

**Type:** RFC
**Status:** Draft
**Systems:** Kernel, Runtime, Compositor, Performance
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Revised:** 2026-04-10
**Related:** LLP 0004, LLP 0008, LLP 0010, LLP 0013, LLP 0016, LLP 0018, LLP 0029, LLP 0033

## Summary

This RFC proposes that Expose should treat important user interactions as **deadline-carrying work**, not just "high priority" work.

When the user touches the screen, starts a scroll, begins typing, opens an app, or drives a system gesture, Expose should create an interaction timeline with one or more explicit milestones and propagate it through:

- input dispatch
- render-service scheduling
- app commit work
- Binder IPC
- GPU submission
- I/O and memory arbitration

The goal is simple:

> Visible response to active user interaction should beat background throughput every time.

## Motivation

Expose already plans to remove major architectural overhead:

- layer/surface compositor fast paths with compositor-native motion
- compositor-owned motion
- Binder control-plane propagation plus shared-memory compositor side channels where they help
- aggressive timer coalescing

Those are necessary, but they are not sufficient.

A phone can have:

- a fast compositor
- a good renderer
- a lightweight runtime

and still feel slow because of **tail latency**. The cause is often not average render cost. It is contention:

- a background sync wakes during a gesture
- image decode competes with input handling
- page faults for launch fight with writeback
- JS or layout work misses the frame deadline by 2 ms
- Binder traffic for non-visible services delays a visible request

The result is the classic problem where everything looks fine in a steady-state benchmark but the phone still feels "sticky" under real use.

Expose should therefore adopt a stronger model:

> Interactions create deadlines. The OS should know which work is on the path to satisfying that deadline and should explicitly suppress work that is not.

## Design

### Product goal

Expose should make the following statement true:

> When the user is actively interacting with the device, the stack should behave as if that interaction owns the machine until the visible response is delivered.

This does not mean starving the rest of the system indefinitely. It means:

- promoting critical work early
- shedding or delaying non-critical work
- measuring the resulting deadline hit rate

### Core principles

1. **Deadlines over vague priority**
A touch, keypress, launch, or gesture should carry an explicit deadline set tied to the display timeline.

2. **Tail latency matters more than average latency**
The p99 frame that misses is what the user feels.

3. **Promotion must be end-to-end**
Boosting only the app thread or only the compositor is not enough.

4. **Background work should cooperate by default**
Maintenance tasks must yield predictably to visible work.

5. **Untrusted apps do not self-assign critical priority**
The system owns promotion policy.

### QoS classes

Expose should define a small set of QoS classes:

#### 1. `interaction_critical`

Work required to satisfy the **current unmet interaction milestone** when missing that milestone would be user-visible immediately.

This includes both:

- the next visible response to active user input
- the next useful-progress milestone after an initial fallback has already been shown, such as reaching the first useful app frame after a launch snapshot

Examples:

- input dispatch
- compositor frame loop during active gesture
- foreground app commit path when it is on the active milestone path
- keyboard input handling
- camera preview path

#### 2. `frame_critical`

Work needed to keep the current visual experience smooth but not directly driven by fresh input.

Examples:

- compositor-owned animation frames
- visible video playback composition
- image upload needed for the next frame

#### 3. `user_visible`

Foreground work that matters soon, but is **not** on the current interaction milestone path.

Examples:

- app startup work that can wait until after the first useful frame
- route data binding that affects the active screen but is not required for the current useful-progress contract
- visible list item decode outside the immediate viewport

#### 4. `utility`

Useful short-lived work not on the current interaction path.

Examples:

- notification fetch handling
- indexing of new media
- speculative prewarm work

#### 5. `maintenance`

Background, deferrable, or charging-time work.

Examples:

- cache compaction
- large writeback
- artifact derivation
- full reindexing

### Interaction scheduler

Expose should add an **Interaction Scheduler** as a system facility coordinated closely with the render service.

Responsibilities:

- create interaction timelines
- assign deadline sets aligned with display presentation
- propagate QoS to app/runtime threads and service calls
- defer or suppress lower-class work
- emit trace events and scoreboard metrics

This does not need to be a single giant daemon. It is a policy layer spanning:

- the render service
- Binder service plumbing
- cgroup and scheduler controls
- storage and memory policy

### Triggering an interaction timeline

An interaction timeline should begin on events such as:

- touch-down
- key-down from the software keyboard or hardware buttons
- app icon activation
- app switcher focus and commit
- edge-back or swipe-home gesture start
- notification shade pull-down
- camera shutter and preview continuity

Each interaction timeline gets:

- an interaction id
- a start timestamp
- a deadline set with one or more milestones
- a set of participating threads, services, and GPU submissions

### Deadline sets, not single timestamps

Not every interaction is answered by one frame. Expose should model a small **deadline set** per interaction rather than one timestamp for everything.

Common milestones include:

- **first visible response**: the first stable acknowledgement the user can see, such as gesture motion, caret echo, a launch snapshot, or another immediate shell response
- **first useful progress**: the first frame or state that materially advances the task, such as the first useful app frame for launch or resume per LLP 0029
- **steady-state frame cadence**: subsequent frame deadlines while the interaction remains active

Different interaction types may use different subsets of these milestones. The important rule is that the scheduler knows which milestone is currently unmet and promotes only the work on the path to satisfying that milestone.

For launch and resume, once the first visible response has been satisfied, the work required to reach the route's first useful frame becomes the active interaction milestone and should be eligible for `interaction_critical` treatment until that milestone is met.

### Frame deadlines

For visible interactions, the render service should compute the relevant deadline or deadline set relative to the display phase.

Conceptually:

1. input sampled or activation committed
2. render service computes the next unmet milestone, such as first visible response, first useful progress, or the next steady-state frame
3. only the participating threads and services on the path to that milestone inherit the corresponding deadline
4. if the app misses the first visible-response deadline, the compositor uses the best available prior committed state, snapshot, or shell-owned fallback
5. if the app misses a later useful-progress deadline, the system preserves visible fallback, attributes the miss, and continues scheduling toward the next meaningful milestone

This connects directly to LLP 0008's "last committed state wins" model. Deadline scheduling is what makes that model systematic rather than incidental.

For launch and resume specifically, this means the scheduler should distinguish between:

- the deadline to show an immediate visual response
- the deadline to reach the route's first useful frame

Those are related, but they are not the same event. After the first visible-response milestone is satisfied, launch and resume work needed for the first useful frame remains on the active critical path rather than dropping automatically into a generic foreground bucket.

### Admission to the critical path

Starting an interaction timeline at touch-down does not mean every foreground task becomes `interaction_critical`.

The Interaction Scheduler should admit work to the critical path incrementally:

- compositor input dispatch, system recognizers, and compositor-owned motion needed for immediate response may become `interaction_critical` immediately
- declarative app recognizer kernels that participate directly in cross-boundary arbitration may become `interaction_critical` when they are on the currently winning or still-plausible arbitration path
- app-preview observers and Tier C custom recognizers from LLP 0033 remain below `interaction_critical` until the arena commits to the app side
- once a gesture arena commits to the app side, the minimum app threads needed for the next visible response may be promoted
- losing recognizers and their associated work are demoted immediately

This prevents revocable preview work from displacing compositor or system gesture work during unresolved arbitration.

### CPU scheduling policy

Expose should use the Linux scheduler and cgroup stack aggressively rather than relying on default heuristics.

At minimum:

- separate foreground-interaction, visible, utility, and maintenance cgroups
- use `uclamp` or equivalent utilization clamping to guarantee interactive headroom
- temporarily raise only the foreground app threads admitted to the active critical path
- deprioritize or freeze maintenance workers during interaction-critical windows

The system may also investigate newer mechanisms such as `sched_ext`, but the policy should not depend on unproven kernel work to be useful.

### Binder propagation

Binder is on the control path for most system services. Interaction deadlines should propagate over Binder transactions.

That means:

- visible, deadline-carrying Binder calls inherit elevated priority
- service worker threads servicing those calls are promoted appropriately
- unrelated utility or maintenance Binder traffic is deprioritized during interaction bursts
- Binder calls triggered only by revocable preview work do not inherit top-tier priority until the interaction commits them onto the critical path

This is especially important for:

- input method management
- app launch coordination
- permissions or picker flows that block visible progress
- camera and media service interactions

### GPU and render policy

The render service should map interaction timelines to GPU scheduling policy when the driver stack allows it.

Goals:

- prioritize command submission for interaction-critical frames
- avoid long-running best-effort GPU work overlapping with active gestures
- reserve headroom for camera preview and compositor composition

Where the driver cannot provide true queue priorities, Expose should still enforce this policy at submission time by ordering and delaying less-important work.

### I/O policy

I/O is a frequent source of jank during launch and scroll.

During an interaction-critical window, Expose should:

- prioritize page faults and file reads for the foreground app's working set
- delay bulk writeback
- pause or slow asset derivation and indexing
- limit opportunistic prefetch not directly tied to the active interaction

This matters most during:

- cold and warm app launch
- large list scrolls with image assets
- keyboard open with font or layout faults

### Memory and reclaim policy

Memory pressure must account for QoS too.

Rules:

- reclaim maintenance caches before foreground working-set pages
- kill speculative prewarm state before visible app state
- avoid foreground page reclaim during active gesture windows when possible
- preserve recently committed layer state and any retained fallback render metadata needed for fallback composition

This turns memory policy into part of interaction quality rather than a separate subsystem with different priorities.

### Runtime and SDK integration

The Expo runtime should expose a structured mapping from logical work to QoS classes.

Examples:

- JS thread handling revocable preview updates during unresolved gesture arbitration -> `user_visible`
- JS or layout work needed for the next frame after the gesture commits to the app side -> `interaction_critical`
- layout or reconciliation needed for this frame after app-side ownership is committed -> `interaction_critical`
- app-local custom recognizer logic on the preview path -> `user_visible`
- launch or resume work needed to satisfy the route's first useful frame after an initial snapshot is already visible -> `interaction_critical`
- additional startup work after the first useful frame -> `user_visible`
- image decode for near-future visible cells -> `user_visible`
- route data prefetch -> `utility`

Native apps should get a comparable API for declaring or inheriting QoS classes, but the system should remain the final authority.

### Work shedding

Expose should prefer dropping or delaying non-essential work to dropping visible response.

During interaction-critical windows, the system may:

- defer background sync callbacks
- defer non-visible image decodes
- pause cache compaction
- coalesce utility timers more aggressively
- tell the runtime to postpone non-essential GC or cleanup phases

If something must miss, it should be background ambition, not the user's finger.

### Observability

This RFC only matters if it is measurable.

The Interaction Scheduler should emit per-interaction traces that include:

- trigger time
- deadline-set assignment and milestone transitions
- participating threads and services
- missed-deadline cause attribution
- dropped or deferred work classes

LLP 0010 should incorporate:

- deadline hit rate by milestone class
- p95 and p99 miss size
- counts of deferred maintenance work during benchmark interactions

## Alternatives considered

### Generic Linux scheduling only

Rejected. The default scheduler is not designed around mobile interaction feel.

### Real-time scheduling for everything visible

Rejected. It risks starvation, complexity, and abuse. Expose needs a narrower and more explicit model.

### Let apps request arbitrary priority boosts

Rejected. Untrusted apps will overuse any such API.

## Implementation plan

### Phase 1: Trace-first model

- define interaction ids, deadline-set schema, and critical-path admission trace schema
- tag compositor, input, and foreground app work in traces
- measure current miss patterns on golden interactions

### Phase 2: CPU and Binder QoS

- introduce cgroup separation and promotion rules
- propagate QoS over Binder for visible calls
- distinguish provisional preview work from committed app-side critical work
- defer maintenance work during active interactions

### Phase 3: I/O and memory integration

- prioritize launch and viewport-critical reads
- teach reclaim and cache policy about interaction classes
- validate warm-launch and long-list-scroll improvements

### Phase 4: GPU and runtime cooperation

- integrate queue or submission prioritization where available
- expose runtime hooks for GC and work-shedding cooperation
- tune with LLP 0010 regression budgets

## Open questions

1. Which Linux primitives should Expose standardize on first: cgroup `uclamp`, `sched_setscheduler`, `ioprio`, or a more ambitious custom scheduler path?

2. How much Binder priority propagation should be policy in userspace versus attributes attached to the kernel transaction path?

3. What is the right runtime contract for GC deferral so that it improves frame deadlines without causing pathological later pauses?

4. Can the target GPU drivers expose enough scheduling control to make queue priorities meaningful, or does Expose need to solve most of this in submission ordering?

5. How should this model interact with accessibility and automation clients that are user-visible but not always on the immediate touch-to-pixel path?
