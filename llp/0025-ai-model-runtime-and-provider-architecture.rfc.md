# LLP 0025: AI Model Runtime and Provider Architecture

**Type:** RFC
**Status:** Draft
**Systems:** AI, Runtime, System Services
**Author:** Charlie Cheever / Claude / Codex
**Date:** 2026-04-08
**Related:** LLP 0010, LLP 0023, LLP 0024

## Summary

Expose should have a provider-neutral AI runtime that supports local and cloud inference, routes requests according to privacy and latency policy, and presents a stable interface to the system assistant and other first-party AI features.

This RFC covers where models run, how providers plug in, what the system setting means, and what privacy guarantees the runtime should enforce. It does **not** define assistant UX or the agent automation substrate.

## Motivation

Once Expose has AI-facing product features, the "where does the model run?" question stops being an implementation detail.

The platform needs to balance:

- privacy
- latency
- offline behavior
- cost
- provider choice
- product consistency

If these concerns are left to each feature or app independently, the result will be chaos:

- duplicated integrations
- inconsistent privacy behavior
- fragmented settings
- poor fallback behavior offline
- no clear benchmark story

Expose should centralize this in an **AI Runtime** system service.

## Design

### Goals

The AI runtime should:

1. present one stable system interface to higher-level features
2. allow multiple provider backends without changing product UX
3. support a meaningful on-device baseline
4. minimize what leaves the device
5. make routing decisions explicit and inspectable

### Non-goals

This RFC does not define:

- the assistant product and app action model
- the low-level introspection and automation API
- a third-party app API for arbitrary unrestricted model execution

### Core architecture

Expose should provide an **AI Runtime** system service.

Consumers include:

- the system assistant from LLP 0024
- first-party AI-powered system features
- developer or diagnostic tooling where explicitly allowed

The runtime should expose a small number of high-level capabilities:

- text generation / structured reasoning
- tool-calling / structured action planning
- speech-to-text
- text-to-speech
- image or screen understanding where supported

Trusted runtime adapters sit beneath that interface.

### Inference tiers

The runtime should support three practical tiers.

#### Tier 0: local utility models

Always-local components such as:

- wake-word detection
- voice activity detection
- lightweight redaction / classification
- OCR or small visual preprocessing helpers

These should never require network access.

#### Tier 1: on-device foundation model

A small local model for:

- offline fallback
- simple commands
- low-latency short interactions
- privacy-sensitive preprocessing and summarization where feasible

This tier does not need to match cloud quality on open-ended reasoning. It needs to be fast, dependable, and good enough to keep the assistant useful without a network.

#### Tier 2: cloud model

Used for:

- complex reasoning
- longer planning horizons
- higher-quality generation
- heavier multimodal tasks

Cloud inference will likely be necessary for the best near-term assistant experience, but it should sit behind strong policy and clear provider boundaries.

### Proposed default

The best default architecture is **hybrid**:

- local utility models always on-device
- a small on-device fallback for simple/offline interactions
- cloud inference for harder tasks

Out of the box, Expose may ship with an **Expo-managed default provider profile** for the cloud tier so the system works immediately. But the runtime architecture must make switching providers straightforward and must not assume the Expo-operated backend is the only serious option.

### Adapter model and trust boundary

Expose should distinguish between:

- **runtime adapters**
  Trusted code shipped with the OS or platform updates that knows how to talk to a cloud provider API or a local model runtime
- **provider profiles**
  Data and credentials selected by the user for a supported adapter

This distinction matters. "Switch providers in Settings" should mean **switch between supported built-in adapters and profiles**, not load arbitrary third-party executable plugins into the AI runtime.

Remote providers mostly need built-in API adapters plus credentials. Local inference engines and accelerator backends are part of the platform runtime, not user-installable provider plugins.

### Adapter and provider-profile abstraction

Each runtime adapter should declare:

- supported capabilities
- model families and quality/latency classes
- maximum context and media limits
- whether data is retained, logged, or used for training
- authentication and billing requirements

The runtime should normalize:

- streaming behavior
- structured output contracts
- tool-calling interface
- error taxonomy
- timeout and cancellation behavior

Apps and system features should target the normalized runtime contract, not provider-specific SDKs.

### Routing policy

The runtime should make routing decisions using policy, not ad hoc feature code.

Inputs should include:

- task class
- sensitivity class
- latency target
- network availability
- battery / thermal state
- user provider selection
- user privacy settings

Examples:

- wake-word detection: local only
- simple timer request on airplane mode: local
- complex multi-step request with app actions: likely cloud if allowed
- highly sensitive content: prefer local preprocessing and local-only handling when possible

### Privacy contract

This is the most important part of the runtime.

Rules:

- provider choice is a **system setting**, not a per-app surprise
- the system should disclose when content leaves the device
- local preprocessing and redaction should happen before cloud upload where it materially helps
- retention, training use, and logging policy must be visible per provider
- the user should be able to view and clear local assistant/runtime history

The runtime should classify data before sending it to a cloud model. Some tasks may be:

- local only
- local preferred but cloud allowed
- cloud allowed with disclosure

### Credentials and provider switching

Users should be able to:

- keep the default Expo-managed provider profile
- add their own provider credentials where supported by a built-in adapter
- switch the default provider without breaking higher-level assistant UX

The assistant and other first-party features should not expose provider-specific UI all over the product. Provider management belongs in system settings and the AI runtime.

### Observability and benchmarking

If Expose is serious about AI as a platform feature, it should measure it like any other subsystem.

The runtime should emit metrics such as:

- request latency by task class
- on-device vs cloud routing rate
- token / compute cost where applicable
- cancellation and fallback rate
- energy impact for local inference

Relevant latency and quality targets should eventually fold into the benchmark culture described in LLP 0010.

### Security considerations

- Only trusted system components should talk to the full AI runtime directly at first.
- Only OS-shipped runtime adapters and local inference backends are part of the trusted computing base.
- User-selected provider profiles and credentials are configuration data, not executable plugins.
- Cloud providers must not implicitly gain new device powers; they only receive the data the runtime chooses to send.
- Model outputs are untrusted and should not directly trigger privileged execution without the checks defined in LLP 0024 and LLP 0021.

## Alternatives considered

### On-device only

Rejected as the sole near-term architecture. Privacy and offline behavior are excellent, but current mobile hardware is still too limiting for the full assistant experience Expose wants.

### Cloud only

Rejected. It creates a weak offline story, a poor privacy baseline, and too much dependency on a single backend.

### Per-feature provider integrations

Rejected. It fragments policy, privacy behavior, and settings UX.

## Implementation plan

1. Define the normalized AI runtime interface and capability taxonomy.
2. Implement Tier 0 local utilities needed for wake-word, redaction, and speech preprocessing.
3. Prototype one on-device foundation model path for simple/offline requests.
4. Implement an Expo-managed cloud provider backend.
5. Add provider settings, credential management, and routing policy controls.
6. Add runtime telemetry and benchmark hooks.

## Open questions

1. Which on-device model families are realistic on the first target hardware for Tier 1 quality and latency?

2. How much local preprocessing is worth doing before cloud inference, given battery and thermal cost?

3. Should the runtime ever be opened to third-party apps directly, or should app access stay mediated through higher-level system features?

4. How should billing and quota policy work if users bring their own provider credentials?
