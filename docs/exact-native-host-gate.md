# Exact Native host gate — LLP 0143

<!-- @ref LLP 0143#work-plan-and-ceiling — append-only charged execution
ledger for the bounded Exact producer-to-Expose host vertical -->

**Plan status:** Accepted
**Execution state:** `CLOSED_OUTCOME_2_SOURCE_ADMISSION`
**Owner:** Charlie Cheever
**Budget:** 40.00 person-hours hard cap; 13.64 cumulatively consumed (6.97
before the first reopening), 26.36 remains available; the cap does not reset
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
| V1 failed transaction receipt | `docs/exact-native-host-runs/20260725T212122Z-initial-acquisition/receipt.v1.json` |
| V2 failed transaction receipt | `docs/exact-native-host-runs/20260725T222450Z-initial-acquisition-v2/receipt.v1.json` |
| V3 failed transaction receipt | `docs/exact-native-host-runs/20260725T232507Z-initial-acquisition-v3/receipt.v1.json` |
| V4 failed transaction receipt | `docs/exact-native-host-runs/20260725T235310Z-initial-acquisition-v4/receipt.v1.json` |
| V5 successful transaction receipt | `docs/exact-native-host-runs/20260726T002924Z-initial-acquisition-v5/receipt.v1.json` |
| Approved integration-input record | `llp/acceptance-records/2026-07-26-llp-0143-integration-inputs.md`; approved pre-approval blob `d1452ae10d3f4382fe601638ce414ab425261238` |
| Credited-admission Outcome-2 receipt | `docs/exact-native-host-runs/20260726T025650Z-credited-admission-outcome2/receipt.v1.json`; SHA-256 `f25a5adfef65feb645c76b9095ac57dab93a691cb44ec60507e3e60e93268da3` |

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

## Outcome-2 disposition

At `2026-07-25T21:23:33Z`, LLP 0143 reached its prescribed terminal Outcome 2
at the earliest named **dependency-acquisition environment-admission**
boundary. This records execution of the Accepted Plan; it does not amend its
criteria.

- **Expected:** the selected Python interpreter preserves the closed parent
  environment, the dependency producer exits zero with the exact
  `INTEGRATION_INPUTS_AWAITING_OWNER` four-key result, and it publishes the
  dedicated lock, canonical graph, input lock, two host-manifest copies, and
  one Cargo-closure pointer without compiling.
- **Observed in the immutable receipt:** the one authorized transaction
  started at `2026-07-25T21:21:22Z`, completed and verified both native
  captures, then the receipt-bound `acquire.py` child exited `2` in phase
  `dependency-acquisition`. The receipt is 3,373 bytes with SHA-256
  `e83e35eb85fec87f233c1a6416813eeba37c361fbc05c2f6591e53ae0773db92`.
- **Independently reproduced root cause:** a read-only, no-network
  postmortem used the receipt-identified `acquire.py`, the transaction's exact
  closed environment, and `/usr/bin/python3 -B`. That Apple launcher
  materialized `CPATH=/usr/local/include`,
  `LIBRARY_PATH=/usr/local/lib`, and
  `SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk`.
  `acquire()` therefore stopped at its first executable statement with
  `ambient build-injection environment is set: CPATH, LIBRARY_PATH, SDKROOT`.
  This was before path admission, temporary-workspace creation, Cargo,
  dependency resolution, network use, compilation, linking, or execution.
- **Receipt limitation and retained fix:** the original child printed its
  detailed error on stdout, while the orchestrator's nonzero path retained
  only stderr. The immutable receipt consequently preserves the phase and
  exit code but not that inner text. The retained verifier now probes the
  interpreter's effective environment during read-only preflight, sends
  producer failure reasons to stderr, and records bounded stdout and stderr
  on nonzero exits. Offline regressions cover all three properties.
- **Succeeded evidence:** the macOS host manifest is 31,396 bytes,
  SHA-256
  `a35fca5d96a801952ef6a1315ad789a9d936403f8b89d9b779eac2ee4d8b8242`,
  and binds native closure
  `82b62d948d568ffb6322fe6ba03221936e260d5bf817034ca76c2ac560e7da09`
  at 11,542,753 bytes. The Ubuntu host manifest is 28,045 bytes,
  SHA-256
  `21425de0d19d3f360bf630976ac0e2555fa7e976194a398b05a2d8e11d78e28d`,
  and binds closure
  `81ad0e3f7003c6530a9964f463cedfd73a768ad13d8deb069bf408a907480f73`
  at 2,513,608 bytes.
- **Absent evidence:** the Cargo CAS is empty. No dedicated `Cargo.lock`,
  `input.lock`, canonical graph, generated host-manifest copies, integration
  input acceptance record, compiled object, linked binary, or integration
  execution exists.
- **Remaining uncertainty:** dependency resolution and every later Exact
  producer/adapter/window boundary were never reached. This outcome is not
  evidence of a Cargo, network, dependency-compatibility, or Exact API defect.
- **Owner and next experiment:** owner Charlie Cheever must explicitly reopen
  the closed WIP slot and separately authorize any new network-capable
  transaction. The one bounded next experiment is then to run read-only
  preflight with the direct Xcode framework Python executable, require the
  effective-environment probe to pass before either marker, and only under a
  fresh one-transaction grant attempt acquisition once. The standing
  `expo-build-*` machine authorization does not turn the consumed one-shot
  grant into a retry.

## Reopen authorization

Recorded at `2026-07-25T21:47:47Z`, the first retained UTC after the owner's
message, Charlie Cheever replied verbatim (this is not claimed as a
finer-grained message timestamp):

> Reopen LLP 0143 and authorize one fresh acquisition transaction using the
> direct Xcode framework Python, conditional on read-only preflight passing.

This is the owner decision required by LLP 0143 §Outcomes to reopen the WIP
slot, plus one new single-use network-capable acquisition grant. It does not
erase, reuse, or alter v1; v2 is a separately authorized fresh transaction.
The fresh attempt is constrained as follows:

- invoke both the orchestrator and its selected local Python children through
  `/Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python`,
  whose preflight identity is SHA-256
  `057446db49d0bb2e41903364c55c7bfee7ac04d17f60c20cea044f59d0b84e00`,
  with `Python 3.9.6` and inner framework runtime
  `/Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/Python3`
  at SHA-256
  `e631cdd2553d2c52fa9df3da34b7b751a47369428da9ef2b7625de0085c74ffe`;
- separately attest the acquisition interpreter's
  `/Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/lib`
  resource tree as 1,810 canonical entries, 40,793,872 logical regular-file
  bytes, and manifest SHA-256
  `72596ec84b1a988537b9efeac5e684ac47a9e3b47a4e1ee3a0878535defebc04`;
  this is transaction-producer evidence, not a widening of the later
  Rust/C native-build closure;
- require isolated `-I -B` execution, reject effective Python import-control
  environment, bind `sys.path` and loaded-module origins/hashes, and re-attest
  the launcher, framework runtime, and resource tree immediately before and
  after each directly invoked local Python child and again after acquisition;
- require read-only preflight to pass before creating either new marker;
- use fresh receipt/local/remote transaction identities ending in `v2`; the
  v1 receipt, local transaction directory, remote marker, and evidence remain
  immutable;
- use the already named `expo-build-1000` under the recorded hash-attested
  host grant and standing project-scoped `expo-build-*` authorization, after
  the preflight load, memory, disk, host-key, and remote-marker checks;
- stop before integration compilation, linking, or execution and publish
  exact generated bytes only at
  `INTEGRATION_INPUTS_AWAITING_OWNER`; and
- consume this fresh grant on the first v2 `run` invocation under any outcome.
  Another refresh or retry would require another explicit owner grant.

No GitHub push, phone/device operation, Exact repin/source modification, or
integration-input approval is granted.

The pinned Xcode paths are root-owned. A privileged actor concurrently
replacing and restoring root-owned Xcode bytes entirely between two immediate
boundary checks is outside this user-scoped transaction's threat model;
lasting or unprivileged mutation fails the byte/stat/resource readbacks.

## V2 terminal disposition

At `2026-07-25T22:26:21Z`, the reopened LLP 0143 slot reached terminal
Outcome 2 at the **dependency-acquisition target-emptiness** boundary. This
preserves the v1 disposition above as history: v2 was a fresh transaction
whose independently authorized grant is now consumed.

- **Precondition passed:** standalone read-only preflight returned the exact
  `status=PREFLIGHT_PASS` result before the first v2 `run`. It re-attested the
  direct Xcode framework Python launcher, runtime, and 1,810-entry resource
  tree at the identities recorded under `Reopen authorization`. It also
  admitted `expo-build-1000` with 1,793,049,174,016 available bytes,
  264,083,329,024 available memory bytes, load `0.0`, and 96 processors. The
  v2 receipt and both transaction markers were absent at that boundary.
- **Exactly-once result:** the first and only v2 `run` invocation started at
  `2026-07-25T22:24:50Z` and failed at `2026-07-25T22:26:21Z`. Per the grant,
  that invocation consumed the fresh authorization under this outcome. It was
  not retried.
- **Expected:** the dependency producer exits zero with the exact
  `INTEGRATION_INPUTS_AWAITING_OWNER` four-key result and publishes the
  dedicated `Cargo.lock`, canonical graph, `input.lock`, two generated
  native-toolchain manifest copies, and one Cargo-closure pointer without
  compiling.
- **Observed:** the terminal receipt records status `FAILED`, phase
  `dependency-acquisition`, and the exact failure:
  `TransactionError: dependency acquisition: command failed (2):
  stderr='error=Cargo target: directory is not empty:
  /Users/ccheever/expose-build/llp0143/workspace-parent-v2/llp0143-acquire-3uf7s398/target\n';
  stdout='status=ACQUISITION_FAILED\n'`.
- **Durable receipt:** the external receipt at
  `/Users/ccheever/expose-build/llp0143/initial-acquisition-receipt-v2.json`
  is 21,662 bytes with SHA-256
  `fdb1e21ade707e4ba1ac17a5d4e128d651b2a61cb66fae1e3dd1b5455bb6d562`.
  Its repository evidence copy at
  `docs/exact-native-host-runs/20260725T222450Z-initial-acquisition-v2/receipt.v1.json`
  is byte-for-byte identical.
- **Succeeded native evidence:** v2 captured the same admitted native
  identities as v1. The macOS host manifest is 31,396 bytes at SHA-256
  `a35fca5d96a801952ef6a1315ad789a9d936403f8b89d9b779eac2ee4d8b8242`
  and binds the 11,542,753-byte closure
  `82b62d948d568ffb6322fe6ba03221936e260d5bf817034ca76c2ac560e7da09`.
  The Ubuntu manifest is 28,045 bytes at SHA-256
  `21425de0d19d3f360bf630976ac0e2555fa7e976194a398b05a2d8e11d78e28d`
  and binds the 2,513,608-byte closure
  `81ad0e3f7003c6530a9964f463cedfd73a768ad13d8deb069bf408a907480f73`.
- **Absent evidence and stopped scope:** the v2 Cargo CAS is empty, the
  workspace parent is empty, and no dedicated `Cargo.lock`, canonical graph,
  `input.lock`, generated native-toolchain manifest copy, Cargo-closure
  pointer, compiled object, linked binary, or integration execution exists.
  V1 remains immutable.
- **Root cause and retained correction:** Cargo 1.93.1 successfully completed
  the real `cargo generate-lockfile`, but its admitted query-only rustc
  invocation wrote `target/.rustc_info.json` before the strict empty-target
  readback. This was a version-query cache, not compilation. Host-only,
  no-network reproductions proved that setting `CARGO_CACHE_RUSTC_INFO=0`
  leaves the target exactly empty through `generate-lockfile`, `vendor`, and
  `metadata`. The retained correction forces that value for every admitted
  Cargo invocation and keeps the empty-target assertion; it does not admit
  `.rustc_info.json` as a build artifact.
- **Owner and next experiment:** no v2 grant remains. Any next
  network-capable acquisition requires Charlie Cheever to reopen the closed
  WIP slot and explicitly authorize one new fresh transaction. Only then may
  a bounded experiment use fresh receipt, marker, workspace, and CAS
  identities, require standalone read-only preflight to pass, and invoke
  `run` once. Integration compilation, linking, execution, and the owner
  exact-byte checkpoint remain unreached.

```text
reopened_recorded_at=2026-07-25T21:47:47Z
previous_terminal_outcome=2 (v1 dependency-acquisition environment admission)
v2_preflight_status=PREFLIGHT_PASS
v2_transaction_started_at=2026-07-25T22:24:50Z
v2_transaction_failed_at=2026-07-25T22:26:21Z
execution_state=CLOSED_OUTCOME_2
fresh_transaction=v2
fresh_transaction_authorized=consumed (single use; no retry)
fresh_transaction_condition=read-only preflight PASS
fresh_receipt=/Users/ccheever/expose-build/llp0143/initial-acquisition-receipt-v2.json
fresh_local_transaction=/Users/ccheever/expose-build/llp0143/transaction-v2
fresh_remote_transaction=/var/cache/expose-build/llp0143-initial-acquisition-v2
fresh_workspace_parent=/Users/ccheever/expose-build/llp0143/workspace-parent-v2
fresh_cargo_cas=/Users/ccheever/expose-build/llp0143/cargo-cas-v2
fresh_native_cas=/Users/ccheever/expose-build/llp0143/native-cas-v2
person_hours_used=8.69
person_hours_unspent_released=31.31
person_hours_remaining=0.00 (gate closed)
```

## Second reopen and iterative acquisition authorization

Recorded at `2026-07-25T23:20:53Z`, the first retained UTC after the owner's
message, Charlie Cheever replied verbatim (this is not claimed as a
finer-grained message timestamp):

> Reopen LLP 0143 and authorize one fresh v3 acquisition transaction using the
> direct Xcode framework Python, conditional on read-only preflight passing.
>
> If you need to do mulitple acquisition attempts to get it, doo as many as
> you need

This is the owner decision required by LLP 0143 §Outcomes to reopen the WIP
slot after v2. The first sentence grants one fresh v3 transaction. The second
sentence supplies advance authorization for additional sequential fresh
acquisition transactions if a fail-closed acquisition blocker must be
corrected before reaching the exact-byte checkpoint. It does not permit
reusing or erasing any receipt or transaction identity.

Every attempt under this authorization inherits the v3 condition and the
constraints recorded for v2:

- run standalone read-only preflight through the pinned direct Xcode framework
  Python and require `PREFLIGHT_PASS` before creating either transaction
  marker;
- allocate a never-before-used `vN` receipt, local marker, remote marker,
  workspace parent, Cargo CAS, and native CAS for each attempt;
- consume that attempt's grant on its first `run` invocation under any
  outcome; never invoke `run` twice against one identity;
- after failure, freeze and copy the terminal receipt, diagnose from
  read-only/host-static evidence, commit and validate any bounded correction,
  and only then prepare the next fresh attempt;
- stop the acquisition sequence immediately when
  `INTEGRATION_INPUTS_AWAITING_OWNER` is reached. No integration compilation,
  linking, or execution may precede Charlie's separate exact-byte approval;
  and
- stop for new owner/review authority rather than iterating if a correction
  would change the Exact pin, modify Exact source, substantively amend the
  Accepted Plan, exceed the original 40-person-hour cap, or leave the
  acquisition boundary.

The authorization does not grant a GitHub push, phone/device operation,
integration-input approval, or later compilation/execution. It ends on the
first successful acquisition checkpoint, owner revocation, a boundary
requiring new authority, or the unchanged 40-person-hour ceiling.

The first fresh identities are:

```text
reopened_recorded_at=2026-07-25T23:20:53Z
execution_state=REOPENED_PREFLIGHT_PENDING
next_transaction=v3
transaction_authority=sequential fresh attempts until first acquisition success or governing stop
transaction_condition=standalone read-only preflight PASS for every attempt
receipt=/Users/ccheever/expose-build/llp0143/initial-acquisition-receipt-v3.json
local_transaction=/Users/ccheever/expose-build/llp0143/transaction-v3
remote_transaction=/var/cache/expose-build/llp0143-initial-acquisition-v3
workspace_parent=/Users/ccheever/expose-build/llp0143/workspace-parent-v3
cargo_cas=/Users/ccheever/expose-build/llp0143/cargo-cas-v3
native_cas=/Users/ccheever/expose-build/llp0143/native-cas-v3
person_hours_used=8.69
person_hours_remaining=31.31
```

## V3 attempt disposition

V3 is an immutable failed attempt within the still-open bounded acquisition
campaign; it is not a reusable transaction identity and is not yet a terminal
Plan outcome.

- **Precondition passed:** standalone read-only preflight returned
  `status=PREFLIGHT_PASS` before either v3 marker existed. The direct Xcode
  Python launcher, runtime, and 1,810-entry resource tree matched the
  previously pinned identities. `expo-build-1000` reported
  1,793,046,532,096 available bytes, 264,075,157,504 available memory bytes,
  load `0.0`, and 96 processors.
- **Exactly-once result:** the first and only v3 `run` started at
  `2026-07-25T23:25:07Z` and failed at `2026-07-25T23:26:58Z`. V3 is consumed
  and was not rerun.
- **Observed:** the terminal receipt records status `FAILED`, phase
  `dependency-acquisition`, and
  `TransactionError: dependency acquisition: command failed (2):
  stderr='error=addr2line: bad checksum\n';
  stdout='status=ACQUISITION_FAILED\n'`.
- **Durable receipt:** the external receipt is 21,559 bytes with SHA-256
  `b7ab1dd6fe3773808c1c82ac500eeb7d9b563ea353cbfc8e5d3423214bfaa062`.
  The repository evidence copy named in `Fixed authority` is byte-for-byte
  identical.
- **Succeeded native evidence:** both native captures again match v1/v2
  exactly. The macOS host manifest is 31,396 bytes at SHA-256
  `a35fca5d96a801952ef6a1315ad789a9d936403f8b89d9b779eac2ee4d8b8242`
  and binds the 11,542,753-byte closure
  `82b62d948d568ffb6322fe6ba03221936e260d5bf817034ca76c2ac560e7da09`.
  The Ubuntu manifest is 28,045 bytes at SHA-256
  `21425de0d19d3f360bf630976ac0e2555fa7e976194a398b05a2d8e11d78e28d`
  and binds the 2,513,608-byte closure
  `81ad0e3f7003c6530a9964f463cedfd73a768ad13d8deb069bf408a907480f73`.
- **Absent evidence and stopped scope:** the v3 Cargo CAS and workspace parent
  are empty. The dedicated lock, graph, input lock, generated host-manifest
  copies, compiled objects, linked binary, and integration execution are
  absent. The pristine Expose and Exact clones remain clean.
- **Root cause:** real Cargo 1.93.1 completed `generate-lockfile`, dependency
  vendoring, and offline metadata. Cargo metadata format 1 does not supply a
  registry-package checksum field; the verifier nevertheless required that
  field and failed on `addr2line`, the first registry package encountered.
  The generated lock records `addr2line` 0.26.1 at checksum
  `59317f77929f0e679d39364702289274de2f0f0b22cbf50b2b8cff2169a0b27a`,
  and the locally cached crate bytes match it. This is not evidence of a
  corrupt crate.
- **Retained correction:** derive each registry checksum from a strict parse
  of the generated dedicated lock, join it exactly by package name, version,
  and source to Cargo metadata, require the vendored
  `.cargo-checksum.json.package` value and complete per-file checksum set to
  match, and place only that lock-derived checksum in the canonical graph.
  Missing, extra, duplicate, malformed, or conflicting identities remain
  fatal.
- **Host/static proof:** 62 direct-Xcode-Python acquisition/orchestrator
  fixtures pass. A real Cargo 1.93.1 offline fixture with one active and one
  disabled optional dependency proved that `cargo vendor --versioned-dirs`
  materializes exactly every locked registry package while the active
  metadata graph is a strict subset. Registry manifests and every target are
  now confined to their exact checksum-verified package directory; duplicate
  checksum-record keys, unknown checksum-record fields, lexical or symlink
  escapes, and exact or case-folded package-directory collisions fail closed.
  Independent review found no remaining pre-v4 blocker. The 78 ordinary
  workspace tests, strict Clippy, LLP reference check, whitespace check, and
  `./dev check` also pass.

The next permitted transaction is v4, after the retained correction passes
host/static fixtures and a fresh standalone preflight:

```text
execution_state=REOPENED_PREFLIGHT_PENDING
next_transaction=v4
receipt=/Users/ccheever/expose-build/llp0143/initial-acquisition-receipt-v4.json
local_transaction=/Users/ccheever/expose-build/llp0143/transaction-v4
remote_transaction=/var/cache/expose-build/llp0143-initial-acquisition-v4
workspace_parent=/Users/ccheever/expose-build/llp0143/workspace-parent-v4
cargo_cas=/Users/ccheever/expose-build/llp0143/cargo-cas-v4
native_cas=/Users/ccheever/expose-build/llp0143/native-cas-v4
```

## V4 attempt disposition

V4 is an immutable failed attempt within the still-open bounded acquisition
campaign. Its single-use identities may not be reused.

- **Precondition passed:** standalone read-only preflight returned
  `status=PREFLIGHT_PASS` before either v4 marker existed. The direct Xcode
  Python launcher, runtime, and 1,810-entry resource tree matched their pinned
  identities. `expo-build-1000` reported 1,793,043,890,176 available bytes,
  264,063,410,176 available memory bytes, load `0.01`, and 96 processors.
- **Exactly-once result:** the first and only v4 `run` started at
  `2026-07-25T23:53:10Z` and failed at `2026-07-25T23:54:34Z`. Process and
  marker inspection confirms that no second invocation occurred and no v4
  process remains.
- **Observed:** the terminal receipt records status `FAILED`, phase
  `dependency-acquisition`, and the first missing declared target:
  `taffy target[1]: cannot resolve
  <EXACT>/vendor/taffy/examples/basic.rs: [Errno 2] No such file or
  directory`.
- **Durable receipt:** the external receipt is 21,752 bytes with SHA-256
  `56db43b0528e24137276e801defd550a7b9e54165266a9a357b312242c4b9ddc`.
  The repository evidence copy named in `Fixed authority` is byte-for-byte
  identical and canonical.
- **Succeeded native evidence:** the macOS and Ubuntu host/closure manifests
  again match the v1-v3 identities exactly. The local CAS copies and pulled
  Ubuntu closure were independently rehashed.
- **Absent evidence and stopped scope:** the workspace parent and Cargo CAS
  are empty; all five planned generated inputs are absent; both pristine
  source clones are clean at their receipt-bound commits and trees; and no
  object, linked integration binary, or integration execution exists.
- **Root cause:** Cargo metadata faithfully reproduces every target declared
  in a package manifest, not only targets selected for a root build. The
  pinned Taffy manifest declares one library and eight examples, while
  `vendor/taffy/EXACT-PATCHES.md` explicitly records that the curated Exact
  tree removed `examples/`. The integration uses Taffy as a dependency, so a
  fixed root-bin build selects its library, not its examples. The verifier
  nevertheless strict-resolved every declaration. This is not a missing
  build input or a changed Exact identity.
- **Retained correction:** bind the exact stable root-bin Cargo target
  selection into the canonical graph. Strictly attest every selected root
  target, dependency library/proc-macro target, and build script. The generated
  integration root must expose exactly the fixed gate binary and no other
  Cargo target; this prevents an uncredited root library or build script from
  participating despite `--bin`. Separately retain every non-selected
  dependency bin/example/test/bench declaration, including its normalized
  logical path, required features, exclusion reason, and present/absent state.
  Unknown or ambiguous kinds, missing selected sources, target-selection
  drift, path escape, symlink alias, or gitlink reach remain fatal. Because
  `input.lock` binds the graph digest, the later credited build must use
  exactly this owner-reviewed selection.
- **Host/static proof:** 63 direct-Xcode-Python
  acquisition/orchestrator fixtures pass, including the real Cargo metadata
  shapes and absent Taffy example declarations that stopped v4. Independent
  review found and resolved fail-closed root-target-surface and duplicate
  literal-key defects, then reported no remaining pre-v5 blocker. The 78
  ordinary workspace tests, strict Clippy, LLP reference check, whitespace
  check, receipt/source readback, and `./dev check` (36 pass, 5 declared
  skips, 0 fail) also pass.

The next permitted transaction is v5, only after this correction passes
host/static fixtures, independent review, and a fresh standalone preflight:

```text
execution_state=REOPENED_PREFLIGHT_PENDING
next_transaction=v5
receipt=/Users/ccheever/expose-build/llp0143/initial-acquisition-receipt-v5.json
local_transaction=/Users/ccheever/expose-build/llp0143/transaction-v5
remote_transaction=/var/cache/expose-build/llp0143-initial-acquisition-v5
workspace_parent=/Users/ccheever/expose-build/llp0143/workspace-parent-v5
cargo_cas=/Users/ccheever/expose-build/llp0143/cargo-cas-v5
native_cas=/Users/ccheever/expose-build/llp0143/native-cas-v5
```

## V5 successful acquisition checkpoint

V5 reached the Plan-required exact-byte owner checkpoint. The iterative
acquisition campaign is closed; no additional acquisition attempt is
permitted or needed for these inputs.

- **Precondition passed:** the standalone read-only preflight returned
  `status=PREFLIGHT_PASS` while both transaction markers and the receipt were
  absent. The direct Xcode Python launcher, runtime, and 1,810-entry resource
  tree matched their fixed hashes. The pristine Expose source was commit
  `d8706db52dc8fc73b847204e5e803737b2265517`, tree
  `2a4d010310eedeae44fa4bf9cc008e871f26200b`; Exact remained at the accepted
  commit/tree. `expo-build-1000` reported 1,793,041,248,256 available bytes,
  264,063,868,928 available memory bytes, load `0.00`, and 96 processors.
- **Exactly-once result:** the only v5 `run` started at
  `2026-07-26T00:29:24Z` and reached
  `INTEGRATION_INPUTS_AWAITING_OWNER` at `2026-07-26T00:31:32Z`. The canonical
  40,651-byte receipt has SHA-256
  `48a6baf57b476f7af5bf8679468eee394df8bda8b2c18661c7c43508804f7913`,
  contains one start and one terminal event, and records no failure.
- **Generated bytes:** the dedicated lock is 60,113 bytes at SHA-256
  `90c1f15ab71b4eb6a90a1a48708b14cc33b0d8171914667e5ee2f59b3f04661e`;
  the canonical graph is 532,286 bytes at
  `e744a2553309efeb7f3db88ac862faa91fc2b4211136e179cf0647a8c055a321`;
  and `input.lock` is 8,110 bytes at
  `051b73c116ddc33c00569bfe31ed72c42d4d18a7e230612b45eb881475537f9b`.
  Both host-manifest bytes retain the previously audited identities. Exact
  copies of all five outputs are frozen under `tools/exact-native-host/`.
- **Cargo closure:** the canonical 3,058,187-byte manifest has SHA-256
  `38723a6a1589c2d68ff7d7f0bbcae1cc5f58d85070103d97d5d1a5270578b9f2`,
  binds 17,847 vendor files and both lock identities, and is stored at
  `cas://cargo/sha256/38723a6a1589c2d68ff7d7f0bbcae1cc5f58d85070103d97d5d1a5270578b9f2`
  beneath the v5 Cargo CAS.
- **Graph:** 249 packages equal 249 resolve nodes, with 667 edges, 305
  selected targets, and 794 retained non-build declarations. The fixed
  target-selection identity is
  `869f429aa914ed94348480b7bec05a457312df9cbceb162741f61065c4a3c700`;
  the root is exactly the fixed gate binary, and Taffy's eight intentionally
  absent examples remain visible with no build credit.
- **Independent evidence:** three read-only audits agreed on the receipt,
  source identities, generated byte hashes, markers, graph/lock joins, and
  native manifests. Two independently rehashed all 17,847 Cargo files with
  zero discrepancy; the native verifier reconstructed both complete native
  closure/symlink chains.
- **Stopped scope:** the generated workspace parent is empty. No v5
  transaction process remains, and no integration compilation, linking,
  binary generation, or integration execution occurred.

At `2026-07-26T02:01:55.272Z`, Charlie Cheever explicitly approved the exact
pre-approval record blob
`d1452ae10d3f4382fe601638ce414ab425261238` and authorized the Accepted Plan's
offline integration build and evidence run. The acquisition campaign remains
closed, and all approved bytes remain immutable. The next state is:

```text
execution_state=OWNER_APPROVED_BUILD_PREFLIGHT_PENDING
compile_authority=PRESENT_ONLY_UNDER_ACCEPTED_FAIL_CLOSED_RUNNER
link_authority=PRESENT_ONLY_UNDER_ACCEPTED_FAIL_CLOSED_RUNNER
integration_run_authority=PRESENT_ONLY_UNDER_ACCEPTED_FAIL_CLOSED_RUNNER
```

## Credited-admission terminal disposition

LLP 0143 reached its prescribed terminal Outcome 2 at the earliest named
**source/admission** boundary. This ends the reopened WIP slot; it does not
relax the Accepted Plan or earn real-producer, pixel, window, or bench credit.

- **Read-only preflight correction:** the first pristine preflight at
  `2026-07-26T02:55:21.431265Z` stopped before any durable run at
  `PREAPPROVAL_RECORD_INVALID`. The immutable pre-approval blob spells its
  status `AWAITING_OWNER_APPROVAL`; the initial verifier expected the shorter
  `AWAITING_OWNER`. The retained correction checks the exact frozen spelling
  and has a host fixture. No evidence directory, Cargo/build action, network
  request, or device action was started by that preflight.
- **Admitted preflight:** from pristine Expose commit
  `0bafb839970f658856c497c9d248dbc8058e8173` and the pinned pristine Exact
  commit, the corrected isolated-Python preflight returned the exact expected
  `SANDBOX_CAPABILITY_UNAPPROVED` blocker. It passed runner/environment/store
  admission, both complete source attestations, Plan and owner-approval
  authority, every approved input identity, 21 dependency-manifest joins, all
  17,847 Cargo closure files, and both native closure structures.
- **Single durable run:** the only authorized `run` invocation started at
  `2026-07-26T02:56:50.130837Z` and wrote its terminal receipt at
  `2026-07-26T02:56:55.234098Z`. The external originals are under
  `/Users/ccheever/expose-build/llp0143/credited-admission-20260726T025636Z/`.
  `started.v1.json` is 526 bytes at SHA-256
  `4be4562b5c8f76c0ba81a378801798c48a9f6daec18dc6496d823f4a7d940bc2`;
  `receipt.v1.json` is 9,809 bytes at SHA-256
  `f25a5adfef65feb645c76b9095ac57dab93a691cb44ec60507e3e60e93268da3`.
  The checked-in evidence copies are byte-identical.
- **Expected:** an owner-approved, closure-bound
  `credited_admission_launcher` for each host, with bootstrap and descendant
  filesystem/process deny-by-default enforcement, complete successful
  read/execute observation, canonical `read-set.v1.json` and
  `exec-set.v1.json`, and fail-closed zero-drop accounting.
- **Observed:** the exact approved `input.lock` has no
  `credited_admission` field. Both approved host manifests have zero launcher
  roles. The matching Ubuntu closure entries are headers, libraries, and
  symlinks; the matching macOS entries are SDK headers, text stubs,
  directories, symlinks, and manpages—not an admitted executable launcher.
  Ambient host tools cannot supply unapproved byte authority.
- **Claim scope:** the receipt is
  `ReproducibleBlockerNonCredit`. Its fixed runner control flow never reaches
  the build phase, but the absent observer also means process counts,
  network/device activity, Cargo/rustc/link/integration/worker/SSH executions
  are recorded as unobserved rather than asserted as independently observed
  zero. Both source worktrees read back pristine after the run.
- **Remaining uncertainty:** no integration compilation, Exact external
  worker, canonical-kernel projection, action receipt, pixels,
  `WindowBackendParity`, named negative corpus, teardown, or
  `UbuntuNativeWindowProof` received credit.
- **Bounded next experiment:** design and independently review a
  bootstrap-covering admission launcher; capture its executable and runtime
  bytes plus capability binding in both native closures; reacquire the changed
  lock/manifests; obtain fresh exact-byte owner approval; and repeat read-only
  preflight before any Cargo invocation. This is a new tranche and requires an
  owner decision under LLP 0143 §Outcomes.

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
| 2026-07-25T21:19:02Z | 2026-07-25T21:23:33Z | Codex root | Final pristine preflight, exact single authorized transaction invocation, monitoring, and terminal receipt readback | 0.08 | 6.37 | 33.63 | failed receipt above; no retry |
| 2026-07-25T21:23:55Z | 2026-07-25T21:27:42Z | Codex postmortem reviewer | Read-only failed-receipt, exit-channel, and retained-artifact audit | 0.06 | 6.43 | 33.57 | receipt SHA-256 and diagnostic-loss finding above |
| 2026-07-25T21:24:00Z | 2026-07-25T21:29:45Z | Codex transaction auditor | Independent read-only native-evidence/CAS/output and no-retry audit | 0.10 | 6.53 | 33.47 | both native captures revalidated; Cargo CAS empty |
| 2026-07-25T21:24:01Z | 2026-07-25T21:28:29Z | Codex evidence auditor | Independent read-only source identities, native manifests, planned outputs, and receipt audit | 0.07 | 6.60 | 33.40 | exact succeeded/absent inventory above |
| 2026-07-25T21:27:42Z | 2026-07-25T21:32:11Z | Codex postmortem reviewer | Read-only assessment of the controlled effective-interpreter reproduction | 0.07 | 6.67 | 33.33 | environment-admission classification above |
| 2026-07-25T21:23:33Z | 2026-07-25T21:41:41Z | Codex root | Independent root-cause reproduction, retained preflight/diagnostic hardening, Outcome-2 evidence freeze, and full host/static validation | 0.30 | 6.97 | 33.03 | 55 acquisition fixtures; `./dev check`: 36 pass, 5 declared skips, 0 fail |
| 2026-07-25T21:47:47Z | 2026-07-25T21:47:47Z | Charlie Cheever / Codex | Verbatim WIP reopen decision and one fresh conditional v2 acquisition grant recorded; no v2 preflight, marker, transaction, or generated input yet | 0.00 | 6.97 | 33.03 | `Reopen authorization` above |
| 2026-07-25T21:47:47Z | 2026-07-25T21:51:57Z | Codex authority auditor | Read-only owner-grant, Outcome-2 reopen, timestamp, budget, and immutable-v1 wording audit | 0.07 | 7.04 | 32.96 | reopen wording above |
| 2026-07-25T21:47:47Z | 2026-07-25T21:54:45Z | Codex interpreter auditor | Read-only direct-Xcode-Python path/hash/version/environment and acquisition-vs-build-closure classification | 0.12 | 7.16 | 32.84 | interpreter identities above |
| 2026-07-25T21:48:22Z | 2026-07-25T21:54:11Z | Codex transaction auditor | Read-only v1/v2 local and remote collision audit; isolated fresh workspace/CAS identities selected | 0.10 | 7.26 | 32.74 | fresh paths above |
| 2026-07-25T21:52:48Z | 2026-07-25T22:00:30Z | Codex interpreter implementer | Initial fail-closed direct-interpreter identity, receipt binding, and negative fixtures | 0.13 | 7.39 | 32.61 | `initial_acquisition.py`; 15 focused fixtures |
| 2026-07-25T21:59:28Z | 2026-07-25T22:02:32Z | Codex interpreter reviewer | Found import-closure and child-execution TOCTOU blockers in the initial binding | 0.05 | 7.44 | 32.56 | findings resolved by the next rows |
| 2026-07-25T22:03:59Z | 2026-07-25T22:12:31Z | Codex interpreter implementer | Isolated child execution, full Python resource identity, per-child bracketing, query-wrapper isolation, and post-acquire re-attestation | 0.14 | 7.58 | 32.42 | 60 acquisition fixtures |
| 2026-07-25T22:13:27Z | 2026-07-25T22:15:45Z | Codex interpreter reviewer | Verified prior fixes and found the unbound absent `python39.zip` import path | 0.04 | 7.62 | 32.38 | resource root widened to bind the complete `lib` namespace |
| 2026-07-25T22:17:55Z | 2026-07-25T22:18:23Z | Codex interpreter reviewer | Final read-only review of widened resource root and explicit `sys.path` containment | 0.01 | 7.63 | 32.37 | PASS; no remaining interpreter-binding blocker |
| 2026-07-25T21:47:47Z | 2026-07-25T22:22:07Z | Codex root | Reopen/grant recording, v2 isolation design, interpreter-binding review and hardening, regressions, and host/static validation | 0.57 | 8.20 | 31.80 | 60 acquisition fixtures; strict Clippy; `./dev check`: 36 pass, 5 declared skips, 0 fail |
| 2026-07-25T22:22:07Z | 2026-07-25T22:34:23Z | Codex root | V2 pristine commit/readback, standalone preflight, exactly-once transaction monitoring, terminal evidence freeze, and query-cache root-cause reproduction | 0.20 | 8.40 | 31.60 | v2 receipt and `V2 terminal disposition` above; no retry |
| 2026-07-25T22:28:32Z | 2026-07-25T22:34:23Z | Codex Cargo-target auditor | Independent read-only failed-phase trace and query-only rustc cache diagnosis | 0.10 | 8.50 | 31.50 | confirmed post-`generate-lockfile` `.rustc_info.json`; no compilation |
| 2026-07-25T22:28:40Z | 2026-07-25T22:32:50Z | Codex v2 evidence auditor | Independent receipt, source identity, native CAS, remote marker, absent-output, and no-retry audit | 0.07 | 8.57 | 31.43 | PASS; repository receipt copy is byte-identical |
| 2026-07-25T22:34:23Z | 2026-07-25T22:41:31Z | Codex root | Strict query-cache suppression, fail-closed regression, v2 disposition/ledger closeout, and full host/static validation | 0.12 | 8.69 | 31.31 | 61 acquisition fixtures; strict Clippy; `./dev check`: 36 pass, 5 declared skips, 0 fail |
| 2026-07-25T23:20:53Z | 2026-07-25T23:20:53Z | Charlie Cheever / Codex | Verbatim second reopen decision, fresh v3 grant, and advance authorization for additional independently preflighted fresh acquisition attempts recorded | 0.00 | 8.69 | 31.31 | `Second reopen and iterative acquisition authorization` above |
| 2026-07-25T23:21:12Z | 2026-07-25T23:22:39Z | Codex authority auditor | Read-only multi-attempt authority, immutable-receipt, stop-boundary, and unchanged-cap audit | 0.02 | 8.71 | 31.29 | PASS; no Plan amendment or clarification required |
| 2026-07-25T23:19:51Z | 2026-07-25T23:23:49Z | Codex v3 invocation auditor | Read-only v3 direct-interpreter, fresh-identity, preflight, and exactly-once invocation review | 0.07 | 8.78 | 31.22 | PASS before v3 invocation |
| 2026-07-25T23:20:53Z | 2026-07-25T23:25:07Z | Codex v3 blocker auditor | Independent read-only v2-to-v3 blocker and fresh-root audit | 0.07 | 8.85 | 31.15 | PASS before v3 invocation |
| 2026-07-25T23:29:39Z | 2026-07-25T23:36:15Z | Codex v3 evidence auditor | Immutable receipt, source, native-capture, absent-output, and no-retry audit | 0.11 | 8.96 | 31.04 | PASS; repository receipt copy byte-identical |
| 2026-07-25T23:27:00Z | 2026-07-25T23:40:00Z | Codex checksum implementer | Lock-authoritative checksum join, exact lock/vendor-set verification, and fail-closed fixtures | 0.22 | 9.18 | 30.82 | 23 focused fixtures; 543 registry packages parsed from the pinned Exact lock |
| 2026-07-25T23:28:00Z | 2026-07-25T23:40:12Z | Codex checksum design reviewer | Read-only v3 root-cause, checksum-authority, graph-subset, and vendor-path threat review | 0.20 | 9.38 | 30.62 | identified and resolved path-binding and duplicate-key blockers |
| 2026-07-25T23:41:11Z | 2026-07-25T23:44:40Z | Codex checksum implementer | Exact registry manifest/target confinement, duplicate-key rejection, and case/path collision hardening | 0.06 | 9.44 | 30.56 | 23 focused fixtures |
| 2026-07-25T23:41:28Z | 2026-07-25T23:45:27Z | Codex Cargo-set reviewer | Real Cargo 1.93.1 no-network lock/vendor/disabled-optional set-semantics smoke | 0.07 | 9.51 | 30.49 | vendor = lock; default graph is a strict subset |
| 2026-07-25T23:45:44Z | 2026-07-25T23:49:32Z | Codex final pre-v4 reviewer | Read-only final checksum, closure, canonical-path, and no-compile authority audit | 0.06 | 9.57 | 30.43 | PASS; no remaining pre-v4 blocker |
| 2026-07-25T23:20:53Z | 2026-07-25T23:50:28Z | Codex root | V3 preflight/invocation, evidence freeze, root-cause reproduction, correction review, and full host/static validation | 0.49 | 10.06 | 29.94 | v3 receipt above; 62 Python fixtures; 78 Rust tests; strict Clippy; LLP and repository checks |
| 2026-07-25T23:55:45Z | 2026-07-26T00:00:10Z | Codex v4 evidence auditor | Read-only receipt, source, native-capture, absent-output, and no-retry audit | 0.07 | 10.13 | 29.87 | PASS; repository receipt copy byte-identical |
| 2026-07-25T23:55:59Z | 2026-07-26T00:00:47Z | Codex target-selection design reviewer | Read-only v4 root cause and fixed Cargo target-projection design | 0.08 | 10.21 | 29.79 | diagnosed declared-target versus selected-target mismatch |
| 2026-07-25T23:56:10Z | 2026-07-26T00:00:40Z | Codex Cargo-target reviewer | Read-only Cargo metadata and fixed-build reachability audit | 0.08 | 10.29 | 29.71 | selected dependency libraries/build scripts; retained non-build declarations |
| 2026-07-26T00:02:46Z | 2026-07-26T00:13:10Z | Codex target-selection implementer | Fixed target-selection graph, selected-source attestation, retained declaration inventory, and fail-closed fixtures | 0.17 | 10.46 | 29.54 | 23 focused direct-Xcode-Python fixtures |
| 2026-07-26T00:14:00Z | 2026-07-26T00:14:44Z | Codex target-selection implementer | Duplicate target-identity hardening | 0.01 | 10.47 | 29.53 | same-name/different-kind positive and same-identity negative fixtures |
| 2026-07-26T00:17:41Z | 2026-07-26T00:18:13Z | Codex target-selection implementer | Exact one-bin integration-root surface enforcement | 0.01 | 10.48 | 29.52 | root lib/custom-build/example/test negatives |
| 2026-07-26T00:19:44Z | 2026-07-26T00:20:07Z | Codex target-selection implementer | Duplicate literal-key cleanup and AST regression | 0.01 | 10.49 | 29.51 | 24 focused direct-Xcode-Python fixtures |
| 2026-07-26T00:14:17Z | 2026-07-26T00:20:48Z | Codex final pre-v5 reviewer | Read-only fixed-argv, target classification, path confinement, gitlink, artifact-dependency, duplicate, and determinism audit | 0.11 | 10.60 | 29.40 | PASS; no remaining pre-v5 blocker |
| 2026-07-25T23:50:28Z | 2026-07-26T00:24:00Z | Codex root | V4 preflight/invocation, evidence freeze, root-cause reproduction, correction review, and full host/static validation | 0.56 | 11.16 | 28.84 | v4 receipt above; 63 Python fixtures; 78 Rust tests; strict Clippy; LLP and repository checks |
| 2026-07-26T00:26:56Z | 2026-07-26T00:28:24Z | Codex pre-v5 invocation auditor | Read-only fresh-identity, source, direct-Python, capacity, and exactly-once argument audit | 0.02 | 11.18 | 28.82 | PASS before v5 invocation |
| 2026-07-26T00:31:50Z | 2026-07-26T00:38:05Z | Codex v5 evidence auditor | Read-only receipt, source, markers, complete Cargo/native CAS, and no-build audit | 0.10 | 11.28 | 28.72 | PASS; all 17,847 Cargo files independently rehashed |
| 2026-07-26T00:32:09Z | 2026-07-26T00:37:33Z | Codex v5 semantic auditor | Read-only lock/graph/selection/manifest/full-closure semantic verification | 0.09 | 11.37 | 28.63 | PASS; no byte-approval blocker |
| 2026-07-26T00:32:11Z | 2026-07-26T00:38:31Z | Codex v5 byte-inventory auditor | Read-only exact-byte, CAS namespace, source/output-set, and no-build inventory | 0.11 | 11.48 | 28.52 | PASS; acquisition and review copies byte-identical |
| 2026-07-26T00:24:00Z | 2026-07-26T00:42:00Z | Codex root | V5 fresh-root/preflight/exactly-once invocation, evidence freeze, independent-audit coordination, and owner packet | 0.30 | 11.78 | 28.22 | v5 receipt and pending acceptance record above; no compile/link/run |
| 2026-07-26T02:03:00Z | 2026-07-26T02:03:00Z | Charlie Cheever / Codex | Exact v5 integration-input approval and offline build/evidence authorization recorded | 0.00 | 11.78 | 28.22 | approved pre-approval record blob `d1452ae10d3f4382fe601638ce414ab425261238` |
| 2026-07-26T02:01:55.272Z | 2026-07-26T02:01:55.272Z | Charlie Cheever / Codex | Timestamp correction: owner approval was received at this retained message UTC; the preceding `02:03:00Z` row is the later recording time | 0.00 | 11.78 | 28.22 | exact owner message; authority and approved blob unchanged |
| 2026-07-26T02:03:49.776Z | 2026-07-26T02:07:32.597Z | Codex approval auditor | Read-only approval text, frozen blob/input, timestamp, and authority-scope audit | 0.06 | 11.84 | 28.16 | immutable bytes/scope PASS; timestamp blocker corrected above |
| 2026-07-26T02:01:55.272Z | 2026-07-26T02:09:00Z | Codex root | Approval recording, governing-LLP orientation, authority audit coordination, and timestamp correction | 0.12 | 11.96 | 28.04 | approval record; no build/network/device action |
| 2026-07-26T02:06:43Z | 2026-07-26T02:10:22Z | Codex admission-capability reviewer | Read-only macOS/Ubuntu confinement and complete read/execute-observation feasibility audit | 0.06 | 12.02 | 27.98 | no admitted launcher in either approved native closure |
| 2026-07-26T02:06:45Z | 2026-07-26T02:15:09.650204Z | Codex adapter/input mapper | Read-only credited-entrypoint, Exact public-API, adapter, and integration-manifest identity audit | 0.14 | 12.16 | 27.84 | identified the canonical-template identity join |
| 2026-07-26T02:06:45Z | 2026-07-26T02:14:48Z | Codex window-parity auditor | Read-only credited window/golden reachability and accepted-graph audit | 0.14 | 12.30 | 27.70 | no real-producer parity entrypoint in approved bytes |
| 2026-07-26T02:18:50Z | 2026-07-26T02:22:39Z | Codex credited-preflight reviewer | Independent read-only fixed-input admission order, launcher authority, fixture, and Outcome-2 evidence review | 0.06 | 12.36 | 27.64 | source/admission Outcome 2 independently confirmed |
| 2026-07-26T02:36:01Z | 2026-07-26T02:42:48Z | Codex credited-runner code reviewer | Independent read-only provenance, durability, and fail-closed control-flow review | 0.11 | 12.47 | 27.53 | must-fix findings resolved before transaction |
| 2026-07-26T02:36:01Z | 2026-07-26T02:42:58.317267Z | Codex credited-runner fixture reviewer | Independent read-only negative-fixture, evidence-race, and claim-scope review | 0.12 | 12.59 | 27.41 | must-fix findings resolved before transaction |
| 2026-07-26T02:09:00Z | 2026-07-26T02:51:00Z | Codex root | Approved-input feasibility probes, fail-closed runner and durability fixtures, independent-review fixes, and full 89-fixture host/static regression | 0.70 | 13.29 | 26.71 | `credited_runner.py`; no Cargo/build/network/device transaction |
| 2026-07-26T02:51:00Z | 2026-07-26T02:54:31Z | Codex root | Repository-wide host/static validation before credited-runner freeze | 0.06 | 13.35 | 26.65 | `./dev check`: 37 pass, 5 declared skips, 0 fail |
| 2026-07-26T02:54:31Z | 2026-07-26T03:03:58Z | Codex root | Pristine preflight marker correction, admitted preflight, single durable Outcome-2 run, exact evidence freeze, current-state closeout, and targeted regression | 0.16 | 13.51 | 26.49 | terminal receipt above; 89 gate fixtures and LLP check PASS |
| 2026-07-26T02:58:01.204723Z | 2026-07-26T03:03:19.520806Z | Codex terminal-evidence auditor | Independent source, authority, complete Cargo closure, native-manifest, canonical receipt, and blocker-fingerprint audit | 0.09 | 13.60 | 26.40 | PASS; all 17,847 Cargo files and 2,889 Expose entries rehashed |
| 2026-07-26T03:03:58Z | 2026-07-26T03:06:25Z | Codex root | Final evidence/current-state repository validation | 0.04 | 13.64 | 26.36 | `./dev check`: 37 pass, 5 declared skips, 0 fail |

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
authorized_transaction_started_at=2026-07-25T21:21:22Z
authorized_transaction_failed_at=2026-07-25T21:23:33Z
outcome=2 (dependency-acquisition environment admission)
outcome_closed_at=2026-07-25T21:41:41Z
person_hours_used=6.97
person_hours_unspent_released=33.03
person_hours_remaining=0.00 (gate closed)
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

## LLP 0147 DeveloperPixelProof tranche

<!-- @ref LLP 0147#timebox-and-outcomes — this is the separate append-only
16-person-hour ledger for the non-credit Ubuntu Exact pixel tranche. -->

**Accepted Plan:** pre-acceptance blob
`49459f918f60eb4ffdcef2d98c45e8196dde48ae`; accepted status-only blob
`bbe40282b7ef232c333d42a88e35d55a2dd59505`.

**Acceptance record:**
`llp/acceptance-records/2026-07-26-llp-0147-acceptance.md`.

**Evidence class:** `DeveloperPixelProof`.
`llp_0143_credited_admission=false`,
`pinned_real_producer_host_credit=false`,
`complete_read_set_observed=false`, and
`complete_exec_set_observed=false`.

**Budget:** 16.00 person-hours hard cap beginning
`2026-07-26T05:39:50Z`. Waiting for owner input or external state is not
charged. Concurrent worker time is additive. Never rewrite a charged row;
append a correction row when needed.

### LLP 0147 append-only person-hour ledger

| Start UTC | End UTC | Worker | Activity | Hours | Cumulative | Remaining | Evidence |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| 2026-07-26T05:39:50Z | 2026-07-26T05:39:50Z | Charlie Cheever / Codex | Exact-blob acceptance, reviewed presenter authority, and attended-run grant recorded; no implementation, transfer, package mutation, build, or run | 0.00 | 0.00 | 16.00 | LLP 0147 acceptance record |
| 2026-07-26T05:39:50Z | 2026-07-26T05:41:51Z | Codex root | Status-only activation, acceptance-pin construction, governing-LLP orientation, and mandatory reviewer-condition mapping | 0.03 | 0.03 | 15.97 | accepted Plan hash and acceptance record |
| 2026-07-26T05:42:39Z | 2026-07-26T05:49:21Z | Codex execution preflight reviewer | Independent strict-host-key, capacity, competing-load, fixed-cache/source, and collision-free path preflight on both builders | 0.11 | 0.14 | 15.86 | READY; no remote mutation; fixed-input hashes revalidated |
| 2026-07-26T05:42:39Z | 2026-07-26T06:18:08Z | Codex Exact/Expose integration implementer | Real external Exact counter Session A/Session B binary, strict projection normalization, renderer parity, native pointer path, process identity, live checkpoints, and targeted teardown implementation | 0.59 | 0.73 | 15.27 | `tools/exact-native-host/src/main.rs`; rustfmt and diff checks pass; authoritative Ubuntu compile pending |
| 2026-07-26T05:54:25Z | 2026-07-26T06:24:08Z | Codex developer-runner security reviewer | Independent frozen-hash review of authority, offline-unit lifecycle, Session A schema, process identity, evidence finalization, presenter, X11, input, and non-credit barriers | 0.49 | 1.22 | 14.78 | 52 fixtures pass; two P0 and four P1 release blockers returned for remediation; no mutation |
| 2026-07-26T05:41:51Z | 2026-07-26T06:25:22Z | Codex root | Implementation supervision, runner/Rust static review, fixed-input and presenter-contract reconciliation, fixture verification, lifecycle disposition, and fail-closed correction routing | 0.73 | 1.95 | 14.05 | 52 fixtures independently reproduced; partial runner held from execution; no remote mutation |
| 2026-07-26T06:25:23Z | 2026-07-26T06:39:08Z | Codex presenter/session runbook reviewer | Read-only M1–M4 topology and tool-availability derivation for fixed presenter install, loopback Xfce/TigerVNC, in-unit X11, XI2 input evidence, capture, operator checkpoints, and teardown | 0.23 | 2.18 | 13.82 | no remote mutation; identified mandatory direct XI2 display inventory before Session B |
| 2026-07-26T06:19:52Z | 2026-07-26T06:48:04Z | Codex Rust integration static reviewer | Read-only pinned-Exact frame derivation and positive-path/schema/lifecycle audit | 0.47 | 2.65 | 13.35 | exact 29-op Ready and two-op Interactive shapes derived; nine release blockers returned; no mutation |
| 2026-07-26T06:25:22Z | 2026-07-26T06:50:23Z | Codex root | Rust/runner positive-path reconciliation, authenticated semantics-domain split, exact synthetic-root/raw/selectable analysis, and corrective routing | 0.42 | 3.07 | 12.93 | independent Rust and runner review findings joined; no remote mutation |
| 2026-07-26T06:44:25Z | 2026-07-26T06:56:08Z | Codex developer-runner security reviewer | Independent frozen-hash re-review of Session A domain joins, boundary handshake, unit/cgroup teardown, durable cleanup evidence, and action causality | 0.20 | 3.27 | 12.73 | 60 fixtures and Python compile pass; three P0 and four P1 residuals returned; no mutation |
| 2026-07-26T06:54:54Z | 2026-07-26T07:02:02Z | Codex Rust binary self-check implementer | Added the V5-compatible in-binary positive/negative counter allowlist and nonce corpus | 0.12 | 3.39 | 12.61 | 14 bounded checks; rustfmt and diff checks pass; authoritative Ubuntu execution pending |
| 2026-07-26T06:50:23Z | 2026-07-26T07:02:15Z | Codex root | Exact-operation fail-closed gate, synthetic-root normalization, inherited raw/selectable boundary, semantic-domain evidence, terminal readback, and self-check supervision | 0.20 | 3.59 | 12.41 | pinned 29+2 operation union implemented; no remote mutation |
| 2026-07-26T07:02:15Z | 2026-07-26T07:11:41Z | Codex root | Generated-workspace offline compile/Clippy/link/self-check verification, channel-type correction, and fresh read-only Ubuntu capacity/input/package-prestate probes | 0.16 | 3.75 | 12.25 | local build and 14/14 self-checks pass; 1000 idle with zero presenter packages installed; no remote mutation |
| 2026-07-26T07:12:32Z | 2026-07-26T07:18:18Z | Codex presenter-provisioning security reviewer | Independent frozen-hash audit of package identity, root staging, apt policy/simulation/install, failure evidence, poststate, audit, and M1 fixtures | 0.10 | 3.85 | 12.15 | 65 fixtures pass; three P0 and two P1 provisioning blockers plus four missing M1 fixtures returned; no mutation |
| 2026-07-26T07:12:47Z | 2026-07-26T07:22:24Z | Codex final Rust static reviewer | Read-only post-fix review of real-session replay, conversion, schema joins, shutdown/removal, and binary negative coverage | 0.16 | 4.01 | 11.99 | one residual: executable over/under-declared header-count negatives; no other Rust-core blocker |
| 2026-07-26T07:28:41Z | 2026-07-26T07:38:50Z | Codex Session B design reviewer | Independent read-only review of X11 process/window binding, exact-window capture, VNC secret/listener handling, M2/M3/M4 evidence, and teardown ordering | 0.17 | 4.18 | 11.82 | mandatory Session B hardening findings routed against a changing runner; no remote mutation |
| 2026-07-26T05:42:39Z | 2026-07-26T07:51:45Z | Codex developer-runner and presenter implementer | Full fail-closed developer runner, fixed presenter provisioning, Session A/B orchestration, M1–M4 evidence, process/window binding, and observed teardown implementation | 2.15 | 6.33 | 9.67 | frozen-candidate runner `644b34c…`; 78 fixtures and Python compile pass; external tunnel-proof freeze blocker found immediately afterward; no remote mutation |
| 2026-07-26T07:43:13Z | 2026-07-26T07:52:22Z | Codex Ubuntu execution-runbook reviewer | Read-only strict-key fleet/path/tool review, presenter-export and handoff derivation, full remote invocation, and local tunnel lifecycle analysis | 0.15 | 6.48 | 9.52 | both builders idle and fixed caches present; immutable-packet tunnel-proof blocker routed; no transfer or remote mutation |
| 2026-07-26T07:51:45Z | 2026-07-26T08:02:14Z | Codex developer-runner and presenter implementer | External tunnel start/close proof, strict SSH-agent admission, failure-path teardown, all-family listener checks, and final fixture hardening | 0.17 | 6.65 | 9.35 | runner follow-up freeze; 81 fixtures and Python compile pass; no transfer or remote mutation |
| 2026-07-26T08:06:01Z | 2026-07-26T08:12:44Z | Codex Session B frozen-slice reviewer | Independent tunnel-failure, readiness ordering, presenter stop fallback, receipt join, and temporary-workspace teardown review | 0.11 | 6.76 | 9.24 | NOT READY; five mandatory teardown/transport blockers routed; 83 fixtures pass; no remote mutation |
| 2026-07-26T08:06:06Z | 2026-07-26T08:14:49Z | Codex Ubuntu frozen-slice reviewer | Independent finalization, external-transport receipt, post-install failure evidence, changed-path delta, and provisioning-boundary review | 0.15 | 6.91 | 9.09 | NOT READY; four mandatory transport/evidence blockers routed; 83 fixtures and Python compile pass; no remote mutation |
| 2026-07-26T08:06:01Z | 2026-07-26T08:29:41Z | Codex fail-closed correction implementer | Transport failure closure, start-before-readiness persistence, exact-unit stop fallback, deep receipt joins, owned mutable-root cleanup, post-apt delta/reattest epilogue, and direct negative fixtures | 0.39 | 7.30 | 8.70 | runner `56fbbd5…`; 99 fixtures and Python compile pass; no transfer or remote mutation |
| 2026-07-26T08:30:51Z | 2026-07-26T08:33:08Z | Codex Ubuntu corrected-slice reviewer | Frozen-hash re-review of transport, finalization, changed-path, V5, and post-mutation package-state collection | 0.04 | 7.34 | 8.66 | NOT READY; one residual dpkg-poststate/audit epilogue blocker routed; 99 fixtures pass; no remote mutation |
| 2026-07-26T08:31:23Z | 2026-07-26T08:34:38Z | Codex nested receipt/cleanup auditor | Independent full-receipt authenticity and pre-identity mutable-materialization failure review | 0.05 | 7.39 | 8.61 | NOT READY; shallow Session B/Xvnc receipt join and partial-materialization cleanup blockers routed; 99 fixtures pass; no remote mutation |
| 2026-07-26T08:30:52Z | 2026-07-26T08:36:26Z | Codex Session B corrected-slice reviewer | Frozen-hash re-review of malformed transport start, command-exception teardown, mutable ownership timing, and complete receipt/presenter joins | 0.09 | 7.48 | 8.52 | NOT READY; four residual fail-closed blockers routed; 99 fixtures pass; no remote mutation |
| 2026-07-26T08:31:23Z | 2026-07-26T08:57:31Z | Codex final fail-closed correction implementer | Independent dpkg collectors, malformed-start finalization gate, exception-safe presenter stop, atomic mutable materialization, and full Session A/B/Xvnc/capture/teardown packet reconstruction | 0.44 | 7.92 | 8.08 | runner `22e023a…`; 113 fixtures and Python compile pass; no transfer or remote mutation |
| 2026-07-26T08:58:26Z | 2026-07-26T09:00:54Z | Codex final Ubuntu provisioning reviewer | Frozen review of post-apt collection, primary-cause preservation, dirty-host evidence, cleanup, and parser sequencing | 0.04 | 7.96 | 8.04 | NOT READY; combined maintainer-failure/audit-dirty cause-order blocker routed; 113 fixtures pass; no remote mutation |
| 2026-07-26T08:58:28Z | 2026-07-26T09:03:03Z | Codex final Session B teardown reviewer | Frozen review of process/unit teardown joins and mutable/root cleanup artifact reconstruction | 0.08 | 8.04 | 7.96 | NOT READY; exact worker/unit/cgroup/cleanup receipt blockers routed; 113 fixtures pass; no remote mutation |
| 2026-07-26T09:00:54Z | 2026-07-26T09:18:11Z | Codex final cause/teardown correction implementer | Preserve apt/maintainer primary cause across dirty audit, reconstruct exact process/unit/cgroup teardown, and join mutable/root-control cleanup identities | 0.29 | 8.33 | 7.67 | runner `5a64b99…`; 121 fixtures and Python compile pass; no transfer or remote mutation |
| 2026-07-26T09:00:54Z | 2026-07-26T09:18:11Z | Codex nested receipt-teardown analyst | Read-only schema analysis inside the parent correction interval; exact child timestamps were not retained, so the full parent envelope is charged conservatively | 0.29 | 8.62 | 7.38 | no edits or remote access; conservative overcharge prevents an understated ceiling |
| 2026-07-26T09:18:11Z | 2026-07-26T09:22:42Z | Codex final correction implementer | Final receipt-schema/runtime consistency repair and complete static/hash audit | 0.08 | 8.70 | 7.30 | runner `aae2dde…`; 121 fixtures, Python compile, whitespace, and AST contract checks pass; no transfer or remote mutation |
| 2026-07-26T09:23:38Z | 2026-07-26T09:26:21Z | Codex ultimate teardown-schema reviewer | Residual-only review of PID-reuse semantics, exact three-root cleanup, and root-control creation identity | 0.05 | 8.75 | 7.25 | NOT READY; three bounded exact-schema residuals routed; 121 fixtures pass; no remote mutation |
| 2026-07-26T09:22:42Z | 2026-07-26T09:29:35Z | Codex teardown-schema correction implementer | Enforce PID-reuse inequality, exact workspace/Cargo-home/target cleanup, and canonical root-owned `/run` control identity | 0.11 | 8.86 | 7.14 | runner `6b29de6…`; 124 fixtures, Python compile, whitespace, AST, and LLP-anchor checks pass; no transfer or remote mutation |
| 2026-07-26T09:23:43Z | 2026-07-26T09:27:57Z | Codex final Ubuntu provisioning reviewer | Residual-only frozen review of apt-primary-cause preservation, dirty audit evidence, and post-mutation collector finalization | 0.07 | 8.93 | 7.07 | READY on runner `aae2dde…`; 121 fixtures and parser probes pass; later bounded teardown-schema edits do not touch provisioning; no remote mutation |
| 2026-07-26T09:30:27Z | 2026-07-26T09:31:17Z | Codex final teardown-schema reviewer | Frozen confirmation of PID-reuse inequality, exact three-root cleanup, and canonical root-control identity | 0.01 | 8.94 | 7.06 | READY on runner `6b29de6…`; 124 fixtures and real-shaped positive/negative probes pass; no remote mutation |
| 2026-07-26T08:02:14Z | 2026-07-26T09:33:00Z | Codex root | Active supervision, independent reproduction, fail-closed finding reconciliation, tunnel lifecycle smoke tests, final gate execution, and frozen-slice review routing; full wall-clock envelope charged conservatively without subtracting brief waits | 1.51 | 10.45 | 5.55 | final runner `6b29de6…`, tests `7679291…`, and Rust `5e333e2…`; 124 fixtures, local offline Rust checks, strict Clippy, and repository gate pass; no transfer or remote mutation |
| 2026-07-26T09:33:00Z | 2026-07-26T10:12:15Z | Codex root | Frozen-slice commit/push, strict-key hash-attested handoff, clean input materialization, read-only Ubuntu package-control probe, real-host helper-path stop, bounded correction, fixtures, and direct candidate repro; full envelope charged conservatively despite transfer waits | 0.65 | 11.10 | 4.90 | commit `ee07631`; run root `20260726T094220Z`; original probe stopped on absent `tar` with zero package mutation; candidate runner `ee14dd4…` validates all 159 control identities and the 17,354-path declared union; 130 fixtures pass |
| 2026-07-26T10:09:00Z | 2026-07-26T10:16:00Z | Codex Ubuntu helper-path reviewer | Two bounded frozen reviews of ambient helper admission and pre-apt ordering; exact child timestamps were not retained, so the full review envelope is charged conservatively | 0.12 | 11.22 | 4.78 | first verdict NOT READY on post-simulation contents preparse; final verdict READY on runner `4eb532b…` and tests `b8287fe…`; no edits or remote mutation |
| 2026-07-26T10:12:15Z | 2026-07-26T10:18:27Z | Codex root | Residual pre-apt ordering repair, reviewer reconciliation, targeted and full repository verification, hash freeze, and ledger update | 0.10 | 11.32 | 4.68 | 130 fixtures pass; `./dev check`: 38 passed, 5 expected platform skips, 0 failed; no package mutation |
| 2026-07-26T10:22:30Z | 2026-07-26T10:23:54Z | Codex Ubuntu authority-marker reviewer | Bounded frozen review of the byte-exact acceptance-record marker and direct record-identity fixture | 0.02 | 11.34 | 4.66 | READY on runner `7b016e6…` and tests `cfae261…`; no edits or remote mutation |
| 2026-07-26T10:18:27Z | 2026-07-26T10:23:54Z | Codex root | Official preflight marker-stop diagnosis, byte-exact correction, actual-record regression, 131-fixture freeze, direct Ubuntu candidate preflight, and review routing | 0.09 | 11.43 | 4.57 | original official preflight stopped before mutable-root creation; candidate preflight PASS; no package mutation |
| 2026-07-26T10:23:54Z | 2026-07-26T10:28:29Z | Codex root | Passwordless-sudo stop diagnosis, accepted-Plan root-control reconciliation, strict-key direct-root identity/capacity probe, and official command-shape verification | 0.08 | 11.51 | 4.49 | direct root SSH PASS on pinned `expo-build-1000` key; UID 0, expected host, systemd 255, idle load, and 372,735,758,336 bytes free; no package or remote filesystem mutation |
| 2026-07-26T10:28:29Z | 2026-07-26T10:42:09Z | Codex root | Root-context source-admission stop audit, exact per-repository Git ownership exception, hostile-config/wildcard/canonical-path fixtures, real-host sibling isolation probe, independent frozen review, and complete repository gate | 0.23 | 11.74 | 4.26 | initial run stopped before evidence/mutable-root/unit/package creation; acquisition tests 26/26, runner tests 131/131, `./dev check` 38 passed with 5 expected platform skips; reviewer READY; no package mutation |
| 2026-07-26T10:42:09Z | 2026-07-26T10:47:24Z | Codex root | Frozen-fix commit/push, strict-key delta-bundle handoff, official root preflight, controller-admission stop audit, failure-evidence return/validation, and presenter-path type preparse | 0.09 | 11.83 | 4.17 | commit `4936e66`; bundle `148a94f…`; preflight PASS; retained failure evidence validates; no workspace, unit, listener, or package mutation; next experiment is canonical `/usr/bin/python3.12` on fresh output roots |
| 2026-07-26T10:47:24Z | 2026-07-26T11:01:13Z | Codex root | Fresh-root parent staging stop, first real offline-unit teardown probe, failure-evidence return/validation, systemd-255 released-cgroup reconciliation, active-to-teardown identity joins, path-disposition schema, and negative fixtures | 0.23 | 12.06 | 3.94 | emergency attempt left no child state; next probe reached exact access unit then cleaned all mutable/control roots; retained evidence validates; runner 140/140 and acquisition 26/26 pass; no package mutation |
| 2026-07-26T11:01:13Z | 2026-07-26T11:07:36Z | Codex root | Frozen cgroup-lifecycle review, omitted-property fail-closed correction, direct runtime negative, final 141-fixture freeze, and repeated complete repository gate | 0.11 | 12.17 | 3.83 | reviewer READY on runner `2790c08…` and tests `23c9035…`; `./dev check` 38 passed with 5 expected platform skips; no remote access or package mutation |
| 2026-07-26T11:07:36Z | 2026-07-26T11:30:18Z | Codex root | Third retained failure audit, exact systemd loaded/already-unloaded disposition model, stop-GC-race handling, immutable pre-reset/final evidence separation, boolean-exit hardening, targeted-fallback negative, two complete local gates, and frozen review routing | 0.38 | 12.55 | 3.45 | retained `OFFLINE_UNIT_RESET_FAILED` evidence validates; runner 146/146 and `./dev check` 38 passed with 5 expected platform skips; no remote access or package mutation in this interval |
| 2026-07-26T11:07:36Z | 2026-07-26T11:30:18Z | Codex Session B teardown reviewer | Independent evolving and frozen review of systemd terminal disposition, stop race, reset/readback relation, exact saved-cgroup traversal, runtime/validator equivalence, and negative fixtures | 0.38 | 12.93 | 3.07 | exact child timestamps were not retained, so the full parent envelope is charged conservatively; READY on runner `522c22e…` and tests `ed7496b…`; independent 146/146 pass |
| 2026-07-26T11:30:18Z | 2026-07-26T11:54:52Z | Codex root | Close five frozen-review blockers: exact presenter exit typing, full Session A/B active-boundary reconstruction, canonical cgroup inventories, complete Xfce/Xvnc process-to-installed-byte-to-teardown joins, GC-coherent snapshots, and exact nested probe schemas; repeat complete gate | 0.41 | 13.34 | 2.66 | final runner `6c1e351…`, tests `77a8da7…`; 151/151, compile/diff-check, and `./dev check` 38 passed with 5 expected platform skips; no remote access or package mutation |
| 2026-07-26T11:07:36Z | 2026-07-26T11:54:52Z | Codex presenter/receipt reviewer | Independent adversarial review, bounded implementation map, two frozen re-reviews, and direct receipt probes across teardown exits, runtime/evidence equivalence, cgroup-key grammar, Xfce lifecycle identity, GC races, and nested handshake records | 0.41 | 13.75 | 2.25 | aggregate active review time within the envelope, rounded conservatively; initial verdict NOT READY, final READY on exact hashes `6c1e351…` / `77a8da7…`; independent 151/151 and compile pass; no edits |
| 2026-07-26T11:54:52Z | 2026-07-26T12:25:36Z | Codex root | Frozen-slice commit/push and strict-key bundle handoff; admitted preflight; owner-authorized offline build and real Session A; fail-closed evidence return/validation; pinned-source root cause; canonical packet/current-state/host-window closeout; complete repository gate | 0.51 | 14.26 | 1.74 | commit `b6876a2`; bundle `b5fa7c8…`; `SESSION_A_FAILED` packet `20260726T120228Z`; `EVIDENCE_VALID`; `./dev check` 38 passed with 5 expected platform skips; presenter install not reached |
| 2026-07-26T12:03:30Z | 2026-07-26T12:09:00Z | Codex outcome-documentation auditor | Read-only placement and lifecycle audit for terminal disposition, non-credit fields, current state, host-window state, and successor-authority boundary | 0.10 | 14.36 | 1.64 | exact child timestamps were not retained, so the full conservative envelope is charged; accepted Plan and acceptance record remain byte-stable |
| 2026-07-26T12:03:30Z | 2026-07-26T12:12:27Z | Codex post-run host auditor | Strict-key read-only mutable-root, control, unit, cgroup, process, dpkg, 159-package, and remote-evidence preservation audit | 0.15 | 14.51 | 1.49 | exact child start was not retained, so the full conservative envelope is charged; clean host PASS; all 19 remote artifacts verify |
| 2026-07-26T12:03:30Z | 2026-07-26T12:14:30Z | Codex pinned-Exact protocol auditor | Read-only derivation of the complete initial 30-operation batch, reconnect-vs-mount distinction, and smallest exact successor correction | 0.18 | 14.69 | 1.31 | exact child timestamps were not retained, so the full conservative envelope is charged; pinned blobs only; no edit, build, or transaction |

### LLP 0147 terminal disposition — Reproducible blocker

<!-- @ref LLP 0147#timebox-and-outcomes — the earliest real automated-session
failure closes this execution slot even though its ceiling was not exhausted. -->

LLP 0147 reached terminal Outcome 2 at the **automated Session A** boundary.
The owner-authorized transaction began at
`2026-07-26T12:00:50.213112Z`; its finalized evidence was returned by
`2026-07-26T12:02:28Z`. This ends the Plan's execution slot. Unused ceiling
does not carry forward and the standing `expo-build-*` machine grant does not
authorize a retry.

- **Fixed identities:** Expose commit/tree
  `b6876a2efccb88f1f68141c5a6d4f7a3d8c10049` /
  `20671f260e820e56002df5fc3ee0b0a1514b9c77`; Exact commit/tree
  `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` /
  `f900cd86e9e8c70bef8492fb87b2315133ec6b77`; runner SHA-256
  `6c1e35133da052afe491d035e06ad3e27d3905d939dc62d3c46f98c1e0888b98`;
  built integration binary SHA-256
  `6763b803771f990e1dff90330e1c29686ffcd7827507a06e528033c3fc379e2c`.
- **Last satisfied requirements:** strict-key/source/authority/input preflight,
  offline workspace materialization, metadata, build, post-build reattestation,
  and the binary's synthetic self-check corpus completed. The real pinned
  producer then started inside the required network-disabled transient unit.
- **Expected:** Session A exit 0 after admission of the exact producer's Ready
  transaction.
- **Observed:** `SESSION_A_FAILED`, exit 1. The producer sent a 30-operation
  Ready frame while `require_counter_operations` required exactly 29.
  Session stderr SHA-256 is
  `c7d1ea9628a07d0be0078fba657b1ad27fde1c27cd6910be1a7a18c6c2a2a002`.
- **Root cause and reproducer:** pinned Exact's initial worker path drains the
  retained mount batch with `take_protocol_frames`; it is not the reconnect
  snapshot. `install_host` emits root `CreateView(0, View)` once and
  `commit_batch` deliberately emits it again before flushing dirty children,
  producing exactly 30 operations in first-seen dirty-parent order. Expose's
  synthetic 29-operation fixture instead copied the distinct postorder
  reconnect-snapshot shape. Pinned Exact blob
  `32cf4f385e610db792c5e8cfdfdc1c51a0ebe45a`
  (`contract-native/src/host.rs`) and Expose
  `tools/exact-native-host/src/main.rs` provide the host-runnable static
  reproducer; the retained real log supplies the dynamic fingerprint.
- **Teardown and package state:** the Session A unit stopped and reset with
  final `not-found/inactive/dead`, PID 0, empty cgroup, and no fallback. The
  transaction's workspace, Cargo home, target, root control, units, cgroups,
  and processes are absent. A strict-key read-only audit at
  `2026-07-26T12:11:37Z` found `dpkg --audit` empty, the dpkg status identity
  predating the run, and all 159 presenter packages still uninstalled. The
  presenter, Xfce/VNC, Session B, tunnel, window, captures, and attended prompt
  never started.
- **Evidence:** the checked-in canonical packet is
  `docs/exact-developer-pixel-runs/20260726T120228Z-ubuntu-24.04/`.
  All 19 artifacts pass `SHA256SUMS`; the canonical validator reports
  `EVIDENCE_VALID`. `receipt.v1.json` SHA-256 is
  `9715b80d0d5299a2326b32251c80099521c271071d3c258517b8069bae2a0bc1`.
  The root-owned remote original remains intact, and its `SHA256SUMS` SHA-256
  `c99672a8f2a55a713c3296ce30b56b4e8c58d770528db3611ab6648579ba8e84`
  matches the returned packet.
- **Claim scope:** `outcome=Reproducible blocker`,
  `evidence_class=DeveloperPixelProof`,
  `llp_0143_credited_admission=false`,
  `pinned_real_producer_host_credit=false`,
  `complete_read_set_observed=false`,
  `complete_exec_set_observed=false`,
  `retroactive_credit_permitted=false`, and
  `historical_input_only=true`. The evidence-class field is the tranche's
  maximum claim class, not a successful pixel proof. No human-readability,
  native-pointer, presentation, or credit claim was earned.
- **Remaining uncertainty:** the real Interactive frame, Expose render/parity
  path, presenter installation, Session B, X11 window, native pointer,
  attended observation, captures, and presentation teardown did not execute.
- **One bounded next experiment:** under a separately reviewed successor Plan
  and fresh owner authority, replace the Ready fixture and allowlist with only
  the exact 30-operation initial-mount sequence; update header counts; add
  negatives for omission, mutation, relocation, and child-flush reordering of
  the second root create; keep Interactive at exactly two operations; and run
  fresh Session A before any presenter provisioning. Do not accept “29 or
  30.” If reconnect is later admitted, give its 29-operation snapshot a
  separate frame kind and allowlist.

## LLP 0148 Exact initial-mount Ready retry

<!-- @ref LLP 0148#evidence-and-outcomes — the accepted successor closes at
the earliest reproducible pre-execution blocker and extinguishes its unused
ceiling. -->

**Accepted Plan:** pre-acceptance blob
`d14d94c4a4a3da95c16530a12e0b3214ef86b00e`; accepted status-only blob
`b4688597d924d5b1ad8b3d736111b1ee86b8866a`.

**Acceptance record:**
`llp/acceptance-records/2026-07-26-llp-0148-acceptance.md`.

**Evidence class:** `DeveloperPixelProof`.
`llp_0143_credited_admission=false`,
`pinned_real_producer_host_credit=false`,
`complete_read_set_observed=false`,
`complete_exec_set_observed=false`, and
`retroactive_credit_permitted=false`.

**Budget:** 6.00 additive person-hours beginning
`2026-07-26T12:50:50Z`. Waiting for user input or an interrupted turn is not
charged. Concurrent worker time is additive. Drafting and Plan review before
acceptance are outside the ceiling. Never rewrite a charged row; append a
correction row when needed.

### LLP 0148 append-only person-hour ledger

| Start UTC | End UTC | Worker | Activity | Hours | Cumulative | Remaining | Evidence |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| 2026-07-26T12:50:50Z | 2026-07-26T12:50:50Z | Charlie Cheever / Codex | Reviewed exact-byte authority activated; no implementation, transfer, package mutation, build, or run | 0.00 | 0.00 | 6.00 | LLP 0148 acceptance record |
| 2026-07-26T12:50:50Z | 2026-07-26T13:04:00Z | Codex Rust implementer | Exact 30-operation Ready fixture/gate, reconnect rejection, repeated-root and dirty-parent adversaries, and LLP 0148 namespace | 0.22 | 0.22 | 5.78 | frozen `main.rs` `224a4d4…`; exact child start was not retained, so the full envelope is charged conservatively |
| 2026-07-26T12:50:50Z | 2026-07-26T13:04:00Z | Codex runner implementer | LLP 0148 authority joins, checkpoint sidecar, namespace plumbing, and host negative fixtures | 0.22 | 0.44 | 5.56 | frozen runner `b053417…`, tests `4d7da34…`; full envelope charged conservatively |
| 2026-07-26T12:50:50Z | 2026-07-26T13:15:00Z | Codex root | Implementation supervision, source/diff audit, 158-fixture gate, acquisition tests, formatting, and complete repository check | 0.40 | 0.84 | 5.16 | 158 runner fixtures, 26 acquisition fixtures, and `./dev check` 38 pass / 5 declared skips / 0 fail |
| 2026-07-26T13:04:00Z | 2026-07-26T13:15:00Z | Codex initial frozen reviewer | Read-only implementation review begun before turn interruption; no verdict retained | 0.18 | 1.02 | 4.98 | candidate unchanged; no remote activity |
| 2026-07-26T18:16:00Z | 2026-07-26T18:24:25Z | Codex replacement frozen reviewer | Independent exact-hash implementation, source-chain, authority, fixture, and control-flow review | 0.14 | 1.16 | 4.84 | `NOT READY`; accepted 393x852 operation 29 disagrees with fixed caller/candidate 320x240 |
| 2026-07-26T18:16:00Z | 2026-07-26T18:24:25Z | Codex execution-runbook reviewer | Read-only immutable-input, fresh-root, strict-key, preflight, run, tunnel, and attended-prompt reconstruction | 0.14 | 1.30 | 4.70 | execution held; no remote mutation |
| 2026-07-26T18:16:00Z | 2026-07-26T18:24:25Z | Codex root | Resume audit, exact source trace, reviewer reconciliation, and fail-closed transaction hold | 0.14 | 1.44 | 4.56 | Plan/candidate mismatch independently reproduced; no bundle or remote root |
| 2026-07-26T18:38:53Z | 2026-07-26T18:43:00Z | Codex root | Canonical static blocker packet, integrity validation, ledger, current-state, and host-boundary closeout | 0.07 | 1.51 | 4.49 | packet `20260726T183853Z-ubuntu-24.04`; no process, unit, package, remote, or device activity |

The passive interrupted interval `2026-07-26T13:15:00Z` through
`2026-07-26T18:16:00Z` is not charged.

### LLP 0148 terminal disposition — Reproducible blocker

LLP 0148 reached terminal Outcome 2 at the **frozen implementation review**
boundary, before an implementation commit or Ubuntu execution transaction.

- **Expected by accepted Plan:** Ready operation 29
  `ComputeLayout(0, 393, 852)`.
- **Observed in the fixed caller and frozen candidate:** Expose passes
  `WIDTH=320`, `HEIGHT=240` to `ExternalRootSessionConfig`; pinned Exact
  transports that exact bootstrap viewport through the worker and counter host
  into root style and `ComputeLayout`. The candidate therefore admits
  `ComputeLayout(0, 320, 240)`.
- **Why it stops:** changing the shared constants would also alter the
  two-operation Interactive frame, adapter viewport, renderer, native window,
  and hit testing. That is outside LLP 0148's Ready-only authority. Changing
  the reviewed Plan literal requires new exact bytes, independent review, and
  fresh owner authority.
- **Satisfied implementation properties:** operations 0–28, exact count and
  order, repeated-root and dirty-parent adversaries, 29-operation reconnect
  rejection, two-operation Interactive shape, LLP 0148 authority joins and
  checkpoint sidecar, namespace consistency, and unchanged
  offline/presenter/evidence/control flow.
- **Checks:** 158 runner fixtures, 26 acquisition fixtures, Python compile,
  Rust/Cargo formatting, whitespace checks, and `./dev check` (38 passed, 5
  declared platform skips, 0 failed).
- **Execution and teardown:** no implementation commit was transferred; no
  fresh remote root, runner transaction, build, unit, process, package
  mutation, presenter, tunnel, attended prompt, or device action started.
  Teardown is not applicable and no residual state was created.
- **Evidence:** integrity-valid static packet
  `docs/exact-developer-pixel-runs/20260726T183853Z-ubuntu-24.04/`; canonical
  receipt format
  `exact-developer-pixel-proof-pre-execution-blocker-v1`. The full runner
  validator is intentionally inapplicable because starting `run` to mint its
  schema would have crossed a known-invalid execution boundary.
- **Claim scope:** this is not successful `DeveloperPixelProof`, human
  readability, native pointer, or LLP 0143 credited admission. The evidence
  class is the tranche's maximum class, not an earned success claim.
- **One bounded next experiment:** review and obtain owner acceptance for a
  successor that changes the normative Ready viewport to the existing
  caller-owned `320 x 240`, adds Ready negatives for the rejected
  `393 x 852` reference viewport, changes no shared viewport or inherited
  transaction behavior, and reruns fresh Session A before presenter
  provisioning.

This result closes LLP 0148's one slot. Its unused 4.49 hours do not carry
forward.

## LLP 0149 Caller-viewport Ready retry

<!-- @ref LLP 0149#evidence-and-outcomes — this successor has one fresh
five-additive-person-hour slot and retains the non-credit boundary. -->

**Accepted Plan:** pre-acceptance blob
`005ce39812f1c4d9447af4f75a6f600a7a1bf804`; accepted status-only blob
`08a6d6d361da29c67ad4df5da155bff6fc36cc90`.

**Acceptance record:**
`llp/acceptance-records/2026-07-26-llp-0149-acceptance.md`.

**Evidence class:** `DeveloperPixelProof`.
`llp_0143_credited_admission=false`,
`pinned_real_producer_host_credit=false`,
`complete_read_set_observed=false`,
`complete_exec_set_observed=false`, and
`retroactive_credit_permitted=false`.

**Budget:** 5.00 additive person-hours beginning
`2026-07-26T19:17:15Z`. Waiting for user input or external state is not
charged. Concurrent worker time is additive. Drafting and Plan review before
acceptance are outside the ceiling. Never rewrite a charged row; append a
correction row when needed.

**Execution state:** `TERMINAL_OUTCOME_2_REPRODUCIBLE_BLOCKER`; the accepted
slot is closed and its unused ceiling does not authorize a retry.

### LLP 0149 append-only person-hour ledger

| Start UTC | End UTC | Worker | Activity | Hours | Cumulative | Remaining | Evidence |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| 2026-07-26T19:17:15Z | 2026-07-26T19:17:15Z | Charlie Cheever / Codex | Exact reviewed-byte acceptance and execution grant recorded; no implementation correction, transfer, package mutation, build, or run | 0.00 | 0.00 | 5.00 | LLP 0149 acceptance record |
| 2026-07-26T19:17:15Z | 2026-07-26T20:06:06Z | Codex root | Implementation correction supervision, local reproduction, frozen-byte re-attestation, exact three-file implementation commit/readback, review retention, and status-packet authoring | 0.81 | 0.81 | 4.19 | implementation commit `e7a094a4b75f85415e71b395e999c21b66dfd4e5`; no transfer or remote access |
| 2026-07-26T19:19:36Z | 2026-07-26T19:41:30Z | Codex delta mapper | Independent read-only complete-diff and allowed-delta map; exact completion timestamp was not retained, so the full envelope through frozen-review start is charged conservatively | 0.37 | 1.18 | 3.82 | exact diff `c9961e8…`, 52,620 bytes; no edits or remote access |
| 2026-07-26T19:41:30Z | 2026-07-26T20:05:02Z | Codex frozen reviewer and source/closeout crosschecker | Independent exact-hash implementation review, eight-hop source proof, LLP 0148 closeout audit, host/static corpus, cached offline build, strict Clippy, and self-check validation; both-worker full envelope charged conservatively because the child interval was not retained | 0.78 | 1.96 | 3.04 | unqualified READY; implementation-review artifact `8c004c0…`; no edits or remote access |
| 2026-07-26T19:42:28Z | 2026-07-26T20:05:02Z | Codex runbook/status auditors | Read-only exact execution-command derivation and accepted-state reconciliation; workers were nonoverlapping, but their transition timestamp was not retained, so the full combined envelope is charged conservatively | 0.38 | 2.34 | 2.66 | strict-key/preflight runbook and minimal two-commit status reconciliation; no edits or remote access |
| 2026-07-26T20:05:02Z | 2026-07-26T20:34:05Z | Codex root | Strict-key host/input/package preflights, hash-attested transfer, same-root handoff correction, official offline run supervision, post-run residual audit, evidence return/validation, root-cause proof, and terminal-packet authoring | 0.48 | 2.82 | 2.18 | terminal packet `20260726T202050Z-ubuntu-24.04`; presenter/Session B not reached |
| 2026-07-26T20:12:19Z | 2026-07-26T20:17:50Z | Codex handoff auditor | Independent read-only ruling on pre-clone `git bundle verify` context failure and exact same-root correction requirements | 0.09 | 2.91 | 2.09 | `CONTINUE_SAME_ROOT`; corrected handoff passed at `20:17:52Z`; no edits or remote access |
| 2026-07-26T20:21:12Z | 2026-07-26T20:34:05Z | Codex outcome and property-order auditors | Independent packet/claim/teardown closeout plus pinned Rust-versus-TypeScript property-order trace; both-worker full envelope charged conservatively because exact child starts were not retained | 0.43 | 3.34 | 1.66 | packet valid; Rust ordering-authority blobs and narrow successor boundary identified; no edits or remote access |

### LLP 0149 frozen implementation checkpoint — READY

At `2026-07-26T20:05:02Z`, the independent read-only reviewer returned
unqualified **READY** for Expose base commit
`b966d390a8f58e6133c3ad3edbd60966aa11611a` plus exactly the following
three-file candidate:

| File | Frozen LLP 0148 SHA-256 / size | Reviewed LLP 0149 SHA-256 / size |
| --- | --- | --- |
| `tools/exact-native-host/src/main.rs` | `224a4d421cfd59504c2b1f5d981736c72a8b4f31727fd3f51f0a5888bbb117cf` / 106,371 | `dcfe5ca1dada468170e3fea2f91b9ff7b1f344d859e7d3c526a193050708996f` / 107,992 |
| `tools/exact-native-host/developer_runner.py` | `b0534172d0a09d6ac2186712ffe345596fef04b44b07cab9cd4f5b84714ed1a3` / 396,690 | `e0cc35b684d2f285e04fc50bc2158aa073fe78166358eea499019de9c20ca709` / 397,801 |
| `tools/exact-native-host/test_developer_runner.py` | `4d7da34ddd516524f28dd52f6afe1a8a8d539bf081fb6513a669c8392046b2c6` / 203,482 | `732a31bd989683298a321558d85b631125fd2b9f1dcca59ef4813b5e8b5270c5` / 205,336 |

This ordered base/before/after tuple plus canonical concatenated-diff SHA-256
`c9961e890cb66880fba61b2750114d697b114e775374c720e526fbefa1d5b1c4`,
52,620 bytes, is the exact implementation-diff identity. No other path belongs
to the reviewed implementation commit.

- **Review artifact:**
  `llp/reviews/0149-exact-caller-viewport-ready-retry.implementation-codex.md`;
  Git blob `8c004c03363fba43476301cf0dddee2bcc6c9a43`, SHA-256
  `43dcb261b680cbc957c2c6f3b2744d64a297a5ddf0453107a772fbc7d5167ea9`,
  6,587 bytes.
- **Required source review:** all eight caller-viewport transport hops were
  independently inspected, including `worker.rs` and `session.rs`.
- **Checks:** candidate/diff identities, Rust formatting, 159/159 runner
  fixtures, 250/250 complete host/static tests, cached Rust 1.93.1 offline
  build, strict Clippy, and exact 27-name fresh/retained self-check validation
  passed. `./dev check` passed 37 gates with 5 declared skips; its one unrelated
  60-second stock-KMI fixture timeout then passed independently, 36/36, in
  37.7 seconds with no assertion failure.
- **Implementation commit/tree:**
  `e7a094a4b75f85415e71b395e999c21b66dfd4e5` /
  `16cd793343b40c0185c3278f89431e1a22fb95a1`; path-level readback reproduces
  all three reviewed hashes above.
- **External-state boundary:** no transfer, remote root, build, process, unit,
  package mutation, presenter, tunnel, attended prompt, or device action began.
- **Claim boundary:** READY authorizes the next bounded phase only. It is not
  successful `DeveloperPixelProof`, observation evidence, `Active` status, or
  LLP 0143 credit.
- **Next boundary:** commit and read back this review/status packet, then
  perform fresh exact-input and host preflights before the first transfer.

### LLP 0149 terminal disposition — Reproducible blocker

LLP 0149 reached terminal Outcome 2 at the official Session A
`automated-session` boundary.

- **Transaction:** the single fresh remote root was
  `/home/ccheever/expose-build/llp0149/20260726T201033Z`; the runner began at
  `2026-07-26T20:19:34.899759Z` and finalized at
  `2026-07-26T20:20:50.011429Z`.
- **Satisfied boundaries:** strict host/input/presenter-package preflights,
  authority and immutable-input re-attestation, offline materialization and
  build, post-build re-attestation, and all 27 binary self-checks passed.
  Expose execution commit/tree were
  `4adf3a46018231e39123ce0d3afc7df7c0ff6db7` /
  `c981e6795b2e87b65130a13fa93adff64f69dfe5`; Exact remained
  `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` /
  `f900cd86e9e8c70bef8492fb87b2315133ec6b77`.
- **Earliest blocker:** `SESSION_A_FAILED`; expected exit 0, observed exit 1.
  The real 30-operation Ready frame matched operations 0–11, then emitted
  operation 12 as
  `SetProp(4, testId="rust-counter-increment")`. The reviewed synthetic
  allowlist expected
  `SetProp(4, accessibilityLabel="Increment")`. Session stderr SHA-256 is
  `66cd40ed235528e34681e61dd4cf323e397fbe42fcead6f1abb120deaad1377f`.
- **Root cause:** Expose copied the separate TypeScript encoder-table order
  (`accessibilityLabel`, `accessibilityRole`, `testId`) into a transaction
  whose real producer is Rust `contract-native`. Pinned `counter.rs`
  `c526c12a8795641e0075824eab6b5f7faa921245`, `reconcile.rs`
  `8f3f2faa304299acf293f2e6ddc804c8d8105d1a`, `stylenorm.rs`
  `f33636d5b2b560096037ef3984e92c7a757da28b`,
  `contract-native/Cargo.toml`
  `599b5b6c481b577d2c4b6e95561accd722cec55b`, and `host.rs`
  `32cf4f385e610db792c5e8cfdfdc1c51a0ebe45a` prove the Rust order is
  `testId`, `accessibilityLabel`, `accessibilityRole`, then `BindEvent`.
  Returned Cargo metadata confirms `serde_json` `indexmap,preserve_order`.
  The packet dynamically observes only the first mismatch; operations 13–29
  remain runtime-unobserved even though the pinned source/build graph proves
  their expected sequence.
- **Handoff disclosure:** the transferred 8,778,715-byte bundle SHA-256
  `ad0236961d7327ee6fc2fe4c592bd1b37e3d65a7b77ce61edda90613c2f15282`
  first hit an auxiliary pre-clone `git bundle verify` invocation-context
  error (`need a repository to verify a bundle`). The root then contained
  only that verified regular bundle. Independent audit required continuation
  in the same root; one clone, repository-relative bundle verification,
  strict `git fsck`, commit/tree/blob, and clean-status readback passed from
  `20:17:50Z` through `20:17:52Z`. No replacement root or hidden retry was
  used.
- **Teardown:** Session A's unit stopped/reset with status `PASS` and final
  `not-found/inactive/dead`, PID 0, empty cgroup, and no fallback kill. The
  workspace, Cargo home, target, root control, units, cgroups, and related
  processes are absent. The runner stopped before presenter staging or apt.
  A separate strict-key read-only post-run audit found `dpkg --audit` clean,
  all 159 presenter packages absent, no display `:42` socket, and no port
  59042 listener.
- **Evidence:** the checked-in packet is
  `docs/exact-developer-pixel-runs/20260726T202050Z-ubuntu-24.04/`.
  The remote original's 19-artifact `SHA256SUMS` SHA-256 is
  `032f400a64f60e8860b0d22564a4ecfc6b637f03960eaa8d131c9448e9034aa4`;
  the checked-in 20-entry sums including README have SHA-256
  `49717dcbac7b9221f7e85c68b7fab9fb751e9fabba52720603a991644c566b9c`.
  Receipt SHA-256 is
  `c814c5c54b762a02de0d37e734d7da439b51c1c00bb7d1739d21586ebf7d96c0`.
  Every checksum passes and the canonical validator reports
  `EVIDENCE_VALID`.
- **Claim scope:** no presenter, Xfce/TigerVNC, Session B, window, capture,
  tunnel, attended prompt, native-pointer observation, or device action began.
  This is not successful `DeveloperPixelProof`, observation evidence,
  human-readability evidence, or LLP 0143 credit.
- **One bounded next experiment:** a separately reviewed Ready-only successor
  reorders operations 12–14 to the pinned Rust order, corrects the reconnect
  negative, rejects the old TypeScript order and other permutations, pins the
  five ordering-authority blobs above, and compares the hand-authored
  allowlist with the real pinned Rust producer in host/static validation.
  Operation count, topology, styles, Interactive, viewport, authority,
  immutable inputs, offline boundary, presenter policy, evidence schema, and
  non-credit fields remain unchanged.

This result closes LLP 0149's one slot at 3.34 additive person-hours. Its
unused 1.66 hours do not carry forward.

## LLP 0150 Rust property-order Ready retry

<!-- @ref LLP 0150#evidence-and-outcomes — this successor has one fresh
six-additive-person-hour slot and retains the non-credit boundary. -->

**Accepted Plan:** pre-acceptance blob
`c3fbcb6ac25c26d9c27e2988f1fb631d337349f2`; accepted status-only blob
`1e593d9a8d0f5528f5de3812a3f8fe84457a1609`.

**Acceptance record:**
`llp/acceptance-records/2026-07-26-llp-0150-acceptance.md`.

**Evidence class:** `DeveloperPixelProof`.
`llp_0143_credited_admission=false`,
`pinned_real_producer_host_credit=false`,
`complete_read_set_observed=false`,
`complete_exec_set_observed=false`, and
`retroactive_credit_permitted=false`.

**Budget:** 6.00 additive person-hours beginning
`2026-07-26T22:52:30Z`. Waiting for user input or external state is not
charged. Concurrent implementation and review worker time is additive.
Drafting and Plan review before acceptance are outside the ceiling. Never
rewrite a charged row; append a correction row when needed.

**Execution state:** `TERMINAL_OUTCOME_2_REPRODUCIBLE_BLOCKER`; Session A
passed, but the root offline presenter installation failed before changing
package state, and the failure receipt finalizer exposed a second validator
defect. The accepted slot is closed.

### LLP 0150 append-only person-hour ledger

| Start UTC | End UTC | Worker | Activity | Hours | Cumulative | Remaining | Evidence |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| 2026-07-26T22:52:30Z | 2026-07-26T22:52:30Z | Charlie Cheever / Codex | Exact reviewed-byte acceptance and execution grant activated; no implementation correction, transfer, remote mutation, build, or run | 0.00 | 0.00 | 6.00 | LLP 0150 acceptance record |
| 2026-07-26T22:58:13Z | 2026-07-26T23:13:54Z | Codex Rust implementer | Corrected Ready/reconnect property order, all five wrong permutations, actual Rust-producer parity, exact 33-name report, and successor process namespace | 0.27 | 0.27 | 5.73 | frozen `main.rs` blob `3c1342935e4bceac531b553ff5834bf776dc789b` |
| 2026-07-26T22:58:13Z | 2026-07-26T23:17:35Z | Codex runner-test implementer | Eight-pin, metadata-feature, ordered-corpus, success/failure/partial-evidence, replay/reconnect, and v1-shape adversarial fixtures | 0.33 | 0.60 | 5.40 | frozen tests blob `f00e94bd1f32f7acc653a30c9fed54b5475ca49a`; 185/185 pass |
| 2026-07-26T22:58:13Z | 2026-07-26T23:18:50Z | Codex runner implementer | LLP 0150 authority/namespace plumbing, eight-object and integration-lock admission, live metadata feature gate, and exact success/failure/partial evidence joins | 0.35 | 0.95 | 5.05 | frozen runner blob `3483a2714177437f9edeefde088935f632ab27e5` |
| 2026-07-26T23:24:42Z | 2026-07-26T23:41:13Z | Independent Codex frozen reviewer | Complete 4,006-line diff, Exact producer/source chain, metadata, evidence-shape, watchdog, teardown, and target-independent check audit | 0.28 | 1.23 | 4.77 | unqualified `READY`; LLP 0150 implementation review artifact |
| 2026-07-26T22:52:30Z | 2026-07-26T23:41:13Z | Codex root | Status-only authority commit/readback, implementation supervision, independent frozen identity/diff/source audit, 185 runner fixtures, 26 acquisition fixtures, formatting, LLP checks, and complete repository gate | 0.82 | 2.05 | 3.95 | three frozen blobs unchanged; `./dev check` 38 passed / 5 declared skips / 0 failed; no remote access or mutation |
| 2026-07-26T23:41:13Z | 2026-07-27T00:09:19Z | Codex root | Frozen implementation commit/push/readback, strict-key host and immutable-input admission, one-bundle handoff, canonical offline execution, post-failure host audit, evidence return, root-cause diagnosis, and terminal packet authoring | 0.47 | 2.52 | 3.48 | implementation commit `972058c`; Session A PASS; emergency packet `20260727T000021Z-ubuntu-24.04`; no package-path change, presenter, attended prompt, or device action |
| 2026-07-26T23:44:00Z | 2026-07-27T00:09:19Z | Codex execution/presenter auditor | Read-only immutable-root and command reconstruction, package prestate, retained failure, apt sandbox, offline-boundary validator, and exact successor-delta audit; full conservative envelope charged because exact child start was not retained | 0.42 | 2.94 | 3.06 | `APT::Sandbox::User=root` and explicit artifact-role unit-user validation identified; no edit or mutation |

### LLP 0150 frozen implementation checkpoint — READY

The mandatory fresh independent implementation review returned unqualified
`READY` with no mandatory or advisory finding. It independently re-attested:

| File | Frozen Git blob | SHA-256 | Bytes |
| --- | --- | --- | ---: |
| `tools/exact-native-host/developer_runner.py` | `3483a2714177437f9edeefde088935f632ab27e5` | `a5f9e0bd5101ef6065c87126255ecfb5f7d4aafb2553c8f9cbbdb5dbf60a8ddc` | 427,679 |
| `tools/exact-native-host/src/main.rs` | `3c1342935e4bceac531b553ff5834bf776dc789b` | `2320e7734651e36b6d053f1cf439686292976eb2467379154eed0df9032c6a20` | 121,435 |
| `tools/exact-native-host/test_developer_runner.py` | `f00e94bd1f32f7acc653a30c9fed54b5475ca49a` | `807a40d1d565c648e8ae59ad141882bf31b920536216efdafcaaab625fd0bc38` | 253,266 |

The canonical complete three-file diff from
`52055e1c41486dfbdbc491a416bb81e256c187f9` has SHA-256
`a78fafbe279616a7275cb67a8cdcf19eb121e4f926ed4550f50b754bd873a966`
and is 165,595 bytes. The reviewer confirmed the inherited replay permutation
is `testId`, role, label; reconnect operations 13–15 are `testId`, label,
role; existing v1 evidence shapes carry every new join without schema drift;
all eight Exact source identities and exact integration-lock
`serde_json@1.0.151` feature authority match; and the synchronous Drop path is
covered by the enclosing transient-unit watchdog without claiming an internal
bound.

Host/static validation: 185 runner fixtures, 26 acquisition fixtures, Python
compilation, Rust 1.93.1 formatting, diff whitespace, LLP references, and the
complete repository gate pass. `./dev check` reports 38 passed, five declared
platform/bench skips, and zero failures. No Ubuntu target result, transfer,
remote mutation, presenter install, attended observation, or device action is
claimed at this checkpoint.

### LLP 0150 terminal disposition — Reproducible blocker

LLP 0150 reached terminal Outcome 2 at the offline presenter-install boundary.

- **Transaction:** the single fresh remote root is
  `/home/ccheever/expose-build/llp0150/20260726T235403Z`; the runner began at
  `2026-07-26T23:58:26.868228Z` and wrote its emergency terminal record at
  `2026-07-27T00:00:21.954698Z`.
- **Satisfied boundaries:** strict-key handoff, exact Expose/Exact source
  admission, the complete V5/presenter immutable union, offline Cargo metadata
  and build, the ordered 33-name self-check corpus, actual pinned Rust
  producer parity, and fresh Session A all passed. Session A admitted
  `Count: 0`, routed the Expose pointer action, admitted authenticated causally
  newer `Count: 1`, verified renderer parity, and tore down cleanly.
- **Earliest operational blocker:** the exact 159-package simulation passed.
  Real local-package installation then exited 100 with
  `seteuid 42 failed ... Operation not permitted` before changing package
  state. `apt` attempted to enter its `_apt` sandbox user inside the
  `NoNewPrivileges=yes` transient unit.
- **Independent finalizer defect:** after recording the primary failure and
  recovery artifacts, terminal validation raised
  `OFFLINE_BOUNDARY_PROPERTY_MISMATCH` because
  `validate_offline_boundary_evidence()` hardcoded `User=ccheever` even for
  root package-manager units. The emergency sink therefore records
  `transaction_finalized=false` and `outcome_claimed=false`; no retroactive
  canonical receipt is manufactured.
- **Host state and teardown:** prestate and poststate both contain 815
  installed packages. The complete 17,354-path presenter union has zero
  changes and identical before/after hashes; `dpkg --audit` is clean. The
  workspace, Cargo home, target, root control, units, cgroups, and related
  processes are gone. Display `:43` and port 59043 are absent.
- **Evidence:** the checked-in integrity-valid emergency packet is
  `docs/exact-developer-pixel-runs/20260727T000021Z-ubuntu-24.04/`. Its
  `SHA256SUMS` verifies every returned artifact and README. It is deliberately
  not described as a runner-finalized `EVIDENCE_VALID` packet.
- **Claim scope:** no Xfce/TigerVNC presenter, Session B, tunnel, capture,
  attended prompt, human-readable pixel observation, native presentation
  pointer, phone, `adb`, `fastboot`, boot, flash, or LLP 0143 credit occurred.
- **One bounded next experiment:** explicitly set
  `APT::Sandbox::User=root` for both fixed local-package simulation and
  install while retaining the network namespace, address-family, no-download,
  empty-source, NNP, exact-package, poststate, and audit gates. Make expected
  unit user a mandatory validator input and use a closed artifact-role mapping
  for generic failures. Run the expanded host fixtures and independent review,
  then use one fresh host transaction.

This result consumes LLP 0150's slot at 2.94 additive person-hours. Its unused
3.06 hours do not carry forward. Prospective LLP 0151 permits the bounded
host-only successor work without making Charlie approve new machine hashes;
it does not weaken evidence, offline, package, or physical-device boundaries.
