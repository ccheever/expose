# LLP 0079: Computational Photography Strategy — Closing the Gap with Apple and Google

**Type:** RFC
**Status:** Draft
**Systems:** Camera, AI, GPU, Hardware, Developer Experience
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Related:** LLP 0018, LLP 0025, LLP 0036, LLP 0042, LLP 0043, LLP 0063, LLP 0078

## Summary

Camera quality is the one area where Exposé has **no shortcut** and the biggest gap to close. Apple and Google have each invested 10+ years and hundreds of engineers in computational photography. Their phone cameras produce great photos not because of optics (the sensors are tiny) but because of software: multi-frame HDR, night mode, portrait depth synthesis, ML denoising, semantic tone mapping, video stabilization, and cinematic video.

This RFC is the honest assessment of where Exposé stands, what it can realistically achieve at each phase, and the strategic approach to closing the gap. It complements LLP 0018 (camera pipeline architecture), which covers the *how*. This RFC covers the *how fast, how good, and at what cost*.

**The honest bottom line:**

- **v1 will not match iPhone or Pixel camera quality.** Good photos in good light. Acceptable in medium light. Noticeably worse in low light, high dynamic range, and portrait mode. Users choosing Exposé at launch care about the platform, not the camera.
- **The gap is closable within 1-2 years** through ML-first approaches, open-source computational photography, community contributions, and vendor partnerships. On-device ML makes this faster than traditional hand-tuned signal processing.
- **The strategic advantage is everything AFTER the shutter button.** Search, organization, AI features in the library (LLP 0078), agent-native photo management (LLP 0069), privacy (on-device only), and open-source pipeline. Even if capture quality lags, the total photo experience can be competitive or better.
- **Camera quality improves continuously via OTA.** Unlike hardware, the computational photography pipeline is software. Every OTA update (LLP 0068) can ship a better pipeline without waiting for a hardware refresh. This is how Google's Pixel cameras improved dramatically over several years on the same hardware.

## The competitive landscape

### What Apple does (the target to beat)

Apple's camera pipeline is the industry benchmark for mobile photography:

- **Deep Fusion** (iPhone 11+): captures 9 frames at different exposures, fuses pixel-by-pixel on the Neural Engine. ~1 trillion operations per photo. Produces extraordinary texture detail in mid-light.
- **Photonic Engine** (iPhone 14+): moves ML processing earlier in the pipeline, operating on uncompressed RAW data before lossy ISP operations. Gets more signal before data is lost.
- **Smart HDR 5** (iPhone 15+): per-subject tone mapping. Faces, skies, backgrounds each get optimized independently based on ML segmentation.
- **Night mode**: long-burst capture with sensor-shift OIS enabling up to 1-second handheld exposures. Neural Engine fusion. Natural-looking results.
- **Cinematic mode**: real-time depth estimation + rack focus with shallow DOF simulation on video. Runs at 30fps.
- **Photographic Styles**: user-configurable tone mapping presets that apply before capture, not as post-processing filters.
- **ProRAW**: lossless RAW with computational photography data baked in (the merge, denoising, and tone mapping applied to the RAW data, not the JPEG).

Apple's advantage is vertical integration: they design the sensor, ISP, Neural Engine, and camera software together. No other phone manufacturer has this level of control.

### What Google does (the algorithmic leader)

Google's Pixel camera is the algorithmic benchmark:

- **HDR+** (Pixel 1+): the foundational multi-frame merge. Published paper (Hasinoff et al., 2016). Captures a burst of underexposed frames, aligns and merges with robust motion handling. Still the best-documented HDR algorithm.
- **Super Res Zoom** (Pixel 3+): uses sub-pixel shifts between burst frames to reconstruct real detail beyond the sensor's optical resolution. Makes digital zoom look much better.
- **Night Sight** (Pixel 3+): long-burst night photography with ML white balance and sky segmentation. Defines the category.
- **Real Tone** (Pixel 6+): ML-trained to accurately represent diverse skin tones. Both a technical and ethical achievement.
- **Magic Eraser / Best Take / Photo Unblur**: generative ML features for post-capture editing. Cloud-powered. Not strictly camera quality but part of the camera experience.
- **Video HDR+** (Pixel 7+): applies HDR merge techniques to video in real-time. Very compute-intensive.

Google's advantage is algorithmic depth and ML talent. Their computational photography team publishes research papers and has been working on these problems since 2014.

### Where Exposé starts

Exposé starts with **zero proprietary camera processing** and two third-party SoCs:

- **Nothing Phone (4a) Pro** — Snapdragon 7 Gen 4 with Qualcomm Spectra ISP. Competent ISP with hardware HDR merge, but tuning is designed for Qualcomm's Android camera framework. Quality without vendor tuning is unknown.
- **Pixel 10 Pro XL** — Tensor G5 with Google's custom ISP. Ironically, we have Google's ISP hardware but not their camera software (which is proprietary). The ISP firmware handles basic processing but Google's magic (HDR+, Night Sight, Real Tone) runs in their camera service, not the ISP.

We have the hardware. We don't have the software. The gap is entirely in the computational photography pipeline.

## The ML-first strategy

### Why ML-first

Apple and Google built their camera pipelines over 10+ years using traditional signal processing (hand-tuned ISP firmware, custom tone mapping curves, per-device color profiles) and then layered ML on top starting ~2017.

Exposé does not have 10 years. The viable strategy is to **skip the hand-tuning decade and go ML-first**: train models that go directly from raw sensor data (or ISP-processed YUV) to a good-looking photo, learning the entire processing chain rather than implementing each stage by hand.

**Why this is now possible:**

1. **Open-source ML models for image processing have matured.** NAFNet (denoising), Restormer (image restoration), Real-ESRGAN (super-resolution), MiDaS/Depth Anything (depth estimation), SAM (segmentation) — these are production-quality models available under permissive licenses.

2. **On-device ML hardware is capable.** The Snapdragon 7 Gen 4's Hexagon DSP and the Tensor G5's TPU can run substantial models at camera-capture speed. Mobile ML inference is no longer a research problem — it's an engineering problem.

3. **Training data is available.** Large datasets of paired images (noisy/clean, low-light/well-lit, HDR/LDR, RAW/processed) exist for research. Additional training data can be generated by capturing pairs on reference devices (take the same photo with an iPhone and with our hardware, train the model to produce the iPhone-quality output from our input).

4. **Google published the core algorithms.** HDR+ (Hasinoff et al., 2016), Night Sight (Liba et al., 2019), and Super Res Zoom (Wronski et al., 2019) are all published papers with enough detail to implement. The algorithms are known; the engineering is the hard part.

### The ML pipeline

Instead of the traditional ISP chain (demosaic → white balance → noise reduction → tone mapping → sharpening), Exposé can use a learned pipeline:

```
RAW sensor data (Bayer pattern)
  → Lightweight ISP preprocessing (hardware-accelerated: 
    black level, linearization, lens shading correction)
  → ML Stage 1: demosaic + denoise + white balance
    (single model, replaces 3 traditional stages)
  → Multi-frame merge (HDR+ style, with ML-learned 
    alignment confidence)
  → ML Stage 2: tone mapping + color grading + sharpening
    (single model, replaces 3 traditional stages)
  → Optional: ML Stage 3: semantic enhancement
    (face enhancement, sky processing, etc.)
  → Hardware HEIF/JPEG encode
```

Each ML stage replaces multiple hand-tuned traditional stages with a single learned model. The training target is "produce output that looks like [reference device]'s photos." This means we can, in principle, train the pipeline to match any desired look — Apple-like warmth, Pixel-like accuracy, or our own Exposé look.

### Training strategy

**Phase 1: Learn from reference devices.**

Capture a paired dataset: for each scene, capture with the Nothing Phone (raw sensor data) AND with an iPhone 16 Pro (final processed photo). Train the ML pipeline to produce the iPhone-quality output from the Nothing Phone's raw input. This is transfer learning — we're borrowing Apple's taste without reverse-engineering their code.

The dataset needs diversity:
- Daylight, indoor, low light, night
- Portraits (diverse skin tones), landscapes, food, documents, pets
- High contrast (backlit subjects, bright sky), low contrast (overcast)
- Close-up, medium distance, wide angle
- Motion (walking, driving, kids running)
- Multiple lighting types (daylight, fluorescent, tungsten, LED, mixed)

Target dataset size: 10,000-50,000 paired captures. This is achievable with a small team over several weeks. Use automated capture rigs (tripod-mounted phone holder, simultaneous trigger) for pixel-aligned pairs.

**Phase 2: Fine-tune for Exposé's own look.**

Once the pipeline matches a reference device, adjust the training target to produce Exposé's preferred aesthetic:
- Start from Pixel-like natural accuracy (good base)
- Warm slightly for flattering skin tones (learn from Apple)
- Tune inclusive skin tone handling (learn from Google's Real Tone)
- Involve Nico (design) in the color science decisions
- This aesthetic tuning is fast — fine-tuning an already-trained model takes hours, not weeks

**Phase 3: Per-device calibration.**

Different sensor hardware produces different raw data. The ML pipeline needs per-sensor calibration:
- Capture a color checker chart under controlled lighting on each device
- Generate per-sensor correction matrices
- Fine-tune the ML models per device (or use a single model with per-device conditioning input)

This needs to be done for each new device Exposé supports. LLP 0059 (broad device support) should incorporate this as a per-device calibration step.

**Phase 4: Continuous improvement.**

As the ML community publishes better models and as Exposé's own team gains expertise, the pipeline improves. Each improvement ships via OTA (Tier 2 component update per LLP 0068) without requiring a hardware refresh. A v1 photo taken on the Nothing Phone gets better camera quality over time, purely through software updates.

This is how the Pixel 1's camera was still competitive 3 years after launch — Google shipped HDR+ and Night Sight improvements via software updates. Exposé can do the same, potentially faster because ML-first pipelines are more amenable to model replacement than hand-tuned signal processing.

## Specific features and their development timeline

### HDR (multi-frame merge)

**v1 (launch):** Use the Qualcomm/Google ISP's hardware HDR merge as the baseline. Add our own tone mapping curve on top. Result: better-than-no-HDR, but not best-in-class. Validate by comparing ISP output quality on our stack vs. on stock Android — if the ISP performs poorly without the vendor's camera service, accelerate the custom pipeline.

**v2 (3-6 months post-launch):** Custom multi-frame merge pipeline. Implement HDR+ algorithm (burst capture, tile-based alignment, robust merge) on the GPU via compute shaders. Pair with ML tone mapping. Result: competitive with Pixel for most scenes.

**v3 (6-12 months):** ML-enhanced merge with learned alignment confidence, per-region tone mapping, semantic-aware processing. Result: genuinely good.

### Night mode

**v1:** Basic night mode — longer exposure (2-4 frames), simple merge, aggressive shadow lift. "Better than nothing but not impressive."

**v2 (3-6 months):** Night Sight-style long-burst pipeline. 6-15 frames with gyroscope-informed exposure time selection. ML white balance. Result: usable night photos.

**v3 (6-12 months):** Sky segmentation (preserve stars, correct light pollution independently), ML denoising tuned for extreme noise, astrophotography mode for tripod detection. Result: competitive.

### Portrait mode

**v1:** If edge quality is good enough (validated against iPhone side-by-side on diverse subjects), ship with ML depth estimation (fine-tuned MiDaS or Depth Anything) + GPU blur synthesis. If edge quality is not good enough: **do not ship**. A phone without portrait mode is unremarkable; a phone with bad portrait mode gets mocked in reviews.

**v2 (3-6 months if not in v1):** Improved depth estimation model with face-aware edge refinement. Ship when edge quality passes the "can't tell it's fake on common subjects" bar.

**v3 (6-12 months):** Portrait lighting effects. Multiple bokeh styles. Foreground blur (objects closer than the subject). Result: competitive.

### Denoising

**v1:** ISP hardware denoising + light post-processing. Acceptable.

**v2 (3-6 months):** ML-based denoising model (NAFNet or similar, fine-tuned on our sensor's noise profile). Run on GPU/NPU. Significant quality jump — ML denoising is one of the biggest wins for the least effort.

### Video

**v1:** 4K30 and 1080p60 with hardware encoding and gyroscope-based EIS. No computational video processing. Decent but not special.

**v2 (6-12 months):** Improved EIS with optical-flow refinement. Temporal noise reduction for low-light video. Real-time tone mapping for HDR video (if hardware can sustain it).

**v3 (12+ months):** Cinematic mode (ML depth + rack focus on video). Video HDR+ (multi-frame temporal merge on video). These are the frontier — Apple and Google are still improving these features.

### Color science

This is a design decision, not a technical timeline. It should be settled before v1 ships:

- Start with natural, accurate base (Pixel-like)
- Warm slightly for flattering feel (Apple-inspired)
- Inclusive skin tone handling from day one (Google Real Tone-inspired)
- Exposé should have its own recognizable look — photos from Exposé devices should be identifiable (the way Instagram filters made phones' photos recognizable, but with better taste)
- Involve Nico in this decision. It's design, not engineering.

## The open-source camera advantage

Exposé can be the **first phone OS where the entire camera pipeline is open source.** This is a genuine differentiator with practical consequences:

1. **Community contributions.** The Gcam mod community (people who port Google's Camera app to non-Pixel phones) has shown there's a substantial group of enthusiasts who care about camera tuning and will contribute for free if the tools are available. Making Exposé's pipeline open invites this community.

2. **Academic collaboration.** Computational photography researchers need real-world mobile camera pipelines to test their work. Most research uses synthetic data or desktop pipelines because production mobile pipelines are proprietary. An open Exposé pipeline becomes the platform for camera research.

3. **Vendor-independent quality.** If Nothing or Qualcomm changes something in their hardware or firmware, the community can adapt. Exposé is not dependent on a single vendor's continued cooperation for camera quality.

4. **Transparency.** Users can see exactly what the camera does to their photos. No hidden processing, no secret facial enhancement, no stealth smoothing. This resonates with privacy-conscious users.

5. **Custom tuning.** Power users can create their own processing profiles, adjust the ML pipeline's aesthetic, or contribute specialized modes (astrophotography, macro, street photography). This is impossible on iOS and Android.

The risk of open-source camera: competitors can study the pipeline. But this risk is low in practice — Apple and Google have enough camera expertise that studying an open-source implementation from a smaller team does not meaningfully help them. And the benefit of community contribution far outweighs the competitive intelligence risk.

## Vendor partnerships

### Nothing partnership

Nothing Phone (4a) Pro is device #1. Nothing has an interest in their hardware looking good. Potential partnership:

- **Camera tuning profiles.** Nothing's camera team (however large it is) likely has per-sensor calibration data, ISP tuning profiles, and 3A algorithm parameters tuned for their hardware. Access to these would accelerate v1 quality significantly.
- **Sensor documentation.** Detailed documentation for the camera sensors (spectral response curves, noise characteristics, defect maps) is needed for good ML pipeline training. Nothing can provide this directly.
- **Lens calibration.** Each lens assembly has manufacturing variance. Nothing may have per-unit calibration data or at least per-batch calibration.
- **Joint testing.** Nothing's QA team can test camera quality on their hardware with our pipeline.

**What we offer Nothing:** Exposé makes the Nothing Phone (4a) Pro special. It's the first phone to run Exposé. That's a marketing story for Nothing, especially with their audience of tech enthusiasts.

### Qualcomm partnership

Qualcomm makes the Snapdragon SoC and the Spectra ISP. Potential partnership:

- **ISP documentation.** Detailed documentation for the ISP's register interface, configuration, and capabilities beyond what's in the Android HAL.
- **Hexagon DSP access.** The Hexagon DSP is designed for ML inference. Qualcomm's SDK and tools for Hexagon are available but better access/support would help.
- **Camera HAL source.** Qualcomm's camera HAL implementation is partially open (via CodeAurora/CodeLinaro). Access to the full implementation would help us understand how to extract maximum quality from the ISP.

### Community camera tuning

Open-source the camera tuning tools. Let enthusiasts:
- Capture reference scenes and contribute to the training dataset
- Create custom processing profiles (like Lightroom presets but for the capture pipeline)
- Fine-tune ML models for specific conditions or aesthetics
- Report camera quality issues with reproducible captures

This is the Gcam mod model but legitimate and supported by the platform.

## Competing on the total photo experience

Even if capture quality lags for the first year, Exposé can compete on the **total photo experience** — everything from the shutter button through the library:

1. **Best-in-class photo search and organization.** Natural language search, face recognition, OCR, auto-organization, memories (LLP 0078). All on-device. These are dramatic quality-of-life improvements that iOS and Android have but that Exposé can do better because the AI is default-on and privacy-preserving.

2. **Agent-native photo management.** "Find the receipt from last Tuesday, extract the total, and add it to my expenses" — a single command that spans photos (OCR), data extraction (AI), and inter-app workflow (LLP 0069). Neither iOS nor Android does this through a unified substrate.

3. **Privacy.** All ML processing on-device. No cloud upload required for AI features. Face recognition data stays on your device. This is a genuine differentiator for privacy-conscious users.

4. **Open photo library.** Photos are files in a directory (LLP 0078). Plug in USB and drag them to your computer. No iCloud dependency, no Google Photos dependency (unless you choose it). No proprietary database format.

5. **Editable pipeline.** The processing pipeline is open source. Power users can adjust it. Researchers can study it. The community can improve it.

6. **Continuous improvement via OTA.** Camera quality gets better every month via software updates, without waiting for a hardware refresh. Users see improvement on the device they already own.

The pitch is: "Exposé's camera is good and getting better fast. And everything you do with your photos after taking them is the best in the industry." This is an honest framing that doesn't pretend the camera matches iPhone on day one but gives users concrete reasons to care about the platform anyway.

## The camera quality gap as a temporary state

The most important thing to internalize: **the camera gap is not permanent.** It is a function of engineering investment, not a fundamental limitation. The hardware is capable — Qualcomm's sensors and ISPs produce good output when properly configured. Apple and Google's advantage is software, not silicon. Software can be built, improved, and shipped via OTA.

The timeline to competitive quality:
- **v1 (launch):** Good in good light. Acceptable in medium light. Noticeably worse in low light. Honest about the gap.
- **v2 (6 months):** ML-based HDR and denoising ship. Night mode ships or improves dramatically. Portrait mode ships (if it wasn't in v1). The gap narrows significantly for still photos.
- **v3 (12 months):** ML pipeline is mature. Per-device calibration is tuned. Community contributions start landing. Quality is competitive for most users in most conditions. The gap is "discernible in side-by-side reviews" but not "obvious in everyday use."
- **v4+ (18+ months):** Video computational photography, cinematic mode, advanced features. Quality is genuinely good. The narrative shifts from "closing the gap" to "the open-source camera that keeps getting better."

The first year is the hardest. Users who buy an Exposé phone at launch are buying the platform and accepting a camera trade-off. Users who buy in year two are getting a camera that is genuinely competitive. This is the same trajectory the original Pixel followed — Pixel 1's camera was good but not great; by Pixel 3, it was arguably the best phone camera in the world, entirely through software improvements.

## Implementation plan

This plan overlays on LLP 0018's existing 4-tier strategy. Refer to LLP 0018 for the pipeline architecture; this plan focuses on the quality-closing strategy.

### Phase 1: Foundation and measurement (Step 18 timeframe)

- [ ] Bring up camera on Nothing Phone — ISP output quality baseline
- [ ] Compare ISP output quality on Exposé vs. stock Android on same hardware
- [ ] If ISP quality is significantly worse without vendor camera service: accelerate Phase 2
- [ ] Implement ZSL, instant feedback, background processing pipeline (LLP 0018)
- [ ] Ship v1 with ISP-processed output + our own tone mapping
- [ ] Establish camera quality benchmark suite: capture a standard set of scenes, compare against reference devices, score
- [ ] Publish camera quality honestly: "here's where we are, here's the plan"

### Phase 2: ML pipeline v1 (3-6 months post-launch)

- [ ] Capture paired dataset: 10,000+ scenes shot on Nothing Phone (raw) + iPhone 16 Pro (reference)
- [ ] Train ML denoising model (NAFNet architecture, fine-tuned on our sensor's noise profile)
- [ ] Train ML white balance model
- [ ] Implement custom HDR+ multi-frame merge on GPU
- [ ] Ship via OTA as a Tier 2 component update (LLP 0068)
- [ ] Re-run benchmark suite; publish improvement

### Phase 3: ML pipeline v2 (6-12 months post-launch)

- [ ] Night mode: long-burst pipeline, ML white balance, sky segmentation
- [ ] Portrait mode: ML depth estimation (MiDaS/Depth Anything, fine-tuned), GPU blur synthesis
- [ ] Semantic tone mapping: per-region processing based on ML segmentation (face, sky, foliage, etc.)
- [ ] Color science finalization with Nico (design decision)
- [ ] Real Tone-inspired inclusive skin tone handling
- [ ] Ship via OTA
- [ ] Re-run benchmark suite; publish improvement

### Phase 4: Community and partnerships (6-12 months post-launch, parallel)

- [ ] Open-source the camera pipeline code
- [ ] Publish camera tuning tools for community use
- [ ] Engage the Gcam mod community
- [ ] Pursue Nothing partnership for sensor calibration data
- [ ] Pursue Qualcomm partnership for ISP documentation
- [ ] Establish a camera quality bug tracker with sample images
- [ ] Accept community contributions for tuning profiles, ML model improvements

### Phase 5: Video computational photography (12+ months post-launch)

- [ ] Temporal noise reduction for video
- [ ] Real-time HDR tone mapping for video
- [ ] Improved EIS with optical-flow refinement
- [ ] Cinematic mode prototype (ML depth + rack focus on video)

### Phase 6: Per-device calibration (ongoing, each new device)

- [ ] Color checker calibration capture for each new device
- [ ] Per-sensor ML model fine-tuning
- [ ] Per-lens calibration for distortion, shading, chromatic aberration
- [ ] Add to LLP 0059's device support checklist

## Open questions

1. **Training dataset collection logistics.** Capturing 10,000+ paired scenes requires people, time, equipment, and diverse locations/subjects. Who does this? A dedicated team? Outsourced? Crowdsourced? Each has quality control implications.

2. **ML model size and latency budget.** How large can the ML models be and still run within the 400-800ms capture budget (LLP 0018)? This constrains model architecture choices. Profiling on target hardware needed before committing to a model.

3. **NPU vs. GPU for ML inference.** Hexagon DSP (Nothing Phone) and Tensor TPU (Pixel) are designed for ML. GPU compute shaders are more flexible. Which is better for each stage? Probably a mix — some stages on NPU, some on GPU. Needs benchmarking.

4. **Transfer learning ethics.** Training on paired data where the reference is "what iPhone produces" is legitimate (we're learning an aesthetic, not copying code), but it could be perceived as "copying Apple." The framing matters: "we trained our models on high-quality reference photos" is better than "we trained our models to produce iPhone-quality output." And ultimately the pipeline should evolve to produce Exposé's own distinctive look, not a permanent iPhone imitation.

5. **Quality regression testing.** How do we prevent an ML model update from regressing quality on specific scenes? Automated benchmark suite helps, but subjective quality (does this skin tone look right?) needs human review. Camera quality reviews should be part of the OTA release process.

6. **Portrait mode quality gate enforcement.** The principle "don't ship bad portrait mode" needs a concrete gate. Who decides? A/B testing with users? Side-by-side judging panel? Automated edge quality metrics? Probably all three.

7. **Color science as a design decision.** The aesthetic of Exposé photos (warm/cool, saturated/natural, contrasty/flat) is a design decision, not an engineering decision. Who makes this call? Nico? Charlie? A panel? This needs to be decided and then consistently applied across the ML training pipeline.

8. **Night mode UX.** How does the user know night mode is active? Automatic detection + indicator? Manual toggle? iOS auto-detects low light and shows a night mode icon; the user can adjust exposure time. This is a good model. But the detection threshold and the UI deserve their own design pass.

9. **RAW + computational photography.** Apple's ProRAW includes computational photography data in the RAW file. Should Exposé do the same? This would mean the RAW file includes the multi-frame merge output (not just one frame), which gives editors a much better starting point. Engineering cost is moderate; value for photography enthusiasts is high.

10. **Camera as a competitive identity.** If Exposé's camera is genuinely good by v3, it becomes part of the platform's identity. "The open-source camera that keeps getting better" is a compelling narrative. Should we invest in telling this story — camera-focused marketing, sample galleries, photographer partnerships — as part of the platform identity?

## References

- LLP 0018: Camera Pipeline Architecture (the pipeline architecture this RFC complements)
- LLP 0025: AI Model Runtime (on-device ML for camera processing)
- LLP 0036: Built-in Apps (camera app planning)
- LLP 0042: Media Framework (video codec support)
- LLP 0043: Video Recording Pipeline
- LLP 0063: Adaptive Driver Architecture (high-performance mode during capture)
- LLP 0068: OTA System Updates (camera quality ships as Tier 2 component updates)
- LLP 0078: Photos and Media Library (where camera output lands)
- Hasinoff et al., "Burst photography for high dynamic range and low-light imaging on mobile cameras" (HDR+), 2016: https://hdrplusdata.org/
- Liba et al., "Handheld Mobile Photography in Very Low Light" (Night Sight), 2019
- Wronski et al., "Handheld Multi-Frame Super-Resolution" (Super Res Zoom), 2019
- NAFNet (denoising): https://github.com/megvii-research/NAFNet
- MiDaS (depth estimation): https://github.com/isl-org/MiDaS
- Depth Anything: https://github.com/LiheYoung/Depth-Anything
- SAM (Segment Anything): https://github.com/facebookresearch/segment-anything
- Real-ESRGAN (super-resolution): https://github.com/xinntao/Real-ESRGAN
