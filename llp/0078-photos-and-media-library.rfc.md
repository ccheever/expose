# LLP 0078: Photos and Media Library

**Type:** RFC
**Status:** Draft
**Systems:** Photos, Storage, AI, SDK, Privacy, Cloud, Compositor
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Revised:** 2026-07-25
**Related:** LLP 0009, LLP 0017, LLP 0018, LLP 0021, LLP 0025, LLP 0042, LLP 0043, LLP 0066, LLP 0069, LLP 0071, LLP 0077, LLP 0141

> **Direction note (2026-07-25):** The photo-library service remains
> framework-neutral. The first-party Photos app is now an ordinary Exact app
> using the same public service contract available to secondary frameworks.

## Summary

This RFC defines Exposé's photo and video library — the system service that stores, organizes, indexes, and serves photos and videos, and the Photos app that presents them.

Key design decisions:

1. **Cloud sync: linked provider first, Expo cloud later.** v1 links to Google Photos, iCloud Photos, OneDrive Photos, etc. via the account framework (LLP 0077). Expo-operated cloud photo storage is deferred. Users who want cloud backup use their existing provider. When Expo cloud launches, it becomes an additional option, not a replacement.

2. **HEIF/HEVC by default** for capture. Automatic JPEG/H.264 conversion when sharing to contexts that don't support modern formats. User-configurable.

3. **All AI features default-on** — face recognition, object/scene recognition, OCR/text search, natural language search, auto-organization, memories, auto-enhancement suggestions, background removal, suggested edits. All on-device via LLP 0025 for privacy. Configurable (user can disable specific features, but the defaults are all-on).

4. **Minimal editor at launch, full editor later.** v1: crop, rotate, basic filters, exposure/contrast/saturation adjustment. v2: healing brush, markup/annotation, portrait depth editing, RAW editing.

5. **Picker-first access model** per LLP 0021. Apps get the photos the user selected, not the whole library. Full library access is a deliberate escalation.

6. **Unified photos + videos library.** No separation between photo and video browsing.

7. **Photos accessible via both the Photos app and the Files app.** The actual image files live in a normal directory tree on the `data` partition. The Photos app provides the rich view (albums, faces, search, memories); the Files app provides raw directory access. Like macOS.

8. **Hidden items** behind biometric authentication, like iOS.

9. **30-day Recently Deleted** folder before permanent deletion.

10. **RAW (DNG) capture supported** as an option in the camera app. Not prominent, but available for photography enthusiasts. Photos app displays and does basic editing on RAW files.

11. **Screenshots auto-organized** into a separate collection with OCR text extraction and selectable text.

12. **Shared albums** designed into the architecture from day one but shipping soon after v1, not at v1.

13. **Photo backup is part of device backup** (future backup RFC), not a separate concern.

## Motivation

The photo library is one of the two or three most important apps on any phone. It is where people's memories live. It is the app that makes people most anxious about switching platforms ("what happens to my photos?"). It is also one of the apps where AI has the most obvious and immediate value — search, organization, and editing are all dramatically improved by on-device ML.

Exposé's photo library has to be:

- **Fast.** Scrolling through years of photos at 120fps, loading thumbnails instantly, zooming into full-resolution images smoothly. LLP 0008 compositor-native motion, LLP 0051 velocity-aware feed pipeline, and LLP 0063 adaptive driver architecture all apply.
- **Smart.** Face recognition, scene classification, text extraction, natural language search — all on-device. These are not luxury features. They are what makes "find the photo of the receipt from last Tuesday" possible vs. scrolling through hundreds of photos manually.
- **Private.** All indexing and ML runs on-device. No cloud processing unless the user explicitly links a cloud provider for sync. Picker-first access prevents apps from harvesting the photo library.
- **Reliable.** Photos are the most emotionally valuable data on the device. Corruption, loss, or accidental deletion is catastrophic. The library must survive crashes, power loss, and storage pressure gracefully.
- **Interoperable.** Photos taken on Exposé should be easy to get off the device — share to any service, access via USB, back up to any cloud provider. No vendor lock-in on the user's own memories.

## Design

### Storage architecture

Photos and videos live as regular files on the `data` partition (LLP 0066), in a structured directory tree:

```
/data/media/
  photos/
    2026/
      04/
        09/
          IMG_20260409_143052.heif
          IMG_20260409_143052.dng     (RAW, if captured)
          IMG_20260409_143215.heif
          VID_20260409_150030.mp4
    screenshots/
      SCR_20260409_120000.png
      SCR_20260409_133045.png
  imports/
    (photos imported from other sources)
  exports/
    (temporary directory for export/share operations)
```

This structure is:
- **Human-readable.** Plug the phone into a computer via USB, navigate to `/data/media/photos/`, see your photos organized by date. No opaque database blob.
- **Accessible from Files app.** The Files app sees the same directory tree and can browse, copy, move, and delete photos. The Photos app adds metadata overlay (albums, faces, search) but the underlying files are just files.
- **Standard naming.** `IMG_YYYYMMDD_HHMMSS.heif` follows the convention used by most camera apps. Collisions are resolved with a suffix (`_01`, `_02`).

### The media database

The directory tree is the source of truth for "what photos exist." On top of it, a SQLite database stores metadata that is expensive to recompute:

```
media.db:
  photos(
    id, file_path, capture_date, width, height, format,
    file_size, duration_ms (for video), location_lat, location_lon,
    camera_make, camera_model, lens_info, iso, aperture,
    shutter_speed, focal_length, orientation, favorite,
    hidden, deleted_at, source (camera, screenshot, import, download)
  )

  thumbnails(
    photo_id, size (small, medium, large), path, generated_at
  )

  faces(
    id, photo_id, bounds_x, bounds_y, bounds_w, bounds_h,
    person_id, confidence, embedding_hash
  )

  persons(
    id, display_name, thumbnail_photo_id, confirmed
  )

  labels(
    photo_id, label, confidence, source (ml_scene, ml_object, ocr, user)
  )

  albums(
    id, name, type (user, smart, shared), created_at, cover_photo_id
  )

  album_members(
    album_id, photo_id, added_at
  )

  text_content(
    photo_id, extracted_text, language, bounds_json
  )

  edits(
    photo_id, edit_type, parameters_json, created_at
  )

  cloud_sync(
    photo_id, provider, provider_id, sync_state, last_synced_at
  )
```

The database is rebuilt from the directory tree if corrupted or lost. All data in it is derived — the raw photos on disk are the source of truth.

Thumbnails are pre-generated at three sizes (small for grid view, medium for detail view preview, large for zoomed preview) and stored alongside the database. Thumbnail generation runs as a background task per LLP 0017's power-aware scheduling.

### The media service

A system service (`expose-media-library`) owns the database, manages indexing, and serves queries to the Photos app and to third-party apps via the capability broker.

**Responsibilities:**
- Watch the photos directory for new files (camera captures, downloads, imports, screenshots)
- Index new photos: extract EXIF, generate thumbnails, queue for ML processing
- Run ML pipelines: face detection, scene/object classification, OCR (all via LLP 0025)
- Maintain the database
- Serve queries: "all photos from April 2026," "photos with Sarah," "photos containing text 'receipt'"
- Handle album management (create, rename, add/remove photos)
- Handle favorites, hidden, and recently-deleted state
- Handle cloud sync with linked providers (Google Photos API, iCloud, etc. via LLP 0077)
- Handle picker requests from the capability broker (LLP 0021)
- Handle storage optimization (when enabled — see below)

The media service runs as a background daemon. It is woken by filesystem events (new photo captured) and by app queries (Photos app opened). During Dormant mode (LLP 0063), it does not run unless a sync or indexing task is pending and the device is charging.

### Capture format

**Default:** HEIF for photos, HEVC (H.265) in MP4 container for video.

HEIF (High Efficiency Image Format) produces files roughly 50% smaller than equivalent-quality JPEG. HEVC produces files roughly 40% smaller than H.264 at equivalent quality. Both are supported by all modern platforms (iOS, Android, Windows, macOS, web browsers since ~2020).

**RAW support:** The camera app (LLP 0018) offers a RAW capture option that saves a DNG file alongside the HEIF. RAW is not the default — it's in camera settings, not prominent, for photography enthusiasts. The Photos app can display DNG files and apply basic edits (exposure, white balance, tone curve) with RAW-aware processing.

**Sharing format:** When a user shares a photo to a destination that might not support HEIF (older email clients, some social media), the system automatically converts to JPEG before sharing. The conversion is transparent — the user taps Share, the system detects the destination's capability (or applies a conservative heuristic), and converts if needed. The original HEIF is preserved on device.

**User configuration:** Settings → Camera → Formats offers "High Efficiency" (HEIF/HEVC, default) and "Most Compatible" (JPEG/H.264). This matches iOS's toggle.

### On-device AI features (default-on)

All ML features run on-device via LLP 0025. No photo data leaves the device for AI processing. Users can disable specific features in Settings → Photos → AI Features, but the defaults are all-on per the project's AI-by-default policy.

#### Face recognition and grouping

The media service runs face detection on every photo as part of indexing. Detected faces are:
- Clustered by visual similarity (embedding-based, similar to Google Photos / Apple Photos)
- Presented in the Photos app as "People" — unnamed clusters that the user can tap to name
- Named clusters become searchable: "Photos of Sarah" returns all photos containing Sarah's face
- The user can merge clusters (if two clusters are the same person) or split them (if one cluster contains two people)
- Face recognition is progressive — new photos refine existing clusters, and occasional re-clustering improves accuracy over time

**Privacy:** Face embeddings are stored locally in the database, never uploaded. The ML model runs on-device. If the user links Google Photos, Exposé's face groupings are independent of Google's (no cross-pollination of face data).

**User control:** Users can delete specific face groupings, rename them, or disable face recognition entirely. Disabled = the face detection pipeline stops running, existing data is retained but no new faces are indexed.

#### Object and scene recognition

Every photo is classified with labels: "beach," "dog," "sunset," "food," "car," "mountain," "building," "wedding," etc. Labels are stored in the database and are searchable.

The model runs as part of the indexing pipeline. Classification is not perfect — it is useful for search and organization, not authoritative for legal or medical purposes.

#### OCR / text extraction

Text visible in photos is extracted via on-device OCR. Use cases:
- Search "receipt" to find photos of receipts
- Search "phone number" or a specific number to find business cards, notes, etc.
- Screenshot text is selectable — the user can tap and select text from a screenshot to copy it, search it, or translate it

Text extraction also runs on screenshots automatically. Extracted text is stored in the `text_content` table with bounding boxes so the UI can highlight the text region.

#### Natural language search

Beyond simple label matching, the Photos app supports natural language queries: "photos of Sarah at the beach last summer," "pictures of food from the trip to Japan," "screenshots with error messages." These are processed by LLP 0025's on-device language model, which translates the query into a combination of face, label, date, and location filters.

#### Auto-organization

Smart albums are generated automatically:
- **People:** one album per recognized person
- **Places:** albums for frequently photographed locations (Home, Work, named cities/landmarks)
- **Events:** clusters of photos by time + location (a birthday party, a vacation, a concert)
- **Categories:** Screenshots, Selfies, Panoramas, Live Photos (if supported), Videos, Receipts, Documents

Smart albums update automatically as new photos are added.

#### Memories

"On this day" compilations: photos from the same date in previous years. Optionally presented as a notification or a widget on the home screen. The system selects the best photos (not duplicates, not blurry, diverse subjects) and can generate a short slideshow with music.

Memories are a natural Live Activity surface (LLP 0070) — a "3 years ago today" card appears on the lock screen with a preview photo, linking to the full memory.

#### Auto-enhancement suggestions

When viewing a photo, the Photos app can suggest improvements: "This photo would look better with more brightness" or "Auto-enhance available." Tapping applies a one-tap enhancement computed by an on-device model trained on professional photo editing patterns.

The enhancement is non-destructive — the original is preserved and the enhancement is stored as an edit operation that can be reverted.

#### Background removal / subject cutout

Tap and hold on a subject in a photo to lift it from the background. The cutout can be copied, pasted into another app, or saved as a separate image with a transparent background. Uses on-device segmentation via LLP 0025.

This is iOS 16's "Visual Look Up" / "Lift Subject" feature, which is popular and useful for messaging (paste a person from a photo into a sticker-like context).

### The Photos app

The first-party Photos app is the primary UI for browsing, organizing, and
editing the photo library. It is an Exact app using the public,
framework-neutral service contract, per LLP 0004's dogfooding principle.

#### Views

**Library view (default):** All photos and videos in a scrollable grid, organized by date (newest first). Pinch to zoom changes the grid density (years → months → days → individual photos). This is the same "zooming timeline" used by Google Photos and Apple Photos — it's the best known pattern for browsing large libraries.

Scroll performance is critical — this view must hit 120fps with thousands of thumbnails. LLP 0051 (velocity-aware feed pipeline) applies: at high scroll velocity, show lower-resolution thumbnails; at low velocity, show full-quality thumbnails. LLP 0008 compositor-native scroll means the JS thread stalling does not drop frames.

**Albums view:** User-created albums, plus smart albums (People, Places, Events, Categories).

**Search view:** Text field with natural language search. Recent searches, suggested searches ("Places you've visited," "People," "Screenshots"). Search results displayed as a filtered grid.

**For You view:** Memories, highlights, auto-enhancement suggestions. Curated by the on-device ML.

#### Detail view

Tapping a photo opens full-screen view:
- Swipe left/right to navigate between photos
- Pinch to zoom
- Double-tap to zoom to fit/fill
- Swipe up to see metadata (date, time, location, camera info, size)
- Tap the Share button to invoke the share sheet
- Tap the Edit button to enter the editor
- Tap the Favorite (heart) button to mark as favorite
- Tap the Delete (trash) button to move to Recently Deleted

For videos: play controls, scrub bar, audio toggle, mute.

#### Editor (v1: minimal)

v1 ships with:
- **Crop and rotate** — free-form and aspect-ratio-locked crops, rotation by degree, flip horizontal/vertical
- **Filters** — a curated set of color/tone filters (similar to Instagram/VSCO in quantity, similar to Apple Photos in tone)
- **Adjustments** — sliders for exposure, brightness, contrast, saturation, warmth, tint, highlights, shadows, sharpness, vignette
- **Auto-enhance** — one-tap ML-driven improvement

All edits are non-destructive. The original file is preserved; edits are stored as a sequence of operations in the database. "Revert to Original" undoes all edits.

v2 (future) adds: healing brush, markup/annotation (draw on photos), portrait mode depth editing, RAW-specific editing tools, video trimming and basic editing.

#### Screenshots

Screenshots are auto-organized into a "Screenshots" smart album. When viewing a screenshot:
- Extracted text is visible and selectable (tap to select, long-press for context menu with Copy, Search, Translate, Share)
- URLs extracted from screenshots are tappable
- The system may suggest "delete screenshot after copying text?" if the user copies text from it

#### Hidden items

Settings → Photos → Hidden Album, or from a photo's share/action menu: "Hide." Hidden photos:
- Are moved to a "Hidden" album that is not visible by default in the Library or Albums views
- Accessing the Hidden album requires biometric authentication (face/fingerprint) or passcode
- Hidden photos do not appear in search results, memories, or widgets
- Hidden photos are still backed up (if backup is configured) and still accessible via Files (they remain in the directory tree; the hiding is a metadata flag, not a file move)
- Apps with full library access (LLP 0021 escalation) can still see hidden photos — the hiding is a UI convenience for the user, not a security boundary against apps with full library access

For a stronger security guarantee (photos that are hidden from apps too), a future version could move hidden photos to a separate encrypted container. For v1, the metadata-flag approach matches iOS's implementation.

#### Recently Deleted

When a photo is deleted, it moves to "Recently Deleted" rather than being immediately erased. Items remain for 30 days, then are permanently deleted.

The Recently Deleted album:
- Is accessible from the Albums view with a "Recently Deleted" section
- Requires biometric authentication to view (like Hidden)
- Shows a countdown per item ("29 days remaining")
- Offers "Recover" and "Delete Permanently" actions per item, plus "Recover All" and "Delete All"

When storage is critically low, the system may prompt the user to empty Recently Deleted to reclaim space.

### Picker-first access model

Per LLP 0021, the default access model for photos is **picker-first:**

1. App requests a photo via `expo-image-picker` or equivalent.
2. The system presents a picker UI owned by the system, not the app.
3. The user browses, searches, and selects one or more photos.
4. The system returns only the selected photo(s) to the app.
5. The app never sees the rest of the library.

**Full library access** is a separate capability that must be declared in the app's manifest and granted by the user via a prominent prompt. Full access lets the app enumerate the entire library, read any photo, and (with additional write scope) modify or delete photos. This is appropriate for dedicated photo apps (photo editors, specialized album managers) but not for apps that just need a profile picture.

**Scoped persistent access:** An app that the user has granted access to specific photos can retain a durable handle to those photos across launches (so the user doesn't have to re-pick every time). The handle grants access only to those specific photos, not to any new ones. The user can revoke at any time from Settings → Privacy → Photos → [App Name].

### Cloud sync (v1: linked providers)

v1 does not include Expo-operated cloud photo storage. Instead, it leverages the account framework (LLP 0077) to sync with existing providers:

**Google Photos:**
- Uses the Google Photos Library API (via the user's linked Google account)
- Two modes:
  - **Backup mode:** new photos taken on Exposé are uploaded to Google Photos. Existing Google Photos library is browsable but not fully cached locally (thumbnails cached, full-res on demand).
  - **Sync mode:** full bidirectional sync. Changes on either side (new photos, deletions, album edits) propagate. More storage-intensive.
- User picks mode in Settings → Photos → Google Photos.
- AI features (face recognition, labels) run locally and independently of Google's cloud-side processing. If Google Photos returns labels, they are displayed alongside local labels but not mixed.

**iCloud Photos:**
- Apple does not provide a third-party API for iCloud Photos. Known limitation.
- Partial workaround: import photos via USB from an iOS device, or via the Files app if iCloud Drive is accessible.
- Documented as a gap. Users migrating from iPhone can import their library at setup time.

**OneDrive Photos (Microsoft):**
- Uses the Microsoft Graph API via the linked Microsoft account.
- Similar backup/sync modes as Google Photos.

**Other providers:**
- Any provider that exposes a standard photo API via the account framework can be integrated.
- Custom providers can be added by the community via Exposé's extensible account framework.

**Future: Expo cloud photo storage.**
When Expo operates cloud storage in the future, it becomes another provider in the account framework — an option alongside Google/Microsoft, not a replacement. End-to-end encrypted, privacy-first, priced competitively with Google One / iCloud+.

### Dual access via Photos and Files

Photo files live on the filesystem and are accessible via both the Photos app (rich, organized view) and the Files app (raw directory view).

**How it works:**
- The actual `.heif` / `.mp4` files live in `/data/media/photos/YYYY/MM/DD/`
- The Photos app reads this directory and maintains its SQLite metadata database alongside it
- The Files app sees the same directory tree — users can browse, copy, rename, move, delete files directly
- Changes made via Files (deleting a file, adding a new photo by copying it into the directory) are picked up by the media service's filesystem watcher and reflected in the Photos app

**Constraints:**
- Moving or renaming files via Files may break the media database's reference. The media service detects this and re-indexes.
- Deleting via Files bypasses the 30-day Recently Deleted safety net. The file is gone immediately. This is intentional — Files is the power-user interface where users take responsibility for their actions.
- Editing a photo via Files (e.g., replacing the file with a modified version) replaces the photo in the Photos library. The non-destructive edit history for the old version is lost.
- The media database is not accessible via Files. It is a system-managed SQLite file in a system directory. Users interact with it only through the Photos app or the SDK.

This dual-access model matches macOS, where the Photos Library is a package that Finder can see but the Photos app manages. The difference is that Exposé uses a flat directory structure (human-navigable) rather than an opaque package (macOS's `.photoslibrary`).

### Screenshots

The camera service (or a dedicated screenshot service) captures screenshots and saves them to `/data/media/photos/screenshots/`.

The media service indexes screenshots with:
- OCR text extraction (via LLP 0025)
- App that was active when the screenshot was taken
- Timestamp

In the Photos app:
- Screenshots appear in the Library view like any other photo
- They are also in the "Screenshots" smart album
- When viewing a screenshot, extracted text is overlaid and selectable
- Long-press on text to copy, search, or translate
- URLs in screenshots are tappable (detected via pattern matching + OCR)
- The system may suggest "This screenshot is 30 days old and you haven't opened it — keep or delete?" as a storage suggestion

### Storage management

For devices without cloud sync, photos accumulate until storage is full. The Photos app provides tools to manage this:

- **Storage usage** in Settings → Storage → Photos shows total photo/video storage with breakdown
- **Smart suggestions:** "You have 147 similar photos from your trip — keep the best ones?"
- **Screenshots cleanup:** "You have 89 screenshots older than 60 days — review?"
- **Large videos:** "These 5 videos are taking 3.2 GB — delete any?"
- **Recently Deleted:** "You have 200 MB in Recently Deleted — empty now?"
- **Duplicate detection:** "These 12 photos appear to be duplicates — keep one?"

For devices with cloud sync, an additional option:

- **Optimize storage:** Keep full-resolution photos in the cloud and only thumbnails + recently-viewed full-res on device. Download full-res on demand. The user sets a target for how much local storage photos should use (e.g., "keep the most recent 10 GB on device"). This is how iCloud Photos optimization works.

Optimize Storage requires a cloud sync provider and is therefore not available in v1 unless the user has linked Google Photos or OneDrive in sync mode.

### Agent-native integration

Per LLP 0069, the Photos app and media service are fully agent-navigable:

- Every photo in the grid is a semantic node with `image` role, labels from ML, and actions (open, share, delete, favorite, hide)
- The search bar is an `input` node that accepts natural language queries
- Albums, smart albums, and the entire navigation hierarchy are semantic nodes
- An agent asked "show me photos of the receipt from last Tuesday" can navigate to search, enter the query, and identify the result
- An agent asked "delete all screenshots from March" can navigate to the Screenshots album, select all from March, and invoke delete (with user handoff confirmation because deletion is irreversible)
- The AI features (face recognition, object labels, OCR) power the agent's ability to find specific photos without relying on pixel-level inspection

### SDK API

Apps interact with photos via the `expo-media-library` SDK module:

```tsx
import { MediaLibrary } from 'expo-media-library';

// Picker-first: get user-selected photos
const result = await MediaLibrary.pickImages({
  allowsMultipleSelection: true,
  mediaTypes: ['photo'],
  selectionLimit: 10,
});

// Full library access (requires granted capability)
const assets = await MediaLibrary.getAssetsAsync({
  first: 50,
  mediaType: 'photo',
  sortBy: 'creationTime',
});

// Search
const searchResults = await MediaLibrary.searchAsync({
  query: 'beach sunset',
  dateRange: { start: '2025-06-01', end: '2025-09-01' },
});

// Create an album
const album = await MediaLibrary.createAlbumAsync('Vacation 2026');
await MediaLibrary.addAssetsToAlbumAsync(selectedAssets, album);

// Save a new photo to the library
await MediaLibrary.saveToLibraryAsync(photoUri);
```

The SDK API mirrors Expo's existing `expo-media-library` module for familiarity. Exposé's implementation adds search (not available on iOS/Android Expo) and AI-powered features.

## Implementation plan

### Phase 1: Media service and basic Photos app (Step 18-19 timeframe)

- [ ] Media service daemon with filesystem watcher
- [ ] SQLite database schema and indexer
- [ ] Thumbnail generation pipeline
- [ ] Basic Photos app: Library grid view (date-organized), detail view, video playback
- [ ] Capture integration: camera app saves to `/data/media/photos/`
- [ ] Screenshot capture and auto-organization
- [ ] Favorites and deletion (with 30-day Recently Deleted)
- [ ] Picker-first access model via capability broker (LLP 0021)
- [ ] Files app sees photo directory

### Phase 2: AI indexing (Step 20-22 timeframe, parallel with AI runtime)

- [ ] Face detection and clustering pipeline (LLP 0025)
- [ ] Scene/object classification
- [ ] OCR / text extraction
- [ ] Search UI: text search with label, date, location, and text-in-photo matching
- [ ] Natural language search via LLP 0025
- [ ] Smart albums (People, Places, Events, Categories, Screenshots)
- [ ] Screenshot text selection and interaction

### Phase 3: Editor v1 (Step 22 timeframe)

- [ ] Crop and rotate
- [ ] Filters
- [ ] Adjustment sliders (exposure, contrast, saturation, etc.)
- [ ] Auto-enhance (one-tap ML improvement)
- [ ] Non-destructive edit storage (operations in database, original preserved)
- [ ] Revert to Original

### Phase 4: Cloud sync with linked providers (Step 23 timeframe)

- [ ] Google Photos API integration via LLP 0077 account framework
- [ ] OneDrive Photos API integration
- [ ] Backup mode: upload new photos to cloud provider
- [ ] Sync mode: bidirectional sync
- [ ] Optimize Storage option (for cloud-synced libraries)
- [ ] Conflict resolution for bidirectional edits

### Phase 5: Hidden items, memories, and polish (Step 23-24 timeframe)

- [ ] Hidden album with biometric authentication
- [ ] Memories / "On This Day" generation
- [ ] Background removal / subject cutout
- [ ] Suggested edits
- [ ] Duplicate detection and cleanup suggestions
- [ ] Storage management suggestions
- [ ] RAW display and basic editing
- [ ] Widget for home screen / lock screen (recent photos, memories)

### Phase 6: Shared albums (Step 24+ timeframe, "soon later")

- [ ] Create a shared album with invite link or contact selection
- [ ] Multiple contributors can add photos
- [ ] Comments and reactions on photos
- [ ] Shared album sync via Exposé account or link-based
- [ ] Privacy controls (who can see, who can add, who can download)

### Phase 7: Editor v2 (Step 25+ timeframe)

- [ ] Healing brush (remove objects from photos)
- [ ] Markup / annotation (draw, text overlay, arrows, shapes)
- [ ] Portrait mode depth editing
- [ ] RAW-specific editing (white balance, tone curve, etc.)
- [ ] Video trimming and basic editing (cut, crop, filter, speed, merge)

### Phase 8: Expo cloud photos (future, separate RFC)

- [ ] Expo-operated cloud photo storage
- [ ] End-to-end encryption
- [ ] Pricing model (free tier + paid tiers)
- [ ] Integration as a provider in the account framework alongside Google/Microsoft

## Open questions

1. **Photo import from iPhone.** When a user switches from iPhone to Exposé, how do they bring their photos? USB cable + import tool? Google Photos as intermediary? Export from iCloud.com? A dedicated "switch from iPhone" setup flow? This matters enormously for adoption.

2. **Live Photos equivalent.** iOS captures a few seconds of video around each photo. Should Exposé do the same? If so, what format? How does it display in the grid? This is a "delight" feature, not critical, but users expect it from premium phones.

3. **ProRAW / computational photography pipeline.** Modern phones do multi-frame fusion, night mode, HDR stacking. These are currently handled by the camera app (LLP 0018). The question is whether the Photos library stores intermediate data (the individual frames before fusion) or only the final output. Storing intermediates enables re-processing with improved algorithms; not storing saves substantial storage.

4. **Metadata privacy on share.** When sharing a photo, should Exposé strip EXIF metadata (location, camera info, timestamps) by default? iOS asks "include location?" on AirDrop but not on other share targets. Privacy-conscious users want stripping; photographers want metadata preserved. Probably: strip location by default on social sharing, preserve on file transfer, with a per-share toggle.

5. **Photo editing format compatibility.** If a user edits a photo on Exposé and then views it on Google Photos, do the edits show? Non-destructive edits stored in the Exposé database are Exposé-specific. For cloud sync, the edited version needs to be rendered to a flat file and uploaded. When does this rendering happen?

6. **Album sync with cloud providers.** Do Exposé albums map to Google Photos albums? If so, which direction does the mapping go? Creating an album on Exposé creates one on Google? And vice versa? This is surprisingly complex because album semantics differ across providers.

7. **HEIF patent licensing.** HEIF uses HEVC for compression, which involves patent licensing (MPEG-LA, HEVC Advance, Velos Media). What are the costs for Exposé? Android handles this at the OEM level; Exposé shipping on existing Android hardware may inherit the OEM's license. Needs legal clarification.

8. **Photo widget content.** What should the home screen widget show? Recent photos? Memories? A random photo from the library? User-selected album? Configurable.

9. **Print support.** Can users print photos directly from the Photos app? Network printer discovery, print quality settings, paper size selection. Low priority but eventually expected.

10. **External camera support.** Can users import from a DSLR or mirrorless camera via USB-C? What about SD card reader? This is important for the photography-enthusiast audience that might care about RAW support.

## References

- LLP 0009: Signed Content-Addressed App Bundles (photo sharing format)
- LLP 0018: Camera Pipeline (capture integration)
- LLP 0021: Capability Broker (picker-first access model)
- LLP 0025: AI Model Runtime (face recognition, scene classification, OCR, NLP search)
- LLP 0042: Media Framework (video playback, codec support)
- LLP 0043: Video Recording Pipeline
- LLP 0051: Velocity-Aware Feed and Image Pipeline (scroll performance)
- LLP 0066: Filesystem and Partition Layout (storage, encryption)
- LLP 0069: Agent-Native Operating System (semantic tree integration)
- LLP 0070: Notifications (memories as Live Activities)
- LLP 0071: Accessibility (photo descriptions for screen readers)
- LLP 0077: Accounts and Identity Framework (cloud provider integration)
- Google Photos Library API: https://developers.google.com/photos/library/guides/overview
- HEIF specification: ISO/IEC 23008-12
- DNG specification: https://helpx.adobe.com/camera-raw/digital-negative.html
