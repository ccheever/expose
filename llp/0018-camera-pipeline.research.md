# LLP 0018: Camera Pipeline Architecture

**Type:** Research
**Status:** Draft
**Systems:** Camera, Compositor, Hardware
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-07-25
**Related:** LLP 0007, LLP 0008, LLP 0017, LLP 0025, LLP 0063, LLP 0078, LLP 0079, LLP 0141

> **Direction note (2026-07-25):** Camera services and capability contracts
> remain framework-neutral. Active LLP 0141 makes the Exact binding and
> Exact-authored built-in camera surface primary; an Expo Camera module is a
> secondary adapter over the same service, not the platform authority.

## Summary

Android cameras feel worse than iOS cameras despite having competitive (sometimes superior) sensor hardware. This document analyzes why, and lays out what Expose can do differently by owning the full stack — compositor, app lifecycle, and a fixed set of target hardware.

The three core problems are: (1) slow camera startup, (2) worse viewfinder feel, and (3) a heavy capture-to-gallery experience. All three are solvable and all three benefit from architectural decisions we're already making.

Beyond the pipeline, the document dives deep into computational photography — the multi-frame merge, ML enhancement, and tone mapping that determine actual photo quality — and proposes a 4-tier strategy that gets us to launch without a 50-person camera team.

## Problem 1: Camera Startup Latency

### What happens on Android

Opening the camera app on Android triggers a cold chain:

1. App process launch (if not already running)
2. `CameraManager.openCamera()` IPC to camera service
3. Camera HAL initialization
4. Sensor power-on and clock stabilization
5. ISP (Image Signal Processor) pipeline configuration
6. Auto-exposure (AE) and auto-focus (AF) convergence
7. Preview stream start

This takes 500ms–1.5s depending on the device and whether the camera service was already running. The user sees a black screen or a frozen splash while this happens.

### What iOS does

iOS makes the camera feel instant through pre-warming:

- **Lock screen swipe**: when the user starts swiping to the camera from the lock screen, iOS begins powering the sensor and running AE/AF convergence *during the swipe animation*. By the time the animation completes, the camera is live.
- **Sensor standby**: the ISP keeps recent AE/AF state cached, so re-convergence after a brief sleep is near-instant rather than starting from scratch.
- **Single HAL owner**: there's no multi-process negotiation for camera access. The camera framework talks directly to a tightly-integrated HAL.

### What Expose should do

**Camera readiness service.** A system-level daemon that manages camera hardware lifecycle independently of any app. It can:

- Pre-warm the sensor on lock screen gestures, proximity sensor triggers, or even accelerometer patterns (phone being raised)
- Keep the ISP in a low-power standby with cached AE/AF state
- Hand off an already-streaming pipeline to the camera app, rather than making the app build the pipeline from scratch

See the [Privacy and Trust](#privacy-and-trust) and [Power Budget](#power-budget) sections for the constraints this service must operate under.

**Thin, device-specific HAL.** We target exactly two devices (Nothing Phone 4a Pro, Pixel 10 Pro XL). We don't need Android's camera HAL abstraction that supports thousands of devices. We can write a thin HAL per device that:

- Eliminates the Camera Service IPC layer (the app talks to the HAL more directly)
- Knows the exact sensor capabilities and optimal configurations
- Can be tuned and profiled for those specific ISPs

**Gesture-triggered pre-warming.** The system should begin camera initialization on any of:

- Lock screen camera gesture start (before the gesture completes)
- Camera app icon tap (before the app process is ready)
- Hardware camera button press (if available)
- Configurable triggers (raise-to-wake + specific grip patterns via accelerometer/gyro)

**Target: < 200ms from intent to live preview.** iOS achieves roughly this. With pre-warming, we should match or beat it.

## Problem 2: Viewfinder Framerate and Feel

### What happens on Android

On Android, preview frames travel through many hops:

```
Camera Sensor → ISP → Camera HAL → Camera Service (IPC) → SurfaceTexture → App GPU render → SurfaceFlinger → Display
```

Each hop involves a buffer copy or at minimum a synchronization fence. The path crosses multiple process boundaries. Under load (HDR processing, face detection, ML features), the preview drops frames — sometimes to 24fps or lower.

The result: the viewfinder feels "laggy" or "swimmy" compared to iOS, even at the same nominal framerate.

### What iOS does

iOS has a much more direct path from ISP to display:

- The camera preview layer (`AVCaptureVideoPreviewLayer`) is a Core Animation layer backed directly by ISP output buffers
- The compositor (Core Animation + Metal) consumes these buffers with minimal copying
- The system prioritizes camera preview rendering — it will drop other UI updates before dropping camera frames
- Preview runs at a consistent 30 or 60fps with very low variance

### What Expose should do

**Direct ISP-to-compositor buffer path.** This is where owning the compositor (LLP 0007) really pays off. The camera preview should be a special compositor layer type:

- The ISP writes frames into a set of shared buffers (DMA-BUFs on Linux)
- The compositor directly samples these buffers as a texture layer during composition — no intermediate copy, no SurfaceTexture, no IPC
- The buffer handoff uses fence-based synchronization (already how Vulkan and DRM/KMS work)

This is essentially zero-copy from ISP to display, with the compositor applying any transforms (rotation, crop, aspect ratio) as part of its normal composition pass.

**Elevated scheduling priority.** The camera preview pipeline should get:

- Real-time scheduling priority for the ISP→buffer→compositor path
- Guaranteed GPU time slots for compositor frames that include camera preview
- The compositor should prioritize camera preview frames over non-critical UI (notification badges, background app updates) — but critical system indicators (low battery, emergency alerts) still take precedence

**Consistent 60fps target.** The preview should target 60fps and maintain it. If computational photography features (face detection, exposure metering, scene classification) are too expensive to run at 60fps, run them on alternating frames or on a parallel pipeline — don't let them block the preview path.

**Viewfinder post-processing.** Light real-time processing on preview frames (local tone mapping, noise reduction preview) should run as compositor shader passes on the camera layer, not as separate GPU submissions from the app. This keeps the pipeline single-submission and avoids scheduling jitter.

## Problem 3: Capture-to-Camera-Roll Heaviness

### What happens on Android

When you tap the shutter on many Android camera apps:

1. A capture request is sent to the camera HAL
2. The ISP captures a full-resolution frame
3. HDR+ or computational photography runs (potentially multiple frames merged)
4. JPEG/HEIF encoding
5. Write to storage
6. Media scanner picks up the new file
7. Gallery thumbnail generated

Steps 3–7 can take 1–3 seconds. During this time, the UI often shows a processing spinner or feels unresponsive. The photo doesn't appear in the gallery until the full pipeline completes. The overall feel is "heavy" — like the phone is working hard to do something that should be instant.

Google's Pixel camera app is actually better than most here (it shows a preview thumbnail quickly), but the platform doesn't enforce good patterns.

### What iOS does

iOS makes capture feel instant through three techniques:

**Zero-shutter-lag (ZSL).** The ISP continuously captures full-resolution frames into a ring buffer. When you press the shutter, the system picks the best recent frame (or set of frames for HDR) from the buffer rather than initiating a new capture. The "photo" already exists before you pressed the button.

**Instant feedback.** The moment you press the shutter:
- Haptic fires (the Taptic Engine gives a satisfying click)
- The screen flashes white briefly
- A thumbnail of the captured frame animates to the corner of the screen
- The shutter button is immediately ready for the next shot

All of this happens before any computational photography or encoding. The user perceives the capture as instant.

**Background processing pipeline.** After the instant feedback:
- Computational photography (Deep Fusion, Smart HDR) runs in the background
- The photo appears in the gallery immediately as a preview-quality image
- The final processed version replaces it when ready (usually 1–2 seconds later)
- The user can keep shooting, leave the app, or browse the gallery — processing continues in the background

### What Expose should do

**Zero-shutter-lag as a system primitive.** The camera readiness service should maintain a ZSL ring buffer whenever the camera is active:

- Continuously capture frames into a circular buffer of ~1–2 seconds
- When the shutter fires, select the optimal frame(s) from the buffer based on sharpness, exposure, and timing
- The buffer lives in DMA-BUF shared memory, accessible to both the ISP pipeline and the processing pipeline
- This eliminates capture latency entirely — the photo is already in memory

**ZSL memory budget.** A naive ZSL buffer is prohibitively large. But in practice, the ZSL buffer doesn't use the sensor's full 50MP resolution — both sensors default to 2x2 pixel binning for normal capture, producing ~12.5MP frames. Full 50MP mode is only used in explicit high-resolution capture modes, not for ZSL. At 12.5MP:

- **Full-resolution binned raw ring**: the most recent ~8–10 frames at 12.5MP × 2 bytes (raw Bayer) ≈ ~200–250MB. This is what the computational photography pipeline uses for the HDR merge.
- **Downsampled ring**: the previous ~1.5 seconds at further reduced resolution (e.g., 3MP compressed), used for frame selection, burst candidate review, and as fallback ≈ ~30–50MB.
- **Preview ring**: the compositor's preview-resolution frames, essentially free since they're already being produced for the viewfinder.

Total ZSL memory budget: ~300–400MB. Significant but manageable — both target devices have 8–12GB RAM. If we ever support a full-50MP ZSL mode (for high-res capture), the buffer grows to ~800MB–1GB, which would require more aggressive background app suspension.

The camera readiness service should reserve this memory when the camera is active and release it promptly on camera close. This memory allocation should be coordinated with the app lifecycle system (LLP 0017) — when the camera activates, the system may need to suspend background apps to free RAM.

**Instant perceptual feedback.** On shutter press, four things happen synchronously: fire haptic, flash the screen, grab the preview-resolution ZSL frame, and animate a thumbnail to the gallery indicator. The visual feedback (screen flash, thumbnail animation) should land within one frame (~16ms). Haptic feedback has additional latency — linear vibration motors typically respond 20–50ms after the software trigger — but visual and haptic arriving within ~50ms of each other is perceived as simultaneous. The key constraint: none of this waits for any capture processing. The preview-resolution frame from the ZSL buffer is used for the thumbnail animation immediately.

**Decoupled processing pipeline.** After capture, a background pipeline handles:

1. **Frame selection / merge** — for HDR, select and align the optimal bracket of frames from the ZSL buffer
2. **Computational photography** — noise reduction, tone mapping, detail enhancement. Run on GPU compute shaders or a dedicated ML accelerator if available
3. **Encoding** — use the SoC's hardware JPEG/HEIF encoder, not a software encoder. Both the Tensor G5 (Pixel) and Snapdragon 7 Gen 4 (Nothing Phone) have hardware encoders
4. **Storage write** — async write to flash storage
5. **Indexing** — update the photo library index, generate final thumbnail

Each stage is async and pipelined. The user never waits for any of them.

**Progressive photo availability.** The photo library should support multiple quality tiers:

- **Immediate**: preview-resolution JPEG from the ZSL buffer (available at capture time)
- **Quick**: full-resolution but minimal processing (available ~200ms after capture)
- **Final**: full computational photography pipeline complete (available 1–3s after capture)

The gallery shows whatever is available, upgrading in place as higher-quality versions complete. The user never sees a placeholder or spinner.

**Burst capture.** With ZSL and a decoupled pipeline, burst mode is natural — the user holds the shutter, we pull frames from the continuous buffer, and processing is queued for all of them. No special burst mode needed at the capture layer.

## Computational Photography Deep Dive

This is the hardest and most important part of the camera experience. Modern phone photos look good not because of the optics (small sensors, tiny lenses) but because of computational photography — software that combines multiple frames, ML models, and signal processing to produce images that exceed what the hardware could capture in a single exposure.

### What the term covers

"Computational photography" is an umbrella for several distinct techniques that work together:

#### 1. Multi-frame capture and merge (HDR+)

The foundational technique. Instead of capturing one frame, the ISP captures a burst of frames (typically 3–15) and merges them.

**How Google's HDR+ works (Hasinoff et al., 2016):**

- Capture a burst of short-exposure, underexposed raw frames. Short exposure avoids motion blur. Underexposure avoids blown highlights.
- **Align** the frames to compensate for hand shake and subject motion. Google uses tile-based alignment: divide each frame into tiles (~16x16 pixels), match each tile to the reference frame using coarse-to-fine block matching. This handles local motion (someone's hand moving) better than global alignment (just shifting the whole frame).
- **Merge** aligned tiles using a robustness model. If a tile aligned well, weight it heavily. If it didn't (because something moved between frames), weight it low — fall back toward single-frame quality in that region. This avoids ghosting artifacts.
- The merged result has much less noise than any single frame (noise averages out across frames) and higher dynamic range (underexposed frames preserve highlights, merging recovers shadows).

**Why this matters for us:** This is the single biggest quality lever. A multi-frame merge pipeline turns a mediocre single-frame capture into something that looks like it came from a bigger sensor. Google published their HDR+ paper and reference code. The algorithm is well-understood. Implementing a production-quality version is engineering-intensive but not research — the hard problems are solved.

#### 2. Local tone mapping

After merging, the raw image has high dynamic range — more than a screen can display. Local tone mapping compresses this range while preserving local contrast.

- **Global tone mapping** applies the same curve everywhere. Simple but loses detail — shadows get crushed or highlights blow out.
- **Local tone mapping** adapts the curve per-region. Bright areas get compressed, dark areas get lifted, but local contrast (texture, edges) is preserved. The photo looks natural — shadows are visible, highlights aren't blown, and it doesn't look "HDR-y."
- Google uses a bilateral grid-based approach for real-time local tone mapping. Apple's approach is similar but runs on the Neural Engine.

This is the difference between "technically correct" HDR and "looks like an iPhone photo." Getting the tone mapping right — so it looks natural, not over-processed — is as much art as engineering. It requires tuning per-sensor and per-lighting-condition.

#### 3. Temporal and spatial noise reduction

Even after multi-frame merge, noise remains, especially in shadows and low light.

- **Temporal noise reduction**: already partially handled by the multi-frame merge (averaging frames reduces temporal noise). Additional temporal filtering can be applied to the merged result.
- **Spatial noise reduction**: within a single frame or the merged result, reduce noise while preserving edges. Traditional approaches: bilateral filtering, non-local means. Modern approaches: ML-based denoising.
- **The tradeoff**: too much noise reduction → image looks "waxy" or "painterly" (classic Samsung criticism). Too little → visible grain. Apple tends toward preserving texture even at the cost of some noise. Google tends toward aggressive denoising. Both are defensible choices — it's a tuning decision.

#### 4. ML-based enhancement

Increasingly, the most impactful processing is ML-model-driven:

- **Denoising**: trained models (e.g., based on U-Net architectures) that learn to separate signal from noise. These outperform traditional spatial filters significantly, especially in low light.
- **White balance**: auto white balance is one of the hardest problems in photography. In mixed lighting (daylight + indoor lamps) or low light (where color casts are extreme), ML models trained on a large dataset of correctly white-balanced images outperform traditional algorithms.
- **Scene detection**: classify the scene (portrait, landscape, food, document, night, etc.) and apply scene-specific processing. A food photo should be warm and saturated. A document should be high-contrast and sharp. A sunset should preserve the orange without white-balancing it away.
- **Semantic segmentation**: identify regions (sky, face, hair, foliage, fabric) and process them differently. Sky should be smooth with preserved gradients. Faces should be detailed but with gentle noise reduction. Foliage should preserve texture.
- **Super-resolution**: ML models that infer detail beyond what the sensor resolved. Digital zoom on modern phones uses this — the 2x "zoom" on a single-lens phone is partly crop and partly ML-inferred detail. Google's Super Res Zoom uses frame-to-frame sub-pixel shifts during a burst to reconstruct real detail.

#### 5. Night mode

Night photography is the showpiece of computational photography. The challenge: very few photons, long exposures introduce motion blur, colors are unreliable.

**How Google's Night Sight works:**

- **Motion metering**: before capture, the system analyzes hand stability and scene motion to determine the maximum useful per-frame exposure time. Steady hands → longer exposures → fewer frames needed. Shaky hands → shorter exposures → more frames needed.
- **Long burst capture**: capture 6–15 frames with relatively long exposure (up to 1/3 second per frame if the hands are steady). OIS (optical image stabilization) is critical here — it lets each frame use a longer exposure without motion blur, reducing the number of frames needed.
- **Robust alignment and merge**: same tile-based approach as HDR+, but more challenging because low-light frames are noisy and hard to align. Night Sight uses a "learning-based" alignment confidence model.
- **Aggressive tone mapping**: bring up shadows dramatically while keeping the image looking natural.
- **ML white balance**: in low light, auto white balance is nearly impossible with traditional algorithms. Night Sight uses an ML model trained on pairs of low-light and correctly white-balanced images.
- **Sky segmentation**: detect the sky region and process it separately — less noise reduction (to preserve stars), different white balance (night sky shouldn't be orange from light pollution correction), optionally longer exposure.
- **Astrophotography**: when the phone detects it's on a tripod (very stable), it enters a long-exposure mode — up to 4 minutes of captures merged. This is where Night Sight photos of the Milky Way come from.

**How Apple's Night mode works:**

Similar in principle but with some differences:
- Fewer frames, each with longer exposure (relies heavily on OIS to stabilize — Apple's sensor-shift OIS is particularly effective)
- Uses the Neural Engine for per-pixel fusion rather than tile-based merge
- Tends to produce warmer, less "lifted" results than Night Sight (more natural-looking darkness)

#### 6. Portrait mode and depth estimation

Portrait mode — synthetic shallow depth of field (bokeh) — is one of the most user-visible computational photography features. Users expect it and judge camera quality by it.

**The pipeline:**

1. **Depth estimation.** Generate a depth map of the scene — how far each pixel is from the camera. Sources:
   - **Dual camera parallax**: if the device has two rear cameras with different positions, the disparity between their views gives depth (same principle as human stereo vision). Most reliable for large depth differences.
   - **Phase-detection autofocus (PDAF) depth**: the AF sensor pixels on the main sensor provide coarse depth information as a byproduct of focusing. Less accurate than dual-camera but available on single-camera devices.
   - **ML depth estimation**: a trained model that infers depth from a single image using monocular cues (perspective, occlusion, relative size, focus). This is the primary approach on modern phones — even dual-camera systems use ML to refine the depth map. Models based on DPT (Dense Prediction Transformer) or MiDaS architectures are state-of-the-art.
   - **Time-of-flight (ToF) / LiDAR**: direct depth measurement via IR sensor. iPhone Pro has LiDAR; our target devices don't. Not available to us.

2. **Subject segmentation.** Separate the subject (usually a person) from the background. This is related to but distinct from depth — a person's hair is at the same depth as their face, but segmentation needs to find the hair boundary precisely. ML segmentation models (trained on portrait datasets) handle this. The hard cases: hair strands, glasses, translucent objects, multiple subjects at different depths.

3. **Blur synthesis.** Apply a blur kernel to the background based on the depth map. The blur should increase with distance from the focus plane, mimicking a real lens's depth of field. Details:
   - The blur kernel should be circular or have the shape of a real lens aperture (for realistic bokeh highlights)
   - Specular highlights in the background should become bright, round bokeh balls
   - The transition from sharp to blurred at subject edges must be smooth — hard edges are the most visible artifact
   - Foreground objects closer than the subject should also be blurred (often forgotten in cheap implementations)

4. **Relighting (optional).** Apple introduced portrait lighting effects that re-light the subject as if in a studio. This requires the depth map + face detection + a lighting model. Impressive but not essential for launch.

**Why this is hard:** The quality of portrait mode lives or dies on edge quality. A perfectly blurred background with a jagged edge around someone's hair looks worse than no blur at all. Apple and Google have invested heavily in segmentation model quality, and it's the area where the gap between good and bad implementations is most visible.

**For Expose:** Start with an ML depth estimation + segmentation model (fine-tuned from an open-source base like MiDaS or Depth Anything). Run it on the GPU or NPU. The blur synthesis itself is a straightforward GPU compute shader. The hard work is in the model quality and edge refinement — budget time for tuning this on diverse subjects and lighting conditions.

### What Apple does that Google doesn't (and vice versa)

**Apple's Deep Fusion (iPhone 11+):**
- Captures 9 frames at different exposures: 4 short, 4 medium, 1 long
- Uses a Neural Engine model to fuse them pixel-by-pixel
- Focuses on mid-light conditions (good light but not great) where the goal is maximum texture and detail
- Runs on the Apple Neural Engine at ~1 trillion operations per photo
- The result: fabric, hair, skin texture are noticeably more detailed than a single frame

**Apple's Photonic Engine (iPhone 14+):**
- Applies Deep Fusion processing earlier in the pipeline — on uncompressed raw data rather than after ISP processing
- Gets more signal before lossy ISP operations (demosaic, noise reduction) reduce detail
- This is an architectural change, not just a better model. It means the ML processing is integrated into the ISP pipeline, not a post-processing step.

**Google's Real Tone:**
- ML model specifically trained to represent diverse skin tones accurately
- Addresses a long-standing problem where camera auto-exposure and white balance are tuned for lighter skin, underexposing or mis-white-balancing darker skin tones
- This is both a technical and ethical differentiator

**Google's Magic Eraser / Best Take / Photo Unblur:**
- Generative ML features that go beyond capture — they modify photos after the fact
- These are cloud-powered (run on Google's servers), not on-device
- Different category than capture-time computational photography, but increasingly part of the overall camera experience

### Strategy for Expose

Building a competitive computational photography pipeline from scratch is a multi-year, 10+ person effort. Google and Apple each have teams of 50–100+ engineers and researchers on this. We need to be strategic.

#### Tier 1: Use what the hardware gives us (launch)

Both our target SoCs have capable ISPs that do significant processing:

- **Tensor G5 ISP**: does multi-frame merge, noise reduction, HDR. Google's ISP firmware implements a substantial portion of HDR+ in hardware/firmware.
- **Snapdragon 7 Gen 4 Spectra ISP**: Qualcomm's ISP does multi-frame noise reduction, HDR, and auto-3A. Not as good as Google's, but competent.

**Critical assumption and risk:** The ISP hardware does the processing, but the quality of that processing depends on firmware tuning, 3A algorithms, and HAL-level configuration that are designed for Android's camera service. Running Expose (not Android) on these devices, we'll access the ISP through the HAL interface, but we may not get the same quality of output that Android gets — the proprietary 3A tuning, scene-specific ISP profiles, and firmware-level HDR merge may assume an Android environment or require Google/Qualcomm's camera service to be running. We need to validate early: bring up the camera HAL on our stack and compare output quality to Android on the same hardware. If the ISP output is significantly worse without the vendor's camera service, the Tier 2 timeline (custom merge pipeline) accelerates from "months 3–6" to "needed at launch."

**The pragmatic approach**: use the vendor ISP's processing as our base. The ISP does: raw capture → demosaic → noise reduction → basic HDR merge → 3A → output YUV. We take the YUV output and add our own post-processing.

What we add at this tier:
- Our own tone mapping curve (the "color science" — this is what gives a camera its look)
- Sharpening and clarity adjustments tuned per-device
- Basic scene detection to adjust parameters
- The fast pipeline (ZSL, instant feedback, background processing) from the rest of this doc

Portrait mode is a stretch goal for launch — see Open Question 4. If edge quality isn't good enough after tuning, it's better to ship without portrait mode than to ship a bad one.

This gets us a camera that *feels* great (fast, responsive) and looks *good* (not best-in-class, but well above average Android). Ship this at launch.

#### Tier 2: Custom multi-frame merge pipeline (months 3–6)

Replace the ISP's multi-frame merge with our own:

- Implement the HDR+ algorithm (burst capture, tile-based alignment, robust merge). The core algorithm is published and there are open-source reference implementations.
- Run it on the GPU via compute shaders. Both target SoCs have capable GPUs for this.
- This gives us control over the merge quality, frame selection, and motion handling.
- Pair it with our own tone mapping and you get a distinctive, high-quality look.

Why do this when the ISP already merges? Because:
- We can tune the merge aggressively for our specific quality targets
- We can use more frames (ISP merge is often limited to 3–4 frames)
- We can experiment with merge strategies that the ISP firmware doesn't support
- We control the pipeline end-to-end, which lets us iterate faster

#### Tier 3: ML-enhanced pipeline (months 6–12)

Add ML models for the things that traditional algorithms can't do well:

- **Learned denoising**: train or fine-tune a denoising model. This is well-researched, and efficient models exist that run on mobile GPUs/NPUs. Significantly better than traditional spatial noise reduction.
- **ML white balance**: train a model on a dataset of correctly white-balanced images. Massive quality improvement in mixed and low-light scenes.
- **Semantic segmentation**: use an off-the-shelf or fine-tuned segmentation model to identify scene regions. Apply per-region processing.
- **Night mode**: implement a Night Sight-style long-burst pipeline. The alignment and merge are similar to HDR+ but with more frames and longer exposure.
- **Portrait mode**: if not shipped at launch, this is where it lands with production-quality depth estimation and segmentation. If already shipped as a Tier 1 stretch goal, upgrade edge quality and add portrait lighting effects.

These models can run on:
- GPU compute shaders (available on both devices, most flexible)
- Tensor TPU (Pixel only, but very efficient for ML inference)
- Hexagon DSP (Nothing Phone, designed for ML workloads)

#### Tier 4: Differentiation (year 1+)

Once the foundation is solid, invest in things that differentiate Expose's camera:

- **Consistent cross-device look**: the same scene should produce the same-looking photo on both target devices, despite different sensors. This is a hard problem (Apple avoids it by controlling the hardware) but if solved, it's a real differentiator.
- **Video computational photography**: apply multi-frame techniques to video (temporal noise reduction, HDR video, real-time tone mapping). This is the current frontier — Google and Apple are both pushing on this.
- **Generative features**: post-capture editing powered by ML (object removal, background replacement, etc.). These could be on-device or cloud-powered.
- **RAW+ mode**: capture the raw sensor data alongside the processed JPEG. Let power users re-process in Lightroom or similar. iOS does this with ProRAW. Most Android implementations are poor.

### The "color science" question

Independent of the computational photography pipeline, the tone mapping curve and color grading — often called "color science" — is what gives a camera its subjective look. This is the most visible and most opinionated part of the pipeline.

- **Apple**: warm, slightly saturated, contrasty. Skin tones are flattering. Shadows are dark but detailed. The look is "polished" — every photo looks ready to post.
- **Google Pixel**: natural, accurate colors. Less warm than Apple. Very good dynamic range. The look is "true to life" — what you see is close to what was there. Sometimes feels less punchy than Apple.
- **Samsung**: historically over-saturated and over-sharpened ("Samsung look"). Has improved significantly in recent years but still tends toward aggressive processing.

For Expose, this is a design decision, not a technical one. It should involve Nico (design) and be as intentional as our system UI color philosophy. Some thoughts:

- Start with a natural, accurate base (closer to Pixel than Samsung)
- Tune skin tones carefully across diverse skin tones from the start (learn from Google's Real Tone work)
- Make the look slightly warm and contrasty — enough to be flattering without being dishonest
- This should be one of the things that makes photos from an Expose phone recognizable

### Computational cost budget

All of this processing needs to fit within power and thermal constraints. Rough budget for per-photo processing:

| Stage | Target time | Compute | Power |
|-------|-------------|---------|-------|
| Frame selection from ZSL buffer | < 10ms | CPU | Minimal |
| Multi-frame alignment | 100–200ms | GPU compute | Moderate |
| Frame merge | 50–100ms | GPU compute | Moderate |
| ML denoising | 50–150ms | GPU/NPU | Moderate |
| Tone mapping + color | 20–50ms | GPU | Low |
| Sharpening + detail | 10–30ms | GPU | Low |
| Portrait depth + blur (if applicable) | 100–200ms | GPU/NPU | Moderate |
| HEIF encode (hardware) | 30–50ms | Hardware encoder | Low |
| **Total** | **~400–800ms** | | |

This fits within the "1–2s for full quality" target, leaving margin for ML white balance, segmentation, and other passes. And it all runs in the background — the user already has their instant preview.

For night mode, the budget is longer (3–5 seconds for merge + processing on 10+ frames) but the user expectation is also different — they know they're in a special mode.

## Integration with Compositor (LLP 0007)

The camera pipeline benefits from several compositor decisions already in flight:

**Live camera layer.** The compositor should have first-class support for a "camera layer" type that:
- Sources directly from ISP output DMA-BUFs
- Supports real-time shader effects (filters, focus peaking, exposure preview)
- Gets priority compositing — never dropped for other layers

**Shutter animation.** The capture feedback animation (flash, thumbnail fly-out) should be compositor-level animations (LLP 0008), not app-level. This means:
- The animation runs even if the app's main thread is busy
- It's perfectly synchronized with the haptic
- It feels like a system-level response, not an app response

**Seamless lens switching.** On multi-camera Android phones, switching between lenses (e.g., 1x → 3x telephoto) causes 200–500ms of viewfinder stutter — the preview freezes, sometimes flashes black, then resumes on the new lens. iOS handles this with a smooth cross-fade between camera feeds. We should do the same:
- When a lens switch is triggered, the compositor keeps displaying the current camera layer while the new sensor initializes and converges
- Once the new sensor's preview is stable, the compositor cross-fades (or zoom-transitions) between the two camera layers over ~150ms
- The user never sees a black frame or a frozen viewfinder during the switch
- This requires the compositor to support two simultaneous camera layers briefly during the transition, which feeds into the multi-camera support below

**Picture-in-picture / multi-camera.** The compositor layer model should support multiple simultaneous camera layers for:
- PiP camera views (e.g., front + back camera)
- Camera preview in other apps (video calls)
- System-level camera access (QR scanning, face unlock)
- Lens switch transitions (two rear cameras active simultaneously during cross-fade)

## Integration with App Lifecycle (LLP 0017)

**Background processing budget.** The app lifecycle system (LLP 0017) needs to give the camera processing pipeline a generous background execution budget. If the user takes a photo and immediately switches apps, the processing pipeline must continue — don't kill it or throttle it aggressively.

**Camera app fast-resume.** The camera app should be in the "never fully suspended" tier. When the user switches away and back, it should resume with a live preview in under 100ms. The camera readiness service maintains the sensor pipeline even while the app is in the background.

**Lock screen integration.** The camera must be launchable from the lock screen without full device unlock. The camera readiness service handles this — it can provide the camera pipeline to a restricted camera UI that only allows capture, not gallery browsing, while locked.

## Privacy and Trust

The camera readiness service — a system daemon that pre-warms the camera and maintains a frame buffer — is inherently privacy-sensitive. Users need to trust that the camera isn't watching them. Design constraints:

**Camera indicator.** Whenever the sensor is powered — including standby and pre-warm states — the system must show a visible indicator. The rule is simple: sensor powered = indicator on, no exceptions. We considered distinguishing "pre-warming" from "active" states, but the added complexity buys nothing for the user and creates room for confusion about whether the camera is "really" on. Implementation:
- Software indicator in the status bar (like iOS's green dot), rendered by the compositor so apps can't spoof or suppress it
- Optionally, hardware LED as well (Nothing Phone's Glyph interface LEDs could serve this purpose)
- The indicator is controlled by the camera readiness service at the system level — no app can disable or hide it

**ZSL buffer isolation.** The ZSL ring buffer contains recent camera frames. It must be:
- Accessible only to the camera readiness service and the active camera app (via the camera API)
- Never written to persistent storage — it's volatile RAM only
- Zeroed immediately when the camera is deactivated (user closes camera, switches apps without camera permission, locks device without camera active)
- Not accessible to apps that don't have camera permission, even system apps

**Pre-warm limitations.** The camera readiness service pre-warms on gesture/sensor triggers, but:
- Pre-warm should not begin capturing frames until the camera app is actually launched — pre-warm means powering the sensor and running AE/AF, not filling the ZSL buffer
- The ZSL buffer only starts filling once the camera app has focus and the user is actively in camera mode
- If the user has a camera privacy toggle (e.g., quick settings tile to disable camera), pre-warm must respect it

**Third-party access.** Apps requesting camera access should go through a permission-gated API. They should never get direct access to the camera readiness service, the ZSL buffer, or DMA-BUFs. See [Third-Party Camera Access](#third-party-camera-access).

## Power Budget

The camera pipeline proposals in this document have real power cost. They need to be weighed against battery life, especially since LLP 0017 establishes aggressive power management as a system goal.

**Sensor standby.** Keeping the sensor in low-power standby (powered but not streaming) costs ~10–30mW depending on the sensor. This is acceptable when the phone is awake and the user is on the lock screen or home screen, but the sensor should fully power down when the phone is in pocket/bag (detected via proximity sensor) or after a timeout.

**ZSL buffer.** Continuously capturing and writing frames to the ring buffer costs:
- Sensor streaming power: ~100–200mW
- ISP processing: ~50–100mW
- Memory bandwidth for writing frames: ~20–50mW

Total ~200–350mW while the camera is active. This is only paid when the camera app is open, so it's not a background drain — but it does mean the camera app is one of the most power-hungry activities on the device. Rapid capture sessions (open camera, take photo, close) should release these resources quickly.

**Pre-warm budget.** Gesture-triggered pre-warm (powering sensor + running AE/AF) takes ~50–100ms and costs a small energy burst. If pre-warm triggers too aggressively (false positives from accelerometer patterns), it becomes a battery drain. The trigger heuristics need tuning to minimize false positives — better to occasionally miss a pre-warm (and have a slightly slower startup) than to constantly power-cycle the sensor.

**Background processing.** The computational photography pipeline runs after capture. Budget: ~1–2 seconds of GPU/NPU at moderate power (~1–2W). This is a one-time cost per photo and is small in absolute terms. The main concern is burst capture — processing a burst of 20 photos queues up significant GPU work. The pipeline should be power-aware: throttle processing if the battery is critically low, and allow the CPU/GPU governors to manage thermal limits.

## Hardware-Specific Notes

### Pixel 10 Pro XL (Tensor G5)

- ISP: Google custom ISP, well-documented for Android HAL
- OIS: sensor-shift OIS on main camera, enabling longer handheld exposures (important for night mode — allows up to ~1/4s per frame)
- Computational photography: Google has published papers on HDR+ and Night Sight algorithms. The core techniques (frame merging, robust alignment, local tone mapping) are implementable independently
- Hardware encoder: HEIF/JPEG hardware encoder available
- ML accelerator: TPU available for ML-based processing (segmentation, scene detection, depth estimation)
- Multi-camera: main + ultrawide + telephoto. All three need to be accessible through our camera API

### Nothing Phone (4a) Pro (Snapdragon 7 Gen 4)

- ISP: Qualcomm Spectra ISP, documented via Qualcomm's Camera HAL interface
- OIS: lens-shift OIS on main camera. Effective but typically slightly less stable than sensor-shift approaches, so night mode may need slightly shorter per-frame exposures compensated by more frames
- Computational photography: Qualcomm provides reference implementations through their camera SDK; we'd likely build our own pipeline
- Hardware encoder: HEIF/JPEG hardware encoder via Venus video encoder
- ML accelerator: Hexagon DSP available for ML workloads
- Multi-camera: main + ultrawide (+ depth sensor if present). Dual camera parallax useful for portrait mode depth estimation

For both devices, the critical path is: get DMA-BUF access to ISP output frames and hardware encoder input, bypassing as much of the Android camera stack as we can.

## Third-Party Camera Access

The architecture in this document is first-party-oriented: the system camera app gets direct compositor integration, ZSL buffers, and the camera readiness service. But third-party apps — Instagram, Snapchat, TikTok, video calling apps — are where most camera usage actually happens on phones. If their camera experience is bad, users blame the phone, not the app.

**The tension:** We want the system camera to be amazing (tight integration, zero-copy paths, system-level services). But we also need third-party apps to have good camera access, and they won't use our system camera UI — they embed the camera in their own viewfinder.

**API design principles:**

- **High-level API for common cases.** Most apps want: open camera, show preview, capture photo/video. Give them a simple API that handles this well — the system manages the ISP pipeline, provides processed frames, handles ZSL. Similar in spirit to iOS's AVCaptureSession, which gives apps a high-quality pipeline without requiring them to manage the hardware.
- **Preview via compositor layer.** Third-party apps should be able to request a camera preview layer that the compositor handles directly (same zero-copy path as the system camera). The app gets the layer handle, positions/sizes it, but doesn't touch the pixel data for preview. This means third-party viewfinders are as smooth as the system camera's.
- **Capture goes through the system pipeline.** When a third-party app triggers capture, it should go through the same ZSL + background processing pipeline. The app gets back a processed photo (or a progressive series: preview → full quality). This means third-party captures are as fast and high-quality as system camera captures.
- **Raw/manual access for power users.** Some apps (Halide, ProCamera, Lightroom) want manual control: raw capture, manual exposure/focus, access to specific lenses. Provide this behind an additional permission, similar to Camera2's advanced capabilities.
- **No direct DMA-BUF access.** Third-party apps should never get direct pointers to the camera's DMA-BUFs. They get compositor layer handles (for preview) and processed image callbacks (for capture). This protects privacy and prevents buggy apps from corrupting the camera pipeline.

**API note:** The camera service contract is framework-neutral and receives
its Exact binding first. A release that activates Expo compatibility also
provides an Expo Camera module over the same native authority. A new
Expose-native camera API is preferred over making another framework's adapter
the platform contract.

## Video Capture

This document focuses on still photos, but video deserves at least a sketch of why it's a different (and in some ways harder) problem.

**Why video is different from stills:**

- **Real-time constraint.** Still photo processing can happen in the background over 1–2 seconds. Video frames must be processed, encoded, and written at 30 or 60fps continuously. Every frame has a ~16ms or ~33ms deadline. There's no "process it later."
- **Encoding.** Video encoding (H.264/H.265/AV1) is far more compute-intensive than JPEG/HEIF still encoding. Hardware encoders are essential — software encoding at 4K60 is not feasible on mobile. Both target SoCs have hardware video encoders, but their capabilities (max resolution, max framerate, codec support) are fixed constraints.
- **Stabilization.** Electronic image stabilization (EIS) for video requires real-time motion estimation and frame warping. OIS helps but isn't sufficient — EIS corrects for residual shake and rolling shutter. This is a real-time GPU workload that competes with everything else. Google's video stabilization is among the best in the industry and relies heavily on the gyroscope + ML.
- **Temporal consistency.** Still photos are independent — each photo's tone mapping and white balance is optimized individually. In video, these must be temporally consistent — sudden changes in exposure, color, or tone mapping between frames cause visible flicker. This means auto-exposure and auto-white-balance must change smoothly, and tone mapping must be stable.
- **HDR video.** Applying computational photography to video (temporal noise reduction, HDR merge across adjacent frames) is the current frontier. Apple's Cinematic Mode and Google's HDR+ Video are early examples. This requires merging information across temporal neighbors in real time — significantly more compute than single-frame processing.
- **Audio sync.** Video captures audio simultaneously. Audio and video must remain in sync through the encoding and muxing pipeline. Latency in the video path can cause A/V desync.
- **Thermal sustained workload.** A 5-minute video recording is a sustained workload — the SoC must manage thermals and may need to throttle. This is different from stills where each capture is a short burst. The system needs a thermal budget that allows recording without visible quality degradation for at least 10–15 minutes.

**For Expose at launch:** Focus on getting high-quality, stable 4K30 and 1080p60 video with hardware encoding and basic EIS. Video computational photography (HDR video, cinematic mode) is a Tier 4 feature. The pipeline architecture — direct ISP-to-encoder paths, hardware encoder access, real-time scheduling — should be designed to support these future features even if we don't ship them initially.

## Open Questions

1. **How much of Android's camera HAL can we bypass vs. reuse?** The HAL does useful things (sensor configuration, ISP tuning, 3A algorithms). We might want to use the HAL for configuration but bypass it for the data path.

2. **Camera API compatibility.** Do we support Android's Camera2/CameraX APIs
   for backward compatibility with existing apps, or do we build a new API
   from scratch? Exact is the primary app target; native Android camera apps
   would still need a separate compatibility layer.

3. **Computational photography team vs. partnership.** The Tier 1 strategy (use vendor ISP + our own color science) is achievable with a small team. Tiers 2–3 (custom HDR+ merge, ML models) require specialized expertise. Do we hire computational photography engineers, partner with a company that specializes in this, or adopt and fine-tune open-source models?

4. **Portrait mode quality gate.** Portrait mode is a stretch goal for launch (not a Tier 1 requirement). The quality bar should be: if edge artifacts are visible on common subjects (hair, glasses, hands holding objects) in a side-by-side with iPhone, don't ship it. A phone without portrait mode is unremarkable; a phone with bad portrait mode gets mocked in reviews. Ship it when it's ready, even if that's Tier 2 or 3.

5. **Video roadmap.** Video capture needs its own detailed analysis (see sketch above). When do we invest in EIS, HDR video, cinematic mode? What's the launch quality bar for video?

## Target Benchmarks

| Metric | Android (typical) | iOS | Expose target |
|--------|-------------------|-----|---------------|
| Cold start to live preview | 800ms–1.5s | 200–400ms | < 200ms |
| Warm resume to live preview | 300–600ms | < 100ms | < 100ms |
| Preview framerate | 30fps (drops under load) | 30–60fps (consistent) | 60fps (consistent) |
| Shutter-to-visual-feedback | 100–500ms | < 50ms | < 50ms (visual + haptic) |
| Photo available in gallery | 1–3s | < 500ms (preview) | Immediate (preview) |
| Full quality photo ready | 1–3s | 1–2s | 1–2s |

## Companion documents

- **LLP 0079 (Computational Photography Strategy)** — the honest assessment of Exposé's camera quality gap vs. Apple and Google, the ML-first strategy for closing it, the training approach, and the timeline from v1 (good in good light) to v3+ (competitive). Read LLP 0079 for the "how fast, how good, at what cost" questions that this document's 4-tier strategy leaves open.
- **LLP 0078 (Photos and Media Library)** — where camera output lands. The library app, AI features, storage architecture, cloud sync.
- **LLP 0043 (Video Recording Pipeline)** — video-specific capture concerns.
