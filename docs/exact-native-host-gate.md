# Exact Native host gate — LLP 0143

<!-- @ref LLP 0143#work-plan-and-ceiling — append-only charged execution
ledger for the bounded Exact producer-to-Expose host vertical -->

**Plan status:** Accepted
**Execution state:** `NOT_STARTED`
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

```text
accepted_at=2026-07-25T19:16:40Z
execution_started_at=
first_charged_action=
integration_inputs_approved_at=
outcome=
person_hours_used=0.00
person_hours_remaining=40.00
```
