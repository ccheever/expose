# LLP 0041: On-Device AI Model Delivery and Update

**Type:** RFC
**Status:** Draft
**Systems:** AI, Runtime, System Services, Updates
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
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
- A runtime adapter (the glue between the model and the AI runtime's normalized interface)
- A **compatibility manifest** declaring:
  - supported AI runtime interface versions
  - target hardware families and NPU backends
  - supported capabilities (text generation, tool calling, speech-to-text, etc.)
  - resource requirements (RAM, storage, peak thermal budget)
- Benchmark metadata (expected latency and quality scores on reference tasks)

Model packages are signed. The AI runtime only loads packages signed by a trusted key (Expo by default, with provision for user-added trust roots for sideloading).

### Baked-in baseline model

The OS image ships with a **baseline model** — a small, conservative, broadly compatible model that serves two purposes:

1. **First-boot capability.** The device works out of the box with no network, including during initial setup.
2. **Fallback.** If an updated model fails validation, crashes, or is deleted, the runtime reverts to the baseline.

The baseline model should be small enough that it does not meaningfully bloat the OS image. A 1-2B parameter model at 4-bit quantization (under 1 GB on disk) is a reasonable target. It does not need to be the best available model — it needs to reliably handle Tier 1 tasks: simple commands, short summarization, basic offline interactions.

The baseline model updates only with OS updates. It is the floor, not the ceiling.

### Model update channel

An independent update channel delivers model packages to devices. This channel operates outside the OS update mechanism, similar to how Google Play Services updates independently from Android.

The update flow:

1. The AI runtime periodically checks for model updates (or receives a push notification that one is available).
2. The update service selects the best available package for the device's hardware, AI runtime version, and user preferences.
3. The package is downloaded in the background, respecting battery and network policy (e.g., Wi-Fi only by default, no downloads below 20% battery).
4. The runtime validates the package signature and compatibility manifest.
5. The new model is loaded and the old one is marked for cleanup.
6. If the new model fails health checks (inference smoke test on a standard prompt set), the runtime rolls back to the previous version.

Updates are **automatic by default** with no user interaction. A system notification may inform the user that the AI assistant has been improved, but this is optional.

### Compatibility contract

The AI runtime defines a **model interface version**. This is the contract between the runtime and model packages.

- The runtime declares which interface versions it supports.
- Model packages declare which interface version they implement.
- The update channel only delivers packages compatible with the device's current runtime version.

When the OS updates and the runtime interface version advances, the update channel delivers a compatible model package. The baked-in baseline is always compatible with its own OS version as a backstop.

The interface version covers:

- The inference API (input format, output format, streaming protocol)
- Tool-calling schema
- Capability negotiation
- Resource management hooks (thermal throttling callbacks, memory pressure signals)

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

- Keep at most two model versions on disk (current + previous for rollback)
- Clean up old versions after the new version passes health checks
- Report model storage usage clearly in storage settings
- Allow the user to delete the updated model and fall back to baseline to reclaim space

### Interaction with Tier 0 and Tier 2

**Tier 0 (utility models):** Wake-word detection, VAD, OCR, and similar small specialized models follow the same package and update mechanism but are separate packages. They are small enough that bundling them in the OS image is also reasonable. The update channel can deliver improved versions independently.

**Tier 2 (cloud):** Unaffected by this RFC. Cloud model selection is a provider configuration concern, not a delivery concern.

## Initial model recommendation

For the first target hardware, the strongest candidate for the initial on-device model is **Gemma 3n 4B** (or its successor at launch time):

- Designed for on-device deployment with dynamic compute scaling
- Strong tooling support via Google AI Edge SDK / MediaPipe
- Good performance on Tensor TPU (Pixel) and reasonable on Snapdragon via QNN
- 4-bit quantized variant fits comfortably in mobile RAM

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

3. **A/B testing.** Should the update channel support rolling out new models to a fraction of devices first, with quality telemetry to catch regressions before full rollout?

4. **Third-party model marketplace.** Is there a future where vetted third-party model packages are available through a curated channel, or should on-device models always be first-party?

## Implementation plan

1. Define the model package format and compatibility manifest schema.
2. Implement model package loading and validation in the AI runtime.
3. Ship initial OS image with baked-in Gemma 3n 2B baseline.
4. Build the model update channel and delivery infrastructure.
5. Package and deliver Gemma 3n 4B as the first over-the-air model update.
6. Add model management UI in system settings.
7. Implement health checks, rollback, and storage management.
