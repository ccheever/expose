# LLP 0043: Video Recording Pipeline

**Type:** Research
**Status:** Draft
**Systems:** Camera, Media, Compositor, Hardware
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0018, LLP 0042, LLP 0026, LLP 0027

## Summary

LLP 0018 designed the still photo capture pipeline but explicitly deferred video recording: "Video capture has its own set of challenges (real-time encoding, stabilization, audio sync) that deserve separate analysis." This document provides that analysis.

Video recording is harder than photo capture because everything happens in real time under hard deadlines. A still photo pipeline can take 600ms to process a frame in the background. A video pipeline must encode every frame within its frame-time budget (16.6ms at 60fps) or drop frames that the user will notice. It must simultaneously maintain a smooth viewfinder, record audio in sync, apply stabilization, and not overheat the phone.

## The four hard problems

### 1. Real-time encoding

#### The constraint

At 4K30, the encoder must process ~124 million pixels per second. At 4K60, that doubles. Each frame must be encoded before the next one arrives.

#### Hardware encode is mandatory

Software encoding (x264, x265, libvpx) at 4K resolution uses 100% of multiple CPU cores and drains the battery in under an hour. Every modern phone uses the SoC's dedicated hardware video encoder. This is a fixed-function block that takes raw YUV frames and outputs a compressed bitstream (H.264, H.265, etc.) at a fraction of the power cost.

**Tensor G5 (Pixel 10 Pro XL):** Custom video encoder. Supports H.264, H.265, VP9 encode. Hardware AV1 encode status is uncertain — Google may have added it for Tensor G5 but it's not confirmed.

**Snapdragon 7 Gen 4 (Nothing Phone 4a Pro):** Qualcomm Venus video encoder. Supports H.264, H.265 encode. VP9 and AV1 encode in hardware is unlikely on this tier of SoC.

#### Codec choice for recording

| Resolution | Codec | Rationale |
|-----------|-------|-----------|
| 1080p30 | H.264 | Universal compatibility. Every device, every editor, every social platform accepts H.264. |
| 1080p60 | H.265 | Better compression at high framerate. File sizes stay manageable. |
| 4K30 | H.265 | H.264 at 4K produces enormous files. H.265 halves the bitrate for equivalent quality. |
| 4K60 | H.265 | Only viable option given hardware encode support and file size. |

**Default recording codec: H.265.** It's well-supported, both target SoCs have hardware encode, and the compression advantage over H.264 at high resolutions is significant. Offer H.264 as a compatibility option in settings for users who need maximum editor/platform compatibility.

**Patent licensing note:** H.265 has a complex patent landscape (MPEG-LA pool, HEVC Advance pool, individual licensors). Shipping a device that encodes H.265 content may require license payments. The per-device cost varies by agreement but should be evaluated early — see LLP 0042 open question 6. AV1 is royalty-free, which is another reason to prioritize AV1 hardware encode when available.

**AV1 recording (future):** When hardware AV1 encode is available, it should become the default. AV1 offers another ~30% bitrate savings over H.265, is royalty-free, and is increasingly supported by platforms. For now, consider offering background AV1 re-encoding of H.265 recordings as an opt-in space-saving feature (encode while charging, similar to HEIF photo re-compression).

#### Bitrate targets

| Mode | Resolution/FPS | Target bitrate | ~1 min file size |
|------|---------------|----------------|-----------------|
| Standard | 1080p30 H.265 | 10 Mbps | ~75 MB |
| High | 1080p60 H.265 | 18 Mbps | ~135 MB |
| 4K | 4K30 H.265 | 30 Mbps | ~225 MB |
| 4K High | 4K60 H.265 | 50 Mbps | ~375 MB |
| Cinematic (stretch) | 4K24 H.265 + HDR10/HLG | 40 Mbps | ~300 MB |

These are in line with what iPhone and Pixel produce. The hardware encoder handles rate control — we configure the target bitrate and the encoder maintains it.

#### Container format

**MP4 (fragmented).** Use fragmented MP4 (fMP4) rather than traditional MP4. In traditional MP4, the moov atom (file index) is written at the end of the file. If recording is interrupted (crash, power loss, storage full), the file is unrecoverable. Fragmented MP4 writes self-contained fragments throughout the file. If recording is interrupted, you lose only the last fragment (typically < 1 second), not the entire recording.

Both iOS and modern Android use fragmented MP4 for recording. It's the correct choice.

### Real-time ISP processing during recording

LLP 0018 covers computational photography for still photos in detail (HDR+ multi-frame merge, tone mapping, ML denoising). During video recording, the ISP also performs real-time per-frame processing, but under much tighter time constraints — every frame must be processed within 16.6ms at 60fps, so the heavy multi-frame techniques used for stills are unavailable.

**What the ISP does per-frame during recording:**

- **3A (auto-exposure, auto-focus, auto-white-balance).** Continuously adjusts sensor parameters. Critical requirement: 3A transitions must be temporally smooth. A sudden exposure jump between frames produces a visible flash; a sudden white balance shift produces a color pop. The ISP must apply 3A changes gradually, ramping over 5-10 frames minimum.
- **Tone mapping.** Applies the same "color science" tone curve used for stills (LLP 0018), but as a real-time LUT or shader pass. This is what gives the video its look — warm, contrasty, flattering skin tones.
- **Noise reduction.** Temporal noise reduction (averaging the current frame with the previous frame, weighted by motion) is effective and cheap. Spatial noise reduction (within a single frame) is also applied but must be light — aggressive spatial NR produces the "waxy" look that makes phone video look processed.
- **Sharpening.** Light edge sharpening to counteract the softness introduced by noise reduction and the sensor's anti-aliasing filter.

All of this runs in the ISP's fixed-function pipeline or as firmware on the ISP's dedicated processor. It does not consume CPU or GPU resources. The output is a processed YUV frame in a DMA-BUF, ready for EIS and encoding.

**HDR video (stretch goal).** HDR video capture (HDR10 or HLG) requires the ISP to output wider dynamic range than standard SDR. This typically means: capture at higher bit depth (10-bit vs 8-bit), apply an HDR tone curve (PQ or HLG transfer function), and embed HDR metadata in the encoded stream. Both target SoCs' ISPs support 10-bit output. HDR video recording is deferred to Phase 3 but the ISP pipeline should be designed to support it.

### 2. Electronic image stabilization (EIS)

#### Why stabilization is hard for video

OIS (Optical Image Stabilization) compensates for hand shake by physically moving the lens element or sensor. It helps but has limits — it can correct small, high-frequency vibrations but not larger movements like walking. Every phone that ships good video also uses EIS.

EIS works by:

1. **Estimating camera motion** from gyroscope data and/or frame-to-frame optical flow analysis
2. **Applying a compensating crop and transform** to each frame, so the output video appears stable even though the camera was moving

The fundamental tradeoff: EIS requires cropping the frame (typically 10-20% of each dimension) to have room for stabilization correction. More aggressive stabilization = more crop = narrower field of view.

#### Gyroscope-based EIS (primary path)

The gyroscope provides high-frequency (typically 200-1000Hz), low-latency rotation data. This is the primary signal for EIS.

**Pipeline:**

```
Gyroscope (200-1000Hz)
    │
    ▼
Motion integration
(rotation quaternions per frame interval)
    │
    ▼
Stabilization filter
(low-pass or predictive filter to determine
 desired "stable" orientation)
    │
    ▼
Per-frame homography/affine transform
(maps each input frame to the stabilized output)
    │
    ▼
GPU warp + crop
(applies the transform as a shader pass
 on the raw frame before encoding)
```

**Key design decisions:**

- **Filter type.** A simple low-pass filter makes the video stable but feels "floaty" — the camera drifts rather than tracking the subject. Better: use a filter that distinguishes intentional panning (low-frequency, sustained rotation) from hand shake (high-frequency, random). Google's approach: a filter that passes through intentional motion but suppresses shake. Apple's approach is similar but adds look-ahead (they buffer a small number of frames and can apply forward-backward filtering for smoother results).

- **Rolling shutter correction.** CMOS sensors read out rows sequentially, not all at once. This causes "jelly" distortion when the camera moves during readout. The gyro data can correct this — because the gyro samples faster than the frame readout, we know the rotation at each scanline and can apply per-row correction. This is a significant quality improvement and should be implemented from the start.

- **Gyro-to-frame time alignment.** The gyro timestamps and frame timestamps must be precisely aligned. If they're off by even a few milliseconds, the stabilization will wobble. Both target SoCs provide synchronized timestamps between the camera and IMU. Getting this synchronization right is critical.

- **EIS lookahead and viewfinder latency.** Apple buffers a small number of frames (~2-3) to apply forward-backward filtering, which produces smoother stabilization but adds latency: 3 frames at 30fps = 100ms between the real world and the viewfinder. Users notice this — the viewfinder feels sluggish, especially during fast pans. The Pixel uses ~2 frames of lookahead as a compromise. For Expose, start with zero lookahead (causal filter only, no added latency) and evaluate 1-2 frames of lookahead in Phase 2 once we can A/B test the quality-vs-responsiveness tradeoff on real hardware. The viewfinder must feel responsive even if stabilization quality is slightly lower.

#### OIS + EIS interaction

Both target devices have OIS (Optical Image Stabilization) on their main rear cameras. OIS and EIS must work together, not fight each other.

**The problem:** The gyroscope measures the full camera motion (phone shake + intentional movement). But OIS has already physically compensated for some of that motion by shifting the lens or sensor. If EIS applies the full gyro-derived correction on top of OIS-corrected frames, it will over-correct — the output will drift or oscillate.

**Options:**

1. **OIS metadata subtraction.** Some ISPs report the OIS correction applied per-frame (the lens shift vector or sensor shift). Subtract this from the gyro-derived correction before applying EIS. This is the cleanest approach but requires the ISP to expose OIS metadata, which is device-specific.

2. **Reduced EIS gain.** Run the EIS filter at lower gain, assuming OIS handles the high-frequency component (fast vibrations) and EIS only needs to handle low-frequency motion (walking sway, slow hand drift). Simpler but less precise.

3. **Optical flow residual measurement.** Use sparse optical flow to measure the _actual_ residual motion in the OIS-corrected frames, rather than relying on the gyro signal that was measured before OIS correction. More robust but adds computational cost.

**Recommendation:** Start with option 1 (OIS metadata subtraction) on whichever target device exposes it. Fall back to option 2 on devices where OIS metadata isn't available. The Pixel's camera HAL likely exposes OIS shift data (Google uses it for their own EIS); the Nothing Phone's Qualcomm HAL may or may not. Verify during hardware bringup.

**Front camera note:** The front camera on both target devices likely lacks OIS, so EIS runs alone there — no interaction concern. However, front camera EIS should account for different stabilization goals: for selfie video, keep the face centered and stable rather than stabilizing the background. This may mean using face detection to anchor the stabilization reference point.

#### Optical flow EIS (supplementary)

For translation (lateral movement, not just rotation), gyroscope data alone is insufficient — gyroscopes measure rotation, not translation. Optical flow analysis (tracking feature points between frames) can estimate translational motion.

This is computationally expensive (analyzing every frame for feature points). Modern approaches use the GPU or a DSP:

- **Feature tracking (sparse optical flow):** Track a set of feature points (corners, edges) across frames. Compute the average translation. Fast but can be fooled by moving subjects.
- **Dense optical flow:** Estimate motion for every pixel. More accurate but much more expensive.

**Recommendation:** Use gyroscope-based EIS as the primary stabilization (rotation + rolling shutter). Add sparse optical flow for translational correction as a Phase 2 enhancement. Dense optical flow is too expensive for real-time on current mobile hardware.

#### Cinematic stabilization mode (stretch goal)

Apple's "Cinematic Stabilization" and Google's "Locked" mode use a larger crop (up to 40%) and more aggressive filtering to produce gimbal-like smoothness. This is a premium feature that's achievable with the same pipeline — just crank up the crop factor and use a more aggressive low-pass filter.

### 3. Audio-video sync

#### The problem

Audio and video are captured by different hardware (microphone vs. camera sensor), processed by different pipelines (audio codec vs. video encoder), and must be played back in perfect sync. A desync of even 40-50ms is perceptible (lips don't match speech).

#### Synchronization approach

**Common clock source.** Both the audio capture pipeline (PipeWire via LLP 0026) and the video capture pipeline (camera + encoder) must timestamp their samples against the same monotonic clock.

Use **`CLOCK_MONOTONIC`**. The device won't enter suspend during active recording (the camera holds a wakelock), so `CLOCK_BOOTTIME`'s suspend-inclusive behavior is unnecessary and would add complexity. Both V4L2 (camera/encoder) and PipeWire (audio) support `CLOCK_MONOTONIC` timestamps. Configure both subsystems to use it explicitly — don't rely on defaults, which may differ.

**Pipeline:**

```
Camera sensor                    Microphone
    │                                │
    ▼                                ▼
Frame buffer                    PCM samples
(timestamp: T_video)            (timestamp: T_audio)
    │                                │
    ▼                                ▼
EIS + processing                 Audio processing
    │                           (noise reduction, AGC)
    ▼                                │
Hardware encoder                     ▼
    │                            Audio encoder (AAC/Opus)
    ▼                                │
    └────────────┬───────────────────┘
                 ▼
            Muxer (fMP4)
        (interleaves A/V by PTS)
```

**The muxer aligns audio and video by their presentation timestamps (PTS).** Each encoded video frame carries its PTS. Each audio packet carries its PTS. The muxer writes them interleaved in timestamp order into the MP4 container. The player uses these PTS values to present audio and video in sync.

**Drift correction.** Over long recordings (10+ minutes), clock drift between the audio and video hardware can accumulate. The muxer should monitor the A/V timestamp difference and apply micro-corrections (duplicate or drop a single audio sample, or adjust PTS slightly) to prevent drift from becoming perceptible. This should be imperceptible — we're talking about corrections of < 1ms over minutes.

**Audio capture and codec:**

- **Sample rate:** 48 kHz (the standard for video production; matches LLP 0026's default PipeWire rate).
- **Bit depth:** 16-bit PCM capture. 24-bit is overkill for phone microphones — their noise floor is well above the 16-bit quantization floor.
- **Codec:** AAC-LC at 256 kbps stereo. Universal compatibility, good quality, hardware-accelerated on both SoCs.
- **Stereo recording** using the device's multiple microphones. Both target devices have at least 3 microphones. The stereo configuration should follow the active camera: rear-camera recording uses the bottom + top microphones for spatial separation; front-camera recording uses the top microphone(s) for voice-optimized capture.
- **Wind noise reduction.** Detect wind noise by comparing signals across microphones (wind is uncorrelated across microphones; sound is correlated). Apply adaptive filtering to reduce wind noise when detected. This is important for outdoor recording quality.
- **Automatic gain control (AGC).** PipeWire provides AGC via its `recording` audio session type (LLP 0026). The AGC should prevent clipping on loud sounds while keeping quiet sounds audible, with smooth gain transitions to avoid pumping artifacts.
- **Opus** as an option for recordings intended for sharing (smaller files, better quality at low bitrates). Not all players/platforms support Opus in MP4 yet, so AAC should remain the default.

### 4. Thermal management

Video recording is the most thermally demanding sustained workload on a phone. The camera sensor, ISP, hardware encoder, GPU (for EIS), and storage controller are all active simultaneously.

#### What happens without thermal management

The SoC heats up. After 3-5 minutes of 4K60 recording, the device hits its thermal limit. Without intervention:

- Frame drops (encoder can't keep up as it's thermally throttled)
- Visible quality degradation (encoder reduces quality to maintain framerate)
- Recording stops entirely (emergency thermal shutdown)

Users notice all of these. "My phone overheats and stops recording" is a common Android complaint.

#### Strategy

**Proactive quality stepping.** Monitor thermal state from the start of recording and proactively step down before the user notices:

1. **Normal:** Full quality. All features active.
2. **Warm:** Disable non-essential processing (scene detection, AI features). Reduce decode-ahead.
3. **Hot:** Step down resolution or framerate (4K60 -> 4K30 -> 1080p60). Notify the user: "Switched to 1080p to keep recording."
4. **Critical:** Stop recording cleanly (finalize the MP4) before emergency thermal shutdown.

The key insight: it's better to step down quality and keep recording than to maintain quality and abruptly stop. A 1080p video is infinitely more valuable than a truncated 4K video.

**Recording duration estimates.** Before recording starts, estimate the maximum recording duration at each quality level based on current thermal state and ambient temperature. Show this in the UI: "~12 min at 4K60, ~25 min at 4K30."

**Background cooldown.** After a long recording session, the media service should deprioritize non-essential hardware use for 30-60 seconds to let the device cool. This prevents the situation where the user stops recording and immediately can't take a photo because the camera HAL is thermally throttled.

## Video modes

The camera app should support these recording modes:

### Standard video

The default mode. Shoots at the user's configured resolution and framerate (default: 1080p30 or 4K30, user preference).

- EIS always on
- Audio recording always on
- Tap to focus/expose during recording

### Slow motion

High framerate capture for slow motion playback.

- **120fps at 1080p:** Both target SoCs support this. 4x slow motion.
- **240fps at 720p-1080p:** May be available depending on sensor and ISP capabilities. 8x slow motion.

High-framerate capture puts extreme pressure on the hardware encoder and storage write speed. **Hardware validation required:** confirm that both target SoCs' hardware encoders support 120fps input at 1080p. If an encoder can't sustain 120fps in real time, the fallback is to buffer frames in a DMA-BUF ring and encode in near-real-time (the recording becomes available a few seconds after capture stops, similar to how LLP 0018's ZSL buffer works for stills). The storage write path must also sustain the higher bitrate — 120fps at 1080p H.265 is roughly 30-40 Mbps.

**Playback:** Slow motion video is recorded at the high framerate and played back at 30fps (or variable — fast then slow then fast, like iOS). The speed ramp metadata is stored in the MP4 container.

### Time-lapse

Low framerate capture for accelerated playback.

- Capture one frame every 1-10 seconds (user configurable)
- Encode as a standard 30fps video
- 30 minutes of real time = ~10 seconds of video at 1 frame/2 seconds

This is straightforward — the camera captures individual frames at intervals, and they're encoded as a normal video. EIS should still be applied (with a very aggressive filter, since the camera may move between frames).

### Cinematic mode / rack focus (stretch)

Simulated depth-of-field in video with the ability to change focus subject during recording.

- Requires real-time depth estimation (ML model or dual-camera depth)
- Applies bokeh blur to the background in real-time
- Focus can be changed by tapping during recording
- Focus transitions animate smoothly (rack focus effect)

Apple's Cinematic Mode runs a real-time depth estimation model on the Neural Engine. This is achievable on our target hardware (Tensor TPU / Hexagon DSP) but is a significant ML + GPU workload on top of already-demanding video recording.

**Recommendation:** Defer to Phase 3 or later. It's a differentiating feature but complex, and the base video recording needs to be solid first.

## Integration with LLP 0018 (camera pipeline)

Video recording shares most of the camera pipeline with still photo capture:

**Shared:**
- Camera readiness service (pre-warming, sensor management)
- ISP configuration and 3A (auto-exposure, auto-focus, auto-white-balance)
- DMA-BUF buffer management
- Viewfinder path (ISP -> compositor, zero-copy)

**Different:**
- Still capture uses the ZSL ring buffer and triggers computational photography. Video recording sends frames continuously to the hardware encoder.
- Still capture can take 600ms to process. Video must process each frame in <16ms (at 60fps).
- Video adds EIS, audio sync, and continuous encoding.

**Simultaneous photo + video.** The user should be able to tap the shutter button during video recording to capture a still photo. This requires:
- Grabbing a full-resolution frame from the ISP during recording (the ISP can output to multiple targets simultaneously)
- Running the still photo pipeline (ZSL selection, computational photography) in parallel with ongoing video encoding
- Not disrupting the video recording (no frame drops, no audio gap)

Both iOS and Android support this. The ISP's ability to output to multiple sinks simultaneously makes it possible, but it requires careful buffer management.

## Integration with LLP 0042 (media framework)

The video recording pipeline uses the media framework's hardware encoder access:

- The media service allocates encoder resources for the recording session
- DMA-BUF frames flow from the EIS stage to the hardware encoder via the media service's buffer pool
- The media service handles encoder configuration (bitrate, profile, level)
- If video calling (LLP 0027) is active simultaneously, the media service arbitrates encoder access (one encode session for recording, one for WebRTC)

## Viewfinder during recording

The viewfinder must stay smooth during recording. This means the compositor receives two streams simultaneously:

1. **Preview frames** from the ISP (for the viewfinder display, via the camera layer)
2. **Recording frames** from the ISP (for the encoder)

These can be the same physical frames (the ISP writes to a DMA-BUF, the compositor reads it for display, and the EIS + encoder pipeline reads it for recording) or different streams (the ISP outputs a lower-resolution preview stream and a full-resolution recording stream simultaneously).

**Recommendation:** Use a single full-resolution stream from the ISP. The compositor samples it for display (applying any necessary downscale as part of composition). The EIS + encoder pipeline processes the same frames. This avoids running the ISP in dual-stream mode, which can reduce quality or increase power on some sensors.

The viewfinder should show exactly what's being recorded — including EIS crop and any filters. What you see is what you get.

## Target benchmarks

| Metric | Android (typical) | iOS | Expose target |
|--------|-------------------|-----|---------------|
| Recording start latency | 300-500ms | < 200ms | < 200ms |
| Frame drops at 4K30 | Occasional | Rare | Zero (step down quality instead) |
| A/V sync drift (10 min) | < 30ms | < 10ms | < 15ms |
| Max 4K60 recording (thermal) | 5-10 min | 10-15 min | 8+ min (step down gracefully) |
| Simultaneous photo during video | Supported (with hiccup) | Seamless | Seamless |
| EIS quality (shake test) | Good (Pixel), mediocre (others) | Very good | Good at launch, very good Phase 2 |

## Implementation phases

**Phase 1 — Basic recording (launch):**
- H.265 encoding via hardware encoder at 1080p30, 1080p60, 4K30
- Gyroscope-based EIS (rotation + rolling shutter correction)
- AAC stereo audio, synchronized via PTS
- Fragmented MP4 container
- Basic thermal management (step down + clean stop)
- Viewfinder shows recording state (red dot, timer)

**Phase 2 — Quality and modes:**
- 4K60 recording
- Slow motion (120fps at 1080p)
- Time-lapse mode
- Optical flow supplementary EIS
- Simultaneous photo capture during recording
- Advanced thermal management with duration estimates

**Phase 3 — Differentiation:**
- Cinematic mode (real-time depth + bokeh in video)
- Cinematic stabilization (aggressive crop, gimbal-like)
- Background AV1 re-encoding (space saving)
- Video HDR (HDR10/HLG recording + display)
- Action mode (ultra-wide + aggressive EIS for extreme motion)

## Open questions

1. **EIS crop factor.** How much of the frame do we reserve for stabilization? More crop = better stabilization but narrower field of view. iOS uses ~10-15% per axis for standard mode, ~30% for cinematic stabilization. We should test on both target devices with real hand-shake data.

2. **H.264 vs. H.265 default.** H.265 is better technically but some users need H.264 for compatibility (editing software, sharing to platforms that re-encode H.265). Should we default to H.265 and offer H.264, or vice versa? iOS defaults to H.265 (HEVC) with an H.264 "Most Compatible" option. Patent licensing costs (see above) are a factor.

3. **OIS metadata availability.** Do both target devices' camera HALs expose per-frame OIS shift data? This determines our OIS + EIS integration strategy (see OIS + EIS interaction section above). Verify during hardware bringup. If OIS metadata is unavailable on one device, we need a graceful fallback (reduced EIS gain or optical-flow-based residual measurement).

4. **Video filters/effects in real-time.** Should the camera app support applying color filters during recording? This adds a GPU pass to an already-busy pipeline. If so, the filter should be baked into the encoded video (not a separate metadata track), since users expect the recording to look like what they saw.

5. **Slow motion encoder throughput.** Can both target SoCs' hardware encoders sustain 120fps at 1080p? If not, the DMA-BUF ring buffer fallback works but adds post-recording processing time that needs to be communicated in the UI. Validate on hardware.

6. **3A temporal smoothing parameters.** How aggressively should auto-exposure and auto-white-balance ramp during recording? Faster adaptation tracks changing lighting conditions but risks visible flicker. Slower adaptation is smoother but lags behind rapid changes (e.g., panning from indoors to a window). This needs empirical tuning per-device.

7. **Front camera stabilization anchor.** For selfie video, should EIS anchor to the face (keep it centered despite camera motion) or to the background (keep the scene stable, face may shift)? Face-anchored feels more natural for talking-head video. Background-anchored is better for showing the scene behind you. Could be adaptive based on face detection confidence.
