# Review of LLP 0147 — Claude (Anthropic) family

Review artifact per LLP 0001. The review prose below is preserved verbatim;
inconsequential Markdown hard-break whitespace is normalized to repository
conventions.

## r4 binding review — 2026-07-25

- **Family:** Claude (Anthropic)
- **Provider/runtime:** Claude Code CLI 2.1.220, model `claude-fable-5`, maximum effort, safe mode, all tools disabled, no session persistence; session `a118fbef-f322-46bd-aeb0-24bd3e9f2632`
- **Date:** 2026-07-25
- **Revision under review:** Committed Git blob `49459f918f60eb4ffdcef2d98c45e8196dde48ae`, SHA-256 `42b58c15c9a9e05635bda1d5715f0fc081f45fb429135d91160c6b6dda0bef4e`
- **Supporting input:** Presenter-manifest Git blob `0480785844a1db5e9f1068b8c4de81530b473b43`, SHA-256 `5597d52f921e912e89caa43b53591606bacce1a6a790113ad6e7ffc5c1eb6360`
- **Topology:** Single-target independent family review
- **Method:** Maximum-effort, tool-less binding review of only the exact LLP 0147 Plan and fixed presenter manifest supplied through standard input; required READY / NOT READY verdict
- **Authorization:** Charlie Cheever explicitly authorized sending these exact Plan and presenter-manifest bytes to Claude/Fable for independent review
- **Prior-artifact exposure:** None; prior reviews were withheld
- **Redaction:** Only the authorized Plan, manifest, target identities, and review instructions were supplied; repository files, credentials, unrelated working-tree state, and prior reviews were withheld
- **Cost:** USD 2.286121 reported by the provider
- **Verdict:** **READY**

### Verbatim review

# Binding Review — LLP 0147 r4 (Ubuntu-First Exact Pixel Tranche)

**Verdict: READY** — fit for the owner to consider exact-blob acceptance. This
review does not accept the Plan, does not authorize implementation, and makes
no claim that any run succeeded. No blocking findings; five material concerns
follow, each resolvable by acceptance-record disposition or
implementation-side enforcement without changing the Plan bytes.

**Reviewer:** Claude (Anthropic model family; model `claude-fable-5`), acting
as the independent Claude/Anthropic-family reviewer. Review date 2026-07-25. I
used no tools, repositories, or prior reviews; this is a standalone textual
review of the supplied bytes only.

## Target identity and binding limitation

Sender-stated identities, recorded but **not verified by me** (I cannot compute
hashes in this review context):

- Plan Git blob `49459f918f60eb4ffdcef2d98c45e8196dde48ae`; Plan
  SHA-256
  `42b58c15c9a9e05635bda1d5715f0fc081f45fb429135d91160c6b6dda0bef4e`
- Presenter manifest Git blob
  `0480785844a1db5e9f1068b8c4de81530b473b43`; manifest SHA-256
  `5597d52f921e912e89caa43b53591606bacce1a6a790113ad6e7ffc5c1eb6360`

This review binds only to the literal bytes between the BEGIN/END markers as
received. Before acceptance, the owner must independently hash the candidate
file and confirm it matches both the stated identities and the reviewed
content; any transport alteration (whitespace, encoding) voids this binding.

Textual consistency checks I could perform: the manifest SHA-256 fixed in the
Plan's input table is string-identical to the sender-stated manifest hash; the
manifest header (format string, source host `expo-build-450b`, run
`20260725T051642Z-ubuntu-24.04`, `entry_count=159`,
`payload_bytes=89450494`) matches the Plan's fixed-input rows exactly; I
counted 159 well-formed `sha256 size filename.deb` entries with unique package
names. I did **not** recompute the per-entry byte sum, the 17,883-byte manifest
size, or any hash.

## Overall assessment

This is a disciplined, internally consistent developer-scope successor to LLP
0143. Its strongest property is honesty engineering: the non-credit boundary
is enforced at every layer (fixed receipt fields, label prohibitions,
validator rejection of credit substitution, no later reclassification), the
`expo-build-450b`-vs-`expo-build-1000` qualification mismatch is surfaced
rather than papered over, and the new presenter-provisioning scope is routed
through explicit exact-blob acceptance with its own bound authority field. The
r4 deltas close real gaps: the manifest is full of percent-encoded epochs
(e.g., `libfontenc1_1%3a1.1.8-1build1`), so deriving identity from `dpkg-deb`
control fields rather than cache filenames is load-bearing, and pinning the
pointer-down activation edge removes an ambiguity between the transaction
spec and the attended "click" observation. The ordering that completes V5
re-attestation, build, Session A, and parity against the pre-install host
before any root package mutation preserves the integrity of every "V5-only"
claim. Remaining concerns are hardening and verification details.

## Blocking concerns

None.

## Material concerns

**M1 — Presenter provisioning has no required negative fixtures.** The "at
minimum" negative-fixture list covers V5 closures, protocol, teardown, and even
receipt-write failure, but not the tranche's single root-privileged
host-mutating step. The stop conditions are specified normatively, yet an
implementer could ship zero fixtures exercising them. *Resolution:* under the
existing "developer-runner positive and negative host fixtures" requirement,
implement and record presenter negatives — tampered `.deb` byte, manifest
entry removed/added, simulation-plan expansion (recommends enabled), enabled
package source detected, maintainer-script failure propagation, duplicate
control identity. Record the chosen set in the acceptance disposition or run
evidence; no r5 needed since the list is explicitly a floor.

**M2 — In-unit X11 reachability under `PrivateNetwork` needs an explicit
probe.** Abstract-namespace UNIX sockets are scoped per network namespace, so
the X client inside the unit cannot reach the display via the abstract socket;
it depends on the filesystem socket fallback (`/tmp/.X11-unix/XN`) and on the
unit not isolating `/tmp` (correctly, `PrivateTmp` is not among the listed
properties — keep it that way). The retained `af_unix=PASS` probe tested socket
creation, not a cross-boundary X connect. *Resolution:* add a pre-Session-B
preflight step that proves an in-unit connection to the target display (and
Xauthority handoff) succeeds, and that the filesystem display socket exists;
treat failure as `OFFLINE_BOUNDARY_UNAVAILABLE`-class stop, not a reason to
weaken the unit.

**M3 — Verify inherited stdio descriptors are not sockets.** A socket created
outside the unit and inherited into it retains its original network namespace
and bypasses `PrivateNetwork`. The Plan's "no inherited non-stdio/network file
descriptors" states the requirement; the read-back checks and AF probes do not
verify it for FDs 0–2. *Resolution:* inside the unit, assert FDs 0–2 are
pipes/tty/`/dev/null` (not sockets) and record that in the offline-boundary
proof.

**M4 — Bind the Session B activation to its input source device.** The closure
ships `xdotool`, so synthetic XTEST pointer input is trivially available on the
same display, while the operator's real click arrives through TigerVNC's
injected input path. The "input-identity preflight" is listed but the evidence
does not bind the activation event's source. *Resolution:* record the XI2
source device of the Session B activation (VNC-injected core pointer vs. XTEST
virtual pointer) where the windowing path exposes it; if it does not, capture
the display's input-device inventory and state explicitly that the "native
pointer" claim rests on the nonce-bound operator attestation.

**M5 — Bind the post-flip `Accepted` blob in the acceptance record.**
Acceptance binds the reviewed pre-acceptance blob, then the lifecycle-metadata
flip necessarily produces a new blob. *Resolution:* have the acceptance record
additionally bind the post-flip operative blob (a superset of the banner's
required fields, so no Plan change), keeping the operative file hash-linked to
the reviewed bytes.

**Minor:** the standing grant conditions `expo-build-*` use on a
competing-load check; the preflight covers `expo-build-1000` but not the
read-only export from `expo-build-450b`. Record a load check (or de-minimis
note) for that export in the run evidence.

## Strengths

- Lifecycle discipline: inoperative-while-Draft banner, two-family review
  gate, exact-blob acceptance with fully enumerated bound fields including
  presenter-closure authority and transfer methods.
- Honest V5 reuse: refusal to rewrite the `AWAITING_OWNER_APPROVAL` spelling,
  respect for `tests=false` via binary self-check modes, the `--worker` arm
  avoiding new root targets, declarative-only handling of macOS references.
- Evidence-class separation: five fixed non-credit fields, prohibition on
  credit labels, `historical_input_only` marking, receipt format that rejects
  the credit format, and explicit non-reclassifiability of Outcome 1.
- Supply chain: exact-set simulation (159, zero drift), per-file hash
  verification, control-field identity derivation, absolute paths, disabled
  sources, `--no-install-recommends --no-download` with the recommends
  expansion documented as forbidden, root network-disabled unit for the
  transaction, and honest non-reverted package disposition.
- Offline boundary: property read-back, namespace identity, positive/negative
  address-family probes, no fallback path, and SSH transport honestly
  accounted outside the build boundary.
- Causality: receipt defined by `acknowledged_host_sequence`, strict
  private-stage→publish→accept→present ordering for both initial and update,
  visible-failure poisoning, two isolated sessions with nothing crossing
  between them.
- Teardown and evidence: PID/start-time/exe-hash/unit binding, no broad
  `pkill`, `finally` teardown on evidence failure, exclusive evidence root,
  `run-complete`-gated `SHA256SUMS`, and
  observed/not-observed/not-applicable epistemics with no absence inference.

## Limitations and open questions

- I verified no hashes, sums, or external artifacts; the V5 records, standing
  grant, `expo-build-450b` attended run, and the 2026-07-25
  feasibility/preflight audits are taken as stated.
- Package version plausibility (e.g., the `libxfont2
  …+deb13u1build0…` string) is not checkable offline; trust is correctly
  scoped to the hash-bound retained cache, and the Plan says so.
- Confirm early that `WindowBackendParity` needs no X connection (the fixed
  order places it before presenter provisioning, and Session A requires it
  headless) and that the V5-fixed graph has no link-time X11 library
  requirement outside the native closure; if either fails, take the named
  reproducible-blocker path rather than reordering.
- The closure is cache-derived and broader than a minimal presenter
  (`shellcheck`, `scrot`, `xdotool`); acceptable under the fixed-cache trust
  model, with `xdotool` addressed in M4.

## Recommended next step

Record this review under `llp/reviews/` and bind its blob; obtain the second
independent-family review of the same exact bytes; disposition M1–M5 and the
minor note in the acceptance record or implementation checklist (none require
an r5, and any substantive byte change would trigger fresh two-family review);
then the owner independently hashes the reviewed file against the stated
identities and, if satisfied, records exact-blob acceptance per the banner.
READY here means only that this Plan is fit for that acceptance decision.
