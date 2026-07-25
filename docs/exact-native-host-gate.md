# Exact Native host gate — LLP 0143

<!-- @ref LLP 0143#work-plan-and-ceiling — append-only charged execution
ledger for the bounded Exact producer-to-Expose host vertical -->

**Plan status:** Accepted
**Execution state:** `IN_PROGRESS`
**Owner:** Charlie Cheever
**Budget:** 40.00 person-hours
**Phone/device scope:** none

## Fixed authority

| Item | Identity |
| --- | --- |
| Accepted pre-acceptance Plan blob | `c0417a5ddb810bebbb71c2f82393273fde3f7535` |
| Plan SHA-256 | `a81021127f15ef5c48939b872fbe6c8e1618790296237ba71be528c29283798c` |
| Anchoring Expose commit | `f936e4f96998134599f436dbced41fff2ea03020` |
| Exact commit | `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` |
| Exact tree | `f900cd86e9e8c70bef8492fb87b2315133ec6b77` |
| Named Ubuntu host | `expo-build-1000` |
| Acceptance record | `llp/acceptance-records/2026-07-25-llp-0143-acceptance.md` |

At `2026-07-25T19:16:40Z`, Charlie Cheever explicitly accepted the exact Plan
blob and separately authorized:

- one network-capable dependency/toolchain closure transaction; and
- hash-attested source handoff to and project-scoped use of
  `expo-build-1000`, without a GitHub push.

No retry, refresh, different host, GitHub push, or device action inherits
authority from those grants.

## Operational interpretations

These choices resolve nonblocking review cautions without weakening the
accepted Plan:

- The deny-by-default admission wrapper covers the complete credited
  transaction, including fixture/worker execution, not only compilation.
  Its fixed syscall/device allowlist must represent entropy explicitly;
  `/dev/urandom` is not called “byte-free.”
- Each frame-level negative is assigned to one supported injection boundary:
  public host decode/validation, an admitted misbehaving worker, or a named
  upstream conformance test. An unforgeable case reaches Outcome 2 rather than
  exposing Exact's private authenticated wire format.
- Replay overflow after any generation is visible poisons the session and
  removes scene and semantics together.
- Evidence stores action receipts, child PIDs, and child executable hashes per
  fresh session.
- Every exact integration-input approval request carries
  `decision_by = request_utc + 24h`. Non-approval by that bound records the
  source/admission Outcome 2.
- The network grant covers any required Rust 1.93.1 and SDK/sysroot closure
  provisioning in the single transaction. A second fetch is a retry and needs
  new authority.
- macOS admission and cross-host golden determinism are not relaxed. If either
  cannot satisfy the accepted contract, record the earliest reproducible
  Outcome 2 boundary.

## Append-only person-hour ledger

Waiting for owner input or external state is not charged. Concurrent worker
time is summed. Never rewrite a charged row; append a correction row when
needed.

| Start UTC | End UTC | Worker | Activity | Hours | Cumulative | Remaining | Evidence |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| 2026-07-25T19:16:40Z | 2026-07-25T19:16:40Z | Charlie Cheever / Codex | Exact-blob acceptance and operational grants recorded; no acquisition, handoff, implementation, build, or run | 0.00 | 0.00 | 40.00 | acceptance record above |
| 2026-07-25T19:22:18Z | 2026-07-25T19:38:18Z | Codex root | Required fleet rules, pinned-host/capacity/toolchain preflight, integration-layout correction, and native-toolchain capture framework | 0.27 | 0.27 | 39.73 | `Pre-acquisition checkpoint A` below; `tools/exact-native-host/` |
| 2026-07-25T19:24:30Z | 2026-07-25T19:38:18Z | Codex dependency mapper | Read-only pinned Cargo/package/feature closure and dual-mode-worker audit | 0.23 | 0.50 | 39.50 | `Pre-acquisition checkpoint A` below |
| 2026-07-25T19:24:30Z | 2026-07-25T19:38:18Z | Codex transaction auditor | Read-only single-transaction, handoff, and pre-compilation-stop audit | 0.23 | 0.73 | 39.27 | `Pre-acquisition checkpoint A` below |
| 2026-07-25T19:24:30Z | 2026-07-25T19:38:18Z | Codex corpus/adapter mapper | Read-only implementation/output map and reusable Expose-boundary audit | 0.23 | 0.96 | 39.04 | `Pre-acquisition checkpoint A` below |
| 2026-07-25T19:38:18Z | 2026-07-25T19:50:00Z | Codex host-slice implementer | Exact-free scene/headless and adapter scaffold | 0.20 | 1.16 | 38.84 | `Pre-acquisition checkpoint B` below |
| 2026-07-25T19:39:00Z | 2026-07-25T20:17:48Z | Codex acquisition implementer | Dedicated lock/graph/Cargo-closure and native-toolchain capture producers with offline fixtures | 0.65 | 1.81 | 38.19 | `Pre-acquisition checkpoint B` below; `tools/exact-native-host/` |
| 2026-07-25T19:39:00Z | 2026-07-25T19:50:00Z | Codex acquisition threat reviewer | Read-only initial transaction and closure threat-model audit | 0.18 | 1.99 | 38.01 | `Pre-acquisition checkpoint B` below |
| 2026-07-25T19:50:00Z | 2026-07-25T20:01:00Z | Codex adapter implementer | Exact-free ownership, replay, atomic publication, dispatch, receipt, and teardown boundary | 0.18 | 2.17 | 37.83 | `Pre-acquisition checkpoint B` below; `product/exact-adapter/` |
| 2026-07-25T19:50:00Z | 2026-07-25T20:13:00Z | Codex capture hardener | Native-toolchain topology, symlink, CAS, and transfer-verification hardening | 0.38 | 2.55 | 37.45 | `Pre-acquisition checkpoint B` below |
| 2026-07-25T20:01:00Z | 2026-07-25T20:12:00Z | Codex adapter reviewer | Read-only pinned-Exact topology/style/semantics audit | 0.18 | 2.73 | 37.27 | `Pre-acquisition checkpoint B` below |
| 2026-07-25T20:12:00Z | 2026-07-25T20:22:36Z | Codex adapter follow-up | Fail-closed sequencing, dispatch, geometry, and style negative fixtures | 0.18 | 2.91 | 37.09 | `Pre-acquisition checkpoint B` below |
| 2026-07-25T20:17:48Z | 2026-07-25T20:52:53Z | Codex acquisition auditor | Complete worktree rehash, Gitlink reachability, fixed wrapper, native closure, and version-policy audit/fixes | 0.58 | 3.49 | 36.51 | 50 offline Python fixtures |
| 2026-07-25T20:18:18Z | 2026-07-25T20:53:03Z | Codex transaction implementer | Durable single-use local/remote markers, preflight, terminal receipt, and no-retry orchestration | 0.58 | 4.07 | 35.93 | `initial_acquisition.py`; 10 orchestrator fixtures |
| 2026-07-25T20:25:00Z | 2026-07-25T20:39:00Z | Codex host-slice reviewer | Read-only adapter/scene/headless correctness review | 0.23 | 4.30 | 35.70 | `Pre-acquisition checkpoint B` below |
| 2026-07-25T20:39:00Z | 2026-07-25T20:46:40Z | Codex six-node adapter follow-up | Corrected pinned Exact wrapper/raw-text leaf topology and semantic parent graph | 0.13 | 4.43 | 35.57 | 16 adapter fixtures at that checkpoint |
| 2026-07-25T20:49:52Z | 2026-07-25T20:55:29Z | Codex final host-slice reviewer | Found clipped terminal glyphs, allocation-bound viewport, and detached `@ref` blockers | 0.09 | 4.52 | 35.48 | reviewer findings resolved below |
| 2026-07-25T20:56:00Z | 2026-07-25T21:00:00Z | Codex pixel/resource worker | Independent fix investigation; interrupted before editing when root took over | 0.07 | 4.59 | 35.41 | no file edits |
| 2026-07-25T21:03:06Z | 2026-07-25T21:03:32Z | Codex final host-slice reviewer | Narrow read-only verification that all three blockers were resolved | 0.01 | 4.60 | 35.40 | 36 focused tests; strict Clippy |
| 2026-07-25T19:38:18Z | 2026-07-25T21:04:00Z | Codex root | Coordination, governing-input review, implementation review/fixes, full host/static validation, and scaffold freeze | 1.43 | 6.03 | 33.97 | `Pre-acquisition checkpoint B` below |
| 2026-07-25T21:04:00Z | 2026-07-25T21:08:30Z | Codex root | Pristine read-only preflight, admitted-macOS-Python portability fix, regression, and scaffold amendment | 0.08 | 6.11 | 33.89 | `Preflight portability stop` below |
| 2026-07-25T21:08:30Z | 2026-07-25T21:15:30Z | Codex root | Pristine deep-source EOL stop, exact HEAD-declared CRLF admission, negatives, and full Exact rehash | 0.12 | 6.23 | 33.77 | `Declared CRLF checkout stop` below |
| 2026-07-25T21:15:30Z | 2026-07-25T21:18:00Z | Codex root | Pinned-key preflight stop, strict ASCII key-file correction, and regression | 0.04 | 6.27 | 33.73 | `Pinned key-file encoding stop` below |
| 2026-07-25T21:18:00Z | 2026-07-25T21:19:02Z | Codex root | Full 52-fixture acquisition regression and LLP/static validation | 0.02 | 6.29 | 33.71 | host/static PASS |

### Pre-acquisition checkpoint A

- The repository-pinned ED25519 key matched `expo-build-1000` at
  `100.65.137.99`. The host was idle with load `0.00`, 96 logical CPUs,
  approximately 245 GiB available RAM, 350 GiB free on `/`, and 1.7 TiB free
  on `/var/cache/expose-build`. Its existing Expose checkout was dirty and is
  excluded from credit.
- Rust/Cargo 1.93.1 is already present on both admitted hosts. The local
  native roots are the complete Rust toolchain, Xcode 26.6 default toolchain,
  and MacOSX 26.5 SDK. The Ubuntu roots conservatively cover Rust, LLVM 18,
  GCC CRT/libexec, glibc/native libraries, headers, pkg-config search data,
  and the two additional in-root symlink targets found by static traversal.
- The external integration manifest must depend on the
  `exact-native-worker` library and supply its own dual-mode executable:
  host mode passes `current_exe()` to `ExternalRootSession`; `--worker` calls
  Exact's public inherited-descriptor worker entrypoint. It must repeat the
  pinned Exact Taffy patch and disable `exact-kernel`'s unrelated default SVG
  raster feature.
- `vendor/ibex` is a Gitlink at the Exact pin but is not expected in the
  integration dependency graph. Acquisition must prove that mechanically; it
  may not assume that an uninitialized Gitlink is harmless.
- The adapter is split into an Exact-free ordinary workspace crate and an
  integration-only typed boundary. No registry dependency acquisition,
  integration compilation/link, GitHub push, source handoff, or device action
  occurred in this checkpoint.

```text
accepted_at=2026-07-25T19:16:40Z
execution_started_at=2026-07-25T19:22:18Z
first_charged_action=required machine/fleet rules and host-capacity preflight
integration_inputs_approved_at=
outcome=
person_hours_used=6.29
person_hours_remaining=33.71
```

### Pre-acquisition checkpoint B

- The ordinary workspace now contains an Exact-free, fail-closed adapter for
  the pinned six-node counter projection, including strict wrapper/raw-text
  topology, style masks and effective values, semantic parentage, replay
  bounds, atomic joint publication, Exact-issued handler dispatch, action
  receipts, poisoning, and complete teardown.
- Deterministic scene/headless primitives preserve the admitted background,
  text size/weight, button fill/border/radius, and label. A final review found
  that the first bitmap metrics clipped the state-changing digit and final
  label glyph; independent horizontal/vertical scaling plus an
  adapter-to-headless regression now proves complete terminal glyphs and
  distinct `Count: 0`/`Count: 1` frame hashes.
- Viewport admission now rejects any candidate above 16,777,216 pixels before
  scene creation, capping the RGBA8 framebuffer at 64 MiB. The boundary and
  above-budget cases are executable fixtures.
- The dependency/native-toolchain acquisition has complete worktree-to-HEAD
  rehashing, absent-or-empty Gitlink and build-reachability proof, exact
  Cargo/rustc 1.93.1 checks, closed query-only rustc wrapper, canonical Cargo
  closure modes, full transferred native-closure verification, and a
  single-use transaction with independent durable local and remote markers.
- Host/static validation passed: formatting, full offline workspace Clippy
  with warnings denied, all 78 ordinary workspace tests, all doc tests, all 50
  acquisition/orchestrator fixtures, JSON/AST checks, LLP reference checking,
  and whitespace checking. The integration entry point remains outside the
  ordinary workspace and was not compiled, linked, or executed.
- No dependency/toolchain acquisition, real capture, source handoff, GitHub
  push, integration compilation, or device action occurred. The one authorized
  transaction remains unused at this checkpoint.

### Preflight portability stop

The first pristine `initial_acquisition.py preflight` stopped read-only before
creating either transaction marker because macOS `/usr/bin/python3` does not
provide `hashlib.file_digest`. Readback proved the local receipt, local
transaction directory, and remote transaction directory were all absent. The
lock attestation now uses a bounded streaming SHA-256 loop compatible with the
admitted interpreter, and all 50 offline acquisition/orchestrator fixtures pass
with an explicit no-`file_digest` regression. This stop did not consume the
single authorized transaction.

### Declared CRLF checkout stop

The next pristine read-only preflight stopped because Exact's tracked
`.gitattributes` deliberately checks `*.ps1` blobs out as CRLF. Git status
correctly regarded that tree as clean, but the initial verifier permitted only
raw blob bytes. Both transaction markers again read back absent. Admission now
allows exactly one deterministic exception: HEAD itself must declare
`text eol=crlf`; filter, working-tree encoding, ident, and legacy CRLF
attributes must be absent; the blob must contain no carriage returns; and the
race-checked working inode must equal the blob's exact LF-to-CRLF projection.
Wrong bytes and filter-based transformations are executable negatives. A full
rehash of the pinned Exact clone passes this stricter rule.

### Pinned key-file encoding stop

The third pristine read-only preflight reached host-key admission and rejected
the checked file because an `@ref` comment contained a UTF-8 em dash, even
though the installed key record was ASCII. Both markers remained absent. The
comment is now ASCII, validation still requires the complete file and sole key
record to be strict ASCII, and a fixture reads and validates the actual
checked-in pinned-key file.
