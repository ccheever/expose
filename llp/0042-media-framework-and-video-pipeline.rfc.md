# LLP 0042: Media Framework and Video Pipeline

**Type:** RFC
**Status:** Draft
**Systems:** Media, Compositor, Hardware, SDK, Security
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0003, LLP 0007, LLP 0018, LLP 0026, LLP 0027

## Summary

Expose needs a system media framework — the layer between apps that want to play or encode video and the hardware that actually does it. This covers hardware codec access, zero-copy video surfaces in the compositor, codec support decisions, and DRM (Widevine) integration for streaming services. This is the video equivalent of LLP 0026 (audio system).

Without this, the browser can't play YouTube smoothly, Netflix won't play above 480p, and every app that touches video has to reinvent the wheel.

## Motivation

Video is the dominant media type on phones. YouTube, TikTok, Instagram Reels, Netflix, video messages — users spend hours per day watching video. The quality of video playback directly affects the perceived quality of the entire OS.

On Android, this stack is mature but convoluted: MediaCodec provides codec access, SurfaceTexture/Surface handles video surfaces, and MediaDrm/Widevine handles DRM. On iOS, AVFoundation and VideoToolbox provide a cleaner but more opaque API. Both work because they've had 15 years of iteration.

Expose is starting from a Linux base, which means:

- **V4L2** (Video4Linux2) provides the kernel interface to hardware codecs
- **VA-API** or **V4L2 stateless** provides the userspace decode/encode API
- **GStreamer** is the most mature Linux media framework (pipelines of elements)
- **DMA-BUF** is the kernel mechanism for zero-copy buffer sharing between hardware blocks

We need to turn these Linux primitives into something that feels as seamless as AVFoundation to app developers, while keeping the zero-copy performance that makes hardware decode worthwhile.

**V4L2 stateful vs. stateless decode.** V4L2 exposes two decoder models. **Stateful** decoders manage reference frames and the decoded picture buffer (DPB) internally in firmware — the media service feeds in compressed packets and gets back decoded frames. **Stateless** decoders push DPB management into userspace, giving more control but requiring the media service to track reference frames, handle reordering, and manage more buffers. Both target SoCs support both modes. We use **stateful decode** for the media service: it's simpler, the firmware is well-tested (it's what Android uses), and the media service doesn't need the extra control that stateless provides. Stateless may be worth revisiting later for advanced use cases (frame-accurate seeking, custom reference frame management for video editing) but for playback it adds complexity without clear benefit.

## Design

### Architecture overview

```
┌─────────────────────────────────────────────────────┐
│                    App Layer                         │
│   expo-video  /  Chromium  /  Camera  /  Apps       │
└──────────────────────┬──────────────────────────────┘
                       │ Expose Media API
┌──────────────────────▼──────────────────────────────┐
│              Expose Media Service                    │
│  ┌─────────────┐ ┌──────────┐ ┌──────────────────┐  │
│  │ Codec       │ │ Pipeline │ │ DRM / License    │  │
│  │ Registry    │ │ Manager  │ │ Manager          │  │
│  └──────┬──────┘ └────┬─────┘ └────────┬─────────┘  │
│         │             │                │             │
│  ┌──────▼─────────────▼────────────────▼──────────┐  │
│  │         Buffer Pool (DMA-BUF)                  │  │
│  │  Zero-copy allocation, sharing, and lifecycle  │  │
│  └──────────────────────┬─────────────────────────┘  │
└─────────────────────────┼───────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────┐
│                 Hardware Layer                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────┐   │
│  │ Video    │  │ Video    │  │ Display          │   │
│  │ Decoder  │  │ Encoder  │  │ Controller       │   │
│  │ (V4L2)  │  │ (V4L2)  │  │ (DRM/KMS)       │   │
│  └──────────┘  └──────────┘  └──────────────────┘   │
└─────────────────────────────────────────────────────┘
```

### Expose Media Service

A system daemon that owns the media hardware and provides a brokered API to apps. Similar in philosophy to how LLP 0026's audio service owns PipeWire and audio policy.

**Why a service, not direct hardware access?**

- **Resource arbitration.** Two apps can't both use the hardware decoder at full capacity simultaneously. The service manages who gets what.
- **Security.** Apps don't get direct V4L2 device access. The service validates requests and manages DMA-BUF lifetimes.
- **Policy.** The service can prioritize foreground video over background, throttle decode rate for power management, and enforce DRM requirements.
- **Consistency.** One place to handle codec quirks, firmware bugs, and device-specific workarounds.

### Codec support

#### Hardware codecs (both target devices)

| Codec | Decode | Encode | Notes |
|-------|--------|--------|-------|
| **H.264 / AVC** | Yes | Yes | Universal. Every video on the internet works. |
| **H.265 / HEVC** | Yes | Yes | Apple ecosystem, some streaming services. Hardware decode is royalty-free; however, shipping a device that _encodes_ H.265 (for video recording — see LLP 0043) may require MPEG-LA and/or HEVC Advance patent license payments. These costs should be evaluated alongside the AV1 timeline. |
| **VP9** | Yes | No* | YouTube's primary codec. Hardware decode is critical. |
| **AV1** | Yes | No* | The future. YouTube, Netflix, and most new content. Tensor G5 has hardware AV1 decode. Snapdragon 7 Gen 4 has hardware AV1 decode. |

*VP9 and AV1 hardware encode is limited on current mobile SoCs. Software encode is available but power-hungry. Hardware encode support is improving generation over generation.

#### Software fallback codecs

For formats without hardware support, provide software decode via bundled libraries:

| Codec | Library | Use case |
|-------|---------|----------|
| VP8 | libvpx | Legacy WebRTC, older web video |
| Theora | libtheora | Rare, but some open web content |
| AV1 (software) | dav1d | Fallback if hardware AV1 decode is unavailable or busy |

#### Audio codecs (for completeness — handled by LLP 0026's audio path)

AAC, Opus, Vorbis, FLAC, MP3, AC-3/E-AC-3 (Dolby, for streaming). The media framework demuxes the container and routes audio to PipeWire via the audio session system.

#### Container formats

| Format | Extension | Notes |
|--------|-----------|-------|
| MP4 / MOV | .mp4, .mov, .m4v | The dominant container. H.264/H.265/AV1 video + AAC audio. |
| WebM | .webm | VP8/VP9/AV1 video + Vorbis/Opus audio. Web-native. |
| MKV | .mkv | Flexible container. Common for downloaded/sideloaded content. |
| MPEG-TS | .ts | Streaming segments (HLS, some DASH). |
| fragmented MP4 | .mp4 | DASH and modern HLS streaming. |

**Demuxer:** Use **FFmpeg's libavformat** for demuxing. It handles every container format that matters. We use it only for demux — not for decode (we prefer hardware decode) or anything else.

**Licensing note:** libavformat is LGPL 2.1+ when FFmpeg is built with the right configure flags (no GPL-only components). Dynamic linking against the LGPL library is fine for a proprietary OS. Ensure the build configuration excludes GPL-only codecs and filters, and that we provide the LGPL source and allow relinking per the license terms. This is standard practice for commercial Linux products.

### Zero-copy video surfaces

This is the critical performance piece. A decoded video frame should go from the hardware decoder to the screen without a single CPU-side copy.

#### The path

```
Hardware Decoder
    │
    │  writes directly to
    ▼
DMA-BUF (GPU-accessible memory)
    │
    │  imported as texture by
    ▼
Compositor (LLP 0007)
    │
    │  sampled during composition
    ▼
Display framebuffer (DRM/KMS scanout)
```

**How this works on Linux:**

1. The media service allocates a pool of DMA-BUFs for decoded frames (typically 4-8 buffers for a decode ring).
2. The hardware decoder (via V4L2 CAPTURE buffers) writes decoded YUV frames directly into these DMA-BUFs.
3. The compositor imports each DMA-BUF as a Vulkan external memory / EGL image and samples it as a texture layer during composition.
4. The compositor applies any necessary color space conversion (YUV -> RGB) as a shader pass during composition — this is cheap and avoids a separate conversion step.
5. After the compositor is done with a buffer (the frame has been scanned out), the buffer is returned to the decode pool.

**Zero copies.** The decoded pixel data never touches the CPU. The GPU reads it directly from the DMA-BUF during composition.

#### Video layer in the compositor

The compositor (LLP 0007) needs a **video layer** type, analogous to the camera layer described in LLP 0018:

- Sources from a DMA-BUF ring provided by the media service
- Applies color space conversion (BT.601/BT.709/BT.2020 YUV to sRGB/Display P3) as a composition shader
- Supports scaling, cropping, and transform (rotation) as part of the composition pass
- Handles frame timing (see below)
- Supports HDR metadata passthrough (HDR10, HLG) when the display supports it

**Frame timing and cadence.** Getting frame cadence right is critical — bad cadence causes visible judder, especially on 24fps cinematic content. The naive approach (3:2 pulldown at 60Hz — alternating 2-frame and 3-frame holds) produces uneven motion that users notice. The correct approach depends on the display:

- **VRR-capable displays (both target devices):** Set the display refresh rate to an exact multiple of the content framerate. 24fps -> 48Hz or 120Hz (5:5 hold). 30fps -> 60Hz or 120Hz (4:4 hold). 25fps -> 50Hz. This eliminates judder entirely. The media service communicates the video framerate to the compositor, which requests the appropriate display mode.
- **Fixed refresh displays (fallback):** At 120Hz, 24fps content gets a perfect 5:5 hold and 30fps gets a 4:4 hold. At 60Hz, 24fps requires 3:2 pulldown (imperfect but unavoidable).

The compositor's video layer must hold each frame for exactly the right number of display refreshes. Off-by-one-refresh errors are visible as stutter. The media service tags each decoded frame with its PTS; the compositor maps PTS to display vsync boundaries.

**Priority:** Video layers get similar priority treatment to camera layers. The compositor should not drop video frames to make room for UI animations. If something has to give during a heavy frame, it's the lower-priority UI layer, not the video.

#### Subtitles and overlay

Subtitles and video UI overlays (play/pause controls, seek bar) are rendered as separate compositor layers on top of the video layer. They are not burned into the video. This means:

- Subtitle rendering quality is independent of video resolution
- Overlays can animate at display refresh rate (120Hz) even when the video is 24fps
- The video layer's zero-copy path is not disrupted

### Seeking and scrub preview

Seeking is latency-sensitive — when the user drags the scrub bar, the preview must track their finger with minimal delay.

**Keyframe-based seeking.** Video codecs encode most frames as delta frames (P/B-frames) that depend on a previous keyframe (I-frame). Seeking to an arbitrary timestamp requires:

1. Find the nearest preceding keyframe in the container index
2. Flush the decoder's internal state (discard buffered reference frames)
3. Decode from the keyframe forward to the target frame
4. Present the target frame

Steps 1-4 take 50-200ms depending on keyframe interval and codec complexity. For smooth scrubbing, this is too slow — the user moves the scrub bar faster than we can decode.

**Scrub preview thumbnails.** For responsive scrubbing, pre-generate a strip of low-resolution thumbnails (one per ~1-2 seconds of video) when a video is first opened or during initial buffering. These can be decoded quickly (they're essentially a set of keyframe-only decodes at reduced resolution) and stored in a small memory cache. During scrubbing, show the thumbnail strip; when the user lifts their finger, perform the full-quality seek.

For adaptive streams, some DASH manifests include a dedicated thumbnail track (low-resolution I-frame-only stream). The media service should use this when available.

**Decoder flush cost.** Stateful decoders (our choice) need a full pipeline flush on seek — all internal reference frames are discarded. This is typically 20-50ms. The media service should initiate the flush immediately on seek rather than waiting for the current decode to complete.

### Picture-in-picture

When a video enters PiP (user navigates away from a video app during playback, or a video call's PiP window), the media decode pipeline continues unchanged — the same DMA-BUF ring, same decode rate, same audio path. Only the compositor layer changes: the video layer is repositioned and scaled to the PiP window dimensions. The compositor handles the scale as part of its normal composition pass (sampling the DMA-BUF texture at a smaller size). No re-encode or resolution change is needed.

The media service needs to know about the PiP transition for two reasons:
- **Adaptive streams:** If the PiP window is 320x180, there's no point decoding a 4K stream. The media service should switch to a lower-quality rendition to save power and decoder bandwidth.
- **Resource priority:** A PiP video is lower priority than a foreground video. If a new foreground video starts while PiP is active, the media service may need to limit the PiP stream's decode rate or quality.

### Adaptive streaming

Modern video delivery uses adaptive bitrate streaming — the player selects quality levels based on available bandwidth and device capability.

#### HLS (HTTP Live Streaming)

Apple's protocol. Used by Apple TV+, many other services, and increasingly the default for live streaming. The media framework must support:

- M3U8 manifest parsing
- MPEG-TS and fragmented MP4 segments
- Multiple quality renditions with seamless switching
- Live streaming (sliding window playlists)
- Low-latency HLS (LL-HLS) with partial segments

#### DASH (Dynamic Adaptive Streaming over HTTP)

The open standard. Used by YouTube, Netflix, and most non-Apple services.

- MPD manifest parsing
- fragmented MP4 segments (dominant) and WebM segments
- Multiple quality renditions
- Live streaming

#### Implementation approach

Don't build an adaptive streaming engine from scratch. The browser (Chromium) already has one. For native apps, provide an API that wraps a proven open-source implementation:

- **ExoPlayer's core** (from Android) — well-tested DASH and HLS implementation. It's Java/Kotlin, but the core logic could be ported or wrapped.
- **libdash + libhls** — lower-level C libraries.
- **GStreamer's adaptivedemux** — GStreamer's adaptive streaming elements.

Recommendation: for launch, lean on Chromium's media stack for browser-based video. For the native SDK API (`expo-video`), start with a direct pipeline (media service + hardware decode) for local files and simple URLs, and add adaptive streaming support in a fast follow.

### DRM and content protection

This is non-negotiable for a phone OS. Without Widevine L1 support, Netflix, Disney+, Hulu, HBO Max, Amazon Prime Video, and most other streaming services will either refuse to play or limit content to 480p SD.

#### Widevine levels

| Level | Security | Content quality | Requirement |
|-------|----------|----------------|-------------|
| **L1** | TEE-based key handling + secure video path | Up to 4K HDR | Hardware TEE, secure decode path |
| **L2** | TEE-based key handling, software video path | Up to 540p typically | Hardware TEE only |
| **L3** | Software only | 480p SD max | Nothing — any device |

**We need L1.** Without it, the device is not competitive. Users will immediately notice that Netflix looks terrible.

#### What L1 requires

1. **Trusted Execution Environment (TEE).** Both target SoCs have one:
   - Pixel 10 Pro XL: Titan M2 + ARM TrustZone (Trusty OS)
   - Nothing Phone (4a) Pro: Qualcomm TEE (QTEE / TrustZone)
   LLP 0012 covers TEE integration at the kernel level.

2. **Widevine Trusted Application (TA).** A signed application that runs inside the TEE and handles:
   - License key decryption and storage (keys never leave the TEE)
   - Content key provisioning
   - Communication with the Widevine license server

3. **Secure video path (SVP).** The decoded video frames for DRM content must flow through a path that the CPU/app never has direct access to:
   ```
   Encrypted stream
       │
       ▼
   TEE decrypts content keys
       │
       ▼
   Hardware decoder (secure mode) decodes frames
       │
       ▼
   Secure DMA-BUFs (marked as protected, not CPU-mappable)
       │
       ▼
   Compositor samples protected buffers
       │
       ▼
   Display controller (HDCP for external displays)
   ```
   The key property: at no point can user-space code read the decoded pixels. The DMA-BUFs are allocated in a protected memory region that only the hardware decoder, compositor GPU, and display controller can access.

4. **Widevine CDM (Content Decryption Module).** The userspace component that mediates between the app (or browser) and the TEE. On Android, this is `libwvdrmengine.so`. We need either:
   - License the Widevine CDM from Google (they provide it to OEMs)
   - Use the existing Android Widevine HAL through a compatibility shim

5. **HDCP for external display.** If the device outputs to an external screen (USB-C DisplayPort), HDCP 2.2+ is required for protected content. Both SoCs support this.

#### Widevine certification

Getting Widevine L1 certified requires working with Google:

- Apply for a Widevine license agreement
- Integrate the CDM and TEE components
- Pass Widevine's compliance and robustness tests
- Device-specific provisioning (each device gets a unique device certificate baked into the TEE at manufacturing time)

This is a process that takes months and has business dependencies (Google approval). **The Widevine license application should start immediately — in parallel with Phase 1 engineering, not after it ships.** The technical integration lands in Phase 2, but the business process (application, legal review, test plan) has long lead times and zero engineering dependency. If we wait until Phase 2 to start the business process, DRM won't ship until well after launch, leaving streaming services crippled at 480p for months.

#### PlayReady (Microsoft)

Some services (particularly in Europe) use Microsoft PlayReady in addition to or instead of Widevine. PlayReady also requires TEE integration. For launch, Widevine is sufficient — it covers all major US streaming services. PlayReady can be added later if needed for international markets.

#### DRM in the browser

Chromium already supports Widevine CDM via its Encrypted Media Extensions (EME) implementation. If we provide the Widevine CDM library and the TEE integration, browser-based streaming services should work with minimal additional effort. This is the fastest path to "Netflix works."

#### DRM in native apps

Native apps (via `expo-video`) need an API to:

1. Request a DRM session for a given license server URL
2. Pass encrypted media samples to the secure decode pipeline
3. Get back protected DMA-BUF handles for the compositor

The app never sees decrypted keys or decoded pixels. The API handles the license exchange, key management, and secure decode transparently.

### SDK API

Apps interact with the media framework through Expo SDK modules. The API should feel familiar to Expo/React Native developers.

#### expo-video (playback)

```typescript
import { VideoView, useVideoPlayer } from 'expo-video';

function VideoScreen() {
  const player = useVideoPlayer('https://example.com/video.mp4', player => {
    player.loop = true;
    player.playbackRate = 1.0;
  });

  return <VideoView player={player} style={{ flex: 1 }} />;
}
```

Under the hood:

1. `useVideoPlayer` creates a media pipeline via the media service: demux -> decode -> buffer pool
2. `VideoView` creates a compositor video layer that sources from the buffer pool
3. The video layer is zero-copy — decoded frames go directly to the compositor
4. Playback control (play/pause/seek) is handled via IPC to the media service

For DRM content:

```typescript
const player = useVideoPlayer({
  uri: 'https://example.com/protected/manifest.mpd',
  drm: {
    type: 'widevine',
    licenseServer: 'https://license.example.com/widevine',
    headers: { Authorization: 'Bearer ...' },
  },
});
```

The DRM configuration is declarative. The media service handles the license exchange and secure decode pipeline. The app code is nearly identical to non-DRM playback.

#### expo-media-codec (advanced, lower-level)

For apps that need direct codec access (video editors, custom camera apps, real-time video processing):

```typescript
import { MediaCodec, MediaFormat } from 'expo-media-codec';

// Create a decoder
const decoder = await MediaCodec.createDecoder({
  mimeType: 'video/avc',
  width: 1920,
  height: 1080,
});

// Feed encoded data
await decoder.queueInputBuffer(encodedFrame);

// Get decoded frames (as DMA-BUF-backed textures)
const output = await decoder.dequeueOutputBuffer();

// Use the decoded frame as a texture in a GL/Vulkan context
// or pass it to the compositor as a video layer
```

This is the equivalent of Android's MediaCodec API. It gives apps direct control over the encode/decode pipeline while still going through the media service for resource management.

### Power management

Video playback is one of the most common battery-draining activities. The media framework must be power-aware:

**Hardware decode is non-negotiable.** Software decode uses 5-10x more power than hardware decode for the same content. The media service should always prefer hardware decode and only fall back to software when hardware is unavailable or doesn't support the codec.

**Display refresh rate adaptation.** When playing 24fps or 30fps video full-screen, the display should drop to the nearest matching refresh rate (e.g., 48Hz or 60Hz) instead of running at 120Hz. This saves significant power. The media service communicates the video framerate to the compositor, which adjusts the display refresh rate. (LLP 0003 mentions variable refresh rate as a TODO.)

**Decode-ahead budget.** The decoder should decode only a few frames ahead of the presentation time (typically 2-4 frames). Decoding the entire video into memory wastes power and memory. The media service manages the decode-ahead buffer size.

**Thermal throttling.** If the device is thermally constrained, the media service can:
- Switch to a lower-resolution rendition (for adaptive streams)
- Reduce decode-ahead budget
- Signal the app to offer a lower quality option

### Performance targets

| Metric | Android (typical) | iOS | Expose target |
|--------|-------------------|-----|---------------|
| Video start latency (local file) | 100-300ms | 50-150ms | < 100ms |
| Video start latency (streaming, buffered) | 200-500ms | 100-300ms | < 200ms |
| Decode-to-display latency | 1-2 frames | 1 frame | 1 frame |
| 4K60 decode power (H.265) | ~200mW (estimate) | ~150mW (estimate) | < 200mW (hardware-dependent; validate on target SoCs) |
| Concurrent decode streams | 2-3 | 2-3 | 3 (see below) |
| Zero-copy path | Sometimes (depends on app) | Always (AVFoundation) | Always (enforced by media service) |

**Concurrent stream scenarios.** The most demanding realistic case is: PiP video call (one decode + one encode via LLP 0027) + foreground app playing video (one decode) + background music (audio only, no video decode). That's two simultaneous decode sessions and one encode session. Both target SoCs support this — their video blocks have multiple codec instances. The media service tracks active sessions and their resource usage. If a fourth decode request arrives and the hardware is at capacity, the service either queues it (with a timeout) or rejects it with an error the app can handle (e.g., "show a poster frame instead").

### Interaction with other systems

**Audio (LLP 0026).** The media framework demuxes audio from video containers and routes it to PipeWire via the audio session system. Video playback uses the `media` audio session type. Audio/video sync is maintained by the media service using presentation timestamps (PTS) — the decoder outputs frames tagged with PTS, and the compositor presents each frame at the correct time relative to the audio clock.

**Compositor (LLP 0007).** Video layers are first-class compositor layer types alongside app layers, camera layers, and system UI layers. The compositor handles video-specific concerns: YUV-to-RGB conversion, frame timing, HDR metadata.

**Camera (LLP 0018).** The camera pipeline and video pipeline share buffer management infrastructure (DMA-BUF pools) and codec access (the hardware encoder is used by both video recording and video calling). The media service arbitrates when both need the encoder simultaneously.

**Video calling (LLP 0027).** WebRTC's media pipeline has its own decode/encode path. For efficiency, the media service should provide WebRTC with direct access to hardware codecs rather than making WebRTC use software codecs. The `communication` audio session type (LLP 0026) handles the audio side.

**Browser (Chromium).** Chromium has its own media stack (media::Pipeline, gpu::VideoDecodeAccelerator). For zero-copy hardware decode in the browser, Chromium needs a backend that talks to our media service or directly to V4L2. On Linux, Chromium supports VA-API and V4L2 backends — we should use whichever integrates best with our buffer management. The EME/Widevine integration for DRM content in the browser is a separate path that needs the Widevine CDM library.

## Implementation phases

**Phase 1 — Basic playback (launch):**
- Media service daemon with V4L2 hardware decode for H.264, H.265, VP9, AV1
- DMA-BUF buffer pool with zero-copy path to compositor
- Video layer in compositor with YUV-to-RGB conversion
- Container demux via libavformat (MP4, WebM, MKV)
- `expo-video` SDK with basic playback API
- Chromium V4L2/VA-API backend for browser video
- Software fallback codecs (dav1d, libvpx)

**Phase 2 — Streaming and DRM:**
- Widevine L1 integration (TEE, CDM, secure video path)
- Adaptive streaming (HLS + DASH) in the native SDK
- DRM API in `expo-video`
- Browser EME/Widevine working for Netflix, etc.
- HDR passthrough (HDR10, HLG)

**Phase 3 — Polish and advanced:**
- Display refresh rate adaptation for video content
- Advanced power management (thermal throttling, decode budget)
- `expo-media-codec` low-level API
- Hardware encode API for apps (video editors, etc.)
- Concurrent multi-stream optimization (PiP + main video)
- PlayReady support (if needed for international markets)

## Open questions

1. **GStreamer vs. custom pipeline.** GStreamer provides a mature pipeline framework with plugins for every codec and container. A custom pipeline is lighter and gives us more control. GStreamer is battle-tested but large (many dependencies). Recommendation: start custom (the media service manages a simple demux -> decode -> buffer pipeline) and evaluate GStreamer if we need more complex pipeline topologies (transcoding, real-time filters).

2. **Chromium integration depth.** Do we modify Chromium to use our media service, or let Chromium talk to V4L2 directly? Using our media service gives unified resource management (the service knows about all active decode sessions and can arbitrate). Direct V4L2 avoids an IPC hop and Chromium's existing V4L2 backend is well-tested. A hybrid approach — Chromium talks to V4L2 directly but registers its sessions with the media service for accounting — may be the pragmatic middle ground.

3. **Widevine license timeline.** The business process (license application, legal review) should start immediately. The technical integration depends on TEE integration (LLP 0012). Both should be tracked on the critical path. Key question: does Google's Widevine team require an Android-based HAL, or can we provide a non-Android TEE integration? If they require Android HAL compatibility, this constrains our TEE interface.

4. **VP9/AV1 hardware encode availability.** Both target SoCs may lack hardware VP9/AV1 encode. For video recording (LLP 0043), this means H.264/H.265 for now, with software AV1 encode as an option for background re-encoding.

5. **HDR display support.** Both target devices have HDR-capable displays. Do we support HDR video playback at launch? It requires HDR metadata passthrough from the decoder through the compositor to the display controller. The main challenge is HDR-SDR compositing — when an HDR video layer is composited with SDR UI elements (play controls, subtitles, status bar), the compositor must tone-map the HDR content or render the SDR elements in HDR space. Android and iOS both handle this at the compositor level. This is non-trivial but well-understood.

6. **H.265 patent licensing.** HEVC has a complex patent landscape (MPEG-LA pool, HEVC Advance pool, individual licensors). Hardware _decode_ is typically covered by the SoC vendor's license. Hardware _encode_ (for video recording in LLP 0043) and software decode may require separate license agreements. The per-device costs should be evaluated against the timeline for AV1 hardware encode, which is royalty-free.
