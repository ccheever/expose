# LLP 0085: System Clipboard

**Type:** RFC
**Status:** Draft
**Systems:** System Services, Compositor, Security, SDK
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-04-10
**Related:** LLP 0014, LLP 0017, LLP 0021, LLP 0022, LLP 0058, LLP 0082

## Summary

This RFC defines the on-device clipboard service for Expose. The clipboard is a system service that stores the current clip (and optionally a history of recent clips), brokers read/write access from apps, integrates with the compositor for copy/paste/drag-and-drop UI, and provides the local endpoint that LLP 0022's cross-device sync connects to.

The design has six parts:

1. **A system clipboard service** that runs as its own process, stores multi-representation clip items, and communicates with apps over Binder IPC.
2. **A privacy model** that distinguishes user-initiated paste (always allowed) from programmatic clipboard reads (indicator-gated), blocks background reads entirely, and default-denies background writes except for narrow user-originated completion flows that use LLP 0021's declared `background task completion` mode plus privileged system services.
3. **Built-in clipboard history** at the system level, not keyboard level, so it works for all content types in all contexts.
4. **Cross-device integration** with the Continuity daemon defined in LLP 0022, syncing only the standard representation subset in v1.
5. **Compositor integration** for generic paste targets, copy/paste gestures, paste confirmation UI, and drag-and-drop.
6. **An Expo SDK API** that is close to `expo-clipboard` for easy migration but adds multi-representation support and handle-based transfer for large payloads.

## Motivation

Every OS has a clipboard. The interesting design space is not *whether* to have one but *how* it interacts with the privacy model, the compositor, and cross-device sync.

Android's clipboard has accumulated problems:

- **Silent reads.** Until Android 10, any app could read the clipboard at any time without the user knowing. Android 12 added a toast, Android 13 restricted background reads. But even today, a foreground app can silently read your clipboard -- the toast is easily missed.
- **No history.** The system provides exactly one clip. History is punted to keyboards (Gboard, Samsung Keyboard) or third-party apps, which means it only works for text and only inside text fields.
- **No paste confirmation.** When an app reads the clipboard programmatically, there is no system UI confirming what was read or giving the user a chance to cancel. iOS 16's paste confirmation dialog was a significant privacy improvement.
- **Weak large-data handling.** `ClipData` can hold a content URI, but there's no standard lifecycle management for clipboard content URIs. Apps that put large images on the clipboard have to keep the content provider alive, leading to memory pressure and stale data.

iOS is better on privacy (paste indicators since iOS 14, paste confirmation since iOS 16) but has no clipboard history and no extensibility for custom types.

Expose can do better on all axes because we control the clipboard service, the compositor, and the keyboard from day one.

## Design

### 1. Clipboard service architecture

The clipboard service (`expose-clipboard`) runs as a system service process, started at boot, managed by the service manager. It is not part of the compositor -- it communicates with the compositor over Binder IPC like any other system service.

#### Data model

The fundamental unit is a **clip item**. A clip item contains one or more **representations** of the same content in different formats.

```
ClipItem {
  id: u64                          // unique, monotonically increasing
  timestamp: Instant               // when the item was written
  source: ClipSource               // which app/device wrote it
  sensitive: bool                   // if true, excluded from history and cross-device sync
  representations: Vec<ClipRepresentation>
}

ClipRepresentation {
  mime_type: String                 // e.g. "text/plain", "text/html", "image/png"
  storage: ClipStorage              // how the data is held
}

ClipStorage = Inline(Vec<u8>)       // small data, held in memory
            | ContentUri(Uri)       // large data, resolved on demand
            | LazyRemote(DeviceId)  // cross-device: not yet fetched (LLP 0022)
```

When an app writes to the clipboard, it provides one or more representations. The clipboard service stores them all. When an app reads, it specifies which MIME types it can accept (in preference order), and the service returns the best available match.

**Multi-item clips:** A single `ClipItem` represents one logical thing with multiple format representations, not multiple distinct things. For multi-selection scenarios (e.g., selecting 5 files in a file manager and copying), the app writes a single `ClipItem` with a `text/uri-list` representation containing all 5 URIs, plus individual representations as appropriate (e.g., `text/plain` with newline-separated paths as a fallback). This is the same approach macOS and Wayland take. Android's `ClipData` supports multiple items natively, but in practice the multi-item feature is rarely used correctly by apps and adds complexity to the read side. A single item with `text/uri-list` is simpler, well-understood, and sufficient.

#### Inline vs. content URI storage

- **Text (plain, HTML, RTF) under 1 MB:** stored inline in the clipboard service's memory. No content URI indirection -- this keeps reads fast and avoids lifecycle complexity for the overwhelmingly common case.
- **Images and binary data under 4 MB:** stored inline. This covers most screenshots and copied photos at reasonable quality.
- **Anything larger:** stored as a content URI. The clipboard service itself hosts a content provider for these URIs. The source app hands the bytes to the clipboard service (via a ParcelFileDescriptor or shared memory), and the service takes ownership. This means the source app can exit or be killed without the clipboard data becoming stale -- the clipboard service holds it.
- **Content URIs from the source app** are also accepted (e.g., an app puts a `content://` URI from its own provider on the clipboard). The clipboard service resolves and caches the data eagerly before acknowledging success. If the service cannot take ownership of a supplied **required** representation, the write fails and the previous clipboard contents remain unchanged. **BestEffort** representations may be omitted, but only before success is returned and only if the write receipt reflects the omission.

**Maximum clip size:** 200 MB per clip item (sum of all representations). Writes exceeding this limit fail with an error. This is deliberately generous -- it covers high-resolution photos, multi-page document selections, and large code blocks without issue. Cross-device sync has its own lower limit (50 MB per LLP 0022); clips larger than 50 MB work locally but are not synced. The 200 MB ceiling prevents a misbehaving app from consuming unbounded storage in the clipboard service.

#### Read transport

Clipboard reads are split into two steps:

1. **Metadata match over Binder.** The app asks for acceptable MIME types in preference order.
2. **Payload transfer via inline bytes or a transient clipboard handle.**

```
ClipReadResult = Inline {
                   mime_type: String,
                   bytes: Vec<u8>
                 }
               | Handle {
                   handle_id: u64,
                   mime_type: String,
                   size_bytes: u64,
                   suggested_name: Option<String>
                 }
```

Small text and other small payloads can be returned inline. Large payloads and file-like payloads are returned as a **transient clipboard handle**, not as giant Binder transactions. The handle is a caller-bound capability in the LLP 0021 sense: it is bound to the Binder caller UID, the clip item ID, the chosen representation, and an expiry time. The app redeems the handle for either:

- a read-only file descriptor stream, or
- a short-lived, app-scoped `content://` URI served by the clipboard service

The handle is the authority object; the file descriptor or URI is just transport. Handles expire after 30 seconds and are revoked if the app loses the associated paste/read session before materializing the data into its own storage.

This is how Expose supports large images, PDFs, and multi-file selections without pretending everything fits comfortably into `string`, `Uint8Array`, or base64-returning helper APIs.

#### Representation retention policy

Representations supplied in a write request are marked with a retention policy:

- **Required** -- this representation must be successfully owned by the clipboard service or the whole write fails
- **BestEffort** -- this representation is desirable but optional; if ownership transfer fails, the write may still succeed as long as every required representation succeeded

The retention policy is part of the **write request**, not the stored `ClipItem`. Once the clipboard service has accepted the write, the stored clip contains only the successfully-owned representations.

Every write request must include **at least one Required representation**. A write succeeds only if the clipboard service stores at least one representation. There is no "successful but empty" clipboard write.

Guidance:

- single-representation helpers such as `setStringAsync` and `setImageAsync` write a single **required** representation
- fallback-safe standard representations (`text/plain`, syncable image/file forms) should usually be **required**
- richer or app-specific representations that improve local app-to-app fidelity but are not essential for basic paste can be marked **BestEffort**

#### Write acknowledgement semantics

Clipboard writes are acknowledged only after the clipboard service has taken ownership of the data:

- inline writes are copied into the service's own memory
- file-descriptor writes are fully consumed or durably staged by the service
- source-app `content://` URIs are opened, read, and cached by the service before success is returned

If ownership transfer fails for any **required** representation, the write fails and the active clipboard remains unchanged. Failed **BestEffort** representations are omitted from the stored clip, but only if the service can still replace the clipboard with a coherent set of required representations.

Successful writes return a **write receipt** describing what actually landed:

```
ClipboardWriteReceipt {
  stored_mime_types: Vec<String>,
  dropped_best_effort_mime_types: Vec<String>
}
```

This keeps copy fail-fast for essential data while preserving the fallback story for multi-representation clips such as `[application/x-custom, text/plain]`.

#### Lifecycle

The clipboard service holds exactly one **active clip** (the most recent `ClipItem`). When a new item is written, the previous active clip moves to history (if history is enabled and the item is not marked `sensitive`). Content URI storage for evicted history items is cleaned up when the item expires or is evicted from history.

The active clip has no expiry -- it persists until overwritten or the device reboots. (Cross-device clips expire per LLP 0022 -- 5 minutes -- but the local copy on the receiving device persists normally once materialized.)

### 2. Privacy model

The clipboard is a privacy-sensitive surface. An app that can silently read the clipboard can steal passwords, 2FA codes, crypto addresses, and anything else the user copies. Expose takes a tiered approach.

**Relationship to LLP 0021:** Ordinary foreground clipboard reads and writes do not require manifest declaration and are not an ordinary runtime permission. Every app can attempt to read and write the clipboard while foreground-visible. The system mediates through paste tokens, foreground checks, and indicators rather than through the capability broker's grant/revoke flow. This is intentional -- clipboard read is too universal to gate behind a permission prompt (every app would request it, and users would always grant it, making the prompt pure friction). The paste token *is* a capability in the LLP 0021 sense -- a short-lived, scoped, unforgeable authority object -- but it's issued implicitly by the compositor on user gesture rather than through an explicit grant flow.

The one exception is the delayed background completion path described below: an app that wants to finish a clipboard write after leaving foreground must declare LLP 0021's `background task completion` mode. That declaration is for the bounded completion window, not for ordinary clipboard use.

#### Access tiers

| Scenario | Behavior |
|----------|----------|
| **User-initiated paste** (user taps "Paste" in context menu, long-press menu, or presses Ctrl+V / Cmd+V on a connected keyboard) | Always allowed. No prompt, no indicator. The user explicitly asked for this. |
| **Clipboard write by a foreground app** | Always allowed. No prompt, no indicator. |
| **Clipboard write by a background app** | **Blocked by default.** Third-party apps may complete only a previously-issued clipboard write continuation tied to a user-initiated foreground copy/export. Those completions show a **write indicator**. Privileged system services (e.g., Continuity daemon) are exempt. |
| **Programmatic read by a foreground app** (`clipboard.read()` without a preceding user paste gesture) | Allowed, but the system shows a **paste indicator** -- a brief, non-blocking banner at the top of the screen: "AppName read your clipboard." The app is not blocked. |
| **Programmatic read by a background app** | **Blocked.** The read returns empty/null. No prompt, no workaround. Apps must be in the foreground to read the clipboard. |
| **Clipboard change listener** (foreground app subscribing to clipboard-changed events) | Allowed. The listener receives notification that the clipboard changed and the available MIME types, but **not the content**. To read the content, the app must call `clipboard.read()`, which is subject to the rules above. |
| **Clipboard change listener (background)** | **Blocked.** Background apps cannot register for clipboard change events. |

#### Background write continuations

Third-party apps do not get ambient background clipboard mutation rights. The one narrow exception is a **clipboard write continuation** for user-originated flows that started in the foreground but need a little more time to materialize the final payload.

Examples:

- exporting a generated image after the user tapped "Copy"
- packaging a file selection into a `text/uri-list`
- finishing ownership transfer from a local provider during a bounded task-completion window

This uses LLP 0021's existing `background task completion` model rather than inventing a clipboard-specific background entitlement. An app that wants this path must declare `background task completion` in its signed manifest. Apps that do not declare it can still copy normally in foreground; they simply cannot finish a delayed clipboard write after suspension. While still foreground-visible, an eligible app can ask the clipboard service for a single-use write continuation. That continuation is:

- bound to the app's Binder UID
- scoped to one draft clipboard write
- valid only for a short completion window (10 seconds maximum)
- usable only for `completeWrite` or `cancelWrite`

If the app finishes the write after leaving foreground but before the continuation expires, the compositor shows a write indicator: "AppName changed your clipboard." If the app misses the window, changes the payload materially, or tries to start a fresh copy from background execution, the write is denied.

#### How user-initiated paste is distinguished

The compositor owns paste gestures. When the user taps "Paste" in a context menu or presses Ctrl+V, the compositor issues a `paste` intent to the focused **paste target**. For text targets this goes through the Input Method Manager path described in LLP 0014; for custom targets it goes through the target's Binder paste handler. In both cases the intent carries a **paste token** -- a short-lived, single-use capability issued by the clipboard service at the compositor's request.

When the target redeems the paste token with the clipboard service, it gets the clipboard contents in the matched representation. The token is scoped to the current clip, target app, target ID, and accepted-type set, and it expires after 5 seconds or one use, whichever comes first. This is the "always allowed" path -- the user explicitly initiated it.

If an app calls `clipboard.read()` without a valid paste token, the clipboard service checks whether the app is in the foreground. If yes, it returns the data and tells the compositor to show the paste indicator. If no, it returns null.

This token-based approach means the system can cryptographically distinguish "the user pasted" from "the app read the clipboard on its own." No heuristics, no race conditions.

#### The paste indicator

The paste indicator is a system-rendered surface that apps cannot suppress, dismiss, or obscure. It appears at the top of the screen (in the status bar region) and reads:

> **AppName** read your clipboard

It's visible for 3 seconds, then fades. If the clipboard contained text, the indicator also shows a truncated preview of what was read (first ~40 characters), so the user knows what the app saw. The indicator does not show previews for images or binary data -- just "AppName read an image from your clipboard."

The indicator is intentionally non-blocking. We are not doing iOS 16's paste confirmation dialog for v1. Rationale:

- The confirmation dialog trains users to tap "Allow" reflexively, reducing its security value.
- It creates friction for legitimate use cases (e.g., link-sharing apps that detect URLs on the clipboard).
- The indicator approach (Android 12+ style, but better -- with content preview) gives users awareness without interruption.
- If data shows that the indicator is insufficient (apps abusing clipboard reads despite the indicator), we can add an opt-in confirmation dialog or a per-app "clipboard access" permission in a future version.

#### Clipboard hijacking defense

Clipboard hijacking is a real attack: the user copies a crypto wallet address from App A, a malicious background App B overwrites it with its own address, and the user pastes into App C thinking it's the original. The paste preview (section 5) partially mitigates this -- the user can see what they're about to paste -- but users don't carefully inspect pasted text, especially when it's a long hex string.

The primary defense is **default deny for third-party background writes**. A background app does not get to mutate the clipboard just because it was scheduled for background work or is trying to be "helpful." The only app-side exception is a short-lived write continuation that was minted during a user-initiated foreground copy/export flow. Those completions still show a banner: "AppName changed your clipboard." Combined with the paste preview, the user has two chances to notice a legitimate delayed write, while arbitrary hijacking attempts are simply blocked.

Privileged system services are treated separately. The Continuity daemon can write inbound remote clips while running in the background because it is a system service, not an untrusted app, and its writes are already covered by the device-to-device trust model in LLP 0022.

#### Sensitive clips

Apps can mark clipboard writes as **sensitive** by setting the `sensitive` flag. Password managers, banking apps, and any field marked `secureTextEntry` should set this flag. Sensitive clips:

- Are **not** added to clipboard history
- Are **not** synced cross-device; instead the Continuity daemon sends a withdrawal update so peers do not keep advertising a stale previously-synced clip
- Are **auto-cleared** after 60 seconds (configurable in system settings, default 60s)
- Show a lock icon in the paste indicator instead of a content preview
- Are still subject to the same access tier rules (user paste: allowed; programmatic foreground: indicator; background: blocked)

The 60-second auto-clear is important. Password managers copy passwords to the clipboard for pasting into login fields. Without auto-clear, a password sits on the clipboard indefinitely, available to the next app that reads it. Most password managers implement their own clear-after-copy logic, but making it a system guarantee means it works even for password managers that don't.

**After auto-clear:** When a sensitive clip expires, the active clip becomes empty (null). The clipboard service does not restore a previous clip from history. This is the safe default -- restoring a prior clip could surface content the user thought was gone. `hasStringAsync()` and similar queries return false; `getStringAsync()` returns null. The clipboard is simply empty until the next write.

### 3. Clipboard history

Clipboard history is a system-level feature, not a keyboard feature. This matters because:

- Keyboard-based history (Gboard, Samsung Keyboard) only works for text, only inside text fields.
- System-level history works everywhere -- paste an image from 3 clips ago into a drawing app, or re-paste a URL you copied an hour ago.
- It gives Expose a consistent clipboard experience regardless of which keyboard the user chooses.

#### History storage

The clipboard service maintains a bounded history of recent clips:

- **Default capacity:** 25 items. Configurable in system settings (range: 0--100, where 0 disables history).
- **Expiry:** Items older than 1 hour are evicted automatically. Configurable (range: 10 minutes -- 24 hours).
- **Storage budget:** Total history storage is capped at 50 MB. When the cap is reached, the oldest items are evicted first. Inline items count their byte size; content-URI items count the size of the cached data.
- **Exclusions:** Items marked `sensitive` are never added to history. Items from apps the user has blocked from history (in system settings) are also excluded.
- **Persistence:** History survives app crashes (it lives in the clipboard service) but is **cleared on reboot** by default. An opt-in "persistent history" setting stores history to encrypted local storage, surviving reboots. Persistent history is off by default because clipboard contents can contain sensitive data that users wouldn't expect to survive a reboot.

#### History UI

The history panel is a system surface rendered by the compositor. It is not part of any app or keyboard. Access points:

1. **Long-press on "Paste"** in any context menu. Instead of pasting immediately, shows the history panel.
2. **Keyboard toolbar button.** The system keyboard (and third-party keyboards that opt in) can show a clipboard icon in the toolbar/suggestion bar. Tapping it opens the history panel.
3. **Quick Settings tile.** A "Clipboard" tile in the notification shade quick settings. Tapping it opens the history panel as an overlay.

The history panel shows:

- A scrollable list of recent clips, newest first.
- Each entry shows a preview: text (truncated), image (thumbnail), or file name/type.
- Tapping an entry pastes it into the currently focused **paste target** (if one exists and accepts at least one of the item's representations). This counts as a user-initiated paste (the system issues a paste token). If no compatible paste target is focused (e.g., the panel was opened from Quick Settings on the home screen), tapping an entry copies it to the active clipboard with a "Copied" confirmation, and the panel dismisses.
- Long-pressing an entry shows options: pin (exempt from expiry and eviction), delete, copy to active clipboard.
- **Pinned items** stay in history until manually deleted, ignoring both time-based expiry and capacity limits. Pinned items count toward the 50 MB storage budget but not the 25-item capacity limit. This is useful for frequently-pasted items like email addresses, phone numbers, or boilerplate text.
- A **"Clear all"** button at the top of the history panel clears all non-pinned items and the active clip. Long-pressing the Quick Settings clipboard tile also offers "Clear clipboard" as a quick action. After clearing, the active clip is empty (null) and the history contains only pinned items.

#### History and cross-device

Clipboard history is **local only**. Cross-device sync (LLP 0022) syncs the active clip, not the full history. This is intentional:

- Syncing history would multiply the privacy surface area.
- History contains a stream of everything the user has copied -- far more sensitive than a single clip.
- The storage and bandwidth costs are disproportionate to the value.

If a cross-device clip arrives and becomes the active clip, it enters the local history normally (unless sensitive).

### 4. Cross-device integration

LLP 0022 defines the cross-device clipboard sync protocol. This section defines how the local clipboard service interfaces with the Continuity daemon.

#### Event flow: outbound (local copy -> remote devices)

1. The active clipboard state changes (app write, explicit clear, sensitive auto-clear, or another clipboard-service transition).
2. The clipboard service emits a `clipboard-changed` event on its internal event bus.
3. The Continuity daemon (which is a privileged system service, not a regular app) subscribes to this event.
4. If the clip is not marked `sensitive`, the daemon selects the **Continuity-syncable standard subset** per LLP 0022 and packages only those representations: MIME types, sizes, and inline data for small payloads. App-specific MIME types are omitted.
5. If at least one syncable representation remains, the daemon sends `clipboard-available` to connected devices. If not, it sends `clipboard-unavailable` so peers invalidate the previously synced remote clipboard from this source rather than keeping stale state.

#### Event flow: inbound (remote copy -> local clipboard)

1. The Continuity daemon receives a `clipboard-available` message from a remote device.
2. For inline payloads, the daemon writes the clip to the clipboard service immediately, with `source` set to `Remote { device_id, device_name }`.
3. For lazy payloads (large images, files), the daemon writes a `LazyRemote` placeholder to the clipboard service. The actual bytes are fetched only when the user initiates paste with a paste token, or when LLP 0022's opportunistic pre-fetch policy materializes the payload early under good conditions. Ordinary indicator-gated foreground reads do **not** trigger network fetch for an unresolved `LazyRemote` representation.
4. The paste indicator (if shown) includes the remote device name: "Pasted from Pixel 10."

If the Continuity daemon receives `clipboard-unavailable` for a source device, it invalidates the last synced remote clip from that source. If that invalidated clip is still the receiver's active clip, the active clip becomes empty (null). If the user has since copied newer local or remote content, the withdrawal does not override it. History entries remain local history and are not retroactively deleted.

#### Continuity representation subset

Local clipboard clips may contain arbitrary MIME types. Continuity v1 does **not** sync that whole set. It syncs only LLP 0022's standard subset: plain text/URLs, HTML/rich text, images, and files.

Rules:

- if a clip has both custom and standard representations, remote devices receive only the standard subset
- if a clip has only custom representations and no syncable standard fallback, the clip stays local-only and triggers a withdrawal update to peers
- file selections represented locally as `text/uri-list` are synced as **file payloads**, not as verbatim local `content://` or filesystem identifiers
- remote paste therefore gets the best available standard fallback, not the full local fidelity of custom in-app formats

#### Origin tagging

Every clip item carries a `ClipSource`:

```
ClipSource = Local { package_name: String, uid: u32 }
           | Remote { device_id: String, device_name: String, app_hint: Option<String> }
           | System   // for clips written by system services (e.g., smart select, OCR)
```

This enables:

- The "Pasted from your Pixel" indicator
- Debugging and audit logging
- Per-app clipboard access controls (if we add them later)

### 5. Compositor integration

The compositor's role in clipboard is limited but critical: it owns the gestures, renders system paste UI, and manages drag-and-drop.

#### Paste targets

Paste is a generic focused-surface protocol, not just a text-field shortcut. Any focused surface that wants to receive pasted data registers a **paste target** with the compositor. Examples:

- text fields and rich text editors
- canvases and drawing surfaces
- file managers or attachment wells
- custom controls that accept pasted media or structured data

A paste target descriptor includes:

- a target ID
- accepted MIME types in preference order
- target geometry for anchoring menus and previews
- an optional action hint such as `insert`, `attach`, or `import`

Text input gets this automatically through the Input Method Manager. The active `TextInput` is exposed as a paste target and uses LLP 0014's `TextInput.replaceRange` path when the chosen representation is textual. Non-text surfaces register their own paste target handler over Binder and receive the same paste-token / matched-type flow.

This is what makes system clipboard history and paste work "everywhere" rather than only in text fields. If no focused target accepts any representation of the current clip, the compositor disables Paste instead of sending the app an unreadable token.

#### Copy

1. The user selects text or content in an app and taps "Copy" in the selection toolbar (or presses Ctrl+C on a connected keyboard).
2. For keyboard shortcuts, the compositor intercepts the key chord and routes it to the focused app as a copy intent. For toolbar buttons, the app handles the tap directly. In both cases, the app decides what data to put on the clipboard.
3. The app calls `clipboard.write()` via the SDK, which sends the data to the clipboard service over Binder IPC. The compositor is not involved in the write itself -- it routes gestures but the write is a direct app-to-clipboard-service IPC call.
4. The compositor may show a brief "Copied" confirmation toast if the app requests it (opt-in, not default -- most apps handle their own confirmation).

#### Paste

1. The user taps "Paste" in a context menu or presses Ctrl+V while a paste target is focused.
2. The compositor looks up that target's accepted MIME types and requests a **paste token** from the clipboard service scoped to the current clip, target app, target ID, and accepted-type list.
3. For text targets, the compositor hands the token to the Input Method Manager's built-in text adapter, which redeems the token and applies the chosen textual representation via `TextInput.replaceRange` (LLP 0014).
4. For custom targets, the compositor sends the token to the target's Binder paste handler. The target redeems the token and receives either inline bytes or a transient clipboard handle, depending on payload size and type.
5. If the chosen representation is a `LazyRemote` type, the clipboard service begins the Continuity fetch immediately. The compositor shows a brief loading indicator in the paste target area while the fetch completes.

#### Paste preview

When the user long-presses on a text field (or other paste target), the context menu shows a "Paste" option. Adjacent to it, the system shows a **paste preview** -- a compact summary of what's on the clipboard:

- For text: the first ~30 characters, truncated with ellipsis.
- For images: a small thumbnail.
- For files: the file name and size.
- For remote lazy clips: "From [DeviceName]" with a cloud icon, plus whatever metadata is available.

The preview is **target-aware**: if the current target accepts only `text/plain`, the preview reflects the textual fallback rather than an unavailable richer representation. If no compatible representation exists, the Paste menu item is disabled.

The paste preview is rendered by the compositor as a system surface. The app cannot see or modify it. This gives users confidence about what they're about to paste.

#### Drag-and-drop

Drag-and-drop shares the clipboard's data model -- a dragged item is a `ClipItem` with one or more representations. The compositor manages the drag lifecycle:

1. **Drag start:** The source app initiates a drag by providing a `ClipItem` and a drag shadow (a bitmap rendered by the app or a system-generated thumbnail).
2. **Drag move:** The compositor renders the drag shadow following the user's finger. It performs hit-testing against window regions to determine the current drop target.
3. **Drop target negotiation:** As the drag shadow enters a window, the compositor notifies the target app of the available MIME types. The target app responds with which types it accepts, and the compositor updates the drag shadow with a visual hint (green checkmark for accepted, red X for rejected).
4. **Drop:** When the user lifts their finger over an accepting target, the compositor delivers the `ClipItem` to the target app. Non-inline payloads use the same transient-handle mechanism as clipboard paste -- the target app gets a scoped, time-limited capability to read the dropped data as a file descriptor or app-scoped URI.
5. **Cancel:** If the user lifts their finger over a non-accepting area, the drag is cancelled and the shadow animates back to the source.

Drag-and-drop does **not** go through the clipboard's active clip. A drag does not overwrite what the user previously copied. The data flows directly from source to target via the compositor, using the same `ClipItem` format but not touching the clipboard service's storage.

Cross-app drag-and-drop is supported from day one. The capability broker (LLP 0021) mediates access -- the drop target receives a scoped capability for the dragged content, not blanket access to the source app's data.

### 6. Expo SDK API

The clipboard SDK API is designed to be close to the existing `expo-clipboard` package for easy migration, with additions for multi-representation and Expose-specific features.

```typescript
import * as Clipboard from 'expo-clipboard';

// --- Writing ---

// Simple text write
await Clipboard.setStringAsync('hello world');

// Image write (base64 or local URI)
await Clipboard.setImageAsync({ base64: '...' });
await Clipboard.setImageAsync({ uri: 'file:///path/to/image.png' });

// URL write (writes both text/uri-list and text/plain representations)
await Clipboard.setUrlAsync('https://expo.dev');

// Multi-representation write (ordered by richness -- first entry is the preferred format)
const receipt = await Clipboard.setAsync([
  { mimeType: 'text/html', value: '<b>hello</b>' },
  { mimeType: 'text/plain', value: 'hello' },
]);
// receipt.storedMimeTypes, receipt.droppedBestEffortMimeTypes

// Rich local type with required plain-text fallback
const richReceipt = await Clipboard.setAsync([
  { mimeType: 'application/x-figma-objects', value: figmaBytes, bestEffort: true },
  { mimeType: 'text/plain', value: '3 layers' },
]);

// Sensitive write (auto-clears, excluded from history and cross-device sync)
await Clipboard.setStringAsync('s3cretP@ss', { sensitive: true });

// --- Reading ---

// Simple text read (triggers paste indicator if not user-initiated)
const text = await Clipboard.getStringAsync();

// Image read convenience
const image = await Clipboard.getImageAsync();
// Returns { uri?: string, base64?: string, size: { width, height }, mimeType: string } | null
// Large images prefer `uri`; small inline images may also expose `base64`.

// Read with type preference
const content = await Clipboard.getAsync(['text/html', 'text/plain']);
// Returns either:
// { mimeType: string, transfer: 'inline', value: string | Uint8Array }
// { mimeType: string, transfer: 'handle', sizeBytes: number, handle: ClipboardItemHandle }

// Large/binary payloads: redeem the handle to a read-only URI or copied cache file
const item = await Clipboard.getAsync(['image/png', 'application/pdf']);
if (item?.transfer === 'handle') {
  const uri = await item.handle.openReadOnlyUriAsync();
  const localFile = await item.handle.copyToCacheAsync();
}
// If the only matching representation is an unresolved remote lazy payload and
// there is no paste token or prefetch materialization yet, getAsync() returns null.

// --- Querying (does NOT trigger paste indicator) ---

// Check what types are available without reading content
const types = await Clipboard.getContentTypesAsync();
// Returns e.g. ['text/plain', 'text/html', 'image/png']

const hasText = await Clipboard.hasStringAsync();
const hasImage = await Clipboard.hasImageAsync();
const hasUrl = await Clipboard.hasUrlAsync();
// hasUrlAsync() returns true if the clip has a `text/uri-list` representation.
// Apps that write URLs should include a `text/uri-list` representation alongside
// `text/plain`. The clipboard service does NOT do content sniffing on plain text
// to detect URLs -- the writing app must declare the type explicitly.

// --- Listening ---

// Subscribe to clipboard changes (foreground only; receives types, not content)
const subscription = Clipboard.addClipboardListener((event) => {
  // event.contentTypes: string[]  -- what types are now available
  // event.source: 'local' | 'remote'  -- whether the clip came from this device
});

// Unsubscribe
subscription.remove();
```

#### Representation ordering

When writing with `setAsync`, the order of the representations array is significant: the first entry is the **preferred** (richest) format. When reading, the clipboard service matches against the reader's preference list and falls back through the writer's list. For example, if an app writes `[text/html, text/plain]` and a reader requests `[text/html]`, it gets the HTML. If a reader requests `[text/plain]`, it gets the plain text. If a reader requests `[image/png, text/plain]`, it gets the plain text (no image available). Convenience methods like `setStringAsync` write a single `text/plain` representation.

Ordering and retention policy are orthogonal: the first entry is still the preferred format for matching, but any entry may be marked `bestEffort` in the write request if it is optional.

#### Large payload APIs

When `getAsync` returns `transfer: 'handle'`, the returned `ClipboardItemHandle` is a short-lived, caller-bound capability backed by the clipboard service. It can be redeemed as:

- `openReadOnlyUriAsync()` -> short-lived read-only `content://` URI
- `copyToCacheAsync()` -> copied file in the app's cache directory
- native-only file-descriptor streaming on lower-level platform bindings

Legacy helpers (`getStringAsync`, `getImageAsync`) remain convenience APIs for simple cases. Large images, documents, and file selections should use the handle path rather than expecting the runtime to materialize everything into a giant JS value.

For unresolved `LazyRemote` payloads, the handle path is available only after materialization. A plain foreground `getAsync()` does not itself trigger network fetch; it returns no match until the payload has been materialized by user-initiated paste or daemon prefetch.

#### Write receipts and migration from expo-clipboard

The API is backward-compatible with `expo-clipboard`. Existing calls to `setStringAsync`, `getStringAsync`, `hasStringAsync`, and `addClipboardListener` work unchanged. New capabilities (`setAsync` for multi-representation, `sensitive` flag, `getAsync` with type preference, `getContentTypesAsync`) are additive.

`setAsync` returns a write receipt because multi-representation writes can legitimately succeed with dropped **BestEffort** representations. Single-representation helpers keep the simple success/failure behavior developers expect.

The main behavioral difference: on Expose, `getStringAsync()` and other read methods may trigger the paste indicator if the read is not associated with a user-initiated paste gesture. On other platforms (iOS, Android), `expo-clipboard` continues to use the platform's native behavior. App developers don't need to handle this difference -- it's transparent.

Targeted paste is a separate API surface from ambient clipboard reads. `expo-clipboard` remains the ambient read/write module; paste-target registration lives in the view/input stack because it depends on focus, geometry, and accepted MIME types. `TextInput` gets this automatically via LLP 0014. Custom views such as canvases, attachment wells, and file browsers register accepted MIME types with the compositor and receive paste tokens through the platform paste-target interface.

## Security considerations

- **No background clipboard reads.** This is the single most important privacy property. Background apps cannot read the clipboard, period. This eliminates the entire class of attacks where a malicious app polls the clipboard in the background to steal passwords, 2FA codes, or crypto addresses.
- **No ambient background clipboard writes.** Third-party apps cannot overwrite the clipboard from arbitrary background execution. The only app-side exception is a short-lived, user-originated write continuation, and those completions always show an indicator.
- **Paste tokens are unforgeable.** The token is generated by the clipboard service and delivered through the compositor. An app cannot fabricate a paste token to bypass the paste indicator.
- **Large payloads use caller-bound handles.** Non-inline reads and drag/drop transfers use scoped clipboard handles rather than raw ambient URIs or giant Binder payloads.
- **Sensitive clip auto-clear.** Passwords and other sensitive content are automatically cleared after 60 seconds, limiting the exposure window.
- **History is local and ephemeral.** Clipboard history is not synced cross-device, cleared on reboot by default, and subject to per-item expiry. Sensitive clips are excluded from history entirely.
- **Drag-and-drop isolation.** Dragged data uses scoped capabilities. The drop target cannot access the source app's data beyond what was explicitly included in the drag item.
- **Clipboard contents excluded from proactive intelligence.** Per LLP 0082, the system AI assistant does not have access to clipboard contents.
- **Third-party keyboard isolation.** Per LLP 0014, paste operations bypass the keyboard entirely. A third-party keyboard never sees clipboard content.

## Resolved questions

1. **System service vs. compositor-owned.** System service. The compositor handles gestures and UI; the clipboard service handles storage, access control, and the IPC interface. This is cleaner for cross-device sync (the Continuity daemon talks to one service, not the compositor) and keeps the compositor focused on rendering.

2. **Paste indicator vs. paste confirmation dialog.** Indicator for v1. The indicator gives users awareness without training them to reflexively tap "Allow." We can add an optional confirmation dialog later if abuse data warrants it.

3. **Keyboard-level vs. system-level clipboard history.** System-level. Keyboard-level history only works for text in text fields. System-level history works for all content types in all contexts, and doesn't depend on which keyboard the user has installed.

4. **History persistence across reboots.** Off by default, opt-in. Clipboard contents can be sensitive; users shouldn't have to worry about them surviving a reboot unless they explicitly enable it.

5. **Screenshots and clipboard.** Taking a screenshot does **not** auto-copy to the clipboard. The screenshot is saved to the gallery and a notification offers sharing options (including "Copy"), but the clipboard is not touched unless the user explicitly taps "Copy." Auto-copying every screenshot would spam clipboard history, overwrite whatever the user had copied, and create a surprising side effect for a common action. If the user wants a screenshot on the clipboard, they tap "Copy" in the screenshot notification or use a future "copy region to clipboard" gesture (like macOS Cmd+Ctrl+Shift+4).

6. **Custom MIME types.** Supported locally from day one. An app can write any MIME type (e.g., `application/x-figma-objects`) as a representation alongside standard types. The standard types ensure basic local paste and cross-device fallback always work; custom types enable richer app-to-app data transfer for apps that understand each other's formats. Continuity v1 syncs only the standard subset, so custom-only clips stay local unless the app also writes a syncable fallback. No registry or approval needed -- MIME types are self-describing.

## Open questions

1. **Paste confirmation dialog.** Should we add an iOS 16-style "Allow Paste?" dialog as an opt-in setting from day one, or wait for abuse data? The argument for shipping it as opt-in: privacy-conscious users get the option immediately. The argument for waiting: it adds complexity to the paste flow and we don't yet know the Expose app ecosystem's behavior patterns.

2. **Clipboard access permission.** Should there be a per-app "clipboard access" permission in system settings, allowing users to block specific apps from reading the clipboard entirely? This would be an additional layer beyond the paste indicator. It adds granularity but also complexity. Android doesn't have this; iOS doesn't either.

3. **History search.** Should the history panel support text search across past clips? Useful for power users, but increases the privacy surface (the history becomes a searchable log of everything copied). If we do it, search should be local and the index should be cleared with the history.

4. **Clipboard data in backups.** LLP 0080 defines backup and restore. Should clipboard history be included in device backups? Leaning no -- clipboard history is ephemeral by design and including it in backups expands the attack surface of backup data.

## Implementation plan

**Phase 1: Core service (LLP 0058 Step 12)**
- Clipboard service process with Binder IPC interface
- Single active clip with multi-representation support
- Inline and content-URI storage with lifecycle management
- Required vs BestEffort representation policy for write requests, plus write receipts
- Transient clipboard handles / scoped read URIs for large payloads
- Paste token mechanism integrated with compositor
- Generic paste-target protocol, with text-target adapter in the Input Method Manager
- Clipboard write continuation flow for bounded user-originated delayed writes, gated by declared `background task completion`
- Paste indicator and background write indicator UI
- Explicit write-failure semantics for required representations and partial-success receipts for dropped BestEffort representations
- `sensitive` flag and auto-clear
- SDK API: `setStringAsync`, `getStringAsync`, `setUrlAsync`, `setAsync`, `getAsync`, `getContentTypesAsync`, `hasStringAsync`, `hasImageAsync`, `hasUrlAsync`, `addClipboardListener`

**Phase 2: History**
- History storage with capacity limits, expiry, and storage budget
- History panel UI (compositor surface)
- Long-press-paste, keyboard toolbar, and Quick Settings access points
- Pinned items
- Persistent history opt-in

**Phase 3: Cross-device integration**
- Continuity daemon event subscription
- Outbound clip packaging and `clipboard-available` emission for the syncable standard subset only
- Inbound clip materialization and `LazyRemote` resolution
- Origin tagging and "Pasted from [Device]" indicator
- Sensitive clip exclusion from sync

**Phase 4: Drag-and-drop**
- Compositor drag lifecycle (start, move, negotiate, drop, cancel)
- Drag shadow rendering and hit-testing
- Cross-app drop with scoped capabilities
- Integration with file manager, photos, and other system apps

**Phase 5: Polish**
- History search (if resolved in favor)
- Per-app clipboard access controls (if resolved in favor)
- Paste confirmation dialog (if resolved in favor)
- Latency optimization for cross-device paste with lazy payloads
