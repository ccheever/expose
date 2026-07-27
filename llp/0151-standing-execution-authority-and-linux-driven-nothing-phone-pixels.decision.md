# LLP 0151: Standing Execution Authority and Linux-Driven Nothing Phone Pixels

**Type:** Decision
**Status:** Active
**Systems:** Governance, Execution, Product, Exact Native, Graphics, Nothing Phone
**Author:** Charlie Cheever / Codex
**Date:** 2026-07-26
**Related:** LLP 0001, LLP 0016, LLP 0126, LLP 0137, LLP 0141, LLP 0142, LLP 0143, LLP 0147, LLP 0148, LLP 0149, LLP 0150

## Summary

Charlie has delegated routine Expose and Exact execution to agents and set the
immediate product outcome: put pixels on the Nothing Phone through Expose and
Exact running as Linux userspace, without Android userspace producing or
compositing those pixels. Cryptographic identities remain mandatory machine
provenance and integrity gates, but they are not owner approval challenges.
Telephony, including voice calls, is deferred and does not gate this milestone.

This is a direct owner Decision recorded by Codex as editor. Its `Active`
status records Charlie's decision; it is not an agent accepting a proposal on
the owner's behalf. The source authority is Charlie's standing-authority and
product-direction instruction in the retained project conversation on
2026-07-26.

## Standing execution authority

For work within the Expose and Exact projects, agents proceed autonomously
using their best judgment. They do not pause for owner approval before routine,
in-scope work, including:

- implementation, tests, static analysis, and documentation;
- independent model review and revision;
- commits and pushes to the existing projects' `main` branches;
- non-destructive cleanup;
- reproducibility and evidence collection;
- builds and runs on the `expo-build-*` fleet, after checking that a suitable
  machine is not materially overloaded;
- non-secret source and LLP review material sent to Codex, Claude, or Fable;
  and
- implementation choices and sequencing within the product direction in this
  Decision.

Agents report these actions afterward. This standing authority is authority for
a class of routine work; it does not convert unrelated, destructive, or
high-consequence work into routine work.

## Human stop boundary

Agents stop before an action that would:

- be destructive or difficult to reverse;
- expose credentials, secrets, or private user data;
- incur material new expense;
- publish a release, deploy a service publicly, or create a new public
  operational commitment beyond normal source pushes to the existing
  repositories;
- flash or materially modify a physical device;
- change the project's product goals rather than choose a method within them;
  or
- require Charlie's personal observation under an operative attended-evidence
  contract.

Read-only device observation is not itself a material modification, but the
applicable machine/device guide and safety constraints still govern it. An
attended checkpoint authorizes only the described observation or interaction;
it does not imply permission for an unrelated physical mutation.

When stopping, the agent explains the concrete boundary in plain language and
recommends the next action.

## Semantic approval, not hash approval

Human approval is for meaning: product direction, material trade-offs,
risk-bearing operations, physical-device changes, public commitments, and
other choices at the human stop boundary.

Git blob IDs, commit IDs, SHA-256 digests, byte counts, lockfile identities,
package manifests, and similar exact-byte values are machine provenance.
Agents continue to freeze, compare, attest, record, and fail closed on those
identities wherever the governing contract requires it. Charlie is not
required to inspect, repeat, or approve those values merely to let routine
work continue.

A changed digest is a signal for agents to determine what changed. If the
semantic change stays within this standing delegation, agents review and
proceed. If it crosses a human stop boundary, they present the semantic change
and its consequence, not a bare hash challenge.

An agent never decides that an RFC, Spec, or Plan is `Accepted` on Charlie's
behalf. Charlie may accept or reject one in ordinary language after receiving
a semantic summary. Once that decision is explicit, an agent may perform the
mechanical status edit and preserve useful machine provenance.

An agent-recorded `Active` Decision must identify the retained owner
instruction or other already-authoritative source it records. Its status must
not be used to manufacture a decision that the owner did not make.

Here, a mechanical revision means only a lifecycle-status edit after an
explicit semantic decision, insertion of machine identities or results that
do not alter the authorized operation, and non-semantic formatting,
cross-reference, or transcription repair. A revision that changes behavior,
risk, scope, evidence credit, a ceiling, or a human stop boundary is semantic
and must follow the applicable semantic decision path.

LLP lifecycle state and execution authority are related but distinct. In the
absence of a specific safety or consequence gate, routine reversible work does
not require an `Accepted` Plan. A governing LLP may still require acceptance
before a particular high-consequence action, but the requested human decision
must be expressed semantically.

## Prospective precedence and historical byte records

This Decision is prospective. Do not edit the accepted bytes or acceptance
records of LLPs 0143 through 0150 to retrofit this policy. Their blob IDs,
digests, and byte counts remain evidence of what was reviewed and executed.

From this Decision forward, a clause in LLPs 0143 through 0150 that would
require a new owner utterance approving a blob, digest, byte count, lockfile,
integration-input identity, or mechanically revised Plan before routine
reversible work may continue is superseded. The corresponding machine freeze,
review, comparison, and fail-closed checks remain in force.

This does not waive an unresolved substantive finding, authorize a physical
device mutation, change an evidence claim, expand an accepted execution
ceiling, or relax a safety boundary. It removes only the requirement that
Charlie act as the human verifier of machine identities.

## Routine successor transaction binding

Standing authority does not reopen, extend, or create a second execution slot
for a closed bounded Plan. A routine successor transaction must:

1. record the closed Plan, its acceptance record, terminal outcome, consumed
   slot, and ledger as historical input only;
2. bind this Decision, a named machine-reviewed execution profile, and the
   source commit actually run as its operative authority;
3. re-attest every inherited input, safety gate, evidence limit, and claim
   boundary;
4. use fresh profile-specific roots, unit names, nonces, evidence, and ledger;
   and
5. close only that named run/profile, not this standing Decision.

The profile and its exact identities are machine provenance and do not require
an owner byte utterance. Numeric ceilings remain consumed or binding unless
Charlie renews them semantically; standing authority supplies no extra slot
under the old Plan. Any attended checkpoint still requires the human
observation named by its evidence contract.

A named machine-reviewed execution profile is a versioned identifier for a
bounded implementation, command/evidence contract, and claim limit that
reviewers have frozen together. It is provenance for one class of routine
transactions, not an LLP lifecycle status or an agent-created acceptance.

## Immediate product outcome

The schedule-driving outcome is:

> Display pixels on the Nothing Phone under an Expose-controlled Linux
> userspace, with Exact/Expose driving the content through Linux graphics
> interfaces, without Android userspace in the pixel-production path.

This is intentionally narrower than a daily-driver phone. It establishes a
real on-device graphics path before broader phone completeness.

### Credited pixel boundary

A run earns on-device Linux-driven pixel credit only when all of the following
are true:

1. the pixels appear on the physical display of the primary Nothing Phone
   (the N-CLEAR Nothing Phone (4a) Pro lane defined by LLP 0126);
2. Expose-owned Linux userspace, including its init/service boundary, controls
   the credited run;
3. an Exact/Expose native process supplies the credited visual content through
   Linux DRM/KMS;
4. no Android userspace application, process, service, framework, runtime
   library, SurfaceFlinger, Hardware Composer service, or other Android
   userspace component participates in configuring, producing, or compositing
   the credited display path; and
5. the artifact, boot identity, observations, and limitations are recorded
   honestly under the applicable evidence contract.

An Ubuntu host presenter run is useful `DeveloperPixelProof`, but it is not
on-device credit. Stock Android observations may be used as a behavioral or
hardware oracle, but they are not credited Expose output.

Android-derived kernel ancestry does not by itself invalidate the result. A
reviewed Android common/GKI kernel and admitted stock-KMI modules are Linux
kernel substrates permitted only under the containment and fail-closed
requirements of LLP 0137 and LLP 0142. Vendor firmware or admitted kernel
modules do not authorize Android userspace in the credited display path.

## Priority and sequencing

Until the credited pixel boundary is crossed:

1. prefer the shortest honest path that retires blockers to Linux DRM/KMS
   display output on the Nothing Phone;
2. use host/static Exact and Ubuntu evidence so that the eventual attended
   physical run is validation rather than live authoring;
3. preserve the fail-closed stock-KMI, identity, evidence, and containment
   gates required by LLP 0137 and LLP 0142;
4. treat Exact as the primary UI foundation and Expo/React Native as a
   non-blocking secondary compatibility option; and
5. defer telephony, voice calls, SMS, cellular data, and general daily-driver
   completeness unless a piece is unexpectedly required for the display path.

The attended physical run remains a human checkpoint because displaying
through a newly booted device path may require a flash or other material device
change. Agents should bring it to a concise, reviewed, host-validated procedure
before asking Charlie to participate.

## What this Decision does not settle

This Decision does not accept Draft LLP 0144's full system-UI process
architecture, choose the final compositor, declare the current module closure
audited, or promote host pixels to phone credit. Those questions remain under
their governing LLPs. It sets the outcome and delegates ordinary execution
toward it.
