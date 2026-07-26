# LLP 0148: Exact Initial-Mount Ready Retry

**Type:** Plan
**Status:** Accepted
**Systems:** Exact Native, Graphics, Input, Build, Evidence
**Author:** Charlie Cheever / Codex
**Date:** 2026-07-26
**Related:** LLP 0001, LLP 0141, LLP 0143, LLP 0147; Exact repo: LLP 0331,
LLP 0332, LLP 0333, LLP 0334

> **Prospective conditional owner authority.** Charlie Cheever directed:
>
> > Draft and independently review a successor Ubuntu Exact pixel tranche that
> > reuses the pinned LLP 0147 inputs, changes only the Ready gate to the exact
> > 30-operation initial-mount sequence with its adversarial fixtures, and
> > returns the reviewed Plan blob for my acceptance. Don't wait for my
> > acceptance to go ahead and just execute on it.
>
> This is the owner's decision to execute the narrowly described successor
> without a second post-review pause. It becomes operative only if reviews of
> the same substantive Draft bytes from at least two independent model
> families are recorded under `llp/reviews/`, both return `READY`, and no
> blocking finding is unresolved. The reviews are advice, not acceptance
> authority; the quoted owner decision is the authority. Record the reviewed
> Draft blob/SHA-256, both review-artifact identities, this exact quote, the
> operative status-only blob, UTC, selected host, and ceiling in
> `llp/acceptance-records/2026-07-26-llp-0148-acceptance.md`. Then change only
> lifecycle `Status` to `Accepted` and execute without waiting. A substantive
> revision, a non-`READY` verdict, a new input, a wider implementation delta,
> or an unresolved blocker exceeds that prospective authority and stops for a
> fresh owner decision.

## Summary

Retry the closed LLP 0147 Ubuntu `DeveloperPixelProof` transaction after
correcting its sole reproducible blocker. The pinned Exact producer emitted
the expected initial-mount Ready frame: exactly 30 operations. Expose
incorrectly admitted Exact's distinct 29-operation reconnect snapshot, so the
real transaction stopped before kernel replay, rendering, presenter
installation, or the attended session.

This successor changes only that producer-specific Ready gate and its
adversarial fixtures. The Interactive gate, Exact source, V5 dependency
graph, Expose adapter behavior after admission, renderer, offline boundary,
presenter closure, two-session transaction, evidence class, non-credit
fields, and teardown contract remain unchanged. It reuses the reviewed LLP
0147 execution implementation and immutable inputs, but not LLP 0147's closed
execution slot, evidence root, mutable workspace, or extinguished hours.

Success still means only `DeveloperPixelProof` and
`DeveloperUbuntuPixelObservation`. It does not satisfy, reopen, imply, or
retroactively upgrade LLP 0143 `PinnedRealProducerHostCredit`.

## Normative baseline and allowed delta

The complete execution contract is LLP 0147 at accepted Git blob
`bbe40282b7ef232c333d42a88e35d55a2dd59505`, SHA-256
`09392e0a9a486a8d1190169af9d50092fe5631786523bf48aa58f99b80916d04`,
28,677 bytes, together with acceptance-record Git blob
`3e4f4ff6aea1f178adfd01df69f74254484216a1`, SHA-256
`c90c3ab3e6e632af4aadfd8b5d930dc81cd5bc9962584d7a2e7db496d2a1edf7`,
6,774 bytes. This Plan incorporates that contract except where this Plan
explicitly replaces the initial Ready allowlist, lifecycle authority,
execution ceiling, run identity, and evidence root.

LLP 0147 reached terminal Outcome 2. Its finalized evidence packet is
`docs/exact-developer-pixel-runs/20260726T120228Z-ubuntu-24.04/`, and the
anchoring Expose commit is
`05078be514555636ab47553ef04145ab3b5f9947`. Those records remain immutable
historical evidence. This Plan neither edits them nor represents LLP 0147 as
open.

The only permitted implementation-semantic delta is:

1. replace `counter_ready_operation_fixture()` with the exact 30-operation
   initial-mount sequence below;
2. require that exact ordered sequence in
   `require_counter_operations(..., CounterFrame::Ready, ...)`;
3. change Ready protocol-header fixtures from 29 to 30 and add the named
   positive and adversarial fixtures below; and
4. update non-obvious Ready-gate annotations to
   `@ref LLP 0148#exact-initial-ready-allowlist`.

Mechanical successor plumbing may bind the reviewed/accepted LLP 0148 Plan
and acceptance record, use `expose-llp0148-*` transaction identities, require
the expanded Ready self-check names, create new immutable output roots, and
record this Plan in current-state/host-gate documentation. It must not alter
runner control flow, evidence formats, claim fields, package policy, process
isolation, presentation behavior, or the two-operation Interactive allowlist.
No Exact file or V5-reachable dependency manifest may change.

Every started/preflight record, re-attestation artifact, checkpoint, terminal
receipt, and evidence validator must exact-bind and agree on the LLP 0148
reviewed Draft, accepted status-only Plan, and acceptance-record identities.
Host fixtures must reject an LLP 0147 authority object, a wrong successor
blob, or disagreement between started and terminal records. This closes
successor authority mechanically; it does not change the v1 evidence schema
or claim semantics.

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

## Exact initial Ready allowlist

The Ready frame is the pinned producer's **initial pending-mount batch**, not
its canonical reconnect snapshot. Admit exactly this ordered sequence:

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
| 28 | `SetStyle(0, exact_root_style)` |
| 29 | `ComputeLayout(0, 393, 852)` |

Operation 22 is intentional. At the pinned Exact commit,
`install_host()` emits the first root create; reconciliation emits created
nodes during append; `commit_batch()` re-emits root creation and flushes dirty
parents in first-seen order before root style/layout; and the encoder does not
deduplicate the repeated create. Initial worker startup labels that pending
batch `FullSnapshot`. Exact's separate reconnect encoder traverses retained
state into the 29-operation postorder shape previously modeled by Expose.

Therefore the gate requires exactly 30 decoded and parsed operations and
`header.op_count=30`. It must not normalize away operation 22, reorder child
flushes, accept “29 or 30,” or silently admit the reconnect snapshot. A future
reconnect transaction needs its own reviewed frame kind and exact allowlist.
After admission, the existing fresh Exact-kernel replay remains authoritative.

<!-- @ref LLP 0148#exact-initial-ready-allowlist — Exact initial startup
publishes the pending mount batch, including a repeated root CreateView and
first-seen dirty-parent flush order; it is not the reconnect snapshot. -->

## Required host/static fixtures

The integration binary's bounded self-check mode must execute and report:

- positive exact 30-operation initial Ready admission;
- positive unchanged two-operation Interactive admission;
- positive header tuple `(30, 30, 30, root=0)`;
- rejection of over-declared `(31, 30, 30, root=0)` and under-declared
  `(29, 30, 30, root=0)` headers;
- rejection after removing operation 22;
- rejection of any 31st operation;
- rejection when operation 22 has a wrong view ID;
- rejection when operation 22 has a non-`View` node type;
- rejection when operation 22 is moved before or after its exact position;
- rejection when operations 23 and 24 are swapped, even though the final
  child union would be the same;
- rejection of the old 29-operation reconnect/postorder fixture as Ready; and
- the existing node, style, property, event, handler, layout, nonce, and
  Interactive fixtures, with indices corrected for the new sequence.

Host-only runner fixtures must reject a missing, duplicate, failed, or
unexpected self-check name and must continue to reject authority, closure,
offline-boundary, presenter, receipt, and evidence drift. A real Session A is
the positive producer fixture: it must emit this 30-operation Ready frame,
survive exact-kernel replay, complete the authenticated Interactive update,
and tear down. Synthetic frames cannot satisfy that positive.

## Execution

After conditional acceptance, use `expo-build-1000` only after the fleet,
strict-host-key, competing-load, memory, disk, OS, architecture, package,
process, and clean residual-state preflights pass. Preserve all mandatory LLP
0147 reviewer conditions M1-M5: presenter adversaries, in-unit filesystem X11
reachability and Xauthority, non-socket inherited descriptors, input-device
inventory/source scope, and operative authority-blob binding.

The order remains fail-closed:

1. re-attest authority, Expose source, Exact source, every V5 input, Cargo
   closure, native closure, and any reused immutable transfer input;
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
must record their actual disposition. The run may reuse unchanged code and
tests from LLP 0147, but it must not reuse a prior nonce, transaction,
checkpoint, receipt, run-complete marker, evidence directory, or mutable
workspace.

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
semantic change, but bind the LLP 0148 reviewed Draft, accepted status-only
Plan, acceptance record, implementation commit/tree, new transaction, and new
run root. Preserve `historical_input_only=true` around LLP 0143/0147 inputs.
The validator must reconstruct the 30-operation Ready identity and reject a
receipt or self-check report that names the old Ready corpus.

The execution ceiling is **6 additive person-hours** after conditional
acceptance; independent review is outside the ceiling. Record an append-only
UTC ledger in `docs/exact-native-host-gate.md`. Exactly one result closes this
successor:

1. **Developer pixel round trip:** all host/static checks, Session A, attended
   Session B, evidence validation, and teardown pass.
2. **Reproducible blocker:** stop at the earliest named boundary with exact
   expected/observed identity, retained reproducer/log, clean teardown, and
   one bounded next experiment.
3. **Ceiling stop:** no single blocker explains the incomplete state at six
   hours; record last satisfied, earliest unmet, exact residual state, and
   uncertainty.

Any result consumes this Plan's one execution slot and extinguishes unused
hours. Update `docs/current-state.md`, `docs/exact-native-host-gate.md`, and
the relevant host-window evidence boundary with the exact non-credit result.

## Completion

This Plan completes when one outcome is recorded, all started processes and
temporary controls are torn down, the evidence validates, and repository
documentation states the claim boundary exactly. A successful attended run
advances Exact as Expose's practical primary UI path; it does not mature LLP
0144, qualify a production operating-system host, or create LLP 0143 credit.
