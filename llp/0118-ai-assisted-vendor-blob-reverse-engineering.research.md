# LLP 0118: AI-Assisted Reverse Engineering of Vendor Binary Blobs

**Type:** Research
**Status:** Draft
**Systems:** Hardware, Device Support, Drivers, Reverse Engineering, Tooling
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-28
**Revised:** 2026-04-28
**Related:** LLP 0011, LLP 0012, LLP 0018, LLP 0019, LLP 0039, LLP 0059, LLP 0087, LLP 0091, LLP 0104, LLP 0108, LLP 0115, LLP 0116, LLP 0117, LLP 0124, LLP 0142

## Summary

The "binary blob problem" gets used as a single bucket, but it's really five overlapping problems: comprehension (we can't read the disassembly), regulation or licensed-service constraints (we can't legally or contractually replace it), cryptography (we can't load our replacement onto the device), integration (we don't have ABI-compatible glue), and provenance (we can't safely ship or even store tainted artifacts). AI helps a lot with comprehension, almost nothing with regulation/licensing and cryptography, meaningfully with some integration work, and only indirectly with provenance by making repeatable audit trails easier to maintain.

The practical implication for Expose is that **AI-assisted RE earns its keep on camera control surfaces, GPU userspace research, sensor HALs, and Wi-Fi/BT host-driver debugging**, where comprehension is often the actual bottleneck. It is **mostly a non-starter for cellular modem firmware and DRM**, where the wall is regulatory, contractual, cryptographic, or certification-related rather than comprehension. For the project's two primary target families (Nothing Phone (4a) Pro on Snapdragon 7 Gen 4 and Pixel 10 Pro XL on Tensor G5), the highest-leverage RE work is usually at the native host-driver or backend boundary: load the vendor firmware, understand the protocol enough to talk to it, and replace Android-specific integration only when that can be done without turning Android HAL compatibility into the hidden default architecture.

This document also surveys the broader phone landscape — Fairphone, PinePhone, Librem 5, Sony Xperia, OnePlus, Volla, Sailfish-supported devices — to ground the question of "which phones make alternative-OS work easier" in the realities of bootloader policy, vendor source releases, and existing community RE.

## 1. The Binary Blob Problem, Decomposed

"Binary blob" is shorthand for any closed-source vendor component the OS depends on. The umbrella term hides five distinct walls:

| Wall | What it actually blocks | Yields to AI? |
|------|------------------------|---------------|
| **Comprehension** | We can't read the binary well enough to understand what it does or how to talk to it. | **Yes — directly.** This is the wall AI most directly attacks. |
| **Regulation / licensed service** | Replacing the blob would require RF recertification, carrier acceptance, emergency-call confidence, or participation in a licensed service such as Widevine. | No. Understanding is irrelevant if you can't legally, contractually, or commercially ship a replacement. |
| **Cryptography** | Even if we wrote a replacement, the SoC's secure boot chain won't load anything we sign. Vendor signing keys are fused into the silicon. | No. Compromising signing keys is an offensive-security problem, not an RE problem. |
| **Integration** | The blob runs, but in an environment that doesn't match ours (Android-specific ABI, Binder IPC, vendor init, Android logging, SELinux policy, Bionic/libc assumptions, libhybris-style mismatches). | **Sometimes.** AI helps write native shims once the interface is understood, but full Android HAL compatibility is a subsystem architecture, not a small glue task. |
| **Provenance / redistribution** | We may understand a blob but still be unable to check extracted firmware, tuning data, decompiler output, LLM prompts, or derived code into the repo or ship them to users. | **Only as process support.** AI can help maintain audit trails, but it can also contaminate implementation work if RE artifacts are mixed with clean code. |

**The key reframe:** the question isn't "can AI reverse engineer this blob?" but "which wall is actually blocking us?" If the wall is comprehension or bounded native integration, AI is a real lever. If the wall is regulation, licensed-service access, cryptography, or provenance, RE produces understanding without necessarily producing a deployable artifact.

This decomposition matters for prioritization. Spending months reverse-engineering Qualcomm modem firmware to perfectly understand its protocol does not translate into a shippable replacement, because the regulatory, cryptographic, and carrier-certification walls remain. Spending the same months on a small sensor protocol or a native camera-control surface can translate, but only if the resulting implementation has clean provenance and does not quietly depend on a full Android vendor-HAL compatibility layer. LLP 0059 treats that compatibility layer as a possible future architecture requiring its own RFC, not as the default device-support plan.

## 2. Blob Taxonomy: Where AI-RE Pays Off

This section walks the major blob classes on a modern smartphone and rates each on (a) where the wall actually is, and (b) how much AI-assisted RE helps.

### 2.1 Cellular modem firmware — non-starter

**Walls:** Regulation and carrier certification (FCC/CE/3GPP type approval, VoLTE/emergency-call behavior), cryptography (modem subsystem signed boot), comprehension (Hexagon DSP for Qualcomm, proprietary architecture for Samsung Shannon), provenance (firmware redistribution).

**State of RE:** ShannonBaseband and shannon-ril have made partial progress on Samsung Shannon modems. Qualcomm modem firmware runs on Hexagon DSP, an architecture with very thin LLM training coverage compared to ARM/x86. Even where understanding is achievable (the QMI control plane is well-documented), the data plane and RF calibration code is firmly behind the regulatory wall.

**AI leverage:** Low for the firmware itself. **Higher for the kernel-side glue** — `qcom_q6v5_mss` remoteproc loaders, QMI message decoding, QRTR routing. AI helps write the host-side shims that load and talk to the blob, not the blob's replacement.

**Recommendation:** Per LLP 0019, treat the modem as something we *use*, not something we *replace*. Extract the firmware blobs through a documented user-supplied or licensed path, load via standard remoteproc paths, talk QMI on Qualcomm and (eventually) Shannon IPC on Samsung. Don't burn AI budget trying to rewrite cellular. If Pixel telephony depends on Android RIL blobs, that is an LLP 0059-style compat backend, not a normal native shim.

### 2.2 GPU userspace + kernel — high leverage

**Walls:** Comprehension (GPU command streams, shader compilers), integration (Android-specific allocator and synchronization conventions), provenance (vendor userspace redistribution and tainted RE output).

**State of RE:** This is the success story. **Asahi Linux** reverse-engineered the Apple M-series GPU well enough to run Vulkan and Wayland at usable performance. **Freedreno/Turnip** (Adreno) and **Panfrost/Panvk** (Mali) provide open Mesa drivers via human-led RE that increasingly uses LLMs for command stream documentation and shader compiler work. **Mesa's PowerVR driver** is Vulkan-conformant on BXS-4-64 but doesn't yet cover the Pixel 10 Pro XL's DXT-48-1536 (per LLP 0124).

**AI leverage:** High for open-driver research. GPU command streams have a lot of repetitive structure that LLMs are good at recognizing. Shader compiler reverse engineering benefits enormously from LLM-assisted decompilation cleanup. The integration wall — understanding Android gralloc/dma-buf/sync expectations and translating findings into a Linux-native Mesa path — is a good AI-assisted workflow. Making proprietary vendor userspace blobs work outside Android can be useful as a bounded probe, but it inherits Bionic, allocator, sync, licensing, and redistribution risks and is not the sustainable Expose graphics answer.

**Recommendation:** This is one of the highest-leverage AI-RE targets for Expose when the output is upstreamable Mesa/Linux knowledge or clean-room protocol documentation. For Tensor G5's PowerVR DXT, AI-assisted RE could meaningfully accelerate Mesa upstream work or, failing that, the bounded-probe path described in LLP 0124. Keep the bounded proprietary-blob probe explicitly labeled as a probe.

### 2.3 Camera ISP firmware and HALs — high leverage

**Walls:** Comprehension (ISP firmware is dense, full of tuning tables), integration (Android Camera HAL is one of the largest, most complex HALs), provenance (device-specific tuning data and derived protocol notes).

**State of RE:** The libcamera project has been steadily adding open implementations for various ISPs (Raspberry Pi VC4/VC6, Rockchip RKISP, Intel IPU3/IPU6). Vendor-specific ISP tuning data (3A algorithms, lens shading, color matrices) is closed and effectively impossible to fully replicate from scratch — it's the result of months of per-sensor-per-module calibration.

**AI leverage:** High for the *control surface* (programming registers, kicking off captures, getting buffers out) and for writing a native libcamera-facing backend once the protocol is understood. **Low for image quality tuning** — that's a calibration problem, not an RE problem, and the tuning blobs are signed/encrypted on many modern phones. AI does not make Android Camera HAL compatibility cheap: Binder, Bionic, properties, SELinux labels, buffer queues, audio/camera permission semantics, power management, and Android HAL version matching still have to be designed explicitly.

**Recommendation:** Per LLP 0018, the realistic Camera v1 path is a native libcamera-facing backend plus vendor-supplied or user-extracted tuning data where the provenance path is acceptable, not a clean image-quality reimplementation. AI-RE accelerates protocol documentation, native backend scaffolding, and decoding tuning data formats for local use. It does not replace the tuning itself, and any Android Camera HAL fallback belongs under the future per-subsystem compat architecture from LLP 0059.

### 2.4 Sensors and small HALs — high leverage, low risk

**Walls:** Comprehension (often modest — sensor HALs are usually small), provenance (making sure decompiler-derived details do not contaminate clean implementation code).

**State of RE:** Sensor HALs (accelerometer, gyro, magnetometer, light, proximity, fingerprint) are typically thin shims around standard I2C/SPI protocols. The sensors themselves often have public datasheets; the proprietary part is usually fusion/calibration logic, not the basic readout.

**AI leverage:** High. These are exactly the kind of small, self-contained binaries where a Ghidra+LLM workflow produces clean Linux drivers in days, not months.

**Recommendation:** Annotate as "low-hanging fruit" for AI-assisted bring-up. Each sensor we own end-to-end is one less Android dependency. The preferred artifact is a short protocol note plus a clean driver implementation, not checked-in decompiler output or generated code copied directly from tainted analysis.

### 2.5 Audio DSP firmware — medium leverage

**Walls:** Comprehension (DSP architectures vary, often Hexagon or proprietary), integration (audio routing through ALSA/PipeWire vs. Android's tinyalsa + audio HAL).

**State of RE:** Qualcomm's audio DSP runs Hexagon firmware (the same DSP family as the modem); RE is non-trivial. MediaTek and Samsung audio DSPs are similarly opaque. PipeWire+WirePlumber on postmarketOS handles call audio routing through ModemManager today (per LLP 0019), but advanced audio effects (echo cancellation, noise suppression) often live in vendor blobs.

**AI leverage:** Medium. The integration glue (audio HAL shimming, routing) yields well. The DSP firmware itself is harder.

**Recommendation:** Use vendor audio DSP blobs as-is via remoteproc; replace only the host-side audio HAL where a native ALSA/PipeWire route is practical. If the only working call-audio path requires Android AudioFlinger or vendor audio HALs, treat that as a compat-backend question with the same LLP 0059 caveats as telephony and camera.

### 2.6 Wi-Fi / Bluetooth firmware — medium leverage

**Walls:** Regulation (RF certification, similar to modem but smaller scope), comprehension.

**State of RE:** Wi-Fi/BT firmware has been a frequent vulnerability research target — projects like Project Zero's BCM4339 work (Nexmon for Broadcom Wi-Fi) demonstrate firmware modification is feasible. The regulatory wall is real but less stringent than cellular.

**AI leverage:** Medium-high for understanding firmware behavior and writing host-side drivers; lower for replacement firmware due to RF certification.

**Recommendation:** Use vendor Wi-Fi/BT firmware blobs; replace or debug the host driver only. AI-RE helps mostly with explaining odd behavior in the host driver and firmware protocol traces. Firmware redistribution still needs the LLP 0059/0091 firmware path.

### 2.7 TEE / TrustZone / secure element — non-starter for replacement

**Walls:** Cryptography (signed boot of secure world), regulation (security certification regimes like FIPS, CC EAL).

**State of RE:** Trustlets running in Qualcomm QSEE and Samsung TEEGRIS have been reverse-engineered by security researchers (Quarkslab, Project Zero), but the goal is vulnerability research, not replacement. Pixel's Titan M2 secure element is a separate chip with its own secure boot chain.

**AI leverage:** Useful for vulnerability research and understanding TEE protocols. **Low for replacement** — the cryptographic wall is absolute.

**Recommendation:** Per LLP 0012, treat TEE as a service we call into for keystore/attestation, not something we replace. Don't burn budget here.

### 2.8 DRM (Widevine, PlayReady) — non-starter

**Walls:** Licensed-service / contractual trust chain (Widevine CDM licensing and license-server trust), cryptography (CDM signed and provisioned).

**State of RE:** Widevine has been broken at the L3 (software) level multiple times; L1 (hardware-backed) remains intact. None of these breaks produce a *legitimate* alternative.

**AI leverage:** Zero for any shippable purpose.

**Recommendation:** If we want streaming services that require Widevine L1 (Netflix HD, Disney+ in HD), we ship the licensed CDM blob. Otherwise we accept SD-only on protected content. Not an RE problem.

### 2.9 NFC and biometrics — case-by-case

**Walls:** Mostly integration. NFC stacks (libnfc-nci) are reasonably documented. Fingerprint sensors range from "trivial SPI device with public datasheet" to "deeply proprietary with on-sensor signed firmware" (e.g., Goodix's recent under-display sensors).

**AI leverage:** Medium-high for the easier cases, lower for under-display sensors with proprietary matching algorithms.

### 2.10 Summary table

| Blob class | Primary wall | AI-RE leverage | Expose recommendation |
|------------|--------------|----------------|----------------------|
| Cellular modem | Regulatory + crypto + certification | Low | Use blobs; native QMI first, compat only by explicit backend (LLP 0019/0059) |
| GPU userspace | Comprehension + integration + provenance | **High** for open-driver work | Prefer Mesa/Linux path; keep vendor-blob probes bounded |
| Camera ISP | Comprehension + tuning + Android HAL complexity | High (control), Low (tuning) | Native libcamera backend plus legal tuning path (LLP 0018) |
| Sensor HALs | Comprehension + provenance | **High** | Clean protocol docs and native drivers |
| Audio DSP | Comprehension + routing integration | Medium | Use blobs; native ALSA/PipeWire route where practical |
| Wi-Fi/BT firmware | Regulatory + comprehension + redistribution | Medium | Use blobs, RE/debug host driver |
| TEE / Secure element | Crypto + certification | Low (replacement) | Treat as service (LLP 0012) |
| DRM (Widevine) | Licensed service + crypto | Zero | License or live without |
| NFC | Integration | Medium-High | Mostly clean reimpl |
| Fingerprint | Variable + provenance | Variable | Per-sensor decision |

## 3. State of AI-Assisted Reverse Engineering (2026)

What you can actually do with AI in RE today, what you can't, and where the field is moving.

### 3.1 The standard toolchain

The conventional RE workflow is: extract firmware → load in Ghidra/IDA/Binary Ninja → run the decompiler → manually annotate types and symbols → write up findings. Every step has been augmented by LLMs in the last few years.

| Tool | LLM augmentation |
|------|-----------------|
| **Ghidra** (NSA, open source) | Multiple community plugins (GhidrAssist, GhidrAI, Sidekick) that pipe decompiler output through an LLM for variable renaming, function summarization, and type inference. MCP server integrations (e.g., Ghidra MCP) let agents drive Ghidra programmatically. |
| **IDA Pro / Hex-Rays** | Commercial plugins (DecompAI, Sidekick) and open ones (IDA Pro MCP) provide similar LLM hooks. Hex-Rays' decompiler is still the strongest non-LLM decompiler; the LLM cleans up its output. |
| **Binary Ninja** | First-party LLM features and plugin ecosystem; particularly strong on the scripting API for agent workflows. |
| **radare2 / Cutter** | Open-source, scriptable, well-suited for agent-driven workflows. |
| **Frida** | Dynamic instrumentation; not RE per se but feeds runtime observations into LLM-assisted analysis. |
| **binwalk, firmware-mod-kit** | Firmware extraction; LLM-assisted format guessing helps with unusual containers. |

### 3.2 What LLMs do well in RE

- **Function summarization.** Given decompiled C, an LLM produces a one-paragraph "what this does" that's roughly accurate for ARM/x86/ARM64 code in the training distribution.
- **Variable and field renaming.** Hex-Rays produces `v1`, `v2`, `a1`; LLMs guess `socket_fd`, `read_count`, `header_buf` based on call patterns and string references. Save hours per binary.
- **Type and struct recovery.** When a function takes a pointer that's used in N ways, LLMs propose plausible struct layouts. Often wrong on details, useful as a starting point.
- **Identifying common idioms.** State machines, parsers, crypto primitives (especially well-known constants like AES S-boxes, SHA round constants), networking protocols. LLMs flag these reliably.
- **Translating RE notes to working code.** Once you understand a protocol, asking an LLM to "write a Linux driver that does this" produces a working scaffold faster than typing it.

### 3.3 What LLMs do poorly in RE

- **Exotic ISAs.** Hexagon DSP (Qualcomm modem/audio/AI), various AI accelerators, custom microcontroller cores. Training data is thin; LLM output is unreliable. Asahi Linux's M1 GPU work was done largely by hand because LLMs of the time couldn't help much with the AGX command stream.
- **Obfuscated or anti-tamper code.** Modern DRM and TEE blobs use control-flow flattening, opaque predicates, and string encryption. LLMs get confused.
- **Calibration data.** Camera tuning tables, RF calibration — these aren't code. LLMs can't reverse-engineer image quality.
- **Verifying correctness.** LLM-proposed type recovery often looks plausible but is subtly wrong. Without runtime testing or symbolic execution backstop, you can ship bugs that took minutes to write and weeks to find.

### 3.4 Notable projects and prior art

- **Asahi Linux** (M-series Apple Silicon): Hand RE of GPU, USB, audio, NVMe, video codecs. Demonstrates that small teams can RE a closed platform to genuine usability. Increasingly uses LLM tools but the foundational work was largely hand-done. Worth studying as an existence proof for Expose.
- **postmarketOS**: The native Linux / mobile-mainline baseline. Its useful precedent for Expose is device packaging, firmware extraction, downstream-vs-mainline kernel staging, hardware status tracking, and the discipline of replacing Android userspace rather than depending on it by default.
- **Halium / Ubuntu Touch**: The Android HAL compatibility precedent. This is the relevant prior art for "use Android vendor components under a non-Android UX." It works, but LLP 0059 records the cost: HAL-version matrices, boot-critical containers, privileged device access, power-management fragility, and audio/camera boundary issues.
- **Sailfish OS on Xperia**: A shipping hybrid precedent. It demonstrates that a non-Android mobile OS can use Android vendor pieces on real consumer hardware, but it also shows why Expose should keep native-first and compat-backend strategies distinct.
- **Replicant** (libsamsung-ipc): Older Samsung Shannon modem RE. Shows what's achievable when the wall is purely comprehension on a constrained interface.
- **Project Zero / BCM Wi-Fi work** (Nexmon): Shows firmware modification is feasible when you can reach signing-bypass primitives.
- **DARPA AMP / academic neural decompilation**: Research direction toward LLMs that produce more accurate decompilation than Hex-Rays. Not yet at production quality but worth tracking.

### 3.5 Artifact provenance rules

> **Authority note (2026-07-25, LLP 0142 acceptance):** LLP 0142
> (Accepted) adopts this section's four-bucket classification as a standing
> floor on its own authority, and adds what this workflow lacks: an
> affirmative pre-action rights gate — the project-owner-signed
> lawful-source and modified-environment determination precedes the first
> Expose-controlled action on any proprietary artifact, including
> acquisition, extraction, and static analysis (the workflow in §3.6 runs
> behind that gate). Terminology: "clean implementation" here is a
> provenance class, distinct from "Android-clean" in LLP 0142's
> contamination zones. The normative home this document's open question 4
> asks for is LLP 0142's provenance section plus its companion Spec.

AI-assisted RE needs an explicit artifact boundary before it becomes a recurring workstream. The goal is not legal theater; it is keeping the repo, the build outputs, and future contributors out of a provenance mess.

Use four buckets:

| Bucket | Examples | Repo status |
|--------|----------|-------------|
| **User-supplied / local-only blobs** | Extracted firmware, vendor HAL `.so` files, tuning tables, device-unique calibration | Never committed unless Expose has redistribution rights. Referenced by hash and extraction recipe. |
| **Tainted analysis artifacts** | Decompiled pseudocode, raw Ghidra databases, copied function bodies, screenshots of proprietary code, prompts containing large decompiler output | Keep in local evidence bundles. Do not paste into implementation issues or commit. |
| **Protocol findings** | Register maps inferred from behavior, message sequences, ioctl names/numbers, clean summaries of observed state machines | May become an LLP, spec note, or driver comment if written as observations and backed by reproducible traces. |
| **Clean implementation** | Driver code, backend code, tests, fixtures generated from public specs or clean protocol findings | May be committed after review. It should not copy proprietary code structure beyond facts needed for interoperability. |

Every durable RE finding should record:

- source blob hash and extraction path
- tool versions (`ghidra`, plugins, scripts, model/provider if an LLM was used)
- prompt/log summary sufficient to reproduce the analysis without storing proprietary code in the repo
- hardware trace or runtime validation that backs the conclusion
- whether the implementer saw tainted artifacts directly or worked from a clean protocol note

When in doubt, split roles: one person or agent produces a protocol note from tainted analysis; another implements from that note plus public specs and hardware traces. This is slower than asking an LLM to translate decompiled C directly into driver code, but it is the only sustainable pattern if Expose ever wants to ship or accept outside contributions.

### 3.6 Practical workflow for an Expose RE task

A reasonable agent-assisted workflow for, say, reverse-engineering a fingerprint sensor HAL on the Nothing Phone:

1. Extract `vendor.fingerprint.so` from a stock OTA.
2. Load in Ghidra, run auto-analysis.
3. Run a Ghidra-MCP-driven agent to: identify exported symbols, propose function names/types, identify call sites that touch `/dev/spi*` or vendor ioctls.
4. Cross-reference with the Android fingerprint HAL spec and any known SDK calls.
5. Use Frida on a stock device to log call sequences during enrollment/match.
6. Record blob hashes, tool versions, prompts, and trace locations in a local evidence bundle.
7. Triangulate static and dynamic findings into a clean protocol document that does not quote decompiled code.
8. Hand the protocol document to an LLM or implementer to draft a Linux driver scaffold.
9. Iterate against real hardware.

Expected outcome on a small HAL like fingerprint: days to weeks, not months. On a large blob like camera HAL: months. On a modem: don't.

## 4. Target Hardware: Nothing Phone (4a) Pro

**SoC:** Qualcomm Snapdragon 7 Gen 4 (per LLP 0019).
**GPU:** Adreno (specific generation tied to 7 Gen 4).
**Modem:** Integrated Qualcomm.
**Camera ISP:** Qualcomm Spectra (integrated).
**Audio:** Qualcomm Aqstic + Hexagon audio DSP.
**Wi-Fi/BT:** Qualcomm FastConnect (integrated).
**Secure boot:** Qualcomm Secure Boot, with QSEE TEE.

**Confidence:** Medium-high for the high-level Qualcomm/Adreno/QMI/Spectra shape because it follows the selected Snapdragon family and LLP 0019. Lower for exact per-board camera tuning, sensor inventory, and firmware filenames until the stock-image inventory and probe evidence are complete.

**RE picture:**

- **GPU (Adreno):** This is the *easy* GPU case. Mesa's Freedreno/Turnip drivers cover Adreno well; for many Snapdragon generations the Linux-native graphics path is more or less ready. AI-RE leverage here is "fill gaps and chase regressions," not "build the driver."
- **Modem:** Qualcomm QMI/QRTR over the standard remoteproc path. We use the firmware blob, talk to it via mainline Linux (per LLP 0019).
- **Camera:** Qualcomm Spectra is closed but has had some libcamera attention. The bigger problem is tuning data; the 4a Pro's camera tuning is Nothing-specific. A workable Expose camera v1 probably uses a native libcamera-facing backend plus user-extracted or licensed tuning data, not committed tuning blobs.
- **Audio DSP:** Hexagon, used as-is.
- **Wi-Fi/BT:** ath11k/ath12k (mainline) plus firmware blob.
- **TEE:** QSEE used as a service, not replaced.

**Why this device is RE-friendly:** Qualcomm's surface is the most-trodden in the open Linux mobile world. postmarketOS, mainline Linux, and Mesa all have years of Qualcomm work to build on. AI-RE accelerates the *integration* layer here more than the comprehension layer, because most of the comprehension work has been done.

**Net:** Of the two primary targets, the Nothing Phone is the better AI-RE target precisely because it's the "easier" one — there's more open work to attach to, and AI helps most when there's an existing scaffold.

## 5. Target Hardware: Pixel 10 Pro XL

**SoC:** Google Tensor G5 (TSMC-fabbed; significant architectural change from Samsung-fabbed G1–G4).
**GPU:** Imagination PowerVR DXT-48-1536 (per LLP 0108, LLP 0124).
**Modem:** Assumed Samsung Exynos 5400 per LLP 0019; not revalidated here for Tensor G5.
**Camera ISP:** Google's own ISP block within Tensor.
**TPU:** Google Edge TPU (proprietary AI accelerator).
**Audio DSP:** TBD (Tensor G5 internal DSP block).
**Wi-Fi/BT:** Likely Broadcom or Synaptics; not yet confirmed in-tree.
**Secure boot:** Google Verified Boot + Titan M2 secure element (separate chip).

**Confidence:** High for the PowerVR DXT-48-1536 graphics fact because LLP 0108/0110 record direct stock-device evidence. Medium-low for the modem until confirmed from stock firmware or device inventory. Low for Wi-Fi/BT vendor and Tensor audio DSP details until probe evidence names the parts.

**RE picture:**

- **GPU (PowerVR DXT-48-1536):** Per LLP 0124, the public Mesa PowerVR driver does not yet cover this part. This is exactly the kind of gap AI-RE could attack — Mesa already has *a* PowerVR driver, so the RE problem is "extend an existing driver to a new SKU" rather than "build from zero." That said, it's still substantial work and benefits from coordination with the Mesa PowerVR upstream.
- **Modem (assumed Exynos 5400):** Per LLP 0019, this is the single biggest telephony risk if the assumption is correct. Shannon modems have partial RE coverage but the 5400 specifically is undocumented. Not a candidate for replacement; the open question is whether a native Shannon path can be built or Android RIL blobs must be exposed through an explicit compat backend. AI helps with protocol documentation and backend scaffolding, not with replacing the modem or bypassing certification.
- **Tensor TPU:** Closed. Google publishes very limited information. RE is theoretically possible but the AI accelerator instruction format is custom. Probably treat as "TPU-dependent features only work via vendor stack" for now.
- **Camera ISP:** Tensor's camera pipeline is heavily Google-tuned (HDR+ etc.). Even if the ISP itself were open, the secret sauce is in the post-processing. Realistically: extract and use, don't replace.
- **Titan M2:** Like other secure elements, not a replacement target.

**The Pixel 10 Pro XL paradox:** Pixels are usually the *easiest* phones for alternative-OS work — Google publishes factory images, lets you unlock the bootloader cleanly, and has a long history of supporting custom ROMs. *But* the Tensor G5 specifically may be the hardest Pixel yet for Expose, because:

- The PowerVR GPU has no mature open driver for this SKU
- The assumed Exynos modem has no open driver path at all
- The Tensor TPU is the most proprietary part of the system
- Google's Camera HAL is even more closely held than usual because it differentiates the product

So unlocking the bootloader is easy; *shipping a working OS* is hard.

**Net:** The Pixel 10 Pro XL is high-risk-high-reward for AI-RE. The PowerVR GPU work is the single most valuable confirmed RE target on the device — if we crack DXT-48-1536, we have a genuine answer for Pixels. But it's also substantial work. The telephony risk should stay marked as assumption-dependent until the modem is directly identified from the stock device or firmware inventory.

## 6. Other Notable Phones

For context: which other phones make alternative-OS work easier or harder, and why. This isn't a commitment to support them — it's a map of where the friction points are.

### 6.1 Friendlier territory

- **Sony Xperia (1 / 5 / 10 series):** Sony's **Open Devices Program** publishes AOSP sources and build instructions for unlocked Xperia models, and Sailfish OS officially supports Xperia. Snapdragon SoCs make the open Linux story tractable. The critical caveat from LLP 0117 is camera: unlocking Xperia devices can wipe DRM keys and degrade Sony's image-processing path. Xperia is a serious flagship alternative only after a measured current-model post-unlock camera evaluation.
- **Fairphone 5 / 6:** Built around long-term support, modular design, and a blessed unlock path. Fairphone publishes kernel sources promptly and works with /e/OS, Ubuntu Touch, and postmarketOS. Qualcomm-based. Per LLP 0117, Fairphone is the leading candidate for a second Qualcomm abstraction test, but it is weaker as a primary flagship reference because of performance and camera/product-optic limits.
- **OnePlus (older models, 6/6T/7/7T era):** Historically the easiest mainstream phones to unlock and ROM. SDM845-era OnePlus 6/6T are heavily covered by postmarketOS and mainline Linux. Per LLP 0117, OnePlus 6T is best understood as a bench device for isolating Mesa/Turnip and QMI behavior, not a 2026 product target.
- **Asus Zenfone / ROG Phone:** Bootloader unlock available; decent custom ROM support. Snapdragon-based.

### 6.2 Purpose-built Linux phones (limited reach, useful as references)

- **PinePhone / PinePhone Pro:** Designed from the start for mainline Linux. Allwinner A64 (PinePhone) or Rockchip RK3399S (Pro). Modem is a Quectel module that speaks AT/QMI directly — no Android RIL involved. **Excellent reference for what a fully open mobile stack looks like; weak hardware for shipping a flagship competitor.** Worth studying for Expose's reference architecture.
- **Librem 5:** Purism's fully libre phone, NXP i.MX 8M Quad. Hardware kill switches. **Even weaker hardware than PinePhone, but useful as a "no blobs anywhere" reference.** Demonstrates what RYF (Respects Your Freedom)-grade looks like in practice.
- **Volla Phone:** Sold as a partner device for Ubuntu Touch and other alt-OSes. MediaTek-based recent models. Limited hardware, decent OS partner story.

### 6.3 Hostile or impractical territory

- **iPhone:** Apple's secure boot chain is unbeatable on production hardware (requires Apple-signed firmware on every boot). Even with full software RE, you can't ship an OS to it. Not a candidate. Worth noting only because Asahi Linux works on Macs because the boot policy is *different there* — Apple deliberately allowed third-party OSes on Apple Silicon Macs but did not on iPhones.
- **Samsung Galaxy S/Note/Z series:** Knox flips a one-way fuse on bootloader unlock. Bootloader unlocking is region-locked (US carrier models often can't be unlocked at all). Hostile to alt-OS work. Even where unlockable, the Exynos modem RE problem is the same as on Tensor.
- **Xiaomi / Redmi / Poco:** Bootloader unlock is theoretically possible but Xiaomi has made it progressively harder (mandatory waiting periods, account verification). MediaTek-heavy lineup adds RE complexity (MTK is less open than Qualcomm).
- **Huawei (post-sanctions):** Hardware (Kirin) is opaque, no Google Mobile Services, HarmonyOS NEXT internals. Per LLP 0115, useful as a *case study* in shipping a non-Android mobile OS at scale, but the device family itself is impractical for Expose RE.

### 6.4 Notable historical and edge cases

- **HarmonyOS NEXT-capable Huawei devices:** The most interesting recent existence proof of "ship a non-Android mobile OS at scale." Studying their stack (per LLP 0115) is more valuable than trying to run Expose on their hardware.
- **KaiOS devices:** Feature-phone class, Mozilla-derived. Demonstrates that a small team can ship a mobile OS, but on much weaker hardware.
- **/e/OS, GrapheneOS, CalyxOS:** Not separate phones but separate *OSes for Pixels*, primarily. They illustrate what's achievable on Pixel hardware *with* the vendor blobs — i.e., the Android/custom-ROM playbook applied with security or privacy focus. Their existence is strong evidence that blob extraction and vendor-partition reuse work on Pixels, but it does not prove Expose's Linux-native driver path.
- **Sailfish OS (Jolla) on Sony Xperia:** Real shipping non-Android mobile OS, on real hardware, today. Uses a hybrid stack (oFono on top, Android RIL blobs underneath). The "Xperia + libhybris" approach is the closest shipping precedent to what Expose's pragmatic Pixel/Nothing path would look like.

### 6.5 What this map suggests for Expose

Three observations:

1. **Snapdragon is the path of least resistance** for AI-RE in the Linux mobile world. Any time we need to compare approaches, comparing against postmarketOS on a Snapdragon device tells us what's achievable.
2. **Fairphone and Xperia are different kinds of third-device candidates.** Fairphone is the cleaner second-Qualcomm abstraction test. Xperia is the only plausible flagship alternative in this survey, but only if the post-unlock camera penalty is measured and acceptable. OnePlus 6T belongs in the bench-device bucket, not the product-candidate bucket.
3. **The Pixel 10 Pro XL is harder than its predecessors** for alt-OS work — which is the opposite of the historical Pixel pattern. The bootloader is still open; the silicon is more closed.

## 7. Recommendations for Expose

### 7.1 The priority stack for AI-RE work

In order of expected leverage per unit of effort:

1. **Sensor HALs and small device drivers** on both Nothing and Pixel. Small surface area, clear protocols, AI-RE produces clean Linux drivers in days. Get these into the project's HAL layer early.
2. **Native camera backend work for libcamera**, using vendor-supplied or user-extracted tuning data only through an acceptable provenance path. Per LLP 0018. AI helps document protocols and scaffold the backend; vendor data stays out of the repo unless redistribution is resolved.
3. **PowerVR DXT-48-1536 work for Tensor G5** — only if we commit to the Pixel as a real graphics target. This is the biggest single AI-RE bet on the Pixel side.
4. **Adreno gap-filling** on Nothing — usually unnecessary, but AI-RE accelerates any Snapdragon 7 Gen 4-specific issues that come up.
5. **Wi-Fi/BT host-driver debugging and small shims** — moderate work, moderate value; mostly we just use the firmware.

Explicitly **deprioritized for AI-RE**:

- Modem firmware (Qualcomm or Samsung)
- DRM / Widevine
- TEE / Titan M2 / QSEE replacement
- Tensor TPU

These are not where to spend AI-RE effort. They are where to *use vendor surfaces as services*, per LLP 0012 and LLP 0019.

### 7.2 The shape of the work

The dominant pattern should be: **don't replace the blob, replace the smallest boundary that lets Expose stay native-first**. There are three different work shapes, and they should not be conflated.

**Native protocol/backend work** is the preferred path:

- use stock Android and static RE to observe the device protocol
- produce a clean protocol note
- implement a native Linux driver or Expose backend
- validate against real hardware and traces

This is the right shape for sensors, some NFC/fingerprint devices, host-side Wi-Fi/BT issues, and narrow camera-control surfaces.

**Firmware loading plus native host driver** is the pragmatic path for subsystems whose firmware cannot be replaced:

- extract or license the firmware through a documented path
- load it through the kernel mechanism expected by the SoC (`remoteproc`, ordinary firmware loader, or device-specific equivalent)
- talk to it through a native kernel/userspace protocol such as QMI/QRTR where available
- keep redistribution and firmware-version assumptions in the device support package

This is the right shape for Qualcomm modem bring-up, Wi-Fi/BT firmware, audio DSP firmware, and some camera ISP pieces.

**Android vendor HAL compatibility** is a separate architecture:

- vendor `.so` files may depend on Bionic, Binder, Android properties, vendor `init`, SELinux labels, Android logging, gralloc/buffer queues, AudioFlinger, or HAL-version-specific framework behavior
- modem and camera HALs can be boot-critical and power-sensitive
- call audio and camera preview cross native/compat boundaries in ways that affect latency, battery, and reliability
- the compatibility layer must be measured for memory, power, latency, and maintenance cost before it becomes a device strategy

This is the LLP 0059 future compat-backend path. AI can help write pieces of it, but this LLP must not imply that a generated shim is enough.

### 7.3 Tooling investments

If AI-RE becomes a real workstream, the project would benefit from:

- A standardized Ghidra+MCP setup so agent runs are reproducible
- A small "RE harness" repo with extraction scripts, common Ghidra scripts, and known-good firmware blob inventories
- Integration with the existing build-machine infrastructure for batch firmware extraction
- A protocol-document template (similar to existing LLP types) for capturing RE findings in a form that survives staff turnover
- A required artifact manifest: blob hashes, extraction recipes, tool versions, model/prompt summaries, local evidence bundle paths, and clean/tainted classification
- A review checklist for accepting RE-derived driver code, including who saw tainted artifacts and what hardware traces validate the result

None of this is urgent for one-off experiments; it becomes mandatory before AI-RE output lands in the repo as implementation guidance or code.

### 7.4 What would change the picture

The recommendations above are based on 2026 capabilities. Things that would shift them meaningfully:

- A purpose-built decompilation model (DARPA AMP-style, or whatever the next generation of neural decompilers looks like) that handles Hexagon at production quality. Would partially open up the modem and audio DSP frontiers.
- Mesa upstream gaining DXT-48-1536 support before we'd otherwise need to RE it. Would remove the largest single Pixel-side gamble.
- A regulatory shift around modem firmware RF certification (unlikely on the relevant timescale).
- A negotiated firmware/tuning-data redistribution path with an OEM or SoC vendor. This would not make AI-RE unnecessary, but it would move several provenance problems out of the critical path.

We should re-read this LLP every six to twelve months and update.

## 8. Open Questions

1. **Is the Tensor G5's modem actually still Exynos 5400, or has Google shifted to a MediaTek modem in G5?** Public reporting has been mixed; LLP 0019 currently assumes Exynos 5400. If the modem family changed, the Pixel telephony picture changes significantly.
2. **What's the realistic AI-RE budget the project can sustain?** A focused two-person AI-RE workstream over six months is one shape; opportunistic AI-RE alongside other work is a different shape with different blob-class priorities.
3. **Should we maintain a "Reference Phone B" outside the Nothing/Pixel pair?** Fairphone 5 is the cleaner second-Qualcomm abstraction test; Xperia 1 V / 1 VI is only a serious flagship alternative after the post-unlock camera penalty is measured (per LLP 0117). The cost is real (another device to support), but the option is worth evaluating once Nothing reaches the right bar.
4. **Do we need a standalone clean-room / RE provenance LLP before any AI-RE implementation lands?** Section 3.5 gives a minimum policy, but a recurring workstream probably needs a normative Spec or Guide with examples, repo paths, and review rules.

## 9. Immediate Driver Study Workstream

The useful work to do now is **not** vendor blob reverse engineering. It is building the shared vocabulary and evidence base needed to recognize when a future blob problem is actually a native Linux driver problem, a firmware-loading problem, or an Android HAL compatibility problem.

This workstream should read upstream code and collect clean device evidence only. Do not extract vendor HAL `.so` files into the repo, do not commit firmware or tuning data, and do not paste decompiler output into issues or LLPs.

Working notes and the first Nothing Phone evidence summary live in [Driver Study Initial Notes](../docs/driver-study-initial-notes.md). The first sensor-specific follow-ups are [Nothing Phone Sensor Driver Map](../docs/nothing-sensor-driver-map.md) and [Qualcomm Sensor Service Probe Checklist](../docs/qualcomm-sensor-service-probe-checklist.md).

### 9.1 Priority matrix

| Priority | Area | Why now | Upstream paths to study | Clean device evidence to collect |
|----------|------|---------|-------------------------|----------------------------------|
| P0 | **Sensors / IIO** | Best near-term fit for clean native drivers. Small surfaces, common I2C/SPI patterns, directly tied to replacing small HALs. | Linux `drivers/iio/`, especially `drivers/iio/imu/st_lsm6dsx/`, `drivers/iio/imu/inv_icm42600/`, `drivers/iio/light/`, `drivers/iio/proximity/`; IIO docs. | Android `dumpsys sensorservice`, `/proc/device-tree` sensor nodes, input/IIO-like device names if exposed, IRQ/GPIO/regulator names, sensor vendor/model strings from logs. |
| P0 | **Qualcomm modem host path** | Nothing Phone depends on QMI/QRTR plus firmware loading. This is host plumbing, not modem firmware RE. | Linux `drivers/remoteproc/qcom_q6v5_mss.c`, `net/qrtr/`, `drivers/soc/qcom/rmtfs_mem.c`; `libqmi`, `libqrtr-glib`, ModemManager QMI-over-QRTR docs. | Boot logs for modem/remoteproc/rmtfs/QRTR, firmware filenames requested, QRTR service inventory, ModemManager-visible ports once Linux reaches that point, stock baseband/build facts. |
| P0 | **Adreno / MSM DRM / Turnip** | Nothing's likely graphics path is the strongest open path. Understanding this stack pays off before any exotic Pixel graphics work. | Linux `drivers/gpu/drm/msm/`; Mesa `src/freedreno/`, `src/freedreno/vulkan/`, `src/freedreno/common/freedreno_devices.py`; Freedreno/Turnip docs. | Stock `ro.hardware.egl` / `ro.hardware.vulkan`, GPU IDs from logs or devicetree, DRM/KGSL node names, firmware names, display pipeline facts, eventual `vulkaninfo` / Mesa device enumeration. |
| P1 | **libcamera pipeline model** | Camera is a product blocker, but full vendor HAL work is premature. First learn the native pipeline shape and inventory requirements. | libcamera `src/libcamera/pipeline/simple/`, `src/libcamera/pipeline/rkisp1/`, `src/libcamera/pipeline/ipu3/`; Linux `drivers/media/platform/qcom/camss/`; libcamera pipeline handler guide. | `dumpsys media.camera`, camera sensor IDs, media/V4L2 node inventory if Linux exposes it, devicetree camera graph, regulator/clock names, stock camera log tags, tuning blob filenames by hash only. |
| P1 | **Wi-Fi / Bluetooth host drivers** | Mostly firmware-backed host driver work. Useful for bring-up and diagnostics; less strategically hard than modem/camera. | Linux wireless `ath11k` / `ath12k`, `mac80211`, Qualcomm WCN firmware paths; Linux Wireless ath12k docs. | Wi-Fi/BT chip identity, firmware filenames, `dmesg` request_firmware lines, board file names, regulatory failures, `lspci`/platform device facts depending on bus. |
| P2 | **PowerVR / Pixel graphics** | High-value research, but secondary until Pixel clears earlier gates. Start with open Mesa/Linux paths, not stock vendor userspace. | Mesa `src/imagination/`, Mesa PowerVR docs, PowerVR `drm-shim`, Linux `drivers/gpu/drm/imagination/`. | Pixel BVNC/product identifiers if exposed, stock EGL/Vulkan properties already captured in LLP 0108/0110, DRM node availability under Linux, vendor firmware names by hash only. |

### 9.2 First-pass reading goals

For each area, the first pass should produce a short note with the same shape:

1. **Subsystem model:** what kernel subsystem owns the device, what user-space API sees it, and what firmware or coprocessor is involved.
2. **Probe path:** how the upstream driver discovers the hardware: device tree compatible, ACPI, PCI/USB ID, platform device, firmware name, or runtime service discovery.
3. **Power path:** what clocks, regulators, runtime PM, wake IRQs, remoteproc states, or suspend hooks matter.
4. **Data path:** how data moves: sysfs/IIO buffer, input event, DRM submit, QRTR socket, V4L2/media graph, mac80211, or DMA buffer.
5. **Device evidence needed:** the smallest stock-device capture that would let us decide whether the upstream path is plausible.
6. **Expose implication:** native driver, firmware-loading path, compat-backend risk, or park.

The output should be boring: source paths, diagrams, and evidence lists. If a note requires decompiled vendor code, it is not part of this immediate workstream.

### 9.3 Concrete first tasks

1. **Create a sensor inventory note for Nothing and Pixel.** Use existing device-info scripts first. Add missing captures only if they are read-only: `dumpsys sensorservice`, relevant `getprop` keys, `/proc/device-tree` sensor nodes, and log snippets. The note should map each observed sensor to a likely Linux subsystem and likely upstream driver family. For Nothing, the follow-on Linux probe should first decide whether the Qualcomm sensor-service path is available before treating the physical sensors as direct IIO chip-driver work.
2. **Create a Qualcomm host-plumbing note.** Explain the relationship between `remoteproc`, `rmtfs`, QRTR, QMI, `libqmi`, and ModemManager. The immediate deliverable is a bring-up checklist for recognizing whether the modem firmware loaded and whether QRTR services appeared.
3. **Create an Adreno/Turnip stack note.** Trace the path from DRM/MSM kernel driver through Mesa Freedreno/Turnip to Vulkan enumeration. The useful output is a list of GPU identity facts and firmware files the Nothing device evidence bundle should capture.
4. **Create a libcamera pipeline note.** Do not attempt camera HAL bridging yet. Read the simple/rkisp1/ipu3 handlers and document what a future Qualcomm camera inventory must contain before any useful backend work starts.
5. **Park PowerVR blob work.** For Pixel, limit immediate work to Mesa `src/imagination`, the PowerVR `drm-shim`, and device identity evidence. Do not try to run stock Pixel PowerVR userspace outside Android until LLP 0124's bounded-probe criteria are written as a concrete plan.

### 9.4 Stop conditions

Stop and write a separate plan before doing any of the following:

- opening vendor HAL binaries in Ghidra or IDA
- committing firmware, camera tuning files, or vendor `.so` artifacts
- using Android RIL or Camera HAL blobs as part of a prototype
- changing the device support strategy around Pixel PowerVR or Pixel telephony
- adding a new compatibility container or libhybris-style dependency

The immediate win is clarity. If these study notes are done well, later bring-up work should be able to say "this is an IIO driver problem," "this is a remoteproc firmware-loading problem," or "this is a true Android HAL compatibility problem" without guessing.

## Sources

Repo sources:

- LLP 0011: [Base System Selection](./0011-base-system-selection.research.md)
- LLP 0012: [Hardware Security and TEE](./0012-hardware-security-tee.research.md)
- LLP 0018: [Camera Pipeline](./0018-camera-pipeline.research.md)
- LLP 0019: [Telephony Stack Options](./0019-telephony-stack.research.md)
- LLP 0039: [Kernel Foundation Rationale](./0039-kernel-foundation-rationale.research.md)
- LLP 0059: [Broad Device Support Strategy](./0059-broad-device-support-strategy.plan.md)
- LLP 0087: [Secondary Target GPU Strategy](./0087-secondary-target-gpu-strategy.research.md)
- LLP 0091: [Hardware Reality and Device Priorities](./0091-hardware-reality-and-device-priorities.research.md)
- LLP 0104: [Reference Phone Exit Criteria](./0104-reference-phone-exit-criteria.spec.md)
- LLP 0108: [Pixel 10 Pro XL Initial Stock Findings](./0108-pixel-10-pro-xl-initial-stock-findings.research.md)
- LLP 0124: [Pixel 10 Pro XL Graphics Stack Paths](./0124-pixel-10-pro-xl-graphics-stack-paths.research.md)
- LLP 0115: [HarmonyOS Lessons](./0115-harmonyos-lessons.research.md)
- LLP 0116: [Pixel 10 Pro XL Stage0 Portability Workstream](./0116-pixel-10-pro-xl-stage0-portability-workstream.plan.md)
- LLP 0117: [Alternative Reference Device Candidates](./0117-alternative-reference-device-candidates.research.md)

External references (general orientation):

- Asahi Linux: <https://asahilinux.org/>
- postmarketOS device wiki: <https://wiki.postmarketos.org/wiki/Devices>
- Halium documentation: <https://docs.halium.org/>
- Linux IIO documentation: <https://docs.kernel.org/driver-api/iio/intro.html>
- Linux remoteproc documentation: <https://docs.kernel.org/staging/remoteproc.html>
- Linux Wireless ath12k documentation: <https://wireless.docs.kernel.org/en/latest/en/users/drivers/ath12k.html>
- ModemManager libqmi documentation: <https://modemmanager.org/docs/libqmi/api-reference/>
- Mesa PowerVR driver: <https://docs.mesa3d.org/drivers/powervr.html>
- Mesa Freedreno driver: <https://docs.mesa3d.org/drivers/freedreno.html>
- Linux PowerVR kernel driver: <https://docs.kernel.org/gpu/imagination/index.html>
- Sony Open Devices Program: <https://developer.sony.com/develop/open-devices>
- Fairphone source releases: <https://code.fairphone.com/>
- PinePhone wiki: <https://wiki.pine64.org/wiki/PinePhone>
- libcamera: <https://libcamera.org/>
- libcamera pipeline handler guide: <https://libcamera.org/guides/pipeline-handler.html>
- ShannonBaseband: <https://github.com/grant-h/ShannonBaseband>
- shannon-ril: <https://github.com/cult-of-mari/shannon-ril>
- Ghidra: <https://ghidra-sre.org/>
- Project Zero on BCM Wi-Fi (Nexmon): <https://github.com/seemoo-lab/nexmon>
- Frida: <https://frida.re/>
