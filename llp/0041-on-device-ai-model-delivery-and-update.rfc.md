# LLP 0041: On-Device AI Model Delivery and Update

**Type:** RFC
**Status:** Draft
**Systems:** AI, Runtime, System Services, Updates
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-04-08
**Related:** LLP 0025

## Summary

On-device AI models should ship as independently updatable packages managed by the AI runtime, not as part of the monolithic OS image. A small baseline model is baked into the OS for first-boot and fallback. An automatic model update channel delivers improved or device-optimized models without requiring an OS update.

## Motivation

LLP 0025 defines a three-tier AI runtime with a Tier 1 on-device foundation model for offline fallback, simple commands, and privacy-sensitive tasks. It leaves open the question of which model families to target and how they ship.

Two facts make this decision urgent:

1. **The model landscape moves faster than an OS release cycle.** New open-weight model families ship every few weeks. Coupling model updates to OS updates means falling months behind for no architectural reason.

2. **Target hardware is heterogeneous.** The Nothing Phone (4a) Pro and Pixel 10 Pro XL have different NPU architectures (Hexagon vs. Tensor TPU). A single baked-in model cannot be optimal for both. Device-specific model variants need a delivery mechanism that doesn't fork the OS image.

## Design

### Principles

1. The on-device model is a **provider plugin** to the AI runtime, not an OS subsystem.
2. Model updates are **automatic and invisible** by default.
3. The system **always has a working model** — no state where the device boots with no local AI capability.
4. Advanced users can **choose or sideload models**, but this is not the default path.

### Model package format

A model package is a versioned bundle containing:

- Quantized model weights
- Tokenizer and vocabulary
- A runtime adapter (see [Runtime adapter contract](#runtime-adapter-contract) below)
- A **compatibility manifest** declaring:
  - supported AI runtime interface versions
  - target hardware families and NPU backends
  - supported capabilities (text generation, tool calling, speech-to-text, etc.)
  - resource requirements (RAM, storage, peak thermal budget)
  - maximum model size class (see [Model size budget](#model-size-budget))
- Benchmark metadata (expected latency and quality scores on reference tasks)

Model packages are signed. The AI runtime only loads packages signed by a trusted key (Expo by default, with provision for user-added trust roots for sideloading). See [Signing and key management](#signing-and-key-management) for key lifecycle details.

### Runtime adapter contract

The runtime adapter is the most architecturally critical component of the model package. It bridges a specific model's inference implementation to the AI runtime's normalized interface. Getting this API wrong makes model swapping painful in practice, so the contract must be explicit.

The adapter must implement:

**Lifecycle methods:**

- `load(device_profile, memory_budget)` — Load model weights and prepare for inference. The runtime provides the hardware profile and a memory ceiling. The adapter must respect the budget or fail cleanly.
- `unload()` — Release all resources. Must be safe to call at any time, including mid-inference.
- `health_check()` — Run a fast self-test (target: under 2 seconds). Returns pass/fail plus diagnostics.

**Inference methods:**

- `generate(request) -> stream<token>` — Core text generation. The request uses the runtime's normalized format (system prompt, messages, tool definitions, generation parameters). The adapter translates to model-native format internally.
- `cancel()` — Abort in-flight inference and release associated resources (KV cache, decode buffers).

**Resource management hooks:**

- `on_thermal_throttle(level)` — The system is getting hot. The adapter should reduce compute (e.g., switch to a smaller nested model variant if using Gemma 3n-style architecture, reduce batch size, or accept higher latency).
- `on_thermal_clear()` — Thermal headroom has recovered. The adapter may ramp compute back to full quality. The runtime sends this when thermal state returns to nominal after a throttle event. The adapter is not required to ramp up immediately — it may do so gradually to avoid re-triggering throttling.
- `on_memory_pressure(level)` — The adapter should shed memory (e.g., trim KV cache, reduce context window).
- `report_resource_usage() -> ResourceSnapshot` — Current memory, estimated thermal contribution, active context size, and estimated time-to-completion for any in-flight inference (used by the scheduler for preemption decisions).

**What the adapter encapsulates (callers never see):**

- KV cache allocation and management
- Prefill/decode split strategy
- Speculative decoding, if the model supports it
- NPU/GPU/CPU delegation decisions
- Quantization-aware weight loading
- Model-specific tokenization quirks

The adapter API is versioned alongside the AI runtime interface version. A model package's adapter must implement the interface version it declares in its compatibility manifest.

Adapters ship as native code inside the model package. They run in the AI runtime's process with a restricted capability set:

- **Allowed:** Access to model weights within the package, NPU/GPU/CPU hardware via vendor inference delegates (QNN, Tensor TPU delegate, GPU delegate), memory allocation within the granted budget.
- **Denied:** Network access, filesystem access outside the package, direct system service calls, IPC to other processes.

The sandbox boundary is between the adapter and *system services*, not between the adapter and hardware. Vendor inference delegates (which need direct hardware access) are part of the trusted platform — the adapter calls into them, and they are vetted as part of the OS or hardware support layer. The adapter itself is untrusted third-party code that happens to run in-process for performance. If the sandboxing story proves too difficult to enforce at the native code level for v1, an alternative is to treat adapter code as trusted (signed and reviewed) and enforce the restrictions through code review and signing policy rather than a runtime sandbox.

### Baked-in baseline model

The OS image ships with a **baseline model** — a small, conservative, broadly compatible model that serves two purposes:

1. **First-boot capability.** The device works out of the box with no network, including during initial setup.
2. **Fallback.** If an updated model fails validation, crashes, or is deleted, the runtime reverts to the baseline.

The baseline model should be small enough that it does not meaningfully bloat the OS image. A 1-2B parameter model at 4-bit quantization (under 1 GB on disk) is a reasonable target. It does not need to be the best available model — it needs to reliably handle Tier 1 tasks: simple commands, short summarization, basic offline interactions.

The baseline model updates only with OS updates. It is the floor, not the ceiling. The baseline does not count toward the two-version storage limit for updated models.

### Model update channel

An independent update channel delivers model packages to devices. This channel operates outside the OS update mechanism, similar to how Google Play Services updates independently from Android.

The update flow:

1. The AI runtime periodically checks for model updates (or receives a push notification that one is available).
2. The update service selects the best available package for the device's hardware, AI runtime version, and user preferences.
3. The package is downloaded in the background, respecting battery and network policy (e.g., Wi-Fi only by default, no downloads below 20% battery).
4. The runtime validates the package signature and compatibility manifest.
5. Model loading and validation are deferred until the device is **idle and charging** (or plugged in with adequate battery) to avoid thermal spikes and latency impact during active use.
6. The new model runs the full health check suite (see [Quality assurance](#quality-assurance)).
7. If health checks pass, the new model becomes active and the old one is marked for cleanup.
8. If health checks fail, the runtime keeps the current model and reports the failure to the update service.

Updates are **automatic by default** with no user interaction. A system notification may inform the user that the AI assistant has been improved, but this is optional.

### Staged rollout

Model updates must roll out gradually, not to all devices simultaneously. A bad model update pushed to every device at once would degrade the AI experience fleet-wide with no easy recovery.

The rollout process:

1. **Canary (1-5% of devices).** The update ships to a small population. The update service monitors quality telemetry for 24-48 hours.
2. **Gradual rollout (5% -> 25% -> 50% -> 100%).** Each stage gates on quality metrics from the previous stage.
3. **Halt and rollback.** If quality metrics regress beyond a threshold at any stage, the rollout pauses. Affected devices automatically roll back to their previous model version.

Quality signals monitored during rollout:

- Health check pass/fail rate
- Inference latency (p50, p95, p99) by task class
- Crash and OOM rate during inference
- Fallback-to-cloud rate (a spike means the local model is failing tasks it previously handled)
- User correction rate where measurable (e.g., assistant retries, explicit "that's wrong" signals)

Devices opt into telemetry reporting as part of the standard system telemetry consent. Rollout decisions are made server-side by the update service.

### Compatibility contract

The AI runtime defines a **model interface version**. This is the contract between the runtime and model packages.

- The runtime declares which interface versions it supports.
- Model packages declare which interface version they implement.
- The update channel only delivers packages compatible with the device's current runtime version.

When the OS updates and the runtime interface version advances, the update channel delivers a compatible model package. The baked-in baseline is always compatible with its own OS version as a backstop.

The interface version covers:

- The adapter API (lifecycle, inference, resource management hooks)
- The normalized request/response format
- Tool-calling schema
- Capability negotiation
- Streaming protocol

### Inference scheduling and concurrency

The on-device model is a shared resource with constrained memory and compute. Multiple system features may need inference simultaneously — for example, the assistant handling a user request while a background feature summarizes a notification.

The AI runtime manages all access to the model through a **request scheduler**:

**Priority levels:**

| Priority | Use case | Behavior |
|----------|----------|----------|
| Critical | Active user interaction (assistant responding to a spoken command) | Preempts lower priorities. Gets full compute budget. |
| Normal | User-initiated but not latency-critical (summarize this article) | Queued fairly. May be throttled under thermal pressure. |
| Background | System-initiated, no user waiting (pre-summarize notifications) | Runs only when idle. Cancelled freely under resource pressure. |

**Concurrency rules:**

- Only one inference runs at a time. The model's memory footprint does not permit concurrent sessions on current mobile hardware.
- A Critical request preempts a Normal or Background request. The preempted request is handled as follows:
  - **Background:** Cancelled outright. The caller is notified and may re-submit later.
  - **Normal:** The runtime calls `cancel()` on the adapter and saves the original request. After the Critical request completes, the Normal request is **re-submitted from the beginning**, not resumed mid-decode. True suspend/resume of inference state (preserving KV cache for two concurrent contexts) is not feasible on current mobile memory budgets. Callers of Normal-priority inference must tolerate re-execution. For short requests this is cheap; for long generations, the runtime may include a `prefix_cache_hint` with the tokens already generated so the adapter can skip re-processing the prompt if it supports prefix caching.
- Normal requests are queued FIFO. Background requests are queued behind all Normal requests.
- If the queue exceeds a depth threshold (e.g., 5 pending requests), the runtime may route overflow requests to the cloud tier rather than queueing indefinitely. **This respects the original routing constraints** — if a request was routed to on-device by LLP 0025's privacy/routing policy (e.g., marked local-only due to sensitive content), it is not eligible for cloud overflow. Local-only requests remain queued or are rejected with an error, never silently sent to cloud.

This is simple and conservative. As hardware improves and models support more efficient batching, the scheduler can evolve.

### Model size budget

Model packages must respect a size budget per device class to prevent storage from growing unboundedly as models improve.

| Device class | Max model package size | Rationale |
|-------------|----------------------|-----------|
| Standard (8 GB RAM, 128 GB storage) | 2 GB | Leaves headroom for apps and media |
| High-end (12+ GB RAM, 256+ GB storage) | 4 GB | Can accommodate larger models |

The compatibility manifest declares which device class the package targets. The update channel will not deliver a package that exceeds the device's budget.

If the best available model exceeds the budget for a device class, the update channel delivers the best model that fits. A 4B model at aggressive quantization is better than no update because the ideal 8B model won't fit.

These budgets apply to the updated model only. The baked-in baseline's size is controlled at OS build time and is not subject to this limit.

### Quality assurance

"Smoke test on a standard prompt set" is not sufficient quality assurance for a component this critical. The system uses a layered approach:

**Pre-deployment (before the update channel ships a package):**

- Automated benchmark suite run against reference tasks by device class
- Comparison against the model being replaced on the same benchmarks
- Human evaluation on a sample of assistant interaction scenarios
- The staged rollout process (above) is itself a quality gate

**On-device (after download, before activation):**

- The adapter's `health_check()` passes
- A **validation prompt set** (10-20 standardized prompts covering key Tier 1 tasks) runs and produces outputs that pass automated quality checks (format correctness, refusal of obviously harmful prompts, basic factuality on known-answer questions). The validation set is **versioned and rotated** — updated via the update channel alongside model packages to prevent over-fitting to a static set. Each model package may include an updated validation set, and the runtime also accepts validation set updates independently.
- Inference latency on the validation set falls within acceptable bounds for the device class
- A **warm-up pass** runs after validation: the runtime executes several representative inference requests to trigger JIT compilation for NPU delegates, populate caches, and stabilize latency. The model is not exposed to real requests until the warm-up pass completes successfully, avoiding a first-inference latency spike for users.

**Post-activation (ongoing):**

- The runtime tracks per-session quality signals: inference latency, crash rate, context-length-exceeded rate, fallback-to-cloud rate, and (where applicable) user correction signals
- These signals feed back to the update service for rollout decisions
- The runtime computes a rolling quality score over a **48-hour post-activation window**, comparing against the baseline established by the previous model version over its last 48 hours of operation. If any key metric regresses beyond a threshold — e.g., p95 latency increases by more than 50%, crash rate doubles, or fallback-to-cloud rate increases by more than 20 percentage points — the runtime autonomously rolls back and reports the issue to the update service. Exact thresholds should be tuned based on real-world data; the point is that rollback is triggered by measured regression against the device's own prior performance, not a universal absolute bar.

### Personalization and model updates

The initial system does not support on-device model personalization (fine-tuning, LoRA adapters, learned user preferences). However, the architecture should not foreclose it.

If personalization is added later, personalization state must be **separate from the base model package** — stored as a sidecar (e.g., adapter weights, prompt cache, preference vectors) that the runtime manages independently. When the base model updates:

- The runtime checks whether existing personalization state is compatible with the new base model (via a version tag in the personalization sidecar).
- If compatible, the sidecar is retained.
- If incompatible, the sidecar is archived and the personalization process restarts. The user should be notified that their AI will "re-learn" their preferences.

This is not implemented in v1. The design constraint is: do not bake personalization state into the model package format in a way that makes it inseparable from the base weights.

### App access to the system model

The system model is primarily for system features and the assistant. App access is a separate concern (LLP 0025 open question #3) but this RFC should define the boundary.

**Apps may not load or replace the system model.** The model package mechanism is a system-level concern.

**Apps may request inference through the AI runtime API** (when this API exists). The runtime applies:

- The same priority scheduling as system features (app requests default to Normal priority)
- Quota limits per app to prevent a single app from monopolizing the model
- The same privacy and routing policy — an app request may be routed to cloud if the task exceeds local capability

**Apps may bundle their own models** for specialized tasks (translation, image generation, etc.). App-bundled models are not managed by the system update channel. They are the app's responsibility. The system may expose shared inference infrastructure (e.g., NPU access, optimized runtimes) that app-bundled models can use, but this is a separate API surface.

### Device-specific optimization

The update channel can deliver different model variants for different hardware:

- A Tensor-optimized variant for Pixel devices using Google's TPU delegation
- A Hexagon-optimized variant for Snapdragon devices using Qualcomm's QNN
- A generic CPU/GPU fallback for unsupported or unknown hardware

The compatibility manifest in the model package declares which hardware backends it supports. The update channel matches packages to devices. The runtime does not need to know about hardware-specific inference details — that's encapsulated in the model package's runtime adapter.

### User-facing model management

**Default experience:** The user never thinks about models. The system updates automatically. Settings shows "AI model: Up to date" or similar, with the model name and version for the curious.

**Power-user path (Settings > AI > Advanced):**

- View installed model, version, size, and hardware backend
- Choose between available model packages (if multiple are offered)
- Sideload a model package from a file (requires enabling developer options or a similar gate)
- Pin the current model version to prevent auto-updates
- Revert to the baked-in baseline

### Storage management

On-device models are large relative to apps. The system should:

- Keep at most two updated model versions on disk (current + previous for rollback), plus the baked-in baseline
- Clean up the previous version after the new version passes health checks and the 48-hour post-activation monitoring window completes without triggering a rollback
- Report model storage usage clearly in storage settings
- Allow the user to delete the updated model and fall back to baseline to reclaim space

### Signing and key management

Model packages must be signed to prevent tampering. The signing infrastructure needs to handle key lifecycle:

- **Primary signing key:** Managed by Expo. Used to sign all official model packages.
- **Key rotation:** The runtime trusts a set of signing keys, not a single key. New keys can be introduced via OS updates or the update channel itself (signed by an existing trusted key). Old keys are retired with a deprecation window.
- **Key revocation:** If a signing key is compromised, a revocation is pushed through the update channel (signed by a different trusted key). Devices that receive the revocation will reject packages signed by the compromised key and re-download the latest package signed by a valid key. Devices that are offline will pick up the revocation on next check-in.
- **Sideloading trust:** Users who enable sideloading can add their own trust roots. Sideloaded models are marked as such in the UI and do not participate in the automatic update channel.

### Interaction with Tier 0 and Tier 2

**Tier 0 (utility models):** Wake-word detection, VAD, OCR, and similar small specialized models follow the same package and update mechanism but are separate packages. They are small enough that bundling them in the OS image is also reasonable. The update channel can deliver improved versions independently.

**Tier 2 (cloud):** Unaffected by this RFC. Cloud model selection is a provider configuration concern, not a delivery concern.

## Initial model recommendation

For the first target hardware, the strongest candidate for the initial on-device model is **Gemma 3n 4B** (or its successor at launch time):

- Designed for on-device deployment with dynamic compute scaling
- Strong tooling support via Google AI Edge SDK / MediaPipe
- Good performance on Tensor TPU (Pixel) and reasonable on Snapdragon via QNN
- 4-bit quantized variant fits comfortably in mobile RAM
- Dynamic compute scaling maps naturally to the adapter's `on_thermal_throttle` hook

For the baked-in baseline, **Gemma 3n 2B** (4-bit quantized) is a reasonable starting point — small enough for the OS image, capable enough for basic commands.

These are starting points, not commitments. The entire point of this architecture is that the model can change without the OS changing.

## Alternatives considered

### Bake the model into the OS image

Simpler testing, one known model per OS version. Rejected because it couples a fast-moving component (models) to a slow-moving one (OS releases). Apple does this but they also control the hardware, release schedule, and model training pipeline end-to-end. Expose does not have that vertical integration and should not pretend it does.

### Let apps bundle their own models

Some Android apps do this today (e.g., offline translation). Rejected as the primary mechanism because it fragments the experience, wastes storage with duplicate models, and makes system-level AI features impossible to coordinate. Apps that need specialized models beyond what the system provides can still bundle their own, but the system model should be shared infrastructure.

### Full user choice with no default

Rejected. Most users should never have to make a decision about which AI model runs on their phone. A sensible default with an opt-in power-user path is the right balance.

## Open questions

1. **Update channel infrastructure.** Should model delivery run through the same infrastructure as OS updates, a separate CDN, or piggyback on an existing mechanism like an app store?

2. **Bandwidth budget.** A 4B model at 4-bit quantization is ~2 GB. How often are model updates acceptable given mobile data constraints? Should the system batch model updates with other large downloads?

3. **Third-party model marketplace.** Is there a future where vetted third-party model packages are available through a curated channel, or should on-device models always be first-party?

## Implementation plan

1. Define the compatibility manifest schema and runtime adapter API (interface version 1).
2. Implement model package loading, signature validation, and adapter capability restrictions in the AI runtime.
3. Implement the request scheduler with priority levels and preemption.
4. Implement on-device quality validation (health checks, validation prompt set, warm-up pass).
5. Add quality telemetry collection and reporting infrastructure. (Required by steps 6-7.)
6. Ship initial OS image with baked-in Gemma 3n 2B baseline.
7. Build the model update channel with staged rollout support and telemetry-gated progression.
8. Package and deliver Gemma 3n 4B as the first over-the-air model update.
9. Implement post-activation monitoring and autonomous rollback.
10. Add model management UI in system settings.
11. Implement storage management and version cleanup.
