# LLP 0078: Device Authentication — Biometrics and Passcode

**Type:** RFC
**Status:** Draft
**Systems:** Security, Authentication, UX, Compositor, Runtime
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Related:** LLP 0012, LLP 0020, LLP 0021, LLP 0056, LLP 0066, LLP 0069, LLP 0070, LLP 0077

## Summary

This RFC defines how a user authenticates to an Exposé device — at the lockscreen, for high-value actions, and for capability grants to apps and agents. The proposed design:

1. **Passcode is the root of trust.** Biometrics are always layered over a passcode and cannot be enrolled without one. Without a passcode configured, the device has no lock at all.
2. **Three strength tiers** — `Strong`, `Weak`, and `Convenience` — determine what a factor is allowed to do. Only `Strong` factors and the passcode can release keystore keys, unlock credential-encrypted storage, or authorize sensitive actions.
3. **Biometric data never leaves the secure world.** Enrollment, template storage, and matching all happen in the TEE or discrete secure element. The normal world only ever sees short-lived `AuthTokens`, signed by the credential service and bound to a specific challenge.
4. **Lockscreen unlock and action authorization are distinct.** Dismissing the lockscreen is one operation; authorizing a specific capability (payment, passkey assertion, agent grant, settings change) is another, with its own system-owned UI and its own freshness requirements.
5. **Wake → unlock is a racing pipeline, not a sequence.** Face, fingerprint, and the passcode keypad are all armed in parallel on wake. Whichever succeeds first releases the unlock token. This is a natural extension of LLP 0056.
6. **Mandatory fallback-to-passcode triggers.** Before-first-unlock (BFU), inactivity timeout, N failed biometric attempts, lockdown mode, post-OTA, and bootloader state changes all force the user back to the passcode.
7. **Lockdown mode is a first-class, one-gesture feature.** It disables biometrics until the next passcode entry, for border crossings, protests, police encounters, and any context where the user wants to deliberately raise the friction.
8. **Agent authorization flows through the same surface.** Agents (LLP 0069) never forge biometric presence. An agent that wants to act on a gated capability asks the user, and the user authorizes through the same system-owned prompt a first-party app would see.
9. **Auditable auth log.** Every biometric match, passcode entry, and `AuthToken` issuance is recorded in a user-visible log. Unlike iOS and Android, users can see exactly what has authorized what.
10. **Honest degraded state.** If the bootloader is unlocked or the secure hardware is operating in a reduced mode, Settings says so plainly and attestation reports it truthfully, per LLP 0020.

The product goal is that Exposé authentication feels at least as fast and smooth as iOS Face ID on a Pixel-class device, while being more transparent, more honest about its failure modes, and less hostile to advanced users.

## Motivation

Authentication is the most frequent security interaction on a phone. A modern user unlocks their device dozens to hundreds of times a day, authorizes payments, approves passkey assertions, and grants capabilities to apps — all through the same small set of primitives: a face, a finger, a passcode.

Both major platforms have strong pieces but neither gets the whole picture right:

- **iOS** has the best-feeling biometrics in the industry. Face ID is fast, the animations are honest, and the fallback to passcode is well-handled. The weaknesses are transparency (you cannot see what the system did on your behalf), extensibility (no way for a third-party agent to request authorization without forging UI), and lockdown (Apple's exists but is buried).
- **Android** has the strongest architectural model — Class 1/2/3 tiers, `AuthToken` plumbing, Gatekeeper, Weaver, and StrongBox — but the user-visible experience is wildly inconsistent across OEMs. Some vendors ship "face unlock" that is a camera-only match not bound to keystore release, and users cannot tell. The biometric prompt is a mandatory API but OEMs skin it inconsistently.
- **Both** fail to give the user an audit trail. Both also mostly treat "unlock the screen" and "authorize this specific action" as the same thing, which leads to confusion about when a recent unlock is enough and when something fresher is needed.

Exposé's opportunity:

1. **Get the speed right.** Use LLP 0056's wake/unlock pipeline to make this faster than stock. Race the sensors. Warm the lock surface early. Release the token the moment any strong factor matches.
2. **Get the architecture right.** Borrow Android's tier model and `AuthToken` plumbing, but wire it into Exposé's own capability broker (LLP 0021) rather than a skinned AOSP path.
3. **Get the transparency right.** Make the log visible. Make the strength tier of every factor obvious. Make degraded state honest.
4. **Get the agent story right.** Per LLP 0069, agents are first-class citizens, but they must never be able to impersonate user presence. Define that boundary clearly.
5. **Get the naming right.** Apple owns "Face ID" and "Touch ID." Exposé needs its own names that convey the model clearly without trading on their trademarks.

## Design

### 1. Threat model

This RFC inherits the threat model from LLP 0012 and does not attempt to restate it in full. The specific properties this design must preserve:

- **Device theft while locked** must not reveal credential-encrypted storage contents.
- **Biometric templates must never be extractable** from the device, including by a compromised normal-world kernel.
- **Biometric matching must be rate-limited in hardware**, not in software — lockout counts are maintained in the secure world.
- **Passcode verification must be rate-limited in hardware**, with exponential backoff enforced by Gatekeeper/Weaver or the equivalent adapter.
- **An unlock on device A must not unlock device B**, even if the user has both paired. Cross-device continuity (LLP 0022) is a separate trust relationship.
- **A captured `AuthToken` must be useless off-device and after its TTL.**

Threats explicitly out of scope for this RFC:

- State-level physical attacks (decapping, invasive fault injection, advanced side-channel work) — deferred per LLP 0012.
- Coerced-consent attacks where the user is physically forced to authenticate. Lockdown mode helps, but the full problem is unsolvable at the device layer.
- Modem and baseband authentication — handled separately in LLP 0019.

### 2. Authentication factors and strength tiers

Exposé recognizes three factor types and three strength tiers. Every concrete factor on a device has exactly one type and exactly one tier.

#### Factor types

- **Knowledge** — something the user knows. The passcode (numeric PIN or alphanumeric passphrase) is the only knowledge factor at v1.
- **Inherence** — something the user is. Face and fingerprint are the inherence factors at v1.
- **Possession** — something the user has. Not used for device unlock at v1, but reserved for future cross-device continuity flows (paired watch, paired laptop).

#### Strength tiers

Exposé borrows the three-tier model from Android's `BiometricManager` and names it plainly.

##### Strong

A `Strong` factor can:

- release keystore keys gated on user authentication
- unlock credential-encrypted (CE) storage
- authorize payments and passkey assertions
- satisfy any freshness requirement for action authorization

Technical requirements for `Strong` status:

- the matcher runs entirely in the secure world (TEE or SE)
- the false-accept rate is below a defined threshold (inherited from Android's `Class 3` thresholds as a starting point — to be validated per sensor)
- rate limiting is enforced in hardware
- the factor's `AuthToken` is signed by the credential service's HMAC key, bound to a challenge, and carries the device's boot state at token issuance
- the factor has been enrolled while the device was in the post-boot authenticated state

The passcode is always `Strong`. On Pixel 10 Pro XL, the under-display fingerprint sensor and the camera-based face unlock both qualify as `Strong` on stock and should on Exposé once the Trusty host-side glue is in place. On Nothing Phone 4a Pro, the fingerprint sensor qualifies as `Strong` if QTEE-backed matching is reachable via `qcomtee`; its camera-only face unlock almost certainly does not.

##### Weak

A `Weak` factor can:

- dismiss the lockscreen
- satisfy low-value app-requested "user present" prompts
- release nothing cryptographic, ever

`Weak` factors exist because some hardware cannot support `Strong` face matching (no depth sensor, no IR, no constant-time matcher). On those devices, a camera-based face unlock may still be useful as a convenience — but the user must see clearly that it is weaker. A `Weak` factor can never be the sole path to keystore release, payment authorization, or passkey assertion.

##### Convenience

Reserved for environmental signals like "on-body detection" or "trusted location." **Exposé will not ship any `Convenience` factors in v1.** This tier exists so that future additions have a place to live without silently expanding what `Weak` is allowed to do. Any proposal to add a `Convenience` factor goes through its own RFC.

#### Composition rules

- Every device must have exactly one passcode. There is no such thing as an Exposé device with biometrics but no passcode.
- A device may have 0, 1, or multiple biometric factors enrolled. Multiple fingerprints are fine. Multiple enrolled faces are an open question (see §14).
- If any `Strong` biometric is enrolled, the passcode becomes required periodically (see §8) but not on every unlock.
- If no biometric is enrolled, the user must enter the passcode for every unlock.
- A `Weak` factor cannot stand in for a `Strong` factor anywhere that a `Strong` factor is required.

### 3. The credential service and AuthTokens

A single system daemon, `credentiald`, owns the normal-world side of authentication. It is the only process that:

- holds the HMAC key used to sign `AuthTokens` (itself rooted in the secure world)
- talks to the secure-world credential TA (Gatekeeper or its Exposé adapter) to verify passcodes
- talks to the biometric TAs to trigger matches and receive their signed results
- issues `AuthTokens` to other system services and apps through the capability broker

No other process ever touches the raw passcode, and no other process ever instructs the biometric TAs directly. Apps that need to prompt for authentication go through the capability broker (LLP 0021), which calls into `credentiald`, which raises the system auth UI (see §6).

#### AuthToken structure

An Exposé `AuthToken` is a compact signed record containing:

| Field | Purpose |
|---|---|
| `version` | Format version |
| `challenge` | 64-bit value bound to the specific operation being authorized |
| `user_id` | The Exposé account that authenticated (always 0 for single-user v1, reserved for future) |
| `authenticator_id` | Which concrete authenticator issued the match (enables revocation per-authenticator) |
| `authenticator_type` | `PASSCODE`, `FINGERPRINT`, `FACE`, etc. |
| `strength` | `STRONG` or `WEAK` |
| `issued_at_boot_ms` | Monotonic time since boot at issuance |
| `wall_time_ms` | Wall clock at issuance (best effort, for audit only) |
| `boot_state` | Verified boot state snapshot at issuance (see LLP 0012) |
| `mac` | HMAC-SHA256 over the above, keyed on the secure-world HMAC key |

This intentionally mirrors Android's `HardwareAuthToken` — it is the piece of the Android authentication model that most cleanly translates to Exposé, and keeping the semantics aligned lets Exposé reuse vendor TA transports without semantic translation layers.

Tokens are never stored. They are presented once to the consumer (keystore, payment service, capability broker) and discarded.

#### Consumers

- **Keystore** checks that the token was issued recently enough for the key's `authValidityDuration`, and that the `strength` matches the key's requirement.
- **CE storage unlock** happens exactly once per boot cycle, from a fresh passcode entry. Biometrics cannot perform the initial CE unlock.
- **Capability broker** records the token's `authenticator_type`, `strength`, and `issued_at_boot_ms` on the capability grant so that the grant itself carries a freshness claim downstream.

### 4. Enrollment

Enrollment is always initiated from Settings and always requires a recent passcode entry (≤ 60 seconds old) before starting. Enrollment cannot be initiated while the device is in lockdown mode, BFU state, or a reduced-power authentication mode.

#### Passcode enrollment

First-run setup prompts for a passcode before anything else. The UI is clear about:

- minimum length and strength (6+ digits or 4+ characters with no trivial sequences)
- the fact that this is the root of trust and cannot be recovered if forgotten
- the fact that all biometrics are built on top of it

Changing the passcode re-derives all keys wrapped by the old passcode. The old passcode must be entered successfully before the new one can be set. There is no "I forgot my passcode" flow that preserves data — only a wipe-and-restart.

#### Biometric enrollment

Biometric enrollment is a dedicated system UI that:

1. Shows the user what kind of factor they are enrolling and its strength tier.
2. For face enrollment: a guided capture that moves the user's head through a set of angles and lighting conditions, entirely inside the secure world's capture pipeline.
3. For fingerprint enrollment: repeated captures of the finger at different orientations, also entirely inside the secure world.
4. Confirms the enrollment with a test match before committing.

Templates are written to secure-world storage. The normal world sees only an opaque `authenticator_id` handle.

#### Deletion

Users can remove any biometric at any time from Settings with no extra friction. Removing a biometric invalidates any keystore keys bound specifically to that `authenticator_id`; keys bound to "any strong authenticator" are not affected.

### 5. The unlock pipeline

This section extends LLP 0056 with the authentication-specific stages.

#### Wake → arm

When wake fires (button, lift, tap), `credentiald` arms all available authenticators in parallel:

- the face matcher is told to start a single-shot match with a short deadline (~1.5s)
- the fingerprint matcher arms its sensor; the UDFP target is rendered on the lock surface
- the passcode keypad is composited but hidden behind the lock surface, ready to reveal on swipe-up

These happen concurrently with the wake/display/brightness stages from LLP 0056. The arming itself must be cheap — it is done speculatively on every wake, even if the user ends up not unlocking.

#### Race to first success

Whichever authenticator returns a `Strong` match first wins:

- face match → `AuthToken` issued → compositor plays unlock transition
- fingerprint match → `AuthToken` issued → compositor plays unlock transition
- passcode entry (user explicitly chose this path) → `AuthToken` issued → unlock

The second and third authenticators are cancelled as soon as the winner reports. A `Weak` face match does **not** win a race against a still-pending `Strong` path; it only dismisses the lockscreen if there is no stronger option available, and it never issues a token that satisfies a `Strong` requirement.

This racing approach is the main latency win over iOS, which only runs Face ID at a time. On Pixel hardware with both UDFP and camera-based face, the user's finger is often on the sensor before the face matcher completes, and Exposé should take the win.

#### Fallthrough

If every armed `Strong` authenticator fails (face times out, no finger, or N failed attempts), the lock surface reveals the passcode keypad. The user can also reveal the keypad at any time with an explicit gesture, bypassing biometrics entirely — useful in low-trust contexts and a lightweight alternative to full lockdown mode.

#### Measurement

LLP 0056 already defines the stage budgets. This RFC adds two authentication-specific signals to the golden scoreboard:

- `biometric_arm_to_match` — time from wake to first successful biometric match
- `token_issue_to_unlock_complete` — time from `AuthToken` issuance to the first live post-unlock frame

### 6. Lockscreen unlock vs. action authorization

These are different operations with different semantics. The biggest UX improvement Exposé can make over iOS and Android is refusing to blur the line.

#### Lockscreen unlock

Dismissing the lockscreen:

- requires any `Strong` factor or a `Weak` factor (if no `Strong` factor is available or the user chose `Weak`)
- releases an `unlock token` with a long TTL (e.g. 4 hours) that represents "the device is in the unlocked state"
- unlocks CE storage (first unlock after boot only)
- releases lockscreen-gated content (notifications revealed, widgets become interactive)

#### Action authorization

A specific capability grant:

- is always mediated by the capability broker (LLP 0021)
- always surfaces a system-owned prompt, never an app-drawn one
- is scoped to exactly one capability (one payment, one passkey assertion, one settings write, one agent grant)
- has its own freshness requirement, set by the capability, typically measured in seconds
- can demand `Strong` only, or `passcode only` regardless of the current unlock state

The system auth prompt for action authorization is a distinct surface, not a copy of the lockscreen. It always shows:

- the app or agent that initiated the request
- the exact capability being authorized (human-readable)
- the strength tier being requested
- a cancel affordance that always works

A common failure mode on other platforms is that apps race to draw fake biometric prompts and harvest credentials. Because the Exposé auth prompt is drawn by the compositor in a surface no app can touch (same category as the OAuth browser in LLP 0077 §576), this class of attack is not possible.

### 7. Fallback to passcode — mandatory triggers

Biometrics are disabled and the passcode is required in all of the following cases. These are non-negotiable — no app, agent, or setting can disable them.

| Trigger | Rationale |
|---|---|
| **Before-first-unlock (BFU)** | CE storage key is still sealed. Only the passcode can unwrap it. |
| **After reboot** | Same as BFU. |
| **After OS update or OTA** | Attestation environment may have shifted; force a known-good root auth. |
| **After bootloader state change** | Any change in verified boot state invalidates the current trust posture. |
| **Lockdown mode active** | User has explicitly requested this friction. |
| **Inactivity: 48h since last passcode entry** | Periodic re-proof of the root credential, so users don't forget it. |
| **Inactivity: 4h since last successful unlock** | Rolling window. |
| **5 failed biometric attempts in a row** | Standard rate limiting. |
| **Biometric sensor reports a fault** | Fail closed. |
| **Remote lock from paired device** (future) | Bound to LLP 0022. |

The 48h and 4h numbers are initial values and should be tunable per device class through LLP 0054's calibration process. They should never be user-configurable upward.

### 8. Lockdown mode

Lockdown is a single-gesture, single-button feature. It is reachable from:

- a power button long-press item ("Lockdown")
- a Settings toggle
- a quick-settings tile (if the user enables it)

When active:

- all biometrics are disabled; the next unlock must be the passcode
- notifications are hidden on the lockscreen regardless of per-notification settings
- the auth prompt for any capability grant demands passcode, not `Strong`
- agent capability grants are blocked entirely until the user exits lockdown

Lockdown clears automatically after the next successful passcode entry. The user can also cancel it explicitly from Settings.

Lockdown mode is a first-class OS feature, not a hidden power-user setting. Border crossings, protests, and encounters with law enforcement are legitimate use cases and Exposé's stance is that protecting the user in these contexts is part of the job.

### 9. Agent authorization

LLP 0069 makes agents first-class citizens of Exposé. This RFC answers the question: how does an agent prove the user is present and consenting?

The short answer: it doesn't. The user does, directly.

Concretely:

- Agents cannot mint `AuthTokens`, trigger biometric matches, or see the passcode.
- When an agent wants to act on a capability that requires user authorization, it calls into the capability broker, which raises a system auth prompt identifying the agent and the specific requested capability.
- The prompt is drawn by the compositor in a surface the agent has no ability to observe or manipulate. The agent sees only the grant result, not the prompt itself.
- The grant is scoped to the specific capability and has a short TTL. Granting "send this message" does not grant "send any message."
- Some capabilities can be pre-authorized with a durable grant ("this agent may always send messages to this contact"), but that durable grant itself had to be created through the same system auth prompt.
- In lockdown mode, no new agent grants of any kind are allowed.

This is strict by design. A general-purpose on-device agent is powerful enough that the friction of explicit user authorization is a feature, not a bug. Exposé's position is that the cost of asking is acceptable.

An interesting open question is whether an agent should be able to *request* a biometric prompt on a regular schedule to keep a long-running task authorized. The current default answer is no: the agent must re-request authorization when its existing grant expires, and the user decides each time.

### 10. Passkey and keystore integration

Exposé's passkey implementation (bound to LLP 0077's account framework) uses the same pipeline:

- WebAuthn/FIDO2 keys are generated and stored in the keystore with `authValidityDuration = 0`, meaning every assertion requires a fresh user authentication.
- When a relying party requests an assertion, the capability broker raises a system auth prompt that identifies the relying party, the account, and the action.
- A successful `Strong` or passcode match releases a fresh `AuthToken`, which the keystore consumes to unlock the key for exactly one signature.
- The assertion is computed in the secure world and returned to the normal world.

Apps can request keystore keys with either a specific `authenticator_id` binding (this key requires *this* fingerprint) or a generic `Strong` binding (any `Strong` authenticator). Passkeys default to the generic binding; apps with unusual threat models can opt into specific binding.

### 11. Auditable authentication log

Exposé maintains a user-visible `authlog` that records every authentication event:

- authenticator type and strength
- wall-clock time
- the capability that was authorized (for action auth) or `device-unlock` (for lockscreen unlock)
- the app or agent that requested it, when applicable
- success or failure (with failure reason category, not details that could leak template info)

The log is stored in CE storage, viewable from Settings, and exportable. Users can search it, filter it, and see patterns. "Why did my bank app authorize a payment at 3:47 AM?" has an answer.

Neither iOS nor Android exposes anything like this. It is a straightforward Exposé differentiator and genuinely useful. It also pairs naturally with LLP 0069's agent introspection: the agent audit trail and the auth audit trail are two views of the same underlying event stream.

### 12. Honest degraded state

Per LLP 0020, Exposé does not lie about its security posture. Applied to authentication:

- If the bootloader is unlocked, Settings says so on the main authentication screen, not buried three menus deep.
- If a biometric sensor is operating in a reduced mode (e.g. sensor firmware downgraded, secure-world component unavailable), that sensor reports its strength honestly — degraded from `Strong` to `Weak`, or unavailable entirely.
- The auth log records the boot state at token issuance, so post-hoc the user can see whether their auth events happened on a fully verified boot or not.
- Attestation continues to reflect reality, per LLP 0012 §6.5. Exposé does not try to spoof a stock verified boot state.

This is the honest alternative to the AOSP "safety net" style of hiding custom ROM state.

### 13. First-run setup flow

The first-run experience establishes authentication in a clear order:

1. Language and region.
2. Network.
3. **Passcode.** Mandatory. Clear language: "Your passcode is the root of your device's security. You will enter it every so often even after you set up biometrics. If you forget it, there is no way to recover your data."
4. **Fingerprint enrollment.** Offered, optional. User sees its strength tier.
5. **Face enrollment.** Offered, optional. User sees its strength tier (and that it is `Strong` or `Weak` on this particular hardware).
6. Lockdown mode explanation and quick-settings tile offer.
7. (Continues to Exposé account setup, LLP 0077.)

Critically, the user sees the strength tier of each biometric option during setup. On hardware where face unlock is `Weak`, the user is told so, with plain language about what that means.

### 14. Naming

Working names used in this document:

- **Passcode** — the knowledge factor. Unambiguous and avoids the Apple-specific "passphrase" connotations.
- **Face Unlock** — the face inherence factor. Descriptive, not a trademark.
- **Fingerprint** — the fingerprint inherence factor. Descriptive, not a trademark.
- **Lockdown** — the hostile-context mode. Common term, widely understood.
- **Strong / Weak / Convenience** — the strength tiers. Borrowed from Android's terminology because it's already the right name.

Naming is deferred to a pre-ship bikeshed. The important constraint is that whatever names Exposé ships with must:

1. Avoid any Apple or Google trademark.
2. Convey the strength tier somewhere obvious (not just in Settings fine print).
3. Not suggest a property the hardware cannot actually deliver.

## Alternatives considered

### Make biometrics the primary factor and passcode a fallback

Rejected. This is roughly what Apple does in practice, and it works for Apple because Face ID is very good. It does not work architecturally: the passcode must be the cryptographic root because CE storage needs to be unsealed from a value only the user knows, before any sensor has a chance to match. Framing biometrics as the primary factor obscures this and leads users to think they "have biometrics set up" as if that replaces the passcode, when it never does.

### Adopt Android's `BiometricPrompt` API directly

Rejected. Exposé can borrow the semantic model (Class 1/2/3, `HardwareAuthToken`, separation of authenticator IDs) without also inheriting AOSP's HAL plumbing and fragmented OEM theming. The wire-level compatibility with Android's keystore tokens is valuable for the TEE adapter layer; the user-facing API should be Exposé's own, consistent with LLP 0021.

### Allow apps to draw their own biometric prompts

Rejected. Exposé categorically does not let apps draw anything that looks like a system auth surface. This class of phishing attack is one of the reasons the OAuth browser in LLP 0077 is a privileged system surface, and the same reasoning applies here.

### Skip face unlock on devices where it cannot reach `Strong`

Considered. This would be cleaner in some ways — no confusing `Weak` tier, no risk of users thinking they have strong face auth when they don't. Rejected for v1 because `Weak` face unlock is still genuinely useful as a convenience layer, provided its limitations are clearly communicated. This decision can be revisited if real-world feedback shows that users misunderstand the distinction in practice.

### Use "trusted location" or "on-body" as `Convenience` factors

Rejected for v1. Both have been tried on Android and both have produced security surprises. The `Convenience` tier exists as a placeholder for future proposals, but Exposé ships with no `Convenience` factors at v1.

### Allow the agent to stand in for the user on a schedule

Rejected for v1. Agents must re-request authorization when their grants expire. Making this convenient is a reasonable future goal, but the default must be that the user decides each time.

### Single-modality unlock (no racing)

Rejected. Racing face and fingerprint is the right design on hardware that has both. The power cost is small (sensors are armed only briefly on wake) and the latency win is meaningful.

### Pixel-first implementation sequence

Considered and rejected for this RFC. LLP 0012 §9 recommends starting the security subsystem on Pixel because Trusty is documented and the custom-ROM precedent is strong. That argument is correct for security *research* — understanding the hardware, validating attestation behavior, and proving that a non-stock OS can still reach the vendor TAs. But for the authentication *implementation sequence*, the more important property is that the device people are actually holding becomes pleasant to use as quickly as possible. LLP 0016 makes Nothing Phone the primary bring-up device, and authentication should follow that prioritization. Pixel adapters arrive in Phase 4 and 5, close enough behind that the security research work is not starved. See the implementation plan preamble for the full argument.

## Implementation plan

### Device prioritization

LLP 0012 §9 suggested starting the security subsystem on Pixel because Trusty is documented and the custom-ROM precedent is strong. This RFC takes a different position for the authentication implementation sequence specifically: **Nothing Phone (4a) Pro is device #1 for the auth stack**, matching the overall bring-up priority in LLP 0016. The reasoning:

1. **Daily-driver value.** Authentication is one of the features that makes a device actually usable. Whoever is dogfooding Exposé will be holding a Nothing phone first; making that device pleasant to use is a higher priority than mapping Pixel's Trusty internals.
2. **Front-load the risk.** The QTEE transport via `qcomtee` is the less-understood path. Doing it first flushes out the unknowns while there is still room to adjust the service boundary in `credentiald`, rather than discovering the surprises after the Pixel adapter has already calcified the interfaces.
3. **Security research can proceed in parallel.** The Pixel adapter remains important as a validation target for attestation, StrongBox-class properties, and as the platform where LLP 0012's deeper security research happens. That work is not blocked by moving Pixel later in this sequence — it happens alongside the Nothing bring-up, not after it.
4. **Fingerprint is a cleaner first biometric than face.** On Nothing, fingerprint via QTEE is architecturally straightforward (sensor + TA matcher + signed result). Face on Nothing is probably camera-only `Weak` or cut entirely, so it does not belong in the early phases regardless.

The consequence is that `Strong` face unlock — the Pixel-exclusive capability — arrives later than it would under a Pixel-first plan. That is an acceptable tradeoff: face unlock is a convenience layer over the already-working passcode + fingerprint path, not the foundation of the security model.

### Phase 1 — `credentiald` and the passcode-only path (Nothing)

- Define the `AuthToken` format.
- Implement `credentiald` as a device-agnostic daemon with a pluggable adapter interface.
- Implement the Nothing adapter for secure-world passcode verification: `qcomtee` transport, Gatekeeper-equivalent TA invocation, HMAC key rooted in QTEE-backed storage.
- First-run setup with passcode enrollment.
- Lockscreen unlock with passcode only (no biometrics yet).
- CE storage unlock on first successful passcode entry.
- Auth log MVP.

### Phase 2 — Fingerprint on Nothing

- Nothing fingerprint adapter (QTEE-backed matcher, signed result returned to `credentiald`).
- Fingerprint enrollment UI.
- Race pipeline: fingerprint + passcode keypad armed in parallel on wake, per §5.
- Strength tier reporting in Settings, with truthful labeling if the matcher cannot reach `Strong`.

### Phase 3 — Action authorization, keystore binding, and lockdown (Nothing)

- Capability broker integration (LLP 0021).
- System auth prompt surface (compositor-owned, unspoofable).
- Keystore `authValidityDuration` enforcement.
- Passkey integration (LLP 0077).
- Lockdown mode with quick-settings tile.
- Fallback-to-passcode trigger enforcement (BFU, inactivity, failed attempts).

At the end of Phase 3, Nothing Phone is a daily-drivable device for the auth use cases people care about: unlocking, paying, signing in with passkeys, and triggering lockdown mode. Further phases add Pixel parity and extend the feature surface.

### Phase 4 — Pixel adapters (passcode + fingerprint)

- Pixel passcode adapter: Trusty host-side path to the existing Gatekeeper TA, not a generic `/dev/tee*` assumption per LLP 0012 §6.
- Pixel UDFP adapter.
- Attestation validation on Pixel to confirm `Strong` fingerprint on real hardware.
- Settings parity.

### Phase 5 — Face unlock on Pixel

- Pixel face adapter (Tensor + Trusty host-side pipeline).
- Face enrollment UI.
- Full face + fingerprint + passcode race per §5.
- Integration with LLP 0056 wake/unlock pipeline benchmarks.
- Decide whether to ship Nothing face unlock as `Weak` or omit it entirely; if shipping, add the Nothing face adapter here.

### Phase 6 — Agent authorization and full audit surface

- Agent grant flows (LLP 0069).
- Full auditable auth log surface in Settings.
- Export and search tools.
- Continuity unlock hooks for LLP 0022 (future).

## Open questions

1. **Multiple enrolled faces.** iOS allows one primary and one "alternate appearance." Android typically allows one. Exposé should decide whether to allow multiple distinct enrolled faces, and if so, how to name them. Families sharing a device is a real use case, but so is the security cost of more templates in the matcher.
2. **Passcode length policy.** The minimum is 6 digits or 4 alphanumeric. Should Exposé prompt for a stronger passcode based on threat signals (e.g., enterprise enrollment, presence of certain apps)?
3. **Duress passcode.** Some security-focused OSes offer a "duress" passcode that wipes the device or enters a decoy state. Strong opinions both ways. This RFC defers the decision.
4. **Face unlock in low light.** Camera-only face unlock degrades in low light. Should Exposé refuse to match below a luminance threshold rather than raising the FAR? Probably yes, but needs per-sensor calibration.
5. **`authValidityDuration` defaults for the system keystore.** What is the right default for keys that opt into "any `Strong` within N seconds"? Apple uses small numbers (~30s) for Apple Pay. Exposé should pick a default that matches user expectations.
6. **How does attestation reflect `Weak` factor use?** If a passkey assertion is gated on `Strong` auth but the device only has `Weak` face unlock available, the assertion should fail — but the failure path must be legible to the relying party and the user.
7. **Continuity unlock from paired devices.** LLP 0022 sketches this. When a paired device "presence attests" the user, does that count as any strength tier, or is it always `Weak` because it isn't really a local inherence factor?
8. **Lockdown mode shortcut placement.** Power button long-press is standard on iOS and Android, but some Pixel devices use the power long-press for the assistant. Need per-device UX calibration (LLP 0054).
9. **First-run face enrollment on sub-`Strong` hardware.** Should Exposé skip the face enrollment step entirely on hardware where face unlock would be `Weak`, to avoid encouraging a weak factor? Or show it with a clear label? Current lean: show it, label it, let the user decide.
10. **Agent-initiated reauthorization.** Is there a narrow case where an agent should be allowed to request a silent refresh of a grant it already held (e.g., renewing within a session), versus always requiring a fresh user prompt? If so, define it tightly.

## Sources and related work

- [Android Biometric authentication](https://source.android.com/docs/security/features/biometric) — classes, `BiometricPrompt`, strength requirements
- [Android `HardwareAuthToken`](https://source.android.com/docs/security/features/authentication#HATs) — token structure this RFC's `AuthToken` mirrors
- [Apple Platform Security: Face ID, Touch ID, passcodes](https://support.apple.com/guide/security/face-id-touch-id-passcodes-sec9479035f1/web) — the benchmark UX to meet or exceed
- [GrapheneOS authentication model](https://grapheneos.org/features#auditor) — prior art for honest attestation and lockdown-like features
- LLP 0012 — Hardware security and TEE architecture (threat model, adapter strategy)
- LLP 0020 — App trust and developer identity attestation (truthful degraded state)
- LLP 0021 — Capability broker and system service model
- LLP 0056 — Wake, unlock, and first-interaction latency (the pipeline this extends)
- LLP 0066 — Filesystem and partition layout (CE storage lifecycle)
- LLP 0069 — Agent-native operating system (agent authorization rules)
- LLP 0070 — Notifications (lockscreen privacy for notification content)
- LLP 0077 — Accounts and identity framework (passkeys, privileged system surfaces)
