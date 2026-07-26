# Acceptance record: LLP 0149 (2026-07-26)

**Document:** `llp/0149-exact-caller-viewport-ready-retry.plan.md` (Plan)
**Owner:** Charlie Cheever
**Recorded at:** 2026-07-26T19:17:15Z (the first retained UTC after the
owner's exact-byte acceptance message; no finer-grained message timestamp is
claimed)

## Exact reviewed identity

Charlie Cheever accepted one exact reviewed Draft byte set:

| Pin | Value |
| --- | --- |
| Reviewed pre-acceptance Git blob | `005ce39812f1c4d9447af4f75a6f600a7a1bf804` |
| Reviewed pre-acceptance SHA-256 | `d41c8d18b64c0ef0ceb44af5232c857def3d742eabdc013769b510a359a496b9` |
| Reviewed pre-acceptance size | 20,265 bytes |
| Review anchoring Expose commit | `0b43ac07a98f4de1e41192e6afb13499804dda1e` |
| Accepted status-only Git blob | `08a6d6d361da29c67ad4df5da155bff6fc36cc90` |
| Accepted status-only SHA-256 | `c6ac7991f38e2be5c91cf22bb92371cc943748fdf251fe95be801ae8390d17cf` |
| Accepted status-only size | 20,268 bytes |
| Codex review Git blob | `e5e2a3403a657ba18116eea0ee8853ba2dff472b` |
| Codex review SHA-256 | `67ab679c03127d742bfa4184fc1123e4e26ef20fbd87489209f92560510196c2` |
| Codex review size | 5,935 bytes |
| Fable review Git blob | `9332149dc542ee6fec476559cf570ad54dec859a` |
| Fable review SHA-256 | `8dd0e802189a3f7dc12df5a3d317a1bf8010ff00d6e256909ebf407b170244bd` |
| Fable review size | 20,947 bytes |

The operative Plan differs from the reviewed bytes only at the lifecycle line
`**Status:** Draft` → `**Status:** Accepted`. The projected accepted identity
was computed before owner acceptance and read back exactly after the edit.
`Accepted` authorizes the bounded implementation and execution; it does not
claim implementation, successful evidence, `Active` status, production
fitness, or LLP 0143 credited admission.

## Independent review

- Codex (OpenAI) family: unqualified **READY** for the exact reviewed Draft,
  after independently recomputing its identity and all eight source-chain
  blobs.
- Claude/Fable (Anthropic) family: unqualified **READY** for the same exact
  Draft, with no blocking findings.
- Verbatim binding artifacts:
  `llp/reviews/0149-exact-caller-viewport-ready-retry.codex.md` and
  `llp/reviews/0149-exact-caller-viewport-ready-retry.fable.md`.

Neither reviewer authored or accepted the final Plan bytes, saw the other's
review before returning its verdict, or claimed execution success.

The reviewers' non-blocking hardening points are mandatory execution
conditions without changing reviewed Plan bytes:

1. the frozen implementation reviewer must independently inspect all eight
   viewport-source hops, including `worker.rs` hop 4 and `session.rs` hop 7;
2. LLP 0148's closeout packet and tracked terminal ledger must remain committed
   and re-attested;
3. the inherited phrase “indices corrected for the 30-operation sequence”
   authorizes no new index edit against the already-30-operation frozen
   candidate;
4. a non-READY frozen implementation review closes this Plan fail-closed as
   Outcome 2 before commit, transfer, or remote mutation;
5. the implementation reviewer is independent of the implementer and
   read-only with respect to candidate bytes and external state, while
   remaining permitted to execute host/static gates; and
6. implementation/review time is charged additively in the append-only
   five-person-hour ledger.

For additional identity depth, the LLP 0148 acceptance-record file is Git blob
`9763fb11a5833cea0b36d462cd2e057a190ac071`, SHA-256
`9877e8434055925379e5a7bfe953fa9daddfe03acf109c7734d0eb78395d1bff`,
6,939 bytes. All three identities are re-attested in LLP 0149 preflight
evidence before use.

## Inherited authority inputs

The successor retains these authority inputs without reinterpretation:

| Input | Git blob | SHA-256 | Size |
| --- | --- | --- | ---: |
| LLP 0147 accepted Plan | `bbe40282b7ef232c333d42a88e35d55a2dd59505` | `09392e0a9a486a8d1190169af9d50092fe5631786523bf48aa58f99b80916d04` | 28,677 |
| LLP 0147 acceptance record | `3e4f4ff6aea1f178adfd01df69f74254484216a1` | `c90c3ab3e6e632af4aadfd8b5d930dc81cd5bc9962584d7a2e7db496d2a1edf7` | 6,774 |
| LLP 0148 accepted Plan | `b4688597d924d5b1ad8b3d736111b1ee86b8866a` | `9703ed8cb6ac0fe6ef8bf1dcf563d03d9c2e10af0d7116df03f61c41fe1dfee2` | 15,391 |
| LLP 0148 acceptance record | `9763fb11a5833cea0b36d462cd2e057a190ac071` | `9877e8434055925379e5a7bfe953fa9daddfe03acf109c7734d0eb78395d1bff` | 6,939 |
| LLP 0143 V5 acceptance record | `d1452ae10d3f4382fe601638ce414ab425261238` | `a205686f9f9dce7bded8fab5d6469e5809888e2a76003fc800e39e78708f5b2d` | 12,116 |

## Owner acceptance and execution authority

Charlie Cheever directed:

> I accept LLP 0149 Draft blob
> 005ce39812f1c4d9447af4f75a6f600a7a1bf804, SHA-256
> d41c8d18b64c0ef0ceb44af5232c857def3d742eabdc013769b510a359a496b9,
> 20,265 bytes, after the Codex and Claude/Fable READY reviews. I authorize
> the status-only transition to Accepted blob
> 08a6d6d361da29c67ad4df5da155bff6fc36cc90 and execution on
> expo-build-1000 under the five-additive-person-hour ceiling, including the
> mandatory frozen-implementation review before commit, transfer, or remote
> mutation.

This grants:

1. the status-only transition to `Accepted`;
2. the exact three-file Ready-only successor delta against LLP 0148's frozen
   candidate;
3. mechanical LLP 0149 authority, namespace, self-check-name, fresh-root, and
   documentation plumbing;
4. one independent exact-hash frozen implementation review and host/static
   gate run;
5. after that review returns unqualified `READY`, implementation commit and
   strict-host-key hash-attested transfer to `expo-build-1000`;
6. reuse only after re-attestation of LLP 0147's pinned Exact, V5, Cargo,
   native, and 159-package presenter inputs; and
7. the unchanged offline automated Session A and attended Session B
   transaction defined by LLP 0147 and corrected by LLP 0149.

No Internet acquisition, repository-backed package fetch, Exact or V5 input
change, package outside the fixed presenter closure, public VNC, phone,
`adb`, `fastboot`, boot, flash, kernel/module work, production deployment,
public evidence claim, LLP 0143 credit, or wider semantic delta is authorized.

## Frozen implementation baseline and claim boundary

The successor delta is compared against exactly:

| File | Frozen LLP 0148 SHA-256 | Size |
| --- | --- | ---: |
| `tools/exact-native-host/src/main.rs` | `224a4d421cfd59504c2b1f5d981736c72a8b4f31727fd3f51f0a5888bbb117cf` | 106,371 |
| `tools/exact-native-host/developer_runner.py` | `b0534172d0a09d6ac2186712ffe345596fef04b44b07cab9cd4f5b84714ed1a3` | 396,690 |
| `tools/exact-native-host/test_developer_runner.py` | `4d7da34ddd516524f28dd52f6afe1a8a8d539bf081fb6513a669c8392046b2c6` | 203,482 |

The maximum successful evidence class is `DeveloperPixelProof`. Every
receipt retains exactly:

```text
evidence_class=DeveloperPixelProof
llp_0143_credited_admission=false
pinned_real_producer_host_credit=false
complete_read_set_observed=false
complete_exec_set_observed=false
retroactive_credit_permitted=false
```

## Ceiling and initial state

The five-additive-person-hour ceiling began at owner acceptance,
2026-07-26T19:17:15Z. Drafting and Plan review before acceptance are outside
the ceiling. Concurrent worker time is additive; passive waiting for owner
input or external state is not charged.

At activation:

- execution state: `STARTED`;
- charged person-hours: `0.00`;
- remaining person-hours: `5.00`;
- implementation correction under LLP 0149: not started;
- frozen implementation review: not started;
- implementation commit or transfer under LLP 0149: none;
- remote mutation under LLP 0149: none;
- presenter package state: subject to fresh read-only preflight;
- evidence class if successful: `DeveloperPixelProof`;
- LLP 0143 credited admission: false.

The append-only execution ledger is maintained in
`docs/exact-native-host-gate.md`. The accepted Plan, this record, reviews, and
final implementation pins must be committed and read back before remote
execution mutation.
