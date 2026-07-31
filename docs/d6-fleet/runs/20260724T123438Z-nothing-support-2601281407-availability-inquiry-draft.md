# Nothing Support `2601281407` Voice Availability Inquiry — Draft

<!-- @ref LLP 0137#stock-kmi-kernel-module-contract — this inquiry requests
metadata only and stops before proprietary-artifact acquisition or receipt -->

**Created:** 2026-07-24T12:34:38Z
**Status:** `DRAFT_NOT_PLACED`
**Scope:** availability, provenance, and terms metadata only
**Artifact transfer authorized:** no
**Phone action authorized:** no

## Official route

Nothing's official support article lists email, live chat, and its contact
form. Nothing's official US customer-support page also lists a 24/7 toll-free
number:

- Voice call: `+1 833 495 4081`
- Official US customer-support page:
  <https://us.nothing.tech/pages/contact-support>
- Official contact-method article:
  <https://support.nothing.tech/hc/en-us/articles/38487283551121-How-can-I-contact-Nothing-Support>
- Official Phone (4a) Pro support:
  <https://support.nothing.tech/hc/en-us/categories/40129794073361-Nothing-Phone-4a-Pro>

Use only an outbound voice call for this first inquiry. Email, live chat, and
the contact form can accept or store an unsolicited attachment before the
operator can reject it, so those routes remain blocked until a pre-delivery
artifact-rejection control is separately proven.

The call origin is not selected yet. Before authorizing the call, the owner
must document a voice origin that cannot receive SMS, MMS, data, or voicemail
and does not expose another electronic return destination. Caller-ID
suppression alone is insufficient because a toll-free recipient may receive
the originating number through telephony signaling. Do not use an ordinary
mobile line or N-CLEAR. Do not supply an email address, messaging destination,
account, or other return channel. If the agent cannot answer verbally, request
only a case identifier and an official telephone route, then end the call.

No contact, call, sign-in, submission, download, or phone-under-test action
occurred while preparing this draft.

## Call script

Hello. This is a voice-only availability and provenance inquiry. Before we
begin, please do not send any firmware, source, package, attachment,
credentials, access token, text message, email, or download/access link. I am
not authorizing a transfer and I will not provide an electronic return
destination. Please answer verbally only.

I own a Nothing Phone (4a) Pro (product FroggerPro) with these exact build
identifiers:

- System:
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- Boot image:
  `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2601281407:user/release-keys`

Could you confirm verbally:

1. Whether Nothing has an official exact-build full/service OTA or recovery
   package for `2601281407`, including matching boot-chain and module-bearing
   artifacts, and whether it can be made available to the device owner.
2. Its authoritative product/region/channel/build identity, package type,
   provenance or catalog identifier, signature status, and any checksum
   metadata Nothing may disclose.
3. Whether matching kernel/source materials exist, and their exact
   revision/provenance.
4. Applicable eligibility, authorization, licence/NDA, privacy, export,
   service-centre, fee, and use/analysis/redistribution terms, plus the
   official process for a later separately authorized request.

At this stage, please provide only spoken confirmation, provenance metadata,
terms, and—if another official team owns this request—the team name and an
official telephone route. Please do not transmit or expose any scoped
artifact. If you can provide one verbally, please give me a case identifier
for this inquiry. I will make a separate explicit request if and when receipt
is authorized.

Thank you.

## Pre-call checklist

- [ ] Owner reviewed and authorizes the exact call script.
- [ ] Owner accepts the support provider's spoken-metadata/privacy handling and
      any terms presented at call start.
- [ ] Owner documented and verified a voice origin that cannot receive SMS,
      MMS, data, or voicemail and exposes no other electronic return
      destination; caller-ID suppression alone was not used as proof.
- [ ] The call will not use an ordinary mobile line or N-CLEAR.
- [ ] No email address, messaging destination, account, or electronic return
      channel will be supplied or confirmed.
- [ ] The operator has a local note sheet ready and will not make an audio
      recording.
- [ ] No artifact receipt, access, download, or analysis is requested or
      authorized.
- [ ] The call start/end UTC timestamps, dialed number, agent identifier if
      offered, case identifier if offered, and contemporaneous metadata notes
      will be recorded.

Use the separate call record:
`docs/d6-fleet/runs/20260724T123438Z-nothing-support-2601281407-voice-call-record.md`.

## Response handling

- Accept only spoken confirmation of availability, provenance, checksum
  metadata, terms, a case identifier, or an official telephone route.
- If the agent offers to send an attachment, artifact bytes, credentials,
  token, text message, email, or access/download link, decline it. Do not
  supply or confirm a destination. Record only that a transfer path was
  offered and end the call.
- If the agent requires an electronic return channel, end the call. A later
  inquiry requires a separately reviewed channel that rejects artifact-bearing
  responses before delivery.
- A support response does not itself authorize receipt or analysis. Prepare a
  new exact-artifact Gate A-0 revision using the returned catalog, provenance,
  checksum, and terms metadata.

## Timebox and decision rule

**Checkpoint:** 2026-07-26T12:34:38Z (48 hours after draft creation)

- If Nothing verbally confirms an eligible exact `2601281407` package and
  supplies sufficient metadata, prepare and owner-sign the receipt-specific Gate A-0
  before requesting or accessing it.
- If Nothing says the package is unavailable, or no actionable response is
  received by the checkpoint, do not substitute an adjacent build. The owner
  must explicitly choose between a separately authorized complete
  `2603231635` A/B rebaseline and the host/native path.
- No timeout outcome automatically authorizes rebaseline, flashing, or a
  phone run.
