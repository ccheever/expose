# LLP 0147 Ubuntu Exact pixel tranche — reproducible blocker

<!-- @ref LLP 0147#timebox-and-outcomes — this finalized outcome closes the
accepted execution slot without an attended or credited pixel claim. -->

The owner-authorized offline transaction began on `expo-build-1000` at
`2026-07-26T12:00:50.213112Z` and stopped fail closed at the Session A
`automated-session` boundary. The finalized packet was returned by
`2026-07-26T12:02:28Z`.

- Outcome: **Reproducible blocker** (`SESSION_A_FAILED`).
- Expected: the hash-attested integration binary exits Session A with status
  0 after admitting the exact Ready transaction.
- Observed: status 1; the real Ready frame contained 30 operations while the
  Expose producer-specific allowlist required 29.
- Session stderr SHA-256:
  `c7d1ea9628a07d0be0078fba657b1ad27fde1c27cd6910be1a7a18c6c2a2a002`.
- Expose commit/tree:
  `b6876a2efccb88f1f68141c5a6d4f7a3d8c10049` /
  `20671f260e820e56002df5fc3ee0b0a1514b9c77`.
- Exact commit/tree:
  `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` /
  `f900cd86e9e8c70bef8492fb87b2315133ec6b77`.
- Developer runner SHA-256:
  `6c1e35133da052afe491d035e06ad3e27d3905d939dc62d3c46f98c1e0888b98`.
- Built integration binary SHA-256:
  `6763b803771f990e1dff90330e1c29686ffcd7827507a06e528033c3fc379e2c`.

## Root cause

The synthetic Expose self-check modeled Exact's 29-operation reconnect
snapshot, not the initial mount batch used for the real Ready observation.
Pinned Exact blob `32cf4f385e610db792c5e8cfdfdc1c51a0ebe45a`
(`contract-native/src/host.rs`) emits `CreateView(0, View)` in
`install_host`, preserves first-seen dirty-parent order while the reconciler
mounts the tree, and deliberately re-emits the root create when
`commit_batch` flushes root children. The resulting initial batch is exactly
30 operations. Expose's fixture at
`tools/exact-native-host/src/main.rs` required a 29-operation postorder shape
and therefore rejected the genuine producer before accepting any projection.

This is an Expose allowlist-modeling defect, not permission to accept either
length. The bounded successor correction is to encode only the exact
30-operation initial-mount sequence, retain the separate two-operation
Interactive sequence, and add adversarial fixtures for omission, mutation,
relocation, and child-flush reordering of the second root create. A reconnect
snapshot, if later admitted, needs its own separate 29-operation frame kind.

## Teardown and mutation boundary

The Session A transient unit stopped and reset successfully. Final readback
was `LoadState=not-found`, `ActiveState=inactive`, `SubState=dead`,
`MainPID=0`, an empty control group, and no fallback kill. The workspace,
Cargo home, target, root-control directory, unit, cgroup, and related
processes are absent.

The fixed runner order stops before presenter provisioning when Session A
fails. A post-run strict-host-key, read-only audit found `dpkg --audit` clean
and all 159 fixed presenter packages still uninstalled. No Xfce, VNC, Session
B, window, capture, tunnel, or attended prompt was started.

## Evidence and claim boundary

`SHA256SUMS` covers all 19 evidence artifacts and verifies completely. The
canonical evidence validator reports `EVIDENCE_VALID`; `receipt.v1.json` is
870 bytes with SHA-256
`9715b80d0d5299a2326b32251c80099521c271071d3c258517b8069bae2a0bc1`.
The durable remote original remains under
`/home/ccheever/expose-build/llp0147/20260726T115954Z/evidence/`, and its
`SHA256SUMS` hash is identical to this checked-in packet:
`c99672a8f2a55a713c3296ce30b56b4e8c58d770528db3611ab6648579ba8e84`.

The packet's fixed boundaries are:

```text
outcome=Reproducible blocker
evidence_class=DeveloperPixelProof
llp_0143_credited_admission=false
pinned_real_producer_host_credit=false
complete_read_set_observed=false
complete_exec_set_observed=false
retroactive_credit_permitted=false
human_readability_observed=not applicable
historical_input_only=true
```

Here `evidence_class` names the tranche's maximum claim class; this blocker is
not a successful `DeveloperPixelProof`. It earns no attended pixels, human
readability, native-pointer, Session B, presenter, or LLP 0143 credited
admission claim. Per LLP 0147, the outcome closes the accepted execution slot;
a correction and another build/run require a separately reviewed successor
tranche and fresh owner authority.
