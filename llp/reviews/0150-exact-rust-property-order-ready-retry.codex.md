# Review of LLP 0150 — Codex (OpenAI) family

Review artifact per LLP 0001. The review prose below is preserved verbatim.

## Initial binding review — 2026-07-26

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh OpenAI Codex collaboration reviewer; current
  GPT-5 runtime
- **Date:** 2026-07-26
- **Revision under review:** Working-tree Git blob
  `3798b90ea69f1e1ad837f8eead37b01180aa952c`, SHA-256
  `23d191eccf5b21bc8b8cb8bad5c2be214409c64474725068f7910a13dbdb91a1`,
  24,131 bytes
- **Topology:** One independent binding reviewer with two bounded read-only
  source/implementation sub-audits
- **Method:** Direct read-only review against LLP 0000/0001, LLP
  0147/0148/0149 and closure evidence, the three-file baseline, and pinned
  Exact source
- **Prior-artifact exposure:** None; the reviewer was prohibited from reading
  or listing LLP 0150 review artifacts
- **Remote/device/provider activity:** None
- **Verdict:** **NOT READY**

### Verbatim review

# LLP 0150 binding review

## Provenance

- Reviewer family: OpenAI Codex
- Provider/runtime: OpenAI Codex, current GPT-5 runtime
- Date: 2026-07-26
- Redacted: No
- Method: fresh, direct, read-only binding review using the `llp-review` workflow
- Independence: I did not author these Draft bytes and did not read any other LLP 0150 review artifact.
- External activity: no files edited; no provider contact, remotes, machines, or devices used.

## Binding identity

The reviewed file is exactly `llp/0150-exact-rust-property-order-ready-retry.plan.md`.

| Identity | Recomputed value | Result |
|---|---|---|
| Git blob | `3798b90ea69f1e1ad837f8eead37b01180aa952c` | Match |
| SHA-256 | `23d191eccf5b21bc8b8cb8bad5c2be214409c64474725068f7910a13dbdb91a1` | Match |
| Size | 24,131 bytes | Match |

For reference only, the status-only `Draft` → `Accepted` projection computes to:

- Git blob: `ad95fd4780b4dc5ffb843dd797048f2e131d065c`
- SHA-256: `f93f0197804f30c9fbc22df913378e50a212b476b47689e296572c4c2b4a0ee6`
- Size: 24,134 bytes

That projection is not acceptance-eligible while the mandatory findings below remain unresolved.

The three current implementation files also exactly match the LLP 0149 baseline identities stated in the Draft.

## Overall assessment

The central diagnosis is correct. The pinned Rust path emits `testId`, `accessibilityLabel`, `accessibilityRole`, then `BindEvent`; the proposed fixture/matcher correction is narrow and feasible. The five non-authoritative permutations are covered, the real-producer parity triangle is technically implementable within `main.rs`, and no fourth implementation-source file is inherently necessary.

The Draft nevertheless has several mandatory specification, ordering, pin-completeness, and evidence-gate defects.

## Mandatory findings

### M1 — The claimed static proof omits an effective property authority

The seven listed Exact identities all recompute correctly, but they do not close the advertised builder-to-wire proof.

`reconcile.rs` calls `tag_lowering()`. For `button`, the omitted `contract-native/src/lowering.rs` supplies both:

- wire node type `Pressable`; and
- a static `accessibilityRole="button"` before semantic properties.

Because `stylenorm.rs` selects the first matching role, `lowering.rs` is an effective authority for operation 14’s value, not merely incidental context.

Required correction: add this as an eighth ordering-proof object and replace every seven-blob/seven-source reference accordingly:

- Path: `contract-native/src/lowering.rs`
- Git blob: `b6ee35f038e72d93de7f25a0e015e34e09b4ccbe`
- SHA-256: `aa1031fba88792750294ee417aaf17faf08c1374d36651867d7fd8c38fd559d4`
- Size: 13,712 bytes

The whole Exact commit/tree pin mitigates drift, but it does not make the separately claimed seven-object proof self-contained.

### M2 — The canonical ordered 33-name corpus is unspecified

The Draft fixes the 27 inherited names, lists six additions, and requires reordered reports to be rejected. The current runner validates positional list equality, and its tests explicitly reject reversal. The Draft never states where the six names enter the inherited sequence.

Multiple incompatible 33-name reports therefore satisfy the prose while rejecting one another.

Required correction: enumerate the complete ordered 33-name tuple, or state explicitly that the inherited 27 names remain in their exact current order and these six are appended in the listed order:

1. `positive-real-rust-producer-ready-parity`
2. `typescript-fixture-rejected-by-real-producer-parity`
3. `typescript-property-order-as-ready`
4. `property-order-label-testid-role-as-ready`
5. `property-order-role-testid-label-as-ready`
6. `property-order-role-label-testid-as-ready`

Also require that each name is reported only after its corresponding executable assertion passes.

### M3 — The frozen-review/build ordering is unsatisfiable

Acceptance step 5 requires the frozen implementation reviewer to run the offline build and all 33 self-checks before implementation commit, transfer, or remote mutation.

The authoritative build/self-check environment is fixed to Ubuntu `expo-build-1000`. The real-producer self-check requires the systemd/cgroup boundary and `/proc` process-identity checks. Candidate bytes cannot reach that host, acquire a workspace/control root, or be built there without transfer and remote mutation. No alternative pinned local Linux/V5 environment is defined.

Required correction: split the gate explicitly.

A minimal sequence is:

1. Freeze the three candidate files and complete diff.
2. Obtain an independent pre-commit source review covering the eight source pins, exact delta, host/static tests, and teardown logic.
3. Only after approval, commit, push, and read back the candidate.
4. Transfer and execute the canonical fail-closed remote build/self-check gates.

If a second independent review after remote build/self-checks is required, the Plan must additionally authorize a review-only `expose-llp0150-review-*` mode/root, its evidence format, complete teardown, and the pause before Session A. That is currently forbidden by the no-control-flow/no-schema-change language. A cleaner alternative is a separate review-only transaction followed by entirely fresh execution workspace, target, controls, and evidence, repeating build and all 33 checks before Session A.

LLP 0149’s closed-slot review condition does not prohibit a successor from defining this two-stage process, provided LLP 0150 explicitly replaces the ordering while retaining an independent pre-commit source review.

### M4 — Necessary pin and evidence gates fall outside the declared allowed delta

Lines 107–121 call four items the only permitted implementation-semantic delta. Elsewhere the Draft mandates new semantic behavior for:

- eight ordering-object attestations;
- exact Cargo feature-set admission;
- authority disagreement rejection;
- expanded evidence joins; and
- new host-negative fixtures.

The current runner checks the Exact commit/tree and lock identity, but does not admit the ordering objects individually or parse Cargo metadata for the exact `serde_json` feature set. Implementing the later mandates would therefore violate the earlier “only permitted” delta.

Required correction: expressly include ordering-object admission, Cargo-feature validation, authority propagation, self-check evidence joins, and their host fixtures in the permitted three-file semantic delta.

### M5 — Validated success evidence need not prove the 33 checks or their teardown

The runner writes `self-checks-process.v1.json` and `self-checks-report.v1.json`, but terminal evidence validation does not require or parse either one. A packet can omit them, recompute `SHA256SUMS`, and still validate. That fails the Draft’s requirement that Outcome 1 prove all 33 checks, including the real producer and teardown.

Required correction: require terminal validation to join:

- canonical `self-checks-report.v1.json`;
- the exact ordered 33-name tuple and passed status;
- fixed non-credit fields;
- `self-checks-process.v1.json`;
- exact binary `--self-checks` argv, return code, stdout hash, and unit identity;
- unit teardown with inactive/empty cgroup state; and
- the post-self-check re-attestation and matching authority.

Add removal, mutation, stale-27, wrong-order, wrong-argv, wrong-hash, and failed-teardown fixtures. This can remain within the v1 receipt schema, but must be explicitly authorized by the allowed delta.

### M6 — Authority propagation conflicts with the unchanged-schema rule

The Draft requires rejection of disagreement among preflight, started, re-attestation, checkpoint, failure, and terminal authority identities.

The current implementation cannot enforce that contract:

- `failure.v1.json` has no authority field;
- blocker validation only checks that the retained log exists and does not parse or join it;
- `started.preflight` is optional in terminal validation; and
- checkpoint authority is produced only after both Session B checkpoints and its terminal report, leaving partial/failure checkpoints without the asserted join.

Adding authority fields or sidecars is a semantic evidence-format change, while the Draft says the schema cannot change.

Required correction: either authorize and specify exact authority wrappers/sidecars plus their validator joins, or narrow the requirement to an explicitly defined set of existing authority-bearing artifacts. The final contract must cover partial and failure paths rather than only successful Session B completion.

### M7 — Cargo feature admission is ordered before the boundary needed to produce it

Execution step 1 requires exact feature resolution before step 2 proves the offline boundary. The current and appropriate `cargo metadata --locked --offline` command runs inside `OfflineUnitExecutor`, whose boundary handshake necessarily precedes the command.

Required correction: distinguish static preflight from dynamic resolution:

1. attest the integration lock, resolved graph, manifest declaration, and ordering objects;
2. establish and verify the metadata unit’s offline boundary;
3. run locked/offline metadata and admit exactly `serde_json@1.0.151` with `default,float_roundtrip,indexmap,preserve_order,std`;
4. only then build.

Also name the integration lock explicitly. Exact’s repository-level lock resolves a different `serde_json` version, while the fixed Expose integration lock is the authority for `1.0.151`.

## Minor claim and teardown clarifications

- Replace “the stale order came from” the TypeScript tables with “the stale order matches” those tables unless the TypeScript encoder object is pinned as historical-causation evidence.
- The Rust `ExternalRootSession` fail-safe `Drop` loop is internally synchronous and unbounded. The enclosing transient-unit watchdog supplies the actual bound. Evidence and prose should not claim that `Drop` itself is bounded.
- The six-hour ceiling is otherwise coherent, but if a separate remote review transaction is added, state explicitly that its additive work is charged and whether a successful review-only transaction consumes the execution slot.

## Confirmed strengths

- All advertised Draft, three-file baseline, and seven stated Exact identities match.
- The pinned Rust relative order for operations 12–15 is correct.
- The four new permutation fixtures plus inherited `replay-order-mutation` cover all five wrong permutations.
- The real-producer parity triangle is feasible with existing session, decode, matcher, process-identity, and shutdown primitives.
- The reconnect correction is correctly scoped to its own operations 13–15.
- Fresh Session A remains mandatory and is not replaced by static or self-check evidence.
- LLP 0149 closure, non-credit claim fields, presenter sequencing, device prohibitions, one-slot rule, and predecessor-hour extinction remain properly bounded.

All mandatory findings require revised substantive bytes and fresh binding review by both required model families.

NOT READY

## Revised binding review — 2026-07-26

- **Family:** Codex (OpenAI)
- **Provider/runtime:** Fresh OpenAI Codex collaboration reviewer; current
  Codex runtime
- **Date:** 2026-07-26
- **Revision under review:** Working-tree Git blob
  `c3fbcb6ac25c26d9c27e2988f1fb631d337349f2`, SHA-256
  `eaab4194081a0694c443b53a7c474387d58f6dba00a1b8cadc76070efe1197f1`,
  28,806 bytes
- **Topology:** Single-target independent family re-review
- **Method:** Complete read-only binding review against the predecessor
  closure, three-file baseline, eight pinned Exact sources, and revised
  execution/evidence gates
- **Prior-artifact exposure:** None; the reviewer was prohibited from reading
  or listing LLP 0150 review artifacts
- **Remote/device/provider activity:** None
- **Verdict:** **READY**

### Verbatim review

**Provenance:** OpenAI Codex family · current Codex runtime · 2026-07-26 · unredacted · fresh independent read-only local review.

**Binding:** Draft blob `c3fbcb6ac25c26d9c27e2988f1fb631d337349f2`, SHA-256 `eaab4194081a0694c443b53a7c474387d58f6dba00a1b8cadc76070efe1197f1`, 28,806 bytes. Status-only Accepted projection: blob `1e593d9a8d0f5528f5de3812a3f8fe84457a1609`, SHA-256 `fc7a0d97b9639f01f1d7d8e517d672c9508bbd4c9699e8a2e722def525e21670`, 28,809 bytes.

No mandatory finding remains. The predecessor and three-file baseline identities match; all eight pinned Exact blobs match commit/tree `fc8775…` / `f900cd…`; the 27-plus-6 ordered corpus is coherent and covers all five incorrect permutations; the producer-parity triangle, precommit-versus-target gate split, allowed delta, metadata-before-build ordering, success/failure evidence joins, narrowed authority and partial-checkpoint treatment, targeted teardown, outcomes, and owner acceptance boundary are internally feasible and fail closed.

**Final verdict: READY**
