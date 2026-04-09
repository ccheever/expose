# LLP 0044: YouTube Client

**Type:** RFC
**Status:** Draft
**Systems:** Apps, Browser, Compositor, Media
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-04-08
**Related:** LLP 0002, LLP 0007, LLP 0008, LLP 0014, LLP 0016, LLP 0017, LLP 0021, LLP 0026, LLP 0034, LLP 0036, LLP 0042

## Summary

Expose should ship a first-party YouTube app built as a native shell around Chromium's rendering of YouTube's mobile web experience. The app provides OS-level integrations that the browser alone can't — background audio playback, native picture-in-picture, system media controls, and deep links — turning the mobile web experience into something that feels like a native app without reverse-engineering any Google APIs.

This is not a general-purpose "web app wrapper" framework. It's a single purpose-built app for the single most important media service that we can't expect to get a native third-party app for at launch.

## Motivation

YouTube is the most-used media app on any phone. LLP 0036 says "lean on the browser" for YouTube, and that's true — YouTube works in Chromium. But there's a meaningful gap between "works in the browser" and "feels like a real app": background audio stops when the user switches away, PiP is inconsistent, there are no system media controls (lock screen, headphone buttons), no deep links from other apps, and no app drawer icon.

The gap matters because YouTube is the app people will compare most directly to their old phone. If it feels worse on Expose, that's what they'll tell their friends. A thin native shell that adds OS-level integrations closes this gap without reimplementing YouTube.

## Approach: Chromium WebView Wrapper

### Rejected alternatives

**Custom client (NewPipe / yt-dlp approach):** Reverse-engineering YouTube's internal APIs to build a fully custom player. Rejected because: (a) YouTube changes internal APIs frequently, so the app would break periodically; (b) legal risk — Google sends C&Ds to scraping projects, and a commercial OS is a bigger target; (c) YouTube's web already has every feature (comments, Shorts, live chat, playlists, etc.) that we'd spend years reimplementing; (d) Google account sign-in works natively in the web version.

**Containerized Android runtime (Waydroid-style):** Running the actual YouTube APK. Rejected because: (a) requires Google Play Services (proprietary, only licensed to CTS-certified OEMs — we won't have it); (b) microG works for some apps but Google's own apps are the most aggressive about checking for real GMS; (c) strategic risk of a compat layer becoming the default app platform, undermining Expo apps; (d) memory/latency overhead of running an Android container for one app. Android binary compatibility is not a current project goal.

### The WebView approach

The app is a thin native Expo app that hosts a Chromium WebView pointed at `m.youtube.com` (or `youtube.com` — the responsive layout works). The shell is small — most of the logic is integration glue between the WebView and system services (media controls, PiP, deep links, background audio).

## Native Integrations

### Background Audio Playback

When the user navigates away from the YouTube app while a video is playing:

1. The app receives the lifecycle `background` event (LLP 0016 key decisions; see also LLP 0017 power management).
2. Instead of suspending the WebView, the app keeps the audio session alive via the audio system (LLP 0026).
3. The video rendering surface can be released to save GPU/memory — only the audio stream continues.
4. The app registers a media session with the system so media controls work.

This is the single most valuable feature. YouTube Premium's primary selling point, delivered for free at the OS level. Technically, YouTube cannot block this — the audio data is already decoded in the WebView's media pipeline. However, YouTube's ToS may prohibit background playback, and Google could attempt to detect and degrade the experience (e.g., pausing playback via JavaScript when the page loses visibility). We control the WebView, so we can manage visibility API responses, but this is an area to monitor.

### Picture-in-Picture

When the user swipes home or switches apps during video playback:

1. The app captures the current video element's rendering surface.
2. Hands it to the compositor as a PiP surface (LLP 0007, LLP 0008).
3. The compositor manages PiP window placement, resizing, and dismissal using its native animation system.
4. Tap on the PiP window returns to the full app.

The Web Picture-in-Picture API may work here if YouTube's mobile web supports it. If not, the app can extract the `<video>` element's surface directly since we control the WebView implementation.

> **Note:** LLP 0007/0008 provide the compositor infrastructure, but PiP window management (sizing, placement, dismissal gestures, return-to-app) is not yet specified there. This RFC assumes that API exists; it may need its own section in the compositor spec or a dedicated LLP.

### System Media Controls

Integrate with the system media session API (LLP 0026):

- **Lock screen controls:** Play/pause, skip (next video in playlist), seek.
- **Notification media card:** Album art (video thumbnail), title, channel name.
- **Headphone buttons:** Single press = play/pause, double press = next video.
- **Bluetooth metadata:** AVRCP display on car stereos, headphones with displays.

The app bridges YouTube's MediaSession Web API to the Expose system media session. YouTube's mobile web already implements MediaSession, so this should mostly work automatically with the right WebView-to-system plumbing.

### Deep Links

Register as the handler for:

- `youtube.com/*` (covers `/watch`, `/shorts/*`, `/@channel`, etc.)
- `www.youtube.com/*`
- `m.youtube.com/*`
- `youtu.be/*`
- `youtube-nocookie.com/*` (used in embeds)

When any app (Messages, Browser, AI Assistant) opens a YouTube URL, it launches the YouTube app to that URL instead of opening a browser tab.

> **Note:** The system deep-link brokering mechanism (how URL schemes are registered and resolved to apps) is not yet designed. LLP 0021 covers the general capability broker model but doesn't specify URL/deep-link routing. This will need its own LLP or a section in LLP 0002.

### Downloads (Stretch)

For offline viewing, the app could use yt-dlp (or a similar extraction library) as a secondary path specifically for downloads:

1. User long-presses a video and selects "Download."
2. The app extracts the video stream URL (yt-dlp approach) and downloads to local storage.
3. Downloaded videos are playable offline through the native media player (LLP 0042).

This is explicitly a stretch goal. It introduces the maintenance burden we're avoiding for the main playback path, but scoped to a single feature rather than the entire app. It can be added post-launch.

## User Experience

YouTube's mobile web UI and gestures are the app — we add system integration on top, not a custom UI. By default, the WebView shares the browser's Chromium cookie jar so users signed into Google are immediately signed in (see open question #3 for trade-offs). System back gesture maps to WebView history (or exits the app if at the root). System keyboard integration (LLP 0014) and scroll physics (LLP 0034) apply to the WebView like any other Chromium surface.

## Risks

| Risk | Severity | Mitigation |
|------|----------|------------|
| Google degrades mobile web experience to push native app | Medium | They haven't done this historically — mobile web YouTube is a major traffic source for them. If they do, we can evaluate the yt-dlp approach at that point. |
| YouTube detects WebView and serves different experience | Low | Our WebView is full Chromium with a standard user agent. YouTube already works in every Chromium-based browser. |
| Background audio breaks on YouTube changes | Low-Medium | We keep the audio session alive at the OS level, but YouTube can detect backgrounding via the Page Visibility API and pause playback. We control the WebView's Visibility API responses, but this is a cat-and-mouse risk if Google actively targets it. See open question #6. |
| Users expect feature parity with YouTube's native mobile app | Medium | Most features exist in the web version. The main gap is offline downloads (stretch goal) and casting (can be added via Chromium's cast support). |
| Legal challenge from Google | Low-Medium | We're loading their public website in a browser — same as every browser on every OS. But the background audio feature directly undercuts YouTube Premium, which may draw attention. The integrations are OS features, not YouTube modifications, but Google's ToS could be interpreted to prohibit background playback. No precedent for enforcement against an OS-level browser feature, but we're a novel case. |

## Relationship to LLP 0036

LLP 0036 (Built-in App Surface) now treats YouTube as a **Tier 2** app rather than leaving it solely in the browser escape hatch. This RFC is the detailed design for that decision:

- **Dependencies:** Chromium/WebView, compositor (PiP), audio system (media session), deep-link brokering system (not yet designed — see note in Deep Links section)
- **Complexity:** Low-medium. The app is thin; the complexity is in the system integrations that other apps also need.
- **Build phase:** Can be built as soon as the Chromium WebView and audio system media session are functional. Deep links require the URL brokering system to exist, but the app is useful without them.

## Open Questions

1. **YouTube Music.** Should `music.youtube.com` be a separate app or a tab/mode within this app? YouTube Music's web experience is quite good and the same WebView wrapper approach applies.
2. **Casting.** Chromecast support through the WebView is theoretically possible since Chromium supports it. Worth investigating but not a launch requirement.
3. **Cookie/session sharing with Browser.** The UX section assumes shared cookie jars. Privacy implications: if the user clears browser data, does that also log them out of YouTube? Should the YouTube app have its own cookie store?
4. **Notifications.** YouTube's web push notifications could work through the WebView. Worth enabling if the notification system supports web push, but not critical — most users don't love YouTube notifications anyway.
5. **YouTube Premium interaction.** Premium users get downloads and background play natively. Our background play feature overlaps with Premium. If the user is signed into a Premium account, does the app get Premium benefits (ad-free, higher quality) via the web session? If so, we're both undercutting and benefiting from Premium simultaneously — worth thinking through the positioning.
6. **Visibility API strategy.** YouTube uses the Page Visibility API to pause playback for non-Premium users when backgrounded. We control the WebView and can manage what the API reports. Decide whether to spoof visibility (more aggressive, higher legal risk) or find another mechanism to keep audio alive. This is the key technical decision for background audio.
