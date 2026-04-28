# Review of LLP 0119: Maximal iOS Compatibility Strategy

**Reviewer:** Claude Opus 4.7
**Date:** 2026-04-28

## Overall Assessment

The document does the most important thing right: it draws a hard line between
ingest/audit/source-rebuild (the product) and binary execution (a research
lane), and it gives Expose vocabulary for talking about iOS compatibility
without overclaiming. The compatibility ladder, audit-first phasing, and
Mac-assisted neutral export compose cleanly with LLP 0061. The "Product
Language" section in particular is the kind of thing other platforms regret not
writing down.

The main weaknesses are governance and trust-model precision around the new
artifact types this LLP introduces — audit reports, compatibility passports,
migration recipes, neutral manifests, differential traces, corpus entries.
Each is introduced as a clear product idea, but most appear without committing
to signing, retention, takedown, ownership, or who consumes them downstream.
There is also a soft spot in legal/IP discipline at the audit pipeline, which
ingests substantially the same kinds of inputs as the binary lab but applies a
much weaker "authorized" attestation.

A few design knobs (StoreKit mapping, SwiftUI lowering, conformance harness)
are introduced as recurring gates without committing to a path. They are
likely to become blockers for the phases that depend on them.

## Findings

### 1. The audit pipeline imports IPAs with weaker IP discipline than the binary lab

The Binary Lane Red Lines (section "Binary Lane Red Lines") apply tight rules
to inputs: developer-owned, unencrypted, not FairPlay, not dependent on copied
Apple frameworks, etc. The Artifact Intelligence Pipeline ("Artifact Rights,
Privacy, and Retention") uses a softer construction — "explicit rights
attestation from the uploader" — for largely the same input class.

The asymmetry is hard to defend. An IPA that is too risky to *load* in a
sandboxed lab is not obviously safe to *parse, classify, and corpus-mine* in
the cloud. Mach-O parsing pulls Apple-derived strings, symbols, and Swift
runtime fingerprints into the audit report; storyboards and asset catalogs
embed Apple-derived schemas; entitlement strings include Apple-defined keys.
Even an "anonymized" corpus entry derived from a unique app may be
reverse-identifiable from a fingerprint, which the document acknowledges only
in the aggregation-threshold rule.

Recommendation: import the binary-lab red lines into the audit pipeline as a
floor. At minimum, cloud audit should refuse FairPlay-protected artifacts,
refuse private-framework-only artifacts, and require a stronger attestation
than "rights to analyze" — closer to "the uploader is the rights-holder or has
written authorization from the rights-holder." Local audit can be more
permissive because it never produces a shareable corpus entry.

Also: the "anonymized corpus entries must be derived from reports, not raw
artifacts" rule is good but underspecified. A worked example showing what a
corpus entry actually looks like, alongside the redaction rules, would close
the gap. Consider naming this artifact and giving it its own schema.

### 2. The compatibility passport names a signature without naming a trust root

Passports are described as "signed" portable summaries that developers can
attach to issues, PRs, directory submissions, or partnership conversations.
The signature is load-bearing — it is what makes a passport more than a JSON
blob the developer could fabricate — but the document does not say who signs
it.

There are at least three plausible answers, and they imply very different
products:

- the local audit tool self-signs with a developer-controlled key (cheap, low
  trust; equivalent to an unsigned report)
- Expose-hosted cloud audit signs with a service key (medium trust; ties
  passports to a specific Expose service)
- a developer identity from LLP 0020 signs the passport (high trust; aligns
  passports with directory submissions)

Until this is decided, downstream consumers (directory review, partnerships,
PR reviewers) cannot tell what a passport entitles them to believe. It also
affects whether passports can be revoked, whether they expire, and what
happens when a tool version is later found to have miscategorized something.

Recommendation: add a short subsection committing to a trust model for
passports, even if provisional. Cross-link to LLP 0020 for developer identity
and LLP 0009 for packaging signatures so passports are visibly part of the
same trust system, not a parallel one.

### 3. Tier X (consumer IPA execution) should be a non-goal, not a "non-promise"

The Compatibility Ladder lists "Tier X: Consumer IPA execution — Not a product
promise." The Non-Goals section separately says "arbitrary App Store IPA
execution" is not proposed. These two are close but not identical, and Tier X
sitting inside the ladder invites the reading that it is on a roadmap further
out.

Given the document's broader argument — that running App Store IPAs is
legally infeasible, technically dependent on copied Apple frameworks, and
strategically wrong — Tier X probably should not appear in the ladder at all,
or should be relabeled "Out of scope" with a one-line reason. Leaving it as a
greyed-out tier is the kind of thing that gets quoted out of context as
"Expose plans iOS app compatibility eventually."

Recommendation: either remove Tier X from the ladder and move it to Non-Goals
with a sentence, or rename it explicitly to "Excluded: Consumer IPA execution"
with the reason inline. The current wording leaks optionality the rest of the
document is trying to close off.

### 4. The Adapter Roadmap conflates priority with gating mechanism

The "Framework Adapter Roadmap" table mixes two orthogonal things in one row:
how soon Expose should build the adapter (Required/High/Medium/Low) and what
process gates the adapter shipping (LLP 0061, capability tests, separate RFC,
LLP 0076 revision, etc.).

This makes it hard to read the table as either a roadmap or a process
document. For example, AVFoundation is "High" priority but the gate is "may
need a separate adapter RFC if capture/background modes are included." That
reads as a hedge rather than a decision. Photos pickers are "High" with
"capability tests" — implying it can ship via the regular conformance flow,
which is a different organizational commitment from "needs an RFC."

Recommendation: split into two columns: **Priority** (when to start) and
**Ship gate** (what process is needed before it can be advertised as a
profile). Then make the gate values a small enumerated set: LLP 0061
in-scope; conformance tests only; new adapter RFC; existing-LLP revision;
prohibited. That lets readers tell at a glance which adapters can grow
incrementally and which require separate design work first.

### 5. SwiftUI rendering boundary needs enforcement, not just a default

The SwiftUI section commits to "the default early research assumption is that
SwiftUI subset compatibility lowers into UIKitCompat." It also says "a single
app profile should not freely mix both boundaries unless a later RFC defines
the scheduling, rendering, accessibility, and lifecycle contract."

The intent is good, but neither the audit pipeline, the importer, nor the
compatibility profile schema is currently described as enforcing a
single-boundary rule. A SwiftUI app that imports `import UIKit` for one screen
already mixes boundaries — most non-trivial SwiftUI apps do this in practice.
Without an enforcement story (audit-time check? profile validator? build-time
error?), the rule will be aspirational.

Recommendation: either tighten the rule ("an app on the `ios-swiftui-subset`
profile may use UIKitCompat only through a documented embed surface, validated
at build time") or relax it to a heuristic the audit reports rather than
enforces. Either is fine, but the document should say which.

### 6. StoreKit/IAP gap is larger than the document acknowledges

StoreKit appears in three places: the adapter roadmap (Medium / "separate RFC
or LLP 0076 revision"), the migration recipe section ("acceptable" semantics),
and Open Question 4 ("How much of StoreKit can map cleanly onto LLP 0076..."). 
This understates the practical exposure.

Many real consumer iOS apps depend on StoreKit for core flows — subscriptions,
restore-purchases, family sharing, refunds, intro pricing, promotional offers,
and receipt validation. If the LLP 0076 IAP model and Apple's product
semantics diverge in places developers depend on, the migration is not a
"recipe" but a behavior change developers will have to explain to users (lost
family sharing, different refund window, different subscription
upgrade/downgrade rules). The audit cannot honestly tell developers
"compatibility tier 3 candidate" if their StoreKit dependency means a meaningful
piece of their business logic does not survive the port.

Recommendation: promote the StoreKit-to-Expose-IAP mapping question to a
phase-blocking item — Phase 4 cannot honestly ship the "high-leverage
adapters" milestone for monetized consumer apps until this gap is decided in
LLP 0076. Either commit to a small set of compatible flows (one-time
purchase, simple auto-renewing subscription) and surface anything outside that
set as an audit blocker, or accept that StoreKit-heavy apps will need
compensating UX/copy and document that explicitly.

### 7. Conformance tests are a recurring gate but never specified

"Conformance tests" appear repeatedly: the Compatibility Ladder requires them
before tiers become product promises; the Adapter Roadmap lists them as a
gate; the Compatibility Profiles section mentions audit tool versions and
report digests but not the tests themselves; Phase 4 says adapters need
"conformance tests before directory-visible profile claims."

The document never says what a conformance test is, who writes it, what
language/runtime it runs in, where it lives in the repo, or how often it
runs. That matters because every other downstream artifact (passport, profile
declaration, directory label, recipe trust) ultimately bottoms out on whether
conformance was demonstrated.

Recommendation: either commit to an existing harness (a Plan or a sentence on
"conformance tests live in `tests/ios-compat/<profile>/` and are XCTest-style
suites built against UIKitCompat headers") or call out that conformance test
infrastructure is itself a missing prerequisite that needs its own LLP before
profile claims become directory-visible. The current state implies a system
that does not exist.

## Suggestions

- **Add an artifact-type table.** The document introduces audit reports,
  compatibility passports, migration recipes, neutral manifests, differential
  traces, compatibility profiles, package profile declarations, and corpus
  entries. A small table mapping each (lifetime, owner, signature, where it
  lives, who consumes it, how it's revoked) would make the system legible and
  prevent the artifact set from drifting as future LLPs add more.

- **Move the Recipe Registry to its own LLP.** "Over time, Expose can build a
  porting recipe registry" hides several decisions: who can publish recipes,
  signing requirements, recipe-trust-vs-package-trust separation, how a
  recipe-derived port shows in the directory, and revocation. This is at
  least the size of LLP 0083-style work and probably belongs in its own
  document rather than two paragraphs here.

- **Address developers without iOS access** in the Differential Validation
  section. The harness presumes "iOS simulator/device run" as one side of the
  diff. Many open source app ports — exactly the population this LLP wants to
  attract — will not be done by people with active iOS toolchains. Either
  state that differential validation is a developer-controlled optional step,
  or describe a fallback (recorded reference traces, Expose-hosted CI on Mac
  hardware) so the design is honest about who can use it.

- **Add a takedown/incident-response paragraph** for the cloud audit tier.
  The privacy and retention rules are good, but there is no rule for what
  happens when the named rights-holder later revokes consent, or when
  third-party rights holders identify embedded SDK content the uploader did
  not own. Even a one-paragraph commitment ("audit reports and corpus
  entries can be revoked on rights-holder request; passport signatures can be
  marked withdrawn") closes the loop.

- **Disambiguate Tier 6 input ownership.** The phrase "developer-owned,
  unencrypted binaries" can be read as "owned by the original developer of
  the iOS app" or "owned by the operator running the lab." For open source
  iOS apps the second interpretation is the relevant one but is not the
  default reading. A short clarification ("the operator running the lab must
  be the rights-holder or have explicit written authorization") prevents this
  from drifting later.

- **Cross-reference LLP 0009 (packaging), LLP 0020 (developer identity), and
  LLP 0076 (IAP) more explicitly** in the artifact-handling sections. The
  Related: header lists them, but the body of the audit/passport/profile
  sections re-invents adjacent concepts (signing, rights, package fields)
  without naming the existing LLPs as the authoritative location.

- **Distinguish "private API check" from "private framework check"** in the
  audit pipeline. They are different categories of failure: a private API
  call against a public framework is different from linking against a private
  framework, and the audit will need separate detectors and separate
  failure-mode language.

- **Note that Tiers 2-3 are owned by LLP 0061**, not added by this document.
  Right now the Compatibility Ladder reads as if LLP 0119 introduces all
  seven tiers. Saying "tiers 2 and 3 are LLP 0061 deliverables; this document
  adds 0, 1, 4, 5 around them, and bounds 6/X" would prevent confusion about
  which document owns which scope.
