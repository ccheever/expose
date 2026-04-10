# Review of LLP 0085: System Clipboard

**Reviewer:** GPT-5 Codex
**Date:** 2026-04-10

## Overall Assessment

The revised draft is materially better. The earlier large-payload and non-text paste problems are mostly addressed: the handle-based read path is the right shape, the generic paste-target model closes the text-only gap, and background writes are now much tighter.

The remaining issues are narrower, but there are still a few important behavioral gaps.

## Findings

### 1. Non-syncable and sensitive clips leave remote devices with stale clipboard state

Continuity now omits custom-only clips and other non-syncable clips from outbound sync, which is fine, but it does so by sending nothing at all. That means peer devices retain the previously synced clipboard state instead of learning that the newest active clip is local-only. The same issue applies to sensitive clips, which are explicitly excluded from sync.

As a result, after the user copies a custom-only object or a sensitive password on device A, device B can still paste the older previously-synced clipboard item. That is surprising at best and actively misleading at worst.

### 2. Lazy remote payloads are now fetched on any foreground read, not just paste

LLP 0022's model says lazy clipboard data is fetched on paste. But LLP 0085's inbound flow now says the fetch happens "when an app reads this representation," and foreground programmatic reads are explicitly allowed with only an indicator.

That broadens the behavior significantly: any foreground app can trigger network fetch of remote clipboard data without a user paste gesture. This is inconsistent with the fetch-on-paste rationale in LLP 0022 and needs to be either embraced explicitly or narrowed back to paste-token redemption.

### 3. The `BestEffort` model still allows an undefined "successful but empty" write

The new `Required` / `BestEffort` distinction is a good improvement, but the RFC never states whether a write request is allowed to contain only `BestEffort` representations. If it is allowed, and all of them fail ownership transfer, the current wording does not say whether the write fails or succeeds with an empty stored clip / no-op receipt.

The document should require at least one `Required` representation or otherwise say that a write only succeeds if at least one representation is actually stored.

## Suggestions

- Send a continuity tombstone / unsyncable update when the active clip becomes local-only or sensitive, so peers stop advertising stale remote clipboard state.
- Decide whether lazy remote payload fetch is allowed for indicator-gated foreground reads, or restricted to paste-token redemption.
- Require at least one stored representation for a successful write, or require at least one `Required` representation in every write request.
