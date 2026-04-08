# LLP 0043: YouTube Client

**Type:** RFC
**Status:** Draft
**Systems:** Apps, Browser, Compositor, Media
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0007, LLP 0008, LLP 0026, LLP 0036, LLP 0042

## Summary

Expose should ship a first-party YouTube app built as a native shell around Chromium's rendering of YouTube's mobile web experience. The app provides OS-level integrations that the browser alone can't — background audio playback, native picture-in-picture, system media controls, and deep links — turning the mobile web experience into something that feels like a native app without reverse-engineering any Google APIs.

This is not a general-purpose "web app wrapper" framework. It's a single purpose-built app for the single most important media service that we can't expect to get a native third-party app for at launch.

## Motivation

YouTube is the most-used media app on any phone. LLP 0036 says "lean on the browser" for YouTube, and that's true — YouTube works in Chromium. But there's a meaningful gap between "works in the browser" and "feels like a real app":

1. **Background audio.** YouTube in a browser tab stops playing when the user switches away. YouTube Premium exists largely to unlock this. An OS-level app can trivially keep the WebView's audio session alive when the app loses focus.
2. **Picture-in-picture.** The browser can do PiP via the Web API, but it's opt-in per site and YouTube's mobile web PiP is inconsistent. A native app can hand the video surface to the compositor (LLP 0007, LLP 0008) for real system PiP.
3. **System media controls.** Lock screen playback controls, notification media card, headphone button handling — these need integration with the audio system (LLP 0026) that a browser tab doesn't get automatically.
4. **Deep links.** `youtube.com` links from Messages, the AI assistant, or any other app should open in the YouTube app, not spawn a browser tab. This is table stakes for feeling like a real phone.
5. **Launch icon.** Users expect YouTube in their app drawer, not a bookmark.

The gap matters because YouTube is the app people will compare most directly to their old phone. If it feels worse on Expose, that's what they'll tell their friends.

## Approach: Chromium WebView Wrapper

### Why not reverse-engineer YouTube's APIs?

Projects like NewPipe and yt-dlp demonstrate that it's technically possible to extract video streams from YouTube's internal APIs and build a fully custom player. We reject this approach for the YouTube app because:

- **Maintenance burden.** YouTube changes internal APIs frequently. NewPipe breaks regularly and requires constant reverse-engineering effort. We don't want a built-in app that randomly stops working.
- **Legal risk.** Google actively sends cease-and-desist letters to projects that scrape their APIs. A commercial OS shipping this as a default app is a much bigger target than an open-source side project.
- **Feature parity.** YouTube's web experience includes recommendations, comments, subscriptions, playlists, live chat, chapters, Shorts, and dozens of other features that would take years to reimplement. The web already has all of them.
- **Login/account.** Google account sign-in works natively in the web version. A custom client would need to either scrape the auth flow or go without accounts entirely.

### Why not an Android compatibility layer?

Running the actual YouTube Android APK through an Android compat layer (Waydroid-style) is theoretically possible but practically terrible for this use case:

- **Google Play Services.** The YouTube Android app requires GMS, which is proprietary and only licensed to OEMs who pass Google's CTS certification. We won't have GMS.
- **microG** (open-source GMS reimplementation) works partially but is unreliable for Google's own apps, which are the most aggressive about checking for real GMS.
- **Strategic risk.** Building an Android compat layer to get YouTube creates pressure to use that layer for everything else, undermining the native Expo app ecosystem. See: ChromeOS becoming "the Android app runner."
- **Performance overhead.** Running a full Android container adds memory pressure and latency for a single app.

### The WebView approach

The app is a thin native Expo app that hosts a Chromium WebView pointed at `m.youtube.com` (or `youtube.com` — the responsive layout works) with native integration hooks:

```
┌─────────────────────────────────┐
│  Native App Shell (Expo)        │
│  ┌───────────────────────────┐  │
│  │  System Media Controls    │  │
│  │  PiP Management           │  │
│  │  Deep Link Router         │  │
│  │  Background Audio Bridge  │  │
│  ├───────────────────────────┤  │
│  │                           │  │
│  │  Chromium WebView         │  │
│  │  (m.youtube.com)          │  │
│  │                           │  │
│  └───────────────────────────┘  │
└─────────────────────────────────┘
```

The shell is small — most of the logic is integration glue between the WebView and system services.

## Native Integrations

### Background Audio Playback

When the user navigates away from the YouTube app while a video is playing:

1. The app receives the lifecycle `background` event (LLP 0016 app lifecycle).
2. Instead of suspending the WebView, the app keeps the audio session alive via the audio system (LLP 0026).
3. The video rendering surface can be released to save GPU/memory — only the audio stream continues.
4. The app registers a media session with the system so media controls work.

This is the single most valuable feature. YouTube Premium's primary selling point, delivered for free at the OS level. YouTube cannot prevent this — the audio data is already decoded in the WebView's media pipeline.

### Picture-in-Picture

When the user swipes home or switches apps during video playback:

1. The app captures the current video element's rendering surface.
2. Hands it to the compositor as a PiP surface (LLP 0007, LLP 0008).
3. The compositor manages PiP window placement, resizing, and dismissal using its native animation system.
4. Tap on the PiP window returns to the full app.

The Web Picture-in-Picture API may work here if YouTube's mobile web supports it. If not, the app can extract the `<video>` element's surface directly since we control the WebView implementation.

### System Media Controls

Integrate with the system media session API (LLP 0026):

- **Lock screen controls:** Play/pause, skip (next video in playlist), seek.
- **Notification media card:** Album art (video thumbnail), title, channel name.
- **Headphone buttons:** Single press = play/pause, double press = next video.
- **Bluetooth metadata:** AVRCP display on car stereos, headphones with displays.

The app bridges YouTube's MediaSession Web API to the Expose system media session. YouTube's mobile web already implements MediaSession, so this should mostly work automatically with the right WebView-to-system plumbing.

### Deep Links

Register as the handler for:

- `youtube.com/*`
- `youtu.be/*`
- `m.youtube.com/*`
- `www.youtube.com/*`
- `youtube.com/shorts/*`

When any app (Messages, Browser, AI Assistant) opens a YouTube URL, it launches the YouTube app to that URL instead of opening a browser tab.

### Downloads (Stretch)

For offline viewing, the app could use yt-dlp (or a similar extraction library) as a secondary path specifically for downloads:

1. User long-presses a video and selects "Download."
2. The app extracts the video stream URL (yt-dlp approach) and downloads to local storage.
3. Downloaded videos are playable offline through the native media player (LLP 0042).

This is explicitly a stretch goal. It introduces the maintenance burden we're avoiding for the main playback path, but scoped to a single feature rather than the entire app. It can be added post-launch.

## User Experience

### First Launch

The app opens to `m.youtube.com`. The user sees YouTube's standard mobile web interface — trending, recommended, Shorts. If they're signed into their Google account in the browser, the WebView should share that session (shared Chromium cookie jar) and show their subscriptions immediately.

### Navigation

YouTube's mobile web navigation is already gesture-based and well-designed. The app should not fight it:

- YouTube's own back navigation within the WebView handles most cases.
- The system back gesture exits the app (or goes back in WebView history if there is history).
- Pull-to-refresh works natively in the WebView.

### Search

YouTube's mobile web search works. The app ensures the system keyboard (LLP 0014) integrates properly — autocomplete, voice input if available.

### Shorts

YouTube Shorts work in the mobile web. The vertical swipe navigation should feel natural since we control scroll physics (LLP 0034) at the OS level.

## What We Don't Build

- **Custom UI.** No custom video player, no custom recommendation feed, no custom comments section. YouTube's web UI is the UI.
- **Ad blocking.** We don't block YouTube ads. This would invite legal action and isn't worth the risk for a default app. Users who want ad blocking can install a third-party browser extension or app.
- **Account management.** Google account sign-in/sign-out happens through YouTube's web flow. We don't build custom auth.
- **Offline mode** (at launch). See Downloads stretch goal above.
- **YouTube Music.** `music.youtube.com` could get the same treatment as a separate app in the future, but that's out of scope here.

## Risks

| Risk | Severity | Mitigation |
|------|----------|------------|
| Google degrades mobile web experience to push native app | Medium | They haven't done this historically — mobile web YouTube is a major traffic source for them. If they do, we can evaluate the yt-dlp approach or Android compat at that point. |
| YouTube detects WebView and serves different experience | Low | Our WebView is full Chromium with a standard user agent. YouTube already works in every Chromium-based browser. |
| Background audio breaks on YouTube changes | Low | Background audio is an OS-level feature (keeping the audio session alive). It doesn't depend on YouTube's cooperation. |
| Users expect feature parity with YouTube Android app | Medium | Most features exist in the web version. The main gap is offline downloads (stretch goal) and casting (can be added via Chromium's cast support). |
| Legal challenge from Google | Low | We're loading their public website in a browser. This is what every browser on every OS does. The native integrations (PiP, background audio) are OS features, not YouTube modifications. |

## Relationship to LLP 0036

LLP 0036 (Built-in App Surface) currently lists YouTube under the browser escape hatch. This RFC proposes promoting YouTube from "use the browser" to a dedicated app. It should be added to LLP 0036 as a **Tier 2** app:

- **Dependencies:** Chromium/WebView, compositor (PiP), audio system (media session)
- **Complexity:** Low-medium. The app is thin; the complexity is in the system integrations that other apps also need.
- **Build phase:** Can be built as soon as the Chromium WebView and audio system media session are functional. No unique infrastructure dependencies.

## Open Questions

1. **YouTube Music.** Should `music.youtube.com` be a separate app or a tab/mode within this app? YouTube Music's web experience is quite good and the same WebView wrapper approach applies.
2. **Casting.** Chromecast support through the WebView is theoretically possible since Chromium supports it. Worth investigating but not a launch requirement.
3. **Cookie/session sharing with Browser.** Should the YouTube app share the browser's cookie jar so users who sign into Google in the browser are automatically signed in to the YouTube app? Probably yes, but there are privacy implications to consider.
4. **Notifications.** YouTube's web push notifications could work through the WebView. Worth enabling if the notification system supports web push, but not critical — most users don't love YouTube notifications anyway.
5. **YouTube TV / YouTube Premium features.** Premium users get downloads and background play natively. Our background play feature overlaps with Premium — is that a problem? Probably not legally (we're just not suspending the audio), but worth thinking about.
