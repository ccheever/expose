# LLP 0028: Messaging

**Type:** RFC
**Status:** Draft
**Systems:** Communication, System Services, SDK, Cloud
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-04-08
**Related:** LLP 0019, LLP 0022, LLP 0027

## Summary

Expose should ship a first-party messaging app — **Expose Messages** — that is better than iMessage, not just equivalent. The core bet: a **simpler conversation model** (flat messages, no sub-threads), an **open transport story** for interop, and **intelligence features** that Apple can't match because of our AI-forward architecture.

The launch transport stack is layered:

1. **Expose-to-Expose:** A custom protocol over the Expo account system. E2E encrypted, rich features, full control.
2. **SMS/MMS fallback:** For everyone else. Via the cellular modem (LLP 0019).
3. **RCS middle tier (post-launch, conditional):** If the telephony stack gives us a viable RCS path, add it later as a better fallback than SMS/MMS. It is not a launch dependency.

This keeps the long-term architecture similar to iMessage (proprietary protocol for same-network users, carrier fallbacks for everyone else), but without making launch depend on unresolved RCS/IMS support and with a stronger commitment to open interop.

## Motivation

iMessage is the other half of Apple's lock-in story (FaceTime being the first). It's good — reliable, well-integrated, great media handling. But it has real weaknesses:

1. **Threading is confusing.** iMessage added reply threads and they're bad. Tapping a specific message to reply creates a sub-conversation that's hard to follow, easy to miss, and breaks the linear flow. Most people don't use them or use them accidentally.

2. **Green bubble exclusion.** iMessage's deliberate degradation of SMS/non-Apple conversations is a social pressure tool, not a product feature. Expose can be the anti-green-bubble — treat all conversations well regardless of transport.

3. **No cross-platform story.** iMessage is iPhone-only (and Mac, technically). There's no web client, no Windows client, no Linux client. Expose Messages should have a real cross-platform path: launch on phone first, then add desktop companion sync and later a web companion without changing the core conversation model.

4. **Search is mediocre.** Finding old messages in iMessage is painful. We can do much better with local full-text indexing and AI-assisted search.

5. **No intelligence.** iMessage has Siri integration, which is bad. Expose Messages can have real AI features — summarize a conversation you missed, draft replies, extract action items, translate messages.

### Why not just use Signal/WhatsApp/Telegram?

Because the default messaging app on a phone has unique power:

- It's where SMS lands
- It's what opens when you tap a contact's message button
- It handles RCS
- It's pre-installed
- It's integrated with the system notification and sharing infrastructure

No third-party app can replicate this. The system messaging app is a platform feature.

## Design

### Conversation model: flat and simple

The single most important design decision: **no sub-threads in conversations.**

Every message in a conversation is part of one flat, chronological stream. This is how texting has worked since SMS was invented, and it's how most people think about messaging. iMessage's reply threads, Slack's threads, and similar features add cognitive overhead that's appropriate for work tools but wrong for personal messaging.

What we do instead of threads:

| Feature | Description |
|---------|-------------|
| **Quoted reply** | Tap a message to quote it in your next message. The quoted message is shown inline as context (like WhatsApp/Telegram). It's a visual reference, not a branching conversation. |
| **Reactions** | Tap-and-hold to react with emoji. Reactions are displayed on the message, visible to everyone. Unlike iMessage reactions sent to Android users, these never degrade to "Liked [message text]" text messages — they're either rendered natively (Expose-to-Expose) or not sent over SMS at all. |
| **Mentions** | In group conversations, @mention someone to get their attention. Mentioned users get a highlighted notification. |
| **Edit sent messages** | Tap a sent message to edit it. Edited messages show an "(edited)" label. Edit history is available to all participants on tap. Edits propagate over EMP; over SMS/MMS edits are not possible (the option is hidden). |
| **Delete for everyone** | Delete a sent message for all participants within a time window (e.g., 48 hours). The message is replaced with "This message was deleted." After the window, you can only delete locally. |
| **Forward** | Long-press a message to forward it to another conversation. Forwarded messages are labeled "Forwarded" to preserve context and discourage misattribution. |
| **Pinned messages** | In group chats, admins (or any member, depending on group settings) can pin messages to the top of the conversation. Pinned messages are accessible via a dedicated panel. Useful for group rules, meeting links, shared info. |

This is the WhatsApp/Telegram model, and it works. People don't miss threads when they have good quoting and reactions.

### Message types

Beyond plain text, Expose Messages supports:

| Type | Phase | Details |
|------|-------|---------|
| **Text** | 0 | Unicode text with basic formatting (bold, italic, monospace, strikethrough). No Markdown rendering — just the subset that every messaging app supports. |
| **Photos** | 1 | Compressed preview sent over the wire. Recipient can request full-res download from the EMP media store (see [Media storage](#media-storage) below). |
| **Videos** | 1 | Same as photos. Adaptive quality based on connection. Inline playback in conversation. |
| **Voice messages** | 1 | Press-and-hold to record. Waveform visualization. Playback at 1x/1.5x/2x speed. On-device transcription appears once intelligence features ship (Phase 2). |
| **Files** | 1 | Any file type. Rendered inline when possible (PDFs, images). Download button for others. |
| **Contacts** | 1 | Share a contact card (vCard). |
| **Location** | 3 | Static pin or live location sharing (time-limited: 15 min, 1 hr, 8 hr). Requires location permissions and map integration. |
| **Link previews** | 3 | Automatic rich preview for URLs (title, description, image). Fetched by the sender's device at send time so the recipient doesn't leak their IP to the linked server. |
| **Stickers** | 3 | Sticker packs installable from a store. Developers can create sticker packs via the SDK. |

### Protocol: Expose Messages Protocol (EMP)

For Expose-to-Expose messaging, we use a custom protocol. This gives us full control over features, encryption, and reliability.

#### Why not Matrix?

Matrix is a real option and we should keep an eye on it, but the concerns are:

- **Complexity.** The Matrix spec is large and growing. We'd be implementing a subset anyway, so we'd get the complexity without the interop benefits (nobody our users are texting is on Matrix).
- **Federation overhead.** We don't need federation for Expose-to-Expose messaging. We control both ends. Federation is valuable for an open ecosystem play, but adds latency, complexity, and makes E2E encryption harder to get right.
- **Performance.** Matrix servers (Synapse) are notoriously resource-heavy. Conduit/Dendrite are better but still carry federation overhead. For a mobile messaging system, we need something lean.

We can always add a Matrix bridge later if there's demand.

#### Why not build on RCS directly?

RCS (Rich Communication Services) is the "open protocol on Android" and we may support it as a later transport tier — but we don't build on it as our primary protocol because:

- **Carrier dependency.** RCS still routes through carrier infrastructure (or Google's Jibe hub). Reliability depends on carrier support.
- **No real E2E encryption.** Google Messages adds E2E encryption on top of RCS, but it's a Google proprietary extension, not part of the RCS spec. Other RCS clients don't support it.
- **Limited feature set.** RCS Universal Profile supports text, images, video, location, and group chat. It doesn't support reactions (properly), voice messages with transcription, sticker packs, or any of the intelligence features we want.
- **Google controls the ecosystem.** Google runs the Jibe RCS hub that most carriers use. Building our primary messaging on infrastructure controlled by a competitor is a strategic risk.
- **Platform viability is unresolved.** LLP 0019 establishes a plausible path for calls, SMS, and data on our target hardware, but it does not yet give us a production-ready RCS/IMS story. We should not make launch depend on that gap closing.

RCS is at most a **conditional fallback transport**, not a foundation.

#### EMP architecture

```
┌──────────────────────────────────────────────────┐
│                 Expose Device                     │
│                                                   │
│  ┌─────────────┐  ┌───────────┐  ┌────────────┐ │
│  │  Messages    │  │  Notif    │  │  Crypto    │ │
│  │  App UI      │  │  Service  │  │  Engine    │ │
│  └──────┬──────┘  └─────┬─────┘  └──────┬─────┘ │
│         └───────┬───────┘               │        │
│           ┌─────┴──────┐          ┌─────┴──────┐ │
│           │  Message    │◄────────│  E2E Key   │ │
│           │  Store      │         │  Store     │ │
│           │  (SQLite)   │         │  (Secure)  │ │
│           └─────┬──────┘          └────────────┘ │
│                 │                                 │
│           ┌─────┴──────┐                         │
│           │  Transport  │                         │
│           │  Layer      │                         │
│           └─────┬──────┘                         │
└─────────────────┼────────────────────────────────┘
                  │
         ┌────────┼────────┐
         ▼        ▼        ▼
    ┌────────┐ ┌──────┐ ┌──────┐
    │  EMP   │ │ RCS  │ │ SMS/ │
    │ Server │ │(carrier)│ │ MMS │
    └────────┘ └──────┘ └──────┘
```

**EMP Server** is an Expo-hosted service that handles:

- **Message relay.** Receives encrypted messages from senders, stores them until the recipient's device fetches them, then deletes them. The server never sees plaintext — messages are E2E encrypted before they leave the sender's device.
- **Push notifications.** Sends a push notification to wake the recipient's device so it can fetch the message.
- **Presence** (optional). Online/offline/last-seen status, if the user opts in.
- **Key distribution.** Public keys for E2E encryption are distributed via the Expo account system.

The server is deliberately thin. It's a mailbox, not a message processor. Product intelligence features are client-side experiences layered above EMP; they should prefer on-device execution, and if LLP 0025 routes a given feature to cloud inference, that does not change the EMP server's role into a message processor.

#### E2E encryption

EMP uses the **Signal Protocol** (Double Ratchet + X3DH) for E2E encryption. This is the gold standard for messaging encryption, used by Signal, WhatsApp, and Google Messages (for RCS E2E). We use it because:

- It's battle-tested and peer-reviewed.
- It provides forward secrecy (compromising a key doesn't decrypt past messages).
- It handles the asynchronous nature of messaging (you can send a message to someone who's offline).
- Open-source implementations exist (libsignal).

**Group messaging encryption** uses the Sender Keys variant of the Signal Protocol (same as WhatsApp groups). Each group member has a sender key that's distributed to other members. This is more efficient than pairwise encryption for large groups.

**Group size limit: 1,024 members.** This matches WhatsApp's current limit and is well within what Sender Keys can handle. iMessage's 32-person limit is too low for community use cases (school groups, neighborhoods, clubs). Telegram's 200K is a broadcast channel, not a conversation — we don't need to go there. 1,024 is large enough for any real group chat while keeping key distribution and notification fanout manageable.

#### Wire format

EMP messages are serialized as **Protocol Buffers (protobuf)**. Reasons:

- **Compact.** Binary encoding is significantly smaller than JSON, which matters on cellular connections and for the server's storage-before-delivery window.
- **Schema evolution.** Protobuf's field numbering makes it straightforward to add new message types and fields without breaking older clients. This is critical for a messaging protocol that will evolve for years.
- **Strong typing.** Message extensions and new content types are defined as protobuf messages, giving SDK developers a clear contract.
- **Fast parsing.** Lower CPU and memory overhead on mobile devices compared to JSON deserialization.

The protobuf schema is the canonical definition of EMP. It should be versioned and published so third-party clients (desktop companion, web client, potential community clients) can implement against a stable contract.

#### Push infrastructure

Expose cannot rely on Google's FCM or Apple's APNs — it's its own platform. EMP requires a **first-party push service** (Expo Push):

- **Persistent connection.** Each Expose device maintains a single persistent TLS connection to Expo's push gateway. This connection is shared across all apps that use push notifications, not just Messages. One connection, one battery cost.
- **Wake-on-push.** When the EMP server accepts a message for delivery, it sends a lightweight push notification through Expo Push to wake the recipient device's Messages app. The app then fetches the encrypted message from the EMP server.
- **Reliability.** Push delivery must be at-least-once. The EMP server retries delivery via push until the device acknowledges receipt or the 30-day retention window expires.
- **No message content in push payload.** The push notification contains only a signal to wake the app and a message ID. The actual encrypted message is fetched separately. This means the push infrastructure never handles message content, even encrypted.

This push service is a platform-level dependency shared with all other Expose system services and third-party apps. Its design should be specified in a separate LLP, but Messages is its first and most demanding consumer.

#### Key verification

Users need a way to verify that their E2E encryption hasn't been compromised by a man-in-the-middle attack. EMP supports **safety numbers** (same concept as Signal):

- Each 1:1 conversation has a unique safety number derived from both participants' identity keys.
- Users can compare safety numbers in person (visually or by scanning a QR code) to verify their conversation is secure.
- If a contact's identity key changes (new device, reinstalled app), the conversation shows a prominent warning: "Alice's security key has changed." The user can verify the new key or choose to continue without verification.
- Safety numbers are accessible from the conversation info screen but are not pushed in the user's face during normal use. The goal is to make verification available without creating alarm fatigue.

### Transport fallbacks

#### RCS

RCS is a post-launch transport, not a launch dependency. We should only ship it once the device telephony stack gives us a defensible path to carrier IMS/Jibe interop. Until then, non-Expose fallbacks go straight from EMP to SMS/MMS.

When messaging a non-Expose user on a device/carrier combination where we do have a working RCS path:

- Messages are sent via a validated system RCS backend exposed through the telephony layer.
- Feature set is limited to what RCS Universal Profile supports: text, images, video, location, group chat, read receipts, typing indicators.
- Reactions are sent as emoji in the RCS reaction extension (if the other side supports it) or omitted entirely. **We never send "Liked [message text]" as a text message.**
- No E2E encryption over RCS (unless both sides support Google's proprietary extension, which Expose won't implement in v1).

#### SMS/MMS

When messaging someone without RCS:

- Plain text via SMS, media via MMS.
- **Media size limits.** MMS has a ~300KB payload limit on most carriers, which destroys photo and video quality. For photos, we compress aggressively to fit MMS limits — the recipient gets a usable image, not a great one. For videos and large files, MMS is not viable. We should not silently host media on Expo servers and send a link (that leaks user content to our infrastructure for non-E2E conversations). Instead, the app shows a clear warning: "This video is too large for SMS. Send as a link?" If the user opts in, we upload to a temporary Expo-hosted URL (encrypted at rest, auto-expires after 30 days) and send the link via SMS. The user makes the tradeoff, not the system.
- Feature limitations are clearly communicated: no read receipts, no typing indicators, media quality is compressed.
- **No green/blue bubble distinction.** All conversations keep the same overall visual language. We don't punish people for not using Expose, but we do show the transport and security state clearly.

### Transport and trust visibility

Expose should avoid transport-shaming without hiding security state.

- **No bubble-color hierarchy.** EMP, RCS, and SMS/MMS conversations use the same overall visual language. We do not create a green-bubble stigma.
- **Persistent status indicator.** Every conversation shows a clear header/composer status such as `Encrypted`, `RCS`, `SMS/MMS`, or `SMS + hosted media link`. This is stronger than a tiny send-button hint because transport choice is also a security property.
- **Explicit downgrade warnings.** If a conversation falls back from EMP to RCS or SMS/MMS, or otherwise loses E2E protection, the app shows a prominent banner before the next send. Users should not discover the downgrade only after a message leaves the device.
- **Explicit hosted-link warning.** If the user chooses the oversized-media SMS fallback, the composer must show that the message will be delivered as `SMS + hosted media link`, not as ordinary MMS and not with EMP encryption. The user is opting into temporary Expo-hosted storage for that attachment.
- **Capability expectations follow transport.** Read receipts, typing indicators, reactions, media quality, and attachment handling expectations are derived from the visible transport state and surfaced in conversation details.

### How we beat iMessage

The features that make Expose Messages better, not just equivalent:

#### 1. Cross-platform without platform lock-in

Expose Messages should expand beyond the phone in stages:
- Expose phone (launch)
- Desktop via companion daemon (LLP 0022) once phone-primary sync is hardened
- Web browser companion after the desktop model proves out

iMessage requires an Apple device. We don't.

#### 2. AI features

Built on the AI runtime (LLP 0025) and the system assistant (LLP 0024):

| Feature | Description |
|---------|-------------|
| **Catch-up summaries** | Missed 50 messages in a group chat? Get a 3-sentence summary of what you missed. Runs on-device. |
| **Smart reply suggestions** | Context-aware reply suggestions beyond "Thanks" and "Ok". Understands the conversation. |
| **Message drafting** | Long-press the compose box to get an AI-drafted reply. Editable before sending. |
| **Action extraction** | "Let's meet at 7 at the restaurant" → floating action chip to create a calendar event. In group chats, extracted action items and events are surfaced as a **shared group checklist** — a lightweight collaborative space inspired by BBM Groups' shared lists. |
| **Translation** | Inline translation of received messages. Tap to see original. |
| **Search** | Natural language search across all conversations. "Find the photo Charlie sent of the restaurant menu last week." |
| **Voice message transcription** | Automatic transcription of received voice messages so you can read them when you can't listen. |

Messaging AI features should be classified as privacy-sensitive under LLP 0025. The product should bias strongly toward on-device execution by requesting `local preferred` routing where quality allows, but it must still honor the system AI runtime's provider and privacy settings. If a feature is allowed to use cloud inference and the runtime routes a request off-device, the UI must disclose that message content is leaving the device.

#### 3. Universal transport, no shame

Every conversation keeps the same overall UX posture:
- No color-coded bubbles based on transport
- Clear persistent transport/security status, not a hidden hint
- Graceful degradation of features (reactions just don't appear in SMS, they don't become embarrassing text)
- Automatic upgrade: if someone you've been SMSing creates an Expo account, the conversation seamlessly upgrades to EMP

#### 4. Better media handling

- **Full-resolution photos** sent over EMP (compressed preview with full-res download on request)
- **Inline video playback** with adaptive quality
- **Shared albums in group chats** — all media from a group conversation automatically organized into a browsable album
- **Photo quality preservation** — no re-compression of images that have already been compressed

#### 5. Better group management

- **Group links** — shareable invite link to join a group (with optional admin approval)
- **Admin controls** — who can add members, who can change the group name/photo
- **Announcement groups** — only admins can send messages (for broadcast use cases)
- **Leave quietly** — leave a group without "X left the group" notification to everyone
- **Shared group checklist** — AI-extracted action items and events (from the action extraction feature) are surfaced as a persistent, collaborative checklist pinned to the group. Members can check off items, add their own, and see who's responsible for what. This is a modern take on BBM Groups' shared lists — instead of manually creating a list, the AI builds it from the conversation and members refine it. Accessible from the group info screen.

### SDK API

Third-party apps should be able to:

1. **Share content into conversations** via the system share sheet.
2. **Create interactive message extensions** — rich content cards that recipients can interact with without leaving Messages (polls, RSVPs, collaborative playlists, etc.).
3. **Register as an SMS/MMS handler** (for apps that want to be the default messaging app, like Google Messages can be on Android).

```typescript
import { MessageExtension } from 'expo-messages';

// Register a message extension (e.g., a poll)
MessageExtension.register({
  type: 'com.example.poll',
  
  // Compose UI — shown when user selects this extension from the app drawer in Messages
  renderCompose: () => <PollCreator />,
  
  // Message bubble UI — shown inline in the conversation
  renderBubble: ({ data }) => <PollBubble poll={data} />,
  
  // Interactive — recipient can vote without leaving Messages
  renderExpanded: ({ data }) => <PollVoting poll={data} />,
});
```

### Privacy

- **E2E encryption** for all Expose-to-Expose messages. The server is a blind relay.
- **EMP relay retention.** The live messaging service is not a durable conversation store. It holds encrypted EMP messages until delivery (or for up to 30 days if the recipient never comes online), then deletes them.
- **Optional cloud copies.** By default, conversation history lives on user devices. If the user opts into encrypted cloud backup, Expo stores backup blobs that contain message history and key material under the backup model described below. If the user opts into the oversized-media SMS fallback, Expo temporarily stores the uploaded attachment until the hosted link expires.
- **Contact discovery.** To find which of your contacts are on Expose, we use a private set intersection protocol. Your contact list is never uploaded in plaintext. (Same technique Signal uses.)
- **Message requests.** Messages from people not in your contacts go to a separate **Message Requests** inbox. You see a preview without the sender knowing you've seen it. You can accept (starts a conversation), decline (silently drops it), or block. This prevents unsolicited messages from strangers who look up your Expo username — a gap BBM solved with its invite-to-connect model and that we need to address given our username-based identity system.
- **Delivery receipts.** On EMP, delivery receipts are always on. Knowing a message reached the recipient's Expose device is basic reliability, not surveillance. On RCS and SMS/MMS, delivery state follows what the underlying transport can actually prove.
- **Read receipts and typing indicators** are opt-in, off by default. (BBM pioneered the D/R checkmark system — delivery confirmation is expected, read tracking is personal.)
- **Last seen / online status** is opt-in, off by default.

### Storage and sync

Messages are stored locally in SQLite. When you set up a new Expose device:

- **Launch model.** At launch, the phone is the primary device and source of truth for message state.
- **Backup/restore via encrypted cloud backup.** Message history is included in the device backup (encrypted with a key derived from your Expo account credentials). This is opt-in. **Key material is included in the backup** so that restored conversations can continue without re-keying. This means Expo theoretically has access to the backup encryption key (derived from account credentials) and could be compelled to decrypt. This is the same tradeoff WhatsApp makes and a different choice than Signal (which never backs up keys and accepts that you lose history on device loss). We choose UX over perfect forward secrecy for backups — most users would rather keep their messages when they switch phones. Users who want Signal-level guarantees can disable cloud backup entirely.
- **No server-side message history.** There is no "sync from cloud" like Telegram. Your messages live on your devices. This is a privacy tradeoff we make deliberately.
- **Desktop sync** (phone + desktop) works via the continuity daemon or relay. Desktop is a companion client that mirrors an online phone rather than a separate cloud mailbox.
- **Web companion** should follow the same model if we ship it: not an independent cloud inbox, and not restored from server-side message history, but a temporary paired surface backed by an online trusted device.

## Open questions

1. **RCS implementation.** If we pursue post-launch RCS, do we use Android's built-in RCS stack (which likely means Google's Jibe infrastructure), implement our own client against carrier IMS, or decide the complexity is not worth it? The Google Jibe dependency is uncomfortable but pragmatic. Implementing our own RCS client is a huge undertaking for uncertain benefit.

2. **Matrix bridge.** Should we offer a Matrix bridge so Expose Messages can interop with the Matrix ecosystem? This would be a meaningful openness story. Could be a community-maintained bridge rather than first-party.

3. **Business messaging.** iMessage has Apple Business Chat. RCS has RCS Business Messaging. Should Expose Messages support a business messaging channel? Probably not in v1, but the architecture should not preclude it.

4. **Disappearing messages.** Signal popularized them, WhatsApp and iMessage adopted them. Should Expose Messages support disappearing messages? Probably yes (it's table stakes), but the UX needs to be clear about the limitations (screenshots, etc.).

5. **Multi-account.** Should the app support multiple Expo accounts? Work + personal separation is a real use case. Probably not in v1 — adds significant complexity.

6. **Desktop as primary.** The current design has the phone as the source of truth. Should we eventually support desktop-primary use (no phone needed, just an Expo account)? This would require server-side message storage, which conflicts with the privacy model.

## Implementation phases

**Phase 1 — Core messaging (launch):**
- 1:1 and group text messaging over EMP
- E2E encryption (Signal Protocol)
- Expo Push service (platform-level push infrastructure)
- SMS/MMS fallback (including media size handling)
- Photos, videos, voice messages
- Quoted replies, emoji reactions, message forwarding
- Edit and delete sent messages
- Message requests inbox
- Contact discovery
- Push notifications
- Basic search (full-text index)
- Safety number verification

**Phase 2 — Intelligence:**
- Voice message transcription
- Catch-up summaries
- Action extraction (calendar events, links)
- Shared group checklists
- Smart reply suggestions
- Natural language search

**Phase 3 — Platform:**
- Conditional RCS support, if the telephony stack gives us a viable path
- Message extensions SDK
- Desktop sync via companion daemon
- Link previews
- Location sharing
- Sticker packs
- Pinned messages in group chats

**Phase 4 — Polish:**
- Web companion client
- Translation
- Disappearing messages
- Shared media albums
- Message drafting AI
- Advanced group management (links, admin controls, announcement mode)
