# LLP 0063: Adaptive Driver Architecture — User-Space Safety, Kernel-Space Speed, Mobile Power Efficiency

**Type:** RFC
**Status:** Draft
**Systems:** Kernel, Drivers, Compositor, Power Management, Performance
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0002, LLP 0004, LLP 0008, LLP 0013, LLP 0017, LLP 0030, LLP 0048, LLP 0055

## Summary

This RFC proposes an **adaptive driver architecture** for Expose that achieves three properties traditionally considered to be in tension:

1. **User-space driver stability** — isolated, restartable driver logic that cannot crash the kernel (the Fuchsia advantage)
2. **Minimal-overhead I/O** — zero-copy, low-latency data paths comparable to kernel-bypass systems like DPDK and SPDK
3. **Mobile-class power efficiency** — aggressive sleep, interrupt coalescing, and duty-cycle-aware scheduling comparable to iOS

The key insight is that Expose's compositor is a unique system-wide signal: it knows the exact interaction state of the entire device at all times — whether the user is actively touching the screen, watching an animation, staring at static content, or has the screen off. This signal drives the entire system between a high-performance polling mode and a low-power interrupt-driven mode, with sub-millisecond transitions.

The architecture combines five techniques:

- **eBPF for driver hot paths** — verified bytecode running in kernel space at native speed, with complex logic in user space
- **Split driver model with IOMMU isolation** — thin kernel shim + restartable user-space daemon, hardware-isolated
- **Shared-memory ring buffers with adaptive signaling** — zero-copy transport that transitions between spin-wait and sleep
- **Compositor-driven interaction mode** — the compositor broadcasts a system-wide signal that shifts all subsystems between poll mode and interrupt mode
- **Unified interrupt and timer coalescing** — one policy controls wake latency vs. power for every subsystem simultaneously

## Motivation

### The three-way tradeoff

**User-space drivers (Fuchsia model):** Drivers run as isolated processes. If a driver crashes, the process restarts without taking down the kernel. This is excellent for stability but adds context switches on every I/O operation (user → kernel → hardware → kernel → user). On Fuchsia, this is mitigated by Zircon's fast IPC (channels + VMOs), but it still adds measurable latency and power cost compared to in-kernel drivers.

**Kernel-bypass I/O (DPDK/SPDK model):** The application maps hardware registers and DMA buffers directly into user space, bypassing the kernel entirely. Latency is minimal — no syscalls, no context switches, no copies. The cost is power: DPDK polls continuously, burning a full CPU core at 100% utilization waiting for packets. Acceptable in a data center, fatal for a phone battery.

**Mobile power efficiency (iOS model):** iOS is aggressive about sleep. Apps are suspended, timers are coalesced, interrupts are batched, the CPU drops to deep C-states between events. The cost is latency: waking from sleep takes microseconds to milliseconds, and the system must re-warm caches and pipelines. iOS manages this by being extremely disciplined about what wakes the CPU and when.

These are usually presented as a trilemma — pick two. But the phone use case has a property that data centers and desktops don't: **extreme temporal locality of interaction**. A phone user actively interacts for seconds at a time, then stops. The active periods demand DPDK-class latency; the idle periods demand iOS-class efficiency. The transitions between these states are signaled by a single, authoritative source: the compositor.

### Why Expose is uniquely positioned

No existing mobile OS has a single component that:
1. Sees every touch event before any app
2. Knows whether an animation is running
3. Knows whether any app is actively rendering
4. Controls the display refresh rate
5. Can broadcast a mode change to the entire system in < 1ms

Expose's compositor is that component. It already owns touch input, gesture recognition, scroll physics, and frame scheduling (LLP 0008, LLP 0033, LLP 0034, LLP 0048). This RFC proposes using it as the clock for the entire system's power/performance mode.

Android has `PowerHint` and `ADPF` (Android Dynamic Performance Framework), but these are advisory hints from the framework to the kernel, not authoritative signals from a component that owns the interaction pipeline. iOS has similar internal mechanisms, but they are proprietary and not available to a Linux-based system.

## Design

### 1. Interaction modes

The compositor maintains a system-wide **interaction mode** that reflects the current state of user engagement. All subsystems — drivers, IPC, scheduling, interrupt coalescing — observe this mode and adjust their behavior.

| Mode | Trigger | Duration | Characteristics |
|------|---------|----------|-----------------|
| **Active** | Touch-down, gesture start, keyboard input | While interaction continues + ~100ms after last event | Poll mode. Minimum latency. All cores available. Touch prediction active. GPU at max clock. Interrupt coalescing disabled. |
| **Animating** | Compositor-driven animation running, scroll deceleration | Until animation completes or is interrupted | Frame-paced. CPU/GPU clocked to meet frame deadline, no higher. Interrupt coalescing = 1 frame period. |
| **Attentive** | Screen on, no active interaction, no animation | Until screen timeout or new interaction | Interrupt-driven. CPU at minimum frequency. GPU idle. Interrupt coalescing = 16-50ms. Timer coalescing aggressive. |
| **Dormant** | Screen off | Until wake event (button, modem, alarm, lift-to-wake) | Deep sleep (suspend-to-RAM or s2idle). Only modem, RTC, and sensor hub can wake. |

**Transition latency budget:** Active → Animating and Animating → Active must complete in < 1ms. Attentive → Active must complete in < 5ms. Dormant → Active is governed by LLP 0056 (wake/unlock latency, target < 500ms).

**The compositor broadcasts mode changes** via a shared-memory atomic variable mapped into every driver and system service. No IPC round-trip is needed — consumers poll or observe the variable at their natural cadence. For the Dormant transition, the kernel's suspend path handles the broadcast.

```
// Shared interaction mode, mapped read-only into driver processes
// Updated atomically by the compositor
struct InteractionState {
    mode: AtomicU8,           // Active=0, Animating=1, Attentive=2, Dormant=3
    frame_deadline_ns: AtomicU64,  // Next vsync deadline (0 if no frame pending)
    active_touch_count: AtomicU8,  // Number of fingers currently down
    sequence: AtomicU64,      // Monotonic counter, incremented on every change
}
```

### 2. eBPF for driver hot paths

#### The idea

eBPF (extended Berkeley Packet Filter) allows verified bytecode to run inside the Linux kernel. The eBPF verifier guarantees that programs:
- Cannot access arbitrary memory (only maps and context)
- Cannot loop infinitely (bounded iteration)
- Cannot call arbitrary kernel functions (only approved helpers)
- Cannot crash the kernel

This gives us Fuchsia's core safety property — driver code that provably cannot take down the system — while running at kernel speed with zero context switches.

#### How it applies to Expose

For each driver subsystem, identify the **hot path** (the per-event, per-frame, or per-interrupt code that runs at high frequency) and the **cold path** (initialization, configuration, error recovery, firmware management).

| Subsystem | Hot path (eBPF in kernel) | Cold path (user-space daemon) |
|-----------|--------------------------|-------------------------------|
| **Touch input** | Read touch controller registers, apply calibration matrix, format touch event, write to shared-memory ring | Controller initialization, firmware update, calibration, gesture recognition parameters |
| **Sensor hub** | Read sensor FIFO, batch events, write to ring buffer, apply interaction-mode-aware sampling rate | Sensor discovery, calibration, power management policy |
| **GPU command submission** | Validate and submit pre-built command buffers to hardware queue | Shader compilation, memory management, context creation, error recovery |
| **Audio** | DMA buffer management, sample format conversion, mixing for simple cases | PipeWire session management, routing policy, codec configuration |
| **Network (Wi-Fi)** | Packet classification, fast-path forwarding, interrupt coalescing adjustment | Association, authentication, roaming, power save mode transitions |
| **Modem IPC** | QMI/QRTR message routing between modem and telephony service | Modem initialization, SIM management, network registration, VoLTE setup |

#### eBPF + interaction mode

eBPF programs read the interaction mode from a BPF map that mirrors the compositor's `InteractionState`. The same eBPF program changes its behavior based on the mode:

```c
// Pseudocode: touch input eBPF program
SEC("perf_event/touch_irq")
int handle_touch(struct touch_irq_ctx *ctx) {
    u8 mode = load_interaction_mode();

    struct touch_event ev = read_touch_registers(ctx);
    apply_calibration(&ev);

    if (mode == MODE_ACTIVE) {
        // Active mode: write immediately, no batching
        // Also run touch prediction extrapolation
        struct touch_event predicted = extrapolate_touch(&ev);
        ringbuf_submit(&ev);
        ringbuf_submit_predicted(&predicted);
    } else if (mode == MODE_ANIMATING) {
        // Animating mode: batch until next frame deadline
        batch_touch_event(&ev);
    } else {
        // Attentive/Dormant: batch aggressively, wake on first touch
        batch_touch_event(&ev);
        if (is_first_touch(&ev)) {
            signal_mode_transition_hint(MODE_ACTIVE);
        }
    }
    return 0;
}
```

#### Maturity and risks

eBPF for networking (XDP, TC) is production-grade and used at massive scale (Facebook, Cloudflare, Google). eBPF for device drivers is newer — the `BPF_PROG_TYPE_STRUCT_OPS` mechanism allows replacing kernel subsystem callbacks with eBPF programs, and work is ongoing to extend this to more subsystems.

**Risk:** Not all driver hot paths can be expressed within eBPF's constraints (bounded loops, limited memory access patterns, restricted helper set). GPU command submission in particular may exceed eBPF's complexity limits. The fallback is a thin, audited kernel module for that specific hot path.

**Mitigation:** Start with touch input and sensor hub, where the hot path is simple and well-bounded. Expand to other subsystems as eBPF capabilities mature (the Linux eBPF subsystem is under very active development).

### 3. Split driver model with IOMMU isolation

For subsystems where eBPF cannot express the hot path, use a split driver model:

```
┌─────────────────────────────────────────────┐
│  User-space driver daemon (restartable)     │
│  - Complex logic, state machines            │
│  - Firmware management                      │
│  - Error recovery                           │
│  - Communicates via shared-memory rings     │
├─────────────────────────────────────────────┤
│  Thin kernel shim (~500-2000 lines of C)    │
│  - DMA setup and teardown                   │
│  - Interrupt handling → ring buffer write   │
│  - Hardware register access                 │
│  - Safe-state on daemon crash               │
├─────────────────────────────────────────────┤
│  IOMMU (hardware)                           │
│  - Restricts DMA to allowed memory regions  │
│  - Prevents crashed daemon from corrupting  │
│    kernel memory via stale DMA descriptors  │
└─────────────────────────────────────────────┘
```

#### IOMMU on target hardware

Both target SoCs have IOMMUs:
- **Snapdragon 7 Gen 4:** Qualcomm SMMU (System Memory Management Unit), ARM SMMU v3 compatible
- **Tensor G5:** ARM SMMU v3

The IOMMU restricts each device's DMA access to specific memory regions. If the user-space daemon crashes and leaves stale DMA descriptors, the IOMMU prevents the hardware from writing to kernel memory or other processes' memory. This is the same mechanism that enables safe GPU and NIC passthrough to VMs via VFIO.

#### Crash recovery protocol

1. Kernel shim detects user-space daemon is unresponsive (missed heartbeat or process exit)
2. Kernel shim puts hardware in safe idle state (stop DMA, mask interrupts)
3. Kernel shim preserves ring buffer state (last known good position)
4. systemd restarts the daemon
5. Daemon reads ring buffer state, re-initializes its internal state, resumes

**Target recovery time:** < 100ms for non-interactive subsystems (sensors, modem IPC). < 16ms (one frame) for interactive subsystems (touch, display). During recovery, the compositor shows the last good frame — the user sees a frozen frame for at most one frame period, not a crash.

#### When to use split drivers vs. eBPF

| Criterion | eBPF hot path | Split driver |
|-----------|--------------|--------------|
| Hot path complexity | Simple, bounded | Complex, stateful |
| Latency requirement | < 1μs | < 100μs acceptable |
| Example | Touch IRQ handling, sensor reads | Camera ISP pipeline, GPU memory management |
| Kernel code size | Zero (verified bytecode) | 500-2000 lines (audited C) |
| Crash isolation | eBPF verifier prevents crashes | IOMMU + safe-state + restart |

### 4. Shared-memory ring buffers with adaptive signaling

All data paths — driver-to-service, app-to-compositor, service-to-service — use a common ring buffer architecture. This is a generalization of the scene graph transport already planned in LLP 0013.

#### Ring buffer design

```
┌────────────────────────────────────────┐
│  Shared memory region (memfd or hugetlb)│
│                                        │
│  ┌──────────────────────────────────┐  │
│  │  Ring header (cache-line aligned) │  │
│  │  - write_pos: AtomicU64          │  │
│  │  - read_pos: AtomicU64           │  │
│  │  - interaction_mode: AtomicU8    │  │
│  │  - eventfd: FileDescriptor       │  │
│  └──────────────────────────────────┘  │
│                                        │
│  ┌──────────────────────────────────┐  │
│  │  Data slots (power-of-2 count)    │  │
│  │  - Fixed-size or variable-size    │  │
│  │  - Zero-copy: producer writes,    │  │
│  │    consumer reads, no memcpy     │  │
│  └──────────────────────────────────┘  │
└────────────────────────────────────────┘
```

#### Adaptive signaling

The consumer side adapts its wait strategy based on the interaction mode:

```rust
fn wait_for_data(ring: &RingBuffer) -> &[u8] {
    let mode = ring.interaction_mode();

    match mode {
        Mode::Active => {
            // Spin-wait for up to 5μs, then fall back to eventfd
            // This matches DPDK-class latency for touch/render hot paths
            for _ in 0..500 {
                if ring.has_data() { return ring.read(); }
                core::hint::spin_loop();
            }
            ring.wait_eventfd()  // Fall back if no data after 5μs
        }
        Mode::Animating => {
            // Brief spin (1μs), then eventfd
            // Frame-paced: data arrives at vsync cadence
            for _ in 0..100 {
                if ring.has_data() { return ring.read(); }
                core::hint::spin_loop();
            }
            ring.wait_eventfd()
        }
        Mode::Attentive | Mode::Dormant => {
            // No spinning. Pure eventfd wait.
            // Kernel coalesces this with other timers.
            ring.wait_eventfd()
        }
    }
}
```

**Why this matters:** In Active mode, the 5μs spin window absorbs almost all touch and render events without a syscall — the producer writes, the consumer reads, no kernel involvement. In Attentive mode, the same code path costs zero CPU — the thread sleeps in the kernel until an event arrives.

The total system power difference between "all consumers spinning" and "all consumers sleeping" is significant — potentially 200-500mW on a mobile SoC. By spinning only during the ~10-20% of screen-on time that involves active interaction, the average power cost of the spin window is 20-100mW — a rounding error in the phone's power budget.

#### Ring buffer subsystems

| Ring | Producer | Consumer | Typical rate |
|------|----------|----------|-------------|
| Touch input | eBPF touch handler | Compositor | 120-240 Hz during touch |
| Scene graph | App (Fabric renderer) | Render service | 120 Hz during animation |
| Sensor data | eBPF sensor handler | Sensor service | 50-200 Hz when active |
| Audio | PipeWire | Audio hardware (DMA) | 48 kHz continuous during playback |
| Modem events | Kernel shim | Telephony service | Sporadic |
| GPU completion | Kernel (fence signal) | Compositor | 120 Hz during rendering |

### 5. Unified interrupt and timer coalescing

The interaction mode drives a single, system-wide coalescing policy. Instead of each subsystem independently configuring its own interrupt moderation, the compositor sets the global policy and subsystems inherit it.

#### Implementation

A kernel module (or eBPF program attached to the timer subsystem) adjusts coalescing parameters when the interaction mode changes:

| Parameter | Active | Animating | Attentive | Dormant |
|-----------|--------|-----------|-----------|---------|
| Touch interrupt coalescing | Disabled (immediate) | 1 frame (8.3ms) | 50ms | N/A (suspended) |
| Sensor interrupt coalescing | Disabled | 1 frame | 100ms | N/A |
| Network interrupt coalescing | 50μs | 1ms | 10ms | N/A |
| Timer slack (`PR_SET_TIMERSLACK`) | 0 | 1ms | 50ms | N/A |
| CPU idle target C-state | C1 (fast wake) | C3 | C6 (deep idle) | Suspend-to-RAM |
| GPU power state | Active, max clock | Active, frame-paced clock | Idle (power gated) | Off |
| Display refresh rate | 120 Hz | 120 Hz (or adaptive per LLP 0048) | 60 Hz or 1 Hz (LTPO) | Off |

#### LTPO integration

Modern OLED panels (including the Nothing Phone (4a) Pro) support LTPO (Low-Temperature Polycrystalline Oxide), which allows the display refresh rate to drop as low as 1 Hz for static content. The interaction mode maps directly:

- **Active:** 120 Hz
- **Animating:** Adaptive (match animation frame rate, per LLP 0048)
- **Attentive:** 1-10 Hz (static content, only clock/notification updates)
- **Dormant:** Display off

The power savings from LTPO in Attentive mode are substantial — display power drops by ~90% compared to maintaining 60 Hz for static content.

### 6. Compositor as the system clock

The compositor doesn't just broadcast the interaction mode — it is the authoritative source of timing for the entire system during Active and Animating modes.

**Frame deadline propagation:** The compositor publishes the next vsync deadline in the `InteractionState` struct. All subsystems that need to deliver data for the next frame (touch input, scene graph updates, GPU completion) use this deadline to schedule their work. This is the deadline-scheduling model from LLP 0030, driven by a concrete hardware signal (vsync) rather than abstract priority levels.

**Touch-to-frame pipeline:**
```
Touch IRQ → eBPF reads registers → ring buffer write → compositor reads →
gesture recognition → scene graph update → GPU submit → scanout

Total budget: 8.3ms at 120 Hz
Target: < 5ms touch-to-pixel (leaving 3.3ms margin)
```

In this pipeline, the eBPF touch handler and the ring buffer read happen without any syscall or context switch. The only kernel crossing is the original interrupt. Everything else is user-space computation on shared memory.

## Comparison with existing approaches

| Property | Linux (standard) | Fuchsia | DPDK | iOS | **Expose (this RFC)** |
|----------|-----------------|---------|------|-----|----------------------|
| Driver crash isolation | No | Yes (user-space) | No | No | Yes (eBPF + IOMMU + split) |
| Hot-path latency | ~5-20μs (syscall) | ~2-10μs (channel) | < 1μs (poll) | ~2-5μs (kernel) | < 1μs (eBPF + spin) in Active mode |
| Power efficiency | Moderate | Moderate | Terrible (100% CPU) | Excellent | Excellent (adaptive) |
| Restart without reboot | No | Yes | No | No | Yes (daemon restart) |
| Zero-copy I/O | Sometimes (splice, etc.) | Yes (VMOs) | Yes (hugepages) | Yes (IOSurface) | Yes (shared-memory rings) |

## Implementation plan

### Phase 1: Ring buffer library and interaction mode (Step 3-4 timeframe)

- [ ] Implement the shared-memory ring buffer library in Rust
- [ ] Define the `InteractionState` struct and compositor broadcast mechanism
- [ ] Use the ring buffer for scene graph transport (replacing ad-hoc shared memory from LLP 0013)
- [ ] Implement adaptive signaling (spin/eventfd based on mode)
- [ ] Compositor publishes interaction mode transitions

This phase validates the core mechanism with the scene graph path, which is already planned.

### Phase 2: eBPF touch input (Step 3 timeframe)

- [ ] Write eBPF program for touch controller interrupt handling on Nothing Phone
- [ ] Touch events flow: hardware IRQ → eBPF → ring buffer → compositor
- [ ] Measure: touch-to-compositor latency with eBPF vs. standard evdev path
- [ ] Implement interaction-mode-aware touch batching in the eBPF program
- [ ] Touch prediction in eBPF (extrapolate touch position, per LLP 0047)

This phase validates eBPF for driver hot paths with the most latency-sensitive subsystem.

### Phase 3: Unified coalescing (Step 10 timeframe)

- [ ] Kernel module or eBPF program that adjusts interrupt coalescing based on interaction mode
- [ ] Timer slack adjustment per interaction mode
- [ ] CPU idle state policy per interaction mode
- [ ] LTPO refresh rate control per interaction mode
- [ ] Measure: power consumption in each mode, transition latency between modes
- [ ] Validate: Active mode latency matches or beats Phase 2 numbers; Attentive mode power matches or beats stock Android idle

### Phase 4: Split drivers for complex subsystems (Step 15+ timeframe)

- [ ] Split driver architecture for camera ISP (thin kernel shim + user-space daemon)
- [ ] IOMMU isolation validated on target hardware
- [ ] Crash recovery protocol: daemon restart within one frame period
- [ ] Evaluate split driver for GPU memory management (Mesa/Turnip)

### Phase 5: Generalize to all subsystems (Step 23+ timeframe)

- [ ] eBPF sensor hub handler
- [ ] eBPF audio DMA handler (if latency-sensitive enough to justify)
- [ ] Ring buffer for modem IPC
- [ ] System-wide power/latency measurements: quantify the benefit of adaptive mode switching
- [ ] Publish findings and contribute eBPF driver infrastructure upstream

## Risks and mitigations

### eBPF verifier limitations

**Risk:** Some driver hot paths may be too complex for the eBPF verifier (deep loops, complex pointer arithmetic, large state).

**Mitigation:** eBPF capabilities are expanding rapidly. The verifier has grown significantly more capable each kernel release. For hot paths that exceed eBPF's limits, fall back to the split driver model (thin kernel shim). The architecture doesn't depend on eBPF for everything — it's an optimization for the simplest, most latency-sensitive paths.

### Interaction mode latency

**Risk:** Transitioning from Attentive to Active too slowly could cause the first touch event to feel sluggish.

**Mitigation:** The first touch interrupt itself triggers the mode transition. The eBPF touch handler handles the first event immediately (no batching for first-touch) and simultaneously signals the mode change. The compositor processes the mode change on the next iteration of its event loop (< 1ms). Subsystems that read the mode atomically from shared memory transition within their next wake cycle.

Additionally, LLP 0029 (App Readiness) and LLP 0056 (Wake/Unlock Latency) already address the related problem of making the first post-wake interaction responsive. The interaction mode is a complementary mechanism.

### IOMMU availability and configuration

**Risk:** IOMMU configuration on mobile SoCs is often controlled by firmware and may not expose fine-grained per-device isolation.

**Mitigation:** Validate IOMMU granularity during Phase 0/1 hardware bring-up. If per-device isolation is not available for a specific peripheral, that subsystem uses eBPF (which doesn't need IOMMU) or a traditional in-kernel driver. The split driver model is an option, not a requirement, for each subsystem.

### Power measurement complexity

**Risk:** The power savings from adaptive mode switching may be difficult to measure in isolation from other power management work (LLP 0017, LLP 0048, LLP 0055).

**Mitigation:** Measure in controlled scenarios: fixed workload (e.g., scrolling a feed for 30 seconds then idle for 30 seconds), compare power draw with and without adaptive mode switching. The ring buffer spin-wait power cost is independently measurable (compare spin-wait vs. pure eventfd for the same workload).

## Open questions

1. **eBPF for GPU command submission.** Can the Mesa/Turnip driver's command submission hot path be expressed as eBPF? Vulkan command buffers are pre-built in user space and submitted to the kernel via ioctls. Replacing the ioctl with an eBPF program that directly writes to the GPU's hardware command queue would eliminate the last syscall on the render path. This is speculative and may not be feasible within eBPF's constraints.

2. **Audio latency vs. eBPF.** PipeWire already achieves good latency via direct ALSA access and RT scheduling. Is there value in an eBPF audio DMA handler, or is the current architecture sufficient?

3. **Interaction mode granularity.** Four modes (Active, Animating, Attentive, Dormant) may be too coarse. Should there be sub-modes (e.g., Active-Scrolling vs. Active-Typing have different latency profiles)?

4. **Multi-app interaction.** When multiple apps are visible (split screen), the interaction mode should reflect the most demanding app. How does this interact with per-app QoS (LLP 0030)?

5. **Mode transition hysteresis.** The 100ms delay before transitioning from Active to Animating/Attentive needs empirical tuning. Too short and the system oscillates; too long and it wastes power.

6. **eBPF program update mechanism.** eBPF programs need to be updated when the kernel or hardware configuration changes. How are they versioned, tested, and deployed? Should they be part of the OS image or loadable at runtime?

## References

- eBPF documentation: https://docs.kernel.org/bpf/
- XDP (eXpress Data Path): https://www.iovisor.org/technology/xdp
- DPDK: https://www.dpdk.org/
- SPDK: https://spdk.io/
- ARM SMMU v3: https://developer.arm.com/architectures/system-architectures/system-components/system-mmu
- VFIO: https://docs.kernel.org/driver-api/vfio.html
- io_uring: https://kernel.dk/io_uring.pdf
- LTPO display technology: variable refresh rate OLED
- LLP 0008: Compositor-Native Motion
- LLP 0013: IPC Mechanisms (shared-memory scene graph transport)
- LLP 0017: Power Management and App Lifecycle
- LLP 0030: Interaction QoS and Deadline Scheduling
- LLP 0047: Touch Prediction and Input Resampling
- LLP 0048: Display Phase and Refresh Rate Policy
- LLP 0055: Thermal Degradation Policy for Interaction Quality
- LLP 0056: Wake, Unlock, and First Interaction Latency
