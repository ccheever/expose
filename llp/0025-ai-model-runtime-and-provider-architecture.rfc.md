# LLP 0025: AI Model Runtime and Provider Architecture

**Type:** RFC
**Status:** Draft
**Systems:** AI, Runtime, System Services
**Author:** Charlie Cheever / Claude / Codex
**Date:** 2026-04-08
**Related:** LLP 0010, LLP 0023, LLP 0024, LLP 0082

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

### Hardware acceleration and model selection

On-device inference performance depends heavily on the SoC's accelerator capabilities. The target devices (Nothing Phone 4a Pro, Pixel 10 Pro) have different NPU/TPU/GPU compute profiles. The runtime needs a hardware abstraction layer:

- **Capability detection**: at first boot and after OS updates, the runtime probes available accelerators (NNAPI delegates, GPU compute shaders, CPU SIMD) and benchmarks a standard workload on each.
- **Model variant selection**: each on-device model ships with multiple variants (e.g., FP16 GPU, INT8 NPU, INT4 CPU-only fallback). The runtime selects the best variant for the detected hardware automatically.
- **Thermal throttling awareness**: if the device is thermally constrained, the runtime should prefer a lighter variant or route to cloud rather than running a heavy local model at degraded speed with the device burning the user's hand.

The inference backend should be a single abstraction (likely ONNX Runtime, llama.cpp, or MediaPipe LLM Inference — TBD based on benchmarking) that handles delegate selection internally. The rest of the runtime should not know or care which accelerator is active.

### Model updates

On-device models (Tier 0 and Tier 1) need to be updated independently of full OS updates:

- **Separate model update channel**: model weights and associated metadata ship through a dedicated update mechanism, not bundled into OS images. This allows faster iteration — a quality improvement or security fix for a local model shouldn't wait for a full system release cycle.
- **Versioned model packages**: each model package is signed, versioned, and content-addressed. The runtime validates signatures before loading.
- **Rollback**: if a new model version degrades quality or performance below benchmarked thresholds, the runtime automatically rolls back to the previous version and reports the regression.
- **Storage budget**: on-device models can be large (1-7 GB for a Tier 1 foundation model). The runtime should manage a storage budget and prune old model versions. The user should see how much storage AI models consume in settings.

Tier 0 utility models are different in degree, not kind:

- they are small enough that a baked-in OS copy is reasonable for first-boot and fallback
- they should still be eligible for the separate model update channel so quality and safety fixes can ship without waiting for a full OS update
- their rollback/storage policy can be lighter than Tier 1 because the baked-in OS copy is an acceptable fallback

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

#### Visual data sensitivity

Screenshots, camera input, and screen recordings are a distinct sensitivity class. Images routinely contain passwords, private messages, financial data, and medical information that the user did not explicitly intend to share.

Routing rules for visual data:

- **Local preprocessing first**: when possible, use local vision models or OCR to extract the relevant information, then send only the extracted text/structure to the cloud. "What's this phone number on screen?" should OCR locally and send the text, not the full screenshot.
- **Explicit consent for image upload**: if the full image must be sent to a cloud model (e.g., "describe what's in this photo"), the assistant should indicate that the image is leaving the device. This can be lightweight (an icon or one-line notice), not a blocking dialog — but it must be present.
- **Redaction before upload**: the runtime should apply the app-side suppression flags from LLP 0023 before sending any screen capture to a cloud model. Regions marked `capture_redacted` should be blanked in the image sent to the provider.
- **No silent background capture**: the assistant should never capture and upload screen content without a user-initiated request. Proactive suggestions ("I noticed you're looking at a restaurant — want directions?") must be powered by local-only analysis.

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

### Session conversation state

The runtime manages the message history sent to the model during an active session. This is distinct from LLP 0024's "learned preferences" (cross-session key-value associations) — this is the raw sequence of user messages, model responses, and tool-call results that form the current conversation context.

Rules:

- **Encrypted at rest.** Session state is stored in an encrypted partition. Even if the device is compromised while the screen is locked, raw conversation history should not be readable.
- **Purged on session expiry.** When a session ends (per LLP 0024's inactivity timeout or explicit user action), the runtime purges the conversation history from local storage. No grace period — expiry means deletion.
- **Never persisted for cloud providers.** The runtime sends messages to the cloud provider for inference but does not rely on the provider to store conversation state. If the connection drops mid-session, the runtime replays the relevant context from its local copy, not from the provider's memory.
- **Scoped to the active provider.** Conversation state is associated with the provider that's serving the session. It is never transferred to a different provider (see "Provider switch behavior" below).
- **Bounded size.** The runtime enforces a maximum context budget per session. If a long conversation exceeds the budget, older turns are summarized or truncated locally before being dropped from the active context. The user is not expected to manage this.

### Credentials and provider switching

Users should be able to:

- keep the default Expo-managed provider profile
- add their own provider credentials where supported by a built-in adapter
- switch the default provider without breaking higher-level assistant UX

The assistant and other first-party features should not expose provider-specific UI all over the product. Provider management belongs in system settings and the AI runtime.

#### Provider switch behavior

When the user changes their default provider:

- **Active sessions are completed on the old provider.** A mid-conversation switch does not re-send conversation history to the new provider. The current session finishes on the old provider, and the next new session uses the new provider.
- **Learned preferences are local and provider-independent.** Entity defaults, action routing preferences, and disambiguation history (LLP 0024) are stored locally and not affected by provider changes.
- **No cross-provider context leakage.** Conversation history from provider A is never sent to provider B. If the user wants continuity, they start a new conversation and re-state the context.

This is a privacy-first design. The cost is that switching providers mid-task is disruptive. That's acceptable — provider switching is a settings change, not a conversation-level action.

#### Cost management

When users bring their own cloud provider credentials, they may incur per-token or per-request costs:

- **Estimated cost tracking**: the runtime tracks estimated cost per request based on token counts and the provider's published pricing. This is an estimate, not a bill — actual costs come from the provider.
- **Cost visibility**: the settings UI shows cumulative estimated cost for the current billing period (day/week/month, user-configurable).
- **Budget limits**: the user can set a soft budget. When the estimate exceeds the budget, the runtime switches to local-only inference and notifies the user. The user can override this per-request.
- **Expo-managed provider**: if the default Expo-managed backend is used, cost handling is Expo's problem — the user doesn't see per-token pricing. This is one of the advantages of the default provider.

The runtime should not silently run up a bill. If a complex multi-step plan would exceed an estimated cost threshold, the assistant should mention the estimated cost in the confirmation surface.

### Performance targets

The runtime needs concrete latency budgets, same as LLP 0023.

The runtime also needs a strict **hot-path rule**: AI inference must not sit on render-critical, input-critical, or first-interaction-critical timelines. Features such as image description, summarization, translation, and accessibility enrichments must have a non-AI fallback, run asynchronously, cache results aggressively, and shed or defer work under memory, thermal, or interaction pressure.

End-to-end targets (user-perceived, not just inference time):

| Scenario | Target | Notes |
|----------|--------|-------|
| Wake-word to assistant-ready | < 500 ms | Includes DSP handoff, VAD, and UI activation |
| Speech-to-text (typical command) | < 300 ms after end-of-speech | Streaming partial results should start sooner |
| Simple local command (set timer, toggle setting) | < 1 s end-to-end | Must feel instant |
| Cloud inference, short query | < 2 s to first response token | Streaming; full response may take longer |
| Cloud inference, complex multi-step plan | < 4 s to plan presentation | User sees the plan before execution starts |
| Local Tier 1 fallback, simple query | < 1.5 s to first token | Offline must still feel responsive |
| Entity resolution across apps | < 200 ms | Fast enough to not be a visible delay in action dispatch |

These should be tracked in the same benchmark infrastructure as LLP 0010. Latency regressions in the AI runtime should be treated as seriously as frame drops in the compositor.

### Observability and benchmarking

If Expose is serious about AI as a platform feature, it should measure it like any other subsystem.

The runtime should emit metrics such as:

- request latency by task class
- on-device vs cloud routing rate
- token / compute cost where applicable
- cancellation and fallback rate
- energy impact for local inference

Relevant latency and quality targets should eventually fold into the benchmark culture described in LLP 0010.

### Proactive intelligence workloads

LLP 0082 defines a proactive ambient intelligence system that runs continuously on-device, observing behavioral patterns and generating suggestions. This is a distinct workload class for the AI runtime:

- **Pattern matching** uses Tier 0 utility models for lightweight routine detection and relevance scoring. These run at low frequency (every few seconds when screen is on) and must stay within a strict CPU budget (< 1% average daily).
- **Complex reasoning** uses Tier 1 on-device models for cross-pattern analysis and natural-language suggestion generation. These are deferrable — they run when the device is idle.
- **Cloud models are never used** for proactive observation or reasoning. This is a hard architectural constraint, not a routing preference. The observation layer and reasoning engine run in an isolated process with no network access.

The runtime should treat proactive intelligence as the lowest-priority inference consumer — below the system assistant, below accessibility AI features, and below any user-initiated task. If the device is thermally constrained or the inference budget is exhausted, proactive workloads are the first to be deferred.

### Third-party app access

Whether apps can access the AI runtime directly is a strategic fork:

- **If yes**: Expose is an AI platform. Developers build AI features using the system's model and pay nothing (or use the user's provider). This is powerful but creates challenges: apps could exfiltrate data through model prompts, run up costs on the user's credentials, or provide inconsistent AI experiences.
- **If no**: Expose is an AI-powered OS. Only system features use the runtime. Apps that want AI bring their own model integration. This is simpler and more secure but less differentiated.

**The proposed position: not at launch, but designed for.**

At launch, only trusted system components (assistant, first-party features) access the AI runtime directly. The API surface is not exposed to third-party apps.

However, the runtime interface should be designed so that a future capability grant (e.g., `ai.inference`) could allow approved apps to make requests through the runtime. This means:

- the runtime API should not assume the caller is the system assistant
- request attribution and cost tracking should work per-caller
- the capability broker should be able to scope grants (e.g., text-only, no tool-calling, limited token budget per request)

The decision to open the API is deferred until the runtime is stable, the security model is proven, and there's clear developer demand. But the architecture should not make it impossible.

### Relationship to LLP 0023 session traces and LLP 0024 audit trail

LLP 0023 defines `session.record` for structured agent session traces (tree snapshots, diffs, action events). LLP 0024 defines an assistant audit trail (what the assistant read, attempted, and achieved). These should not be parallel recording systems that partially overlap.

The recommended architecture:

- **LLP 0023 session traces** are the low-level record. They capture raw observe-act-observe events from the introspection service. The assistant is one client of this system.
- **LLP 0024 audit trail** is a higher-level view derived from the session trace, enriched with assistant-specific context (which plan the action was part of, the user's original request, entity resolution decisions, confirmation responses). It reads from the trace rather than maintaining its own parallel log.
- **The AI runtime's session conversation state** (defined above) is the model-facing context window — messages, responses, tool calls. It is distinct from both the trace and the audit trail. It is ephemeral (purged on session expiry) and never exported.

This layering avoids consistency problems: there is one source of truth for "what happened" (the 0023 trace), one derived view for user-facing history (the 0024 audit trail), and one transient buffer for active inference (the runtime session state).

### Security considerations

- Only trusted system components should talk to the full AI runtime directly at first.
- Only OS-shipped runtime adapters and local inference backends are part of the trusted computing base.
- User-selected provider profiles and credentials are configuration data, not executable plugins.
- Cloud providers must not implicitly gain new device powers; they only receive the data the runtime chooses to send.
- Model outputs are untrusted and should not directly trigger privileged execution without the checks defined in LLP 0024 and LLP 0021. Specifically, tool-calling responses from a cloud model must be validated against the action registry and capability broker before execution — a compromised or adversarial model cannot invoke actions the user hasn't authorized.

## Alternatives considered

### On-device only

Rejected as the sole near-term architecture. Privacy and offline behavior are excellent, but current mobile hardware is still too limiting for the full assistant experience Expose wants.

### Cloud only

Rejected. It creates a weak offline story, a poor privacy baseline, and too much dependency on a single backend.

### Per-feature provider integrations

Rejected. It fragments policy, privacy behavior, and settings UX.

## Implementation plan

This RFC can proceed in parallel with LLP 0023 (introspection substrate). LLP 0024 (assistant product) depends on both this RFC and LLP 0023 being at least partially implemented. The recommended sequencing across the three AI RFCs: 0023 and 0025 in parallel, then 0024.

1. Define the normalized AI runtime interface and capability taxonomy.
2. Implement Tier 0 local utilities needed for wake-word, redaction, and speech preprocessing.
3. Build hardware capability detection and model variant selection.
4. Prototype one on-device foundation model path for simple/offline requests.
5. Implement an Expo-managed cloud provider backend.
6. Build the session conversation state manager with encryption and expiry-on-timeout purge.
7. Add provider settings, credential management, cost tracking, and routing policy controls.
8. Add runtime telemetry and benchmark hooks targeting the performance table above.

## Open questions

1. Which on-device model families are realistic on the first target hardware for Tier 1 quality and latency? Candidates include Gemma, Phi, and Llama variants — needs benchmarking on actual Nothing Phone 4a Pro / Pixel 10 Pro hardware with representative workloads.

2. How much local preprocessing is worth doing before cloud inference, given battery and thermal cost? Aggressive local preprocessing saves privacy but drains the battery. The tradeoff depends on workload and how good the local models actually are.

3. What is the right inference backend? ONNX Runtime, llama.cpp, MediaPipe LLM Inference, and ExecuTorch are all candidates. The choice affects which accelerators are supported, which model formats are accepted, and how much maintenance burden the platform takes on.

4. Should the Expo-managed default provider be a single model/provider, or should Expo operate a routing layer that can switch between providers on the backend? A routing layer would allow Expo to optimize for cost and quality without user-visible changes, but adds complexity and opacity.
