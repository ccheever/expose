# LLP 0149: Exact Caller-Viewport Ready Retry

**Type:** Plan
**Status:** Accepted
**Systems:** Exact Native, Graphics, Input, Build, Evidence
**Author:** Charlie Cheever / Codex
**Date:** 2026-07-26
**Related:** LLP 0001, LLP 0141, LLP 0143, LLP 0147, LLP 0148; Exact
repo: LLP 0331, LLP 0332, LLP 0333, LLP 0334

## Summary

Retry the closed LLP 0148 Ubuntu `DeveloperPixelProof` tranche after
correcting its pre-execution specification blocker. LLP 0148 correctly
identified the pinned producer's 30-operation initial pending-mount batch, but
its normative operation 29 copied Exact's reference viewport
`393 x 852`. The fixed Expose caller actually supplies `320 x 240` to
`ExternalRootSessionConfig`, and pinned Exact transports that caller-owned
viewport unchanged into both the root style and `ComputeLayout`.

An independent frozen-implementation review stopped LLP 0148 before an
implementation commit, transfer, build, package mutation, or remote
transaction. The candidate implementation already retained Expose's
`320 x 240` caller viewport and therefore matched the real producer, but it
did not match LLP 0148's reviewed and accepted `393 x 852` table. Silently
changing shared dimensions would also change Interactive, adapter, renderer,
and window behavior outside the Ready-only authority.

This Plan corrects the reviewed allowlist instead. It changes only the
initial Ready identity from the erroneous reference viewport to the already
fixed caller viewport, adds adversarial fixtures for the rejected reference
viewport, and performs mechanical LLP 0149 authority/run plumbing. All LLP
0147 and LLP 0148 fixed inputs, the 30-operation order, the two-operation
Interactive frame, adapter and renderer behavior, presenter closure,
offline boundary, evidence schema, non-credit fields, teardown contract, and
attended protocol remain unchanged.

Success still means only `DeveloperPixelProof` and
`DeveloperUbuntuPixelObservation`. It does not satisfy, reopen, imply, or
retroactively upgrade LLP 0143 `PinnedRealProducerHostCredit`.

## Predecessor disposition

LLP 0148 is a terminal pre-execution **Reproducible blocker** under its
accepted Outcome 2:

- accepted Plan blob
  `b4688597d924d5b1ad8b3d736111b1ee86b8866a`, SHA-256
  `9703ed8cb6ac0fe6ef8bf1dcf563d03d9c2e10af0d7116df03f61c41fe1dfee2`;
- acceptance-record blob
  `9763fb11a5833cea0b36d462cd2e057a190ac071`;
- reviewed frozen candidate identities:
  `main.rs`
  `224a4d421cfd59504c2b1f5d981736c72a8b4f31727fd3f51f0a5888bbb117cf`
  (106,371 bytes), runner
  `b0534172d0a09d6ac2186712ffe345596fef04b44b07cab9cd4f5b84714ed1a3`
  (396,690 bytes), and runner tests
  `4d7da34ddd516524f28dd52f6afe1a8a8d539bf081fb6513a669c8392046b2c6`
  (203,482 bytes);
- independent verdict: `NOT READY`, because the accepted operation 29 was
  `ComputeLayout(0, 393, 852)` while both the fixed caller and candidate use
  `320 x 240`;
- all other reviewed implementation properties passed, including operations
  0 through 28, the repeated-root and dirty-parent adversaries, rejection of
  the 29-operation reconnect snapshot, unchanged two-operation Interactive,
  exact authority joins, namespaces, and unchanged offline/presenter/receipt
  control flow; and
- 158 runner fixtures, Rust formatting, Cargo formatting, and whitespace
  checks passed.

LLP 0148 started no Ubuntu execution transaction. No bundle was transferred,
no fresh remote root was created, no package was installed, and no device was
touched. Its unused ceiling does not carry forward. This Plan does not edit
or reuse an LLP 0148 run slot, nonce, evidence root, workspace, target,
receipt, or marker.

The predecessor is now closed in tracked state. Its 1.51-person-hour
append-only ledger, terminal disposition, and exact claim boundary are in
`docs/exact-native-host-gate.md`; `docs/current-state.md` and
`docs/host-window.md` agree. Its integrity-valid static packet is
`docs/exact-developer-pixel-runs/20260726T183853Z-ubuntu-24.04/`, with
`SHA256SUMS` SHA-256
`df44464c5fe64cdb401e0464d64698feb260593379a151d7b193bb2552378775`
and canonical receipt SHA-256
`57b1ccb3933503d9583f249e4298b7ef3bb170a065ca993a2b7f70aebe4b01e4`.
That packet uses the narrow
`exact-developer-pixel-proof-pre-execution-blocker-v1` schema because starting
the full runner merely to mint its started schema would have crossed the known
invalid boundary. Hash validation and the receipt's static blocker predicates
pass; no process needed teardown.

## Normative baseline and allowed delta

The complete execution contract remains LLP 0147 at accepted Git blob
`bbe40282b7ef232c333d42a88e35d55a2dd59505`, SHA-256
`09392e0a9a486a8d1190169af9d50092fe5631786523bf48aa58f99b80916d04`,
28,677 bytes, together with acceptance-record Git blob
`3e4f4ff6aea1f178adfd01df69f74254484216a1`, SHA-256
`c90c3ab3e6e632af4aadfd8b5d930dc81cd5bc9962584d7a2e7db496d2a1edf7`,
6,774 bytes. LLP 0148 supplies the otherwise-correct successor design at its
accepted blob above. This Plan incorporates both predecessors except where it
explicitly replaces the Ready viewport identity, lifecycle authority,
execution ceiling, run identity, and evidence root.

The only permitted implementation-semantic delta from the frozen LLP 0148
candidate is:

1. add an executable Ready negative in which operation 29 uses
   `393 x 852`, reported exactly as
   `reference-viewport-layout-as-ready`;
2. add an executable Ready negative in which operation 28's otherwise-exact
   root style uses `393 x 852`, reported exactly as
   `reference-viewport-root-style-as-ready`; and
3. keep the positive Ready fixture and gate explicitly bound to the existing
   caller-owned `320 x 240` constants, with annotations explaining why Exact's
   `393 x 852` reference viewport is not admissible in this transaction.

The positive candidate's Ready bytes do not change. In particular, do not
change Expose's `WIDTH=320`, `HEIGHT=240`, the
`ExternalRootSessionConfig.viewport`, `ExactAdapter` viewport, render target,
window size, hit testing, Interactive operation, or parity logic.

Mechanical successor plumbing may bind the reviewed/accepted LLP 0149 Plan
and acceptance record, use `expose-llp0149-*` transaction identities, require
the two new self-check names, create new immutable output roots, and record
this Plan in current-state/host-gate documentation. It must not alter runner
control flow, evidence formats, claim fields, package policy, process
isolation, presentation behavior, or the two-operation Interactive
allowlist. No Exact file or V5-reachable dependency manifest may change.

Every started/preflight record, re-attestation artifact, checkpoint sidecar,
terminal receipt, and evidence validator must exact-bind and agree on the LLP
0149 reviewed Draft, accepted status-only Plan, and acceptance-record
identities. Host fixtures must reject LLP 0147, LLP 0148, a wrong successor
blob, or disagreement between started and terminal records. LLP 0148 remains
`historical_input_only=true`.

Any further semantic discrepancy, new input, missing closure byte, presenter
drift, control-flow change, or need to alter a shared viewport exceeds this
Plan and stops for a fresh decision.

## Why the caller viewport is exact

The fixed source chain is deterministic:

1. Expose `main.rs` blob
   `0d30d438e55a4f7c7be2fcf7d14a450a8d0f6981` defines
   `WIDTH=320`, `HEIGHT=240` and passes those values through
   `ExternalRootViewport::new` for both real sessions.
2. Pinned Exact `packages/exact-native-worker/src/host.rs` blob
   `28b281dbdce91ce1f548a961399423788dea9e17` writes
   `config.viewport.as_tuple()` into the external bootstrap.
3. `bootstrap.rs` blob
   `d2d7dbc165b5a30c78adee326bc3dcb4c9e8eb8c` encodes and decodes those
   exact IEEE-754 values.
4. `packages/exact-native-worker/src/worker.rs` blob
   `203ed705d9c79be6c317b9bf35f2f7dd737f01d3` passes
   `bootstrap.viewport` to `LiveRoot::mount_selection_with_snapback`.
5. `live_root.rs` blob
   `ee1de4d70b21e864e8d7ad0df52a5acf656fcef5` passes the decoded
   viewport to `CounterSession::mount`.
6. `counter.rs` blob
   `c526c12a8795641e0075824eab6b5f7faa921245` mounts
   `RustNativeSession` with that viewport.
7. `packages/exact-native-ui/src/session.rs` blob
   `848ad0176190753173b0a3ad143752d9fc383f79` passes the supplied
   viewport to `install_host(viewport)`.
8. `contract-native/src/host.rs` blob
   `32cf4f385e610db792c5e8cfdfdc1c51a0ebe45a` writes the viewport into
   root style and `ComputeLayout` during `commit_batch`.

Exact's `393 x 852` `RootSelection::reference_viewport()` belongs to other
selection-based launch paths. The external M2 embedder path used here carries
the caller's explicit viewport instead. The LLP 0147 real run dynamically
proved the distinct 30-operation initial batch but stopped on count before
logging individual values; the pinned source chain above supplies the
value-level proof.

<!-- @ref LLP 0149#why-the-caller-viewport-is-exact — the external M2
bootstrap transports Expose's explicit 320x240 viewport; Exact's selection
reference viewport is a different launch path. -->

## Exact initial Ready allowlist

Admit exactly this ordered initial pending-mount sequence:

| Index | Exact operation |
|---:|---|
| 0 | `CreateView(0, View)` |
| 1 | `CreateView(1, View)` |
| 2 | `SetStyle(1, mask_lo=0x00000003200443c3, mask_hi=0x300)` |
| 3 | `SetProp(1, testId="rust-counter-root")` |
| 4 | `CreateView(2, Text)` |
| 5 | `SetStyle(2, mask_lo=0x1800800000044000, mask_hi=0x300)` |
| 6 | `SetProp(2, testId="rust-counter-count")` |
| 7 | `CreateView(3, Text)` |
| 8 | `SetProp(3, text="Count: 0")` |
| 9 | `SetStyle(3, mask_lo=0x0800800000000000, mask_hi=0x100)` |
| 10 | `CreateView(4, Pressable)` |
| 11 | `SetStyle(4, mask_lo=0x10000030a00443c0, mask_hi=0x300)` |
| 12 | `SetProp(4, accessibilityLabel="Increment")` |
| 13 | `SetProp(4, accessibilityRole="button")` |
| 14 | `SetProp(4, testId="rust-counter-increment")` |
| 15 | `BindEvent(4, Press, issued_handler_id)` |
| 16 | `CreateView(5, Text)` |
| 17 | `SetStyle(5, mask_lo=0x0000000000044000, mask_hi=0x300)` |
| 18 | `SetProp(5, selectable="false")` |
| 19 | `CreateView(6, Text)` |
| 20 | `SetProp(6, text="Increment")` |
| 21 | `SetStyle(6, mask_lo=0, mask_hi=0x100)` |
| 22 | `CreateView(0, View)` |
| 23 | `SetChildren(0, [1])` |
| 24 | `SetChildren(1, [2, 4])` |
| 25 | `SetChildren(2, [3])` |
| 26 | `SetChildren(4, [5])` |
| 27 | `SetChildren(5, [6])` |
| 28 | `SetStyle(0, exact_root_style(width=320, height=240))` |
| 29 | `ComputeLayout(0, 320, 240)` |

Operation 22 remains intentional. The gate requires exactly 30 decoded and
parsed operations and `header.op_count=30`. It must not normalize away
operation 22, reorder child flushes, admit the 29-operation reconnect
snapshot, accept `393 x 852`, or accept “29 or 30.” A future reconnect or
different viewport needs its own reviewed frame kind and exact allowlist.

LLP 0148's symbolic operation 28 did not state a conflicting numeric literal;
the frozen implementation review found its existing full root-style predicate
correct. The explicit `393 x 852` root-style negative here is defense in depth
that prevents a future implementation from partially applying the erroneous
reference viewport while fixing only operation 29.

After admission, the existing fresh Exact-kernel replay remains authoritative.
Interactive remains exactly:

1. `SetProp(3, text="Count: 1")`; and
2. `ComputeLayout(0, 320, 240)`.

<!-- @ref LLP 0149#exact-initial-ready-allowlist — the Ready identity includes
both the repeated root create and the caller-owned 320x240 viewport. -->

## Fixed inputs

All LLP 0147 inputs remain byte-for-byte fixed:

| Input | Fixed identity |
|---|---|
| Exact commit / tree | `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` / `f900cd86e9e8c70bef8492fb87b2315133ec6b77` |
| LLP 0143 V5 acceptance-record blob | `d1452ae10d3f4382fe601638ce414ab425261238` |
| Integration lock SHA-256 / size | `90c1f15ab71b4eb6a90a1a48708b14cc33b0d8171914667e5ee2f59b3f04661e` / 60,113 |
| Resolved graph SHA-256 / size | `e744a2553309efeb7f3db88ac862faa91fc2b4211136e179cf0647a8c055a321` / 532,286 |
| Input lock SHA-256 / size | `051b73c116ddc33c00569bfe31ed72c42d4d18a7e230612b45eb881475537f9b` / 8,110 |
| Cargo closure SHA-256 / files | `38723a6a1589c2d68ff7d7f0bbcae1cc5f58d85070103d97d5d1a5270578b9f2` / 17,847 |
| Ubuntu host manifest SHA-256 | `21425de0d19d3f360bf630976ac0e2555fa7e976194a398b05a2d8e11d78e28d` |
| Ubuntu native closure SHA-256 | `81ad0e3f7003c6530a9964f463cedfd73a768ad13d8deb069bf408a907480f73` |
| Presenter manifest blob / SHA-256 | `0480785844a1db5e9f1068b8c4de81530b473b43` / `5597d52f921e912e89caa43b53591606bacce1a6a790113ad6e7ffc5c1eb6360` |
| Presenter closure | 159 `.deb` files / 89,450,494 bytes |
| Host / target / Rust | `expo-build-1000` / `x86_64-unknown-linux-gnu` / 1.93.1 |
| Strict known-hosts SHA-256 | `68f79bb13c75b7321224d02c757c453f472b7305731fdfc870da5ea30eccdcdd` |

An existing immutable transfer root may be reused only after the runner
re-attests its complete fixed identity. All workspaces, target roots,
transaction controls, logs, checkpoints, receipts, and local/remote evidence
roots are newly and exclusively created. Any absent or different byte is a
blocker; do not acquire or substitute it.

## Required host/static fixtures

The integration binary's bounded self-check mode must execute and report:

- positive exact 30-operation initial Ready admission at `320 x 240`;
- positive unchanged two-operation Interactive admission at `320 x 240`;
- positive header tuple `(30, 30, 30, root=0)`;
- rejection of over-declared `(31, 30, 30, root=0)` and under-declared
  `(29, 30, 30, root=0)` headers;
- rejection after removing operation 22;
- rejection of any 31st operation;
- rejection when operation 22 has a wrong view ID or non-`View` type;
- rejection when operation 22 is moved before or after its exact position;
- rejection when operations 23 and 24 are swapped;
- rejection of the old 29-operation reconnect/postorder fixture as Ready;
- rejection when Ready operation 28 uses the otherwise-exact
  `393 x 852` root style, reported exactly as
  `reference-viewport-root-style-as-ready`;
- rejection when Ready operation 29 is `ComputeLayout(0, 393, 852)`, reported
  exactly as `reference-viewport-layout-as-ready`; and
- the existing node, style, property, event, handler, layout, nonce, and
  Interactive fixtures, with indices corrected for the 30-operation sequence.

Host-only runner fixtures must reject a missing, duplicate, failed, or
unexpected self-check name and must continue to reject successor authority,
closure, offline-boundary, presenter, receipt, and evidence drift. A real
Session A is the positive producer fixture: it must emit this exact Ready
frame, survive fresh-kernel replay, complete the authenticated Interactive
update, and tear down.

## Execution

After review and fresh owner acceptance of exact Plan bytes, use
`expo-build-1000` only after fleet, strict-host-key, competing-load, memory,
disk, OS, architecture, package, process, and clean residual-state preflights
pass. Preserve all mandatory LLP 0147 reviewer conditions M1-M5.

The order remains fail-closed:

1. re-attest authority, Expose source, Exact source, every V5 input, Cargo
   closure, native closure, and reused immutable transfer input;
2. prove the root-created systemd offline boundary by property, namespace,
   descriptor, and address-family readback;
3. build the same selected integration binary with `--locked --offline`;
4. run its complete self-check corpus;
5. run fresh Session A through Ready `Count: 0`, Expose pointer dispatch,
   authenticated causally newer Interactive `Count: 1`, parity, and teardown;
6. verify and offline-install exactly the reviewed 159-package presenter
   closure only if still absent and only after exact simulation;
7. prove in-unit X11 reachability, start a new loopback-only
   TigerVNC/Xfce display, and run fresh attended Session B;
8. bind the operator's nonce/checkpoints, window-only before/after captures,
   native pointer observation, authenticated update, close, process identity,
   and teardown; and
9. return, validate, document, commit, and push one new immutable evidence
   packet.

Every started phase enters bounded targeted teardown on success, failure,
evidence-write failure, or operator abort. No broad process kill is allowed.
Presenter packages may remain installed exactly as LLP 0147 permits; evidence
must record their actual disposition.

The runner and receipt retain exactly:

```text
evidence_class=DeveloperPixelProof
llp_0143_credited_admission=false
pinned_real_producer_host_credit=false
complete_read_set_observed=false
complete_exec_set_observed=false
retroactive_credit_permitted=false
```

No Internet acquisition, repository-backed package fetch, Exact change,
dependency repin, package outside the fixed presenter closure, public VNC,
phone attachment, `adb`, `fastboot`, boot, flash, kernel/module work,
production deployment, or public evidence claim is authorized.

## Evidence and outcomes

Create one new finalized directory under
`docs/exact-developer-pixel-runs/<UTC>-ubuntu-24.04/`. Reuse
`exact-developer-pixel-proof-v1` and the LLP 0147 artifact schema without
semantic change, but bind the LLP 0149 reviewed Draft, accepted status-only
Plan, acceptance record, implementation commit/tree, new transaction, and new
run root. Preserve `historical_input_only=true` around LLP 0143, LLP 0147,
and LLP 0148 inputs. The validator must reconstruct the 30-operation
`320 x 240` Ready identity and reject a receipt or self-check report that
names the LLP 0148 corpus.

The execution ceiling is **5 additive person-hours** after owner acceptance;
independent drafting and Plan review are outside the ceiling. Record an
append-only UTC ledger in `docs/exact-native-host-gate.md`. Exactly one result
closes this successor:

1. **Developer pixel round trip:** all host/static checks, Session A, attended
   Session B, evidence validation, and teardown pass.
2. **Reproducible blocker:** stop at the earliest named boundary with exact
   expected/observed identity, retained reproducer/log, clean teardown, and
   one bounded next experiment.
3. **Ceiling stop:** no single blocker explains the incomplete state at five
   hours; record last satisfied, earliest unmet, exact residual state, and
   uncertainty.

Any result consumes this Plan's one execution slot and extinguishes unused
hours. Update `docs/current-state.md`, `docs/exact-native-host-gate.md`, and
the relevant host-window evidence boundary with the exact non-credit result.

## Acceptance boundary

The correction changes a reviewed normative literal and therefore is not
covered by LLP 0148's accepted exact-byte identity. Two independent model
families must review one exact Draft byte set and return unqualified `READY`.
Record both verbatim review artifacts and return the reviewed Git blob,
SHA-256, size, findings, and status-only accepted-blob projection to Charlie.

Only Charlie may accept those bytes and authorize execution. Do not infer
acceptance from LLP 0148, the standing `expo-build-*` machine grant, prior
attendance, or this Draft's correctness. After explicit acceptance, change
only lifecycle `Status` to `Accepted`, write a byte-pinned acceptance record,
implement and freeze the exact three-file successor delta, and obtain one
fresh independent read-only implementation review. That reviewer must bind
the candidate file hashes, compare the complete diff against the frozen LLP
0148 identities, rerun the host/static gates, and return unqualified `READY`
before commit, transfer, or remote mutation. Record its artifact and exact
implementation diff identity in the acceptance/preflight evidence. Then
commit and read back the implementation and execute without another pause
unless a reviewed condition fails.

## Completion

This Plan completes when one outcome is recorded, all started processes and
temporary controls are torn down, the evidence validates, and repository
documentation states the claim boundary exactly. A successful attended run
advances Exact as Expose's practical primary UI path; it does not mature LLP
0144, qualify a production operating-system host, or create LLP 0143 credit.
