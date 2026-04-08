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

## Design

### Architecture overview

```
┌─────────────────────────────────────────────────────┐
│                    App Layer                         │
│   expo-video  /  expo-av  /  Chromium  /  Camera    │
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
| **H.265 / HEVC** | Yes | Yes | Apple ecosystem, some streaming services. Patent-encumbered but hardware support is free. |
| **VP9** | Yes | No* | YouTube's primary codec. Hardware decode is critical. |
| **AV1** | Yes | No* | The future. YouTube, Netflix, and most new content. Tensor G5 has hardware AV1 decode. Snapdragon 7s Gen 3 has hardware AV1 decode. |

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
- Handles frame timing — presents each frame for the correct duration based on the video's framerate, even when the display refresh rate differs (3:2 pulldown for 24fps on 60Hz, etc.)
- Supports HDR metadata passthrough (HDR10, HLG) when the display supports it

**Priority:** Video layers get similar priority treatment to camera layers. The compositor should not drop video frames to make room for UI animations. If something has to give during a heavy frame, it's the lower-priority UI layer, not the video.

#### Subtitles and overlay

Subtitles and video UI overlays (play/pause controls, seek bar) are rendered as separate compositor layers on top of the video layer. They are not burned into the video. This means:

- Subtitle rendering quality is independent of video resolution
- Overlays can animate at display refresh rate (120Hz) even when the video is 24fps
- The video layer's zero-copy path is not disrupted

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

This is a process that takes months and has business dependencies (Google approval). It should start as early as possible — it's on the critical path for streaming service support.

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
| 4K60 decode power (H.265) | ~200mW | ~150mW | < 200mW |
| Concurrent decode streams | 2-3 | 2-3 | 3 (PiP + notification + background audio) |
| Zero-copy path | Sometimes (depends on app) | Always (AVFoundation) | Always (enforced by media service) |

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

2. **Chromium integration depth.** Do we modify Chromium to use our media service, or let Chromium talk to V4L2 directly? Using our media service gives unified resource management. Direct V4L2 avoids an IPC hop. Chromium's existing V4L2 backend is well-tested.

3. **Widevine license timeline.** How early can we start the Widevine certification process? This has business dependencies (Google relationship) and technical dependencies (TEE integration). It should be on the critical path tracker.

4. **VP9/AV1 hardware encode availability.** Both target SoCs may lack hardware VP9/AV1 encode. For video recording (LLP 0043), this means H.264/H.265 for now, with software AV1 encode as an option for background re-encoding.

5. **HDR display support.** Both target devices have HDR-capable displays. Do we support HDR video playback at launch? It requires HDR metadata passthrough from the decoder through the compositor to the display controller. The compositor needs to handle HDR-SDR compositing (tone mapping HDR video when mixed with SDR UI elements).
