# Acceptance record: LLP 0147 (2026-07-26)

**Document:** `llp/0147-ubuntu-first-exact-pixel-tranche.plan.md` (Plan)
**Owner:** Charlie Cheever
**Recorded at:** 2026-07-26T05:39:50Z (the first retained UTC after the
owner's message, not claimed as a finer-grained message timestamp)

## Exact reviewed identity

Charlie Cheever accepted the exact pre-acceptance Draft identified by:

| Pin | Value |
| --- | --- |
| Pre-acceptance Git blob | `49459f918f60eb4ffdcef2d98c45e8196dde48ae` |
| Pre-acceptance SHA-256 | `42b58c15c9a9e05635bda1d5715f0fc081f45fb429135d91160c6b6dda0bef4e` |
| Pre-acceptance size | 28,674 bytes |
| Anchoring Expose commit | `7c24ddb2dabc99e574f39cd5f4fca4dd9e514132` |
| Accepted status-only Git blob | `bbe40282b7ef232c333d42a88e35d55a2dd59505` |
| Accepted status-only SHA-256 | `09392e0a9a486a8d1190169af9d50092fe5631786523bf48aa58f99b80916d04` |
| Accepted status-only size | 28,677 bytes |
| Codex review Git blob | `2edf72125543eb55f5efbc2490fffe4128f9742a` |
| Codex review SHA-256 | `afe5f22cbdd4cfbab8900de66458b81dd4cdd82094104d31617d307dc2faee5b` |
| Fable review Git blob | `55c780cd2d80c679f51a7e04718fca5033cb0e3b` |
| Fable review SHA-256 | `984db5e8a2ddb5799823013203f53bf9579d2dee5cad9d6474e8f3c3af09ea8c` |
| Fable-review anchoring commit | `54898eb13f48b3032834cc3713524282e003f8e4` |

The acceptance change alters only the lifecycle `Status`, from `Draft` to
`Accepted`. The accepted status-only bytes were computed before the edit and
are re-attested before the acceptance commit. No substantive Plan text
changed, and `Accepted` does not claim implementation or evidence success.

## Fixed execution inputs

| Input | Bound identity |
| --- | --- |
| Exact commit / tree | `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` / `f900cd86e9e8c70bef8492fb87b2315133ec6b77` |
| LLP 0143 V5 acceptance-record blob | `d1452ae10d3f4382fe601638ce414ab425261238` |
| Presenter-manifest Git blob | `0480785844a1db5e9f1068b8c4de81530b473b43` |
| Presenter-manifest SHA-256 | `5597d52f921e912e89caa43b53591606bacce1a6a790113ad6e7ffc5c1eb6360` |
| Presenter closure | 159 `.deb` files / 89,450,494 bytes |
| `expo-build-1000` tracked known-hosts Git blob | `6cd37c2fde6d669cecfbf07a96938f44bd3acfb5` |
| `expo-build-1000` known-hosts SHA-256 | `68f79bb13c75b7321224d02c757c453f472b7305731fdfc870da5ea30eccdcdd` |
| `expo-build-1000` ED25519 host-key fingerprint | `SHA256:O9l4+Ur22WYw6w6GFHg+IUq8A5w44uH+0yv7h6iry9Q` |
| `expo-build-450b` retained ED25519 host-key fingerprint | `SHA256:o+uJc2kG3PGVXA79NO5SvgCyUNc0ucoLkyplrqT4ZbY` |
| Canonical `expo-build-450b` known-host line SHA-256 | `ce8b03ddd0037e3bee7595de2b324bd250101a1b707f4048fcd7aa4a07686b29` |

The selected build and presentation host is `expo-build-1000`, Ubuntu 24.04
x86_64. `expo-build-450b` is only the read-only source of the retained
presenter package bytes. Both hosts require an immediate competing-load,
memory, disk, and strict host-key check before use.

## Independent review

- Codex (OpenAI) family: **READY** for the exact pre-acceptance blob.
- Claude/Fable (Anthropic) family: **READY** for the same blob, with no
  blockers.
- Verbatim artifacts:
  `llp/reviews/0147-ubuntu-first-exact-pixel-tranche.codex.md` and
  `llp/reviews/0147-ubuntu-first-exact-pixel-tranche.fable.md`.

The review verdicts are inputs to owner acceptance, not acceptance authority.
The Fable review's M1-M5 findings and minor fleet-load note are mandatory
execution conditions:

1. exercise presenter-manifest/package-plan/maintainer-script negative
   fixtures;
2. prove the Session B unit can connect through the filesystem X11 socket with
   its admitted Xauthority while retaining the network boundary;
3. prove inherited descriptors 0-2 are not sockets;
4. record the XI2 source device where exposed, otherwise record the complete
   input-device inventory and scope the native-pointer claim to the
   nonce-bound operator attestation;
5. bind the accepted status-only blob in this record; and
6. record the pre-export competing-load check on `expo-build-450b`.

## Owner acceptance and operational authority

Charlie Cheever replied:

> I accept LLP 0147 pre-acceptance Plan blob
> 49459f918f60eb4ffdcef2d98c45e8196dde48ae, SHA-256
> 42b58c15c9a9e05635bda1d5715f0fc081f45fb429135d91160c6b6dda0bef4e,
> after Codex review blob 2edf72125543eb55f5efbc2490fffe4128f9742a
> and Fable review blob 55c780cd2d80c679f51a7e04718fca5033cb0e3b.
> I authorize the status-only transition to Accepted and execution on
> expo-build-1000 under the 16-person-hour ceiling, including
> strict-host-key hash-attested transfers, offline installation of exactly the
> reviewed 159-package presenter closure, and the attended Ubuntu pixel run.
> The reviewers' M1-M5 hardening items are mandatory implementation
> conditions. This produces DeveloperPixelProof only and does not claim LLP
> 0143 credited admission.

This grants:

1. the status-only transition to `Accepted`;
2. host/static implementation on `main` without changing an input reachable
   from the approved V5 dependency graph;
3. hash-attested Git-bundle/archive transfer of the accepted Expose source,
   pinned Exact source, and approved V5 Cargo closure from the M5 Mac to
   `expo-build-1000` over strict-host-key SSH;
4. reuse and full verification of the approved native closure already present
   on `expo-build-1000`;
5. read-only strict-host-key export of the exact presenter closure from
   `expo-build-450b`, relayed through the M5 Mac and transferred to
   `expo-build-1000`, with hashes checked at every boundary;
6. root-created network-disabled build, package-install, and execution units
   on `expo-build-1000`;
7. offline installation of exactly the reviewed 159 packages after the exact
   dependency simulation and Session A preconditions pass; and
8. the loopback-only attended Ubuntu pixel observation and evidence return
   defined by the Plan.

No Internet acquisition, repository-backed package fetch, Exact-source repin,
phone attachment, `adb`, `fastboot`, boot, flash, kernel/module work,
production deployment, public evidence claim, or LLP 0143 credit is
authorized.

## Execution ceiling and initial state

The two-person-day / 16-person-hour ceiling began at owner acceptance,
recorded as `2026-07-26T05:39:50Z`. Concurrent agent time is additive.
Pre-acceptance orientation, feasibility work, and review are not charged.

At the acceptance instant:

- execution state: `STARTED`;
- charged person-hours: `0.00`;
- remaining person-hours: `16.00`;
- implementation/build/run: not started;
- remote mutation under LLP 0147: none;
- evidence class if successful: `DeveloperPixelProof`;
- LLP 0143 credited admission: false.

The append-only execution ledger is maintained in
`docs/exact-native-host-gate.md`.
