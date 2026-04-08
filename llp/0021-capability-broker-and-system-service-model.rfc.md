# LLP 0021: Capability Broker and System Service Model

**Type:** RFC
**Status:** Draft
**Systems:** Security, Runtime, System Services, SDK
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Related:** LLP 0002, LLP 0009, LLP 0013, LLP 0014, LLP 0020

## Summary

This RFC defines how Expose grants and enforces access to system services.

The core design is a three-layer capability model:

1. **Declaration** in the signed capability manifest
2. **Persistent grant policy** stored by the system
3. **Runtime capability lease or handle** used for a specific operation or session

The capability broker is the **control plane**. It owns prompts, persistent grants, revocation, audit logs, and privileged-role approval. System services are the **data plane**. They enforce access locally using Binder caller identity plus broker-issued scoped leases and handles.

This produces the user experience Expose wants:

- very little approval at install time
- important decisions made in context at runtime
- picker-first access for photos, contacts, and files
- iOS-like permission UX without as many broad, confusing grants
- special handling for unusually powerful roles such as keyboards, accessibility services, and always-on VPN

## Motivation

Expose already has several pieces of the story:

- LLP 0009 defines signed capability manifests in the package format
- LLP 0013 defines Binder as the service IPC layer
- LLP 0020 defines trust tiers and distinguishes ordinary permissions from privileged entitlements

What is still missing is the operational model:

- what a capability actually is
- what is declared at install time versus granted at runtime
- how Binder caller identity and capability checks interact
- how revocation works while an app is running
- how special access roles are issued and re-checked
- how the user-facing permission system stays understandable

Expose should not copy either extreme:

- **Android's historical model** of broad manifest declarations plus install-time or coarse runtime approval
- **Ad hoc per-service prompting** with no explicit capability object model beneath it

The system should instead be explicit internally while staying simple externally:

- users see contextual prompts and clear settings
- developers use straightforward SDK calls
- the OS enforces revocable, scoped authority objects rather than ambient permission bits

## Design

### 1. What a capability is

In Expose, a capability is **not just a permission bit**.

It is the combination of:

1. a **declared request class** in the signed package metadata
2. a **grant record** saying what the user or system has allowed
3. a **runtime lease or handle** giving the app authority to perform a specific operation now

This distinction matters:

- the manifest says what the app may ask for
- the policy database says what has been approved
- the lease or handle is what the service actually enforces

The runtime lease or handle is the real enforcement primitive.

Most app developers should not manually manage raw capability tokens. In normal SDK use, the app calls a system API, the broker mediates if needed, and the service attaches or validates the lease behind the scenes. The main exception is **object-style capabilities** such as a picked photo handle or imported file handle, which naturally surface as returned objects in app code.

### 2. Capability classes

Expose should model three broad classes of access.

#### 2.1 Ordinary runtime permissions

Examples:

- camera
- microphone
- notifications
- location
- bluetooth
- broad photos access
- broad contacts access

These are user-controlled powers that are usually granted in context at runtime.

#### 2.2 Brokered object access

Examples:

- selected photos returned by the system photo picker
- selected contacts returned by the contact picker
- imported files or exported-file destinations
- share-sheet attachments

These should be the preferred path whenever possible. They are narrower, easier for users to understand, and often eliminate the need for a broad permission entirely.

#### 2.3 Privileged entitlements

Examples:

- keyboard replacement
- accessibility service
- always-on VPN
- unusual background execution classes
- device administration or enterprise control surfaces

These are not ordinary first-use permissions. They are special system roles with dedicated approval flows.

### 3. Declaration model

Every installable app version includes a signed capability manifest as defined in LLP 0009.

The capability manifest declares:

- ordinary capability families the app may request later
- privileged entitlements and special roles the app may request
- background modes the app may use
- rationale strings for user-visible access

Expose should keep install-time approval minimal.

Rules:

- the user is usually **not** asked to approve ordinary permissions during install
- install UI may disclose especially powerful declared roles, but approval happens later in context
- an app cannot request a capability family or privileged role it did not declare
- an update that broadens the declared capability contract must trigger renewed review before the broader access becomes effective

This keeps the manifest as a meaningful contract without turning install into a wall of worthless consent.

### 4. Grant model

The capability broker maintains persistent grant records.

Grant records are keyed by:

- installed app identity
- capability class
- scope
- optional resource subset
- grant state

Common scopes include:

- `one_time`
- `while_using`
- `always`
- `selected_items`
- `foreground_only`
- `background_allowed`
- `approximate`
- `precise`

Not every capability uses every scope. Expose should avoid presenting irrelevant choices just because the system can represent them.

The rule is:

- the OS stores rich policy internally
- the prompt only shows the smallest set of choices that matters for this resource

### 5. Picker-first access

Expose should reduce permission complexity by preferring brokered pickers over broad grants.

#### Photos

Default path:

- app launches the system photo picker
- user selects specific items
- app receives handles for those items

Broad library access remains available, but it should be a separate escalation path rather than the default.

#### Contacts

Default path:

- app launches the system contact picker
- user selects one or more contacts
- app receives scoped contact handles or snapshots

Many apps need "pick a person," not "read the user's entire address book."

#### Files

Default path:

- app launches import/export panels
- app receives file handles or persistent bookmarks

This should be the standard way for apps to move data in and out of their sandbox.

#### Location

Default path:

- first ask for foreground location while the app is visibly in use
- only ask for background location later if the app has a legitimate ongoing need

This mirrors iOS's general shape but should be presented more directly.

The design goal is not cleverer prompts. It is fewer broad prompts overall.

### 6. Architecture: broker as control plane, services as data plane

All app-to-service and service-to-service calls use Binder, per LLP 0013.

The enforcement model is split cleanly:

#### Capability broker responsibilities

- persistent grant storage
- system-owned permission prompts
- privileged-entitlement approval flows
- audit logs and "last used" records
- revocation
- lease issuance
- policy evaluation against app trust tier and declaration state

#### System service responsibilities

- derive caller identity from Binder
- validate lease or handle scope locally
- enforce resource-specific policy
- terminate active sessions when leases are revoked
- never trust app-supplied identity strings as authorization input

The broker should not sit on the hot path for every privileged operation. That would centralize too much failure and latency.

The pattern is:

1. app calls a system service over Binder
2. service derives the caller from Binder UID and install record
3. if the request lacks a valid lease or handle, the service asks the broker to resolve policy
4. the broker may present a system prompt
5. if approved, the broker issues a scoped lease
6. the service enforces future requests locally using that lease plus Binder caller identity

This keeps policy centralized without making the whole OS dependent on a single permission round-trip for every call.

### 7. Binder caller identity and lease validation

Binder caller identity is the canonical root of service-side authorization.

For every sensitive service request:

- the service obtains caller UID and PID from Binder
- the service maps that caller to the installed app identity
- the service evaluates any provided lease or object handle against that caller

The caller never gets to assert "I am app X" as an authority claim. Binder says who the caller is.

Every lease should be bound to:

- app install identity
- Binder UID
- target service or interface
- resource scope
- constraints
- expiry time or session lifetime
- grant generation or revocation state

This means a leaked lease reference is not sufficient by itself. The service still checks that the Binder caller is the app the lease was minted for.

Expose should treat the exact wire format as an implementation detail. The default representation should be an **opaque broker-issued capability reference**. Services may validate that reference through cached broker state, authenticated lease metadata, or another efficient mechanism. The important design point is the binding, not whether the on-wire bytes are an integer handle or a compact authenticated blob.

### 8. Runtime leases and object handles

Runtime authority should usually be short-lived and scoped.

Examples:

- a camera preview session lease valid while the app is foregrounded
- a microphone recording lease valid for one active session
- a foreground location lease
- a handle to three photos selected from the picker
- a persistent file bookmark approved through an import panel

Object handles are capabilities too. They should behave like narrowed authority objects, not like reopened ambient access to a whole subsystem.

The SDK should surface these naturally:

- ordinary permissioned APIs look like ordinary APIs
- picker flows return handles or objects
- escalation to broader access is explicit

### 9. Revocation model

Revocation must work while the app is running.

When a user changes a grant or the system revokes access:

- future lease issuance is denied immediately
- existing leases become invalid
- relevant services are notified

Service behavior should be:

- **stateless operations** fail on the next call
- **active streams or sessions** are terminated promptly
- **background work** loses authority at the next checkpoint, or immediately if safety-sensitive

This matters most for:

- camera
- microphone
- location
- keyboard
- accessibility
- VPN

For picker-based resources, revocation is narrower:

- broad browsing access is revoked immediately
- already issued handles remain valid only within their documented lifetime
- persistent handles or bookmarks can be revoked individually from settings

The system should not promise impossible retroactive guarantees such as "bytes already read are unread now." It should promise that authority disappears promptly and mechanically once revoked.

### 10. Privileged entitlements and special access

Privileged entitlements are handled through dedicated system-owned flows, not ordinary first-use prompts.

Flow:

1. the app declares the entitlement in its signed capability manifest
2. the app or user initiates an enable flow
3. the broker presents a dedicated approval UI explaining the power clearly
4. if approved, the broker records a persistent special-access grant
5. the relevant service re-checks the grant on bind, start, and after updates

Examples:

- keyboard replacement
- accessibility service
- always-on VPN
- background execution classes beyond normal suspend rules

Rules:

- privileged entitlements are never silently granted based on trust tier alone
- trust tier from LLP 0020 may affect friction and warnings
- self-signed apps may still be allowed, but the UI should make the risk legible and may require an explicit advanced-user confirmation
- some entitlements have system-wide exclusivity or clear active-owner indicators

Examples of exclusivity:

- one active default keyboard at a time
- one active VPN at a time

### 11. User-facing model

Expose should follow the best parts of iOS's permission UX while trying to be less confusing.

#### Prompting rules

- ask in context, at the moment the app tries to do the thing
- keep the prompt system-owned and visually consistent
- show only the choices that actually matter for that resource
- prefer narrow grants before broad ones

#### Settings surfaces

Expose should provide:

- a **per-app** permissions page
- a **per-capability** page listing apps with access
- a **Special Access** section for privileged entitlements
- usage history such as "last used camera 2 minutes ago"
- review and revocation for selected-item grants where practical

#### Domain defaults

- **Camera / microphone:** foreground, in-context prompt, persistent indicator while active
- **Photos:** system picker first, full library only as explicit escalation
- **Contacts:** contact picker first, full contacts only as explicit escalation
- **Files:** import/export panels and persistent bookmarks instead of broad filesystem visibility
- **Location:** foreground first, background only as a second-step request
- **Notifications:** simple first-use prompt

The platform should be opinionated here. If the default API path encourages narrow access, the permission model becomes simpler without losing power.

### 12. Relationship to trust tiers

This RFC depends on LLP 0020's trust model.

Rules:

- trust tiers do **not** bypass ordinary runtime permissions for user data
- trust tiers may affect warnings and approval friction for privileged entitlements
- the signed capability manifest remains part of the app's contract regardless of trust tier

A Directory-verified app still needs camera consent. A self-signed app can still be useful and installable. The difference is in how much unusual system power the platform is willing to grant and how strongly it warns before doing so.

### 13. Developer-facing API shape

Expose's public SDK should hide most of the machinery.

Preferred developer experience:

- call `Camera.startPreview()` rather than manually requesting a token
- call `Photos.presentPicker()` to get selected assets
- request background location only through an explicit escalation path
- declare special roles in metadata and trigger dedicated enable flows when needed

Developers should think in terms of:

- what they want to do
- when they need to escalate
- what kind of handle or object they receive back

They should not need to think in terms of raw permission bits or hand-built authorization headers.

## Alternatives considered

### Android-style manifest permissions as the primary model

Rejected. Broad manifest declarations create noisy install-time or coarse runtime consent and do not map cleanly to selected-item access or revocable session authority.

### Service-local permission systems with no shared broker

Rejected. This would produce inconsistent prompts, duplicate policy logic, weak auditability, and drifting user experience across services.

### Routing every privileged operation through the broker

Rejected. Too much latency, too much centralization, and too much blast radius if the broker stalls.

### Trust tier bypasses for ordinary permissions

Rejected. It would make the trust system feel like a backdoor around user consent and would contradict LLP 0020.

## Implementation plan

### Phase 1: Policy vocabulary and manifests

- finalize capability classes and scopes
- align the package capability manifest schema in LLP 0009 with the broker model
- define which powers are ordinary permissions versus privileged entitlements

### Phase 2: Broker and service library

- implement the capability broker service
- implement persistent grant storage and audit records
- build shared Binder-side validation libraries for system services

### Phase 3: Picker-first system surfaces

- ship photo picker, contact picker, and import/export panels as first-class brokered flows
- define object-handle lifetimes and persistence rules

### Phase 4: Special Access flows

- build dedicated settings and approval flows for keyboard, accessibility, VPN, and privileged background modes
- add system indicators and active-owner state where required

### Phase 5: SDK integration

- update Expose and Expo-facing APIs so ordinary app code uses the broker model without manual token handling
- make escalation paths explicit in the SDK

## Open questions

1. **Lease wire format.** Should services validate opaque broker IDs against local broker-backed caches, or should the broker mint compact authenticated lease blobs that services can validate directly?

2. **Contacts handle semantics.** Should selected-contact grants return immutable snapshots, live handles into the contacts database, or both?

3. **Enterprise policy overlay.** How should managed-device or work-profile policy restrict or pre-grant capabilities without corrupting the core user-facing model?

4. **Cross-app delegation.** Should Expose eventually support explicit one-app-to-another capability delegation, or should that wait until after the base broker model is stable?
