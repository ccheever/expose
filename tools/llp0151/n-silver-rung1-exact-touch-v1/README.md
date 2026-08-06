# N-SILVER rung-1 Exact touch v1

This directory defines the LLP 0151 routine-successor profile
`n-silver-rung1-exact-touch-v1` for one attended, noncredit rung-1 touch run.
Three built images and their structural comparisons exist. The first two image
tuples are **void** for distinct findings from two independent reviews. The
third tuple incorporated the then-known loader fix. The fourth independent
review examined that exact tuple and returned unqualified **`READY`**. The
2026-08-06 attended boot then returned to the bootloader in about 15 seconds
without ever exposing CDC ACM. Source diagnosis found that the PID-1 shim made
one strict pass over a 171-entry list whose D3 predecessor required retry
passes. That executed tuple is now a failed historical artifact, not a frozen
candidate that may be reused. The profile must be rebound to a rebuilt image
and independently reviewed again.
Owner review of the comparison delta is a required semantic judgment, but it is
not a substitute for LLP 0151's named machine-reviewed-profile gate.

The bounded operation is one temporary `fastboot boot` of the named N-SILVER
image, one real-finger tap after the live `touch=waiting` marker, and
observation of whether Exact publishes `Count: 1`. It never flashes a
partition, force-loads a module, guesses an evdev number, sends a synthetic
panel event, or claims N-CLEAR credit.

## Frozen-candidate tuple

These identities record the third built tuple and the exact failed attended
artifact. They remain historical provenance while the successor is rebuilt:

| Input | Bound identity |
| --- | --- |
| Operative Decision | LLP 0151, Active; Git blob `dd5918d8dc0cb7ef0ab64fd7a75c7cb0a97f8b66`; SHA-256 `e8c25f34438e746d12f8c10d3ae0122bc4b7786d23e0467de4d2ed6c3f9f68e5` |
| Named profile | `n-silver-rung1-exact-touch-v1` |
| Expose source actually built | commit `76229b88365e80fa2e134c667df377c4638d9fcf`; tree `c4bb59ee35b11d5ed6723aeedd7d8ccee49e8f6c` |
| Exact source | commit `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` |
| Kernel source | commit `3637f4904cf55eb3e7eccb9d747d754a4e199740`; clean detached worktree |
| Compiler | `clang-r510928`, build `11368308` |
| Image | `n-silver-rung1-exact-touch-v1-noncredit-diagnostic.noncredit-diagnostic.boot.img` |
| Image identity | SHA-256 `5b754197b4d1b8872c7f5d035513939d61294d17c7b57fab89475105e0a4fca3`; 100,663,296 bytes; Android boot header v4; `ramdisk_size=0` |
| Reviewed D3 module list | SHA-256 `a3dee548fc3120f55bede4081351a540acd599554170959e3cffb3d104a52935` |
| Stock signing certificate | PEM SHA-256 `901e3b8b74caa726c418e6b646ac3fa77fcbcd900975e2acc1693e63abababb8`, per LLP 0114 |
| Golden reference | `exactphone163.img`; SHA-256 `0331cc6c5fd7f63917131ab1ea5e77405152ecbb569cd15295b2b947f88477ee` |
| Structural comparison report | SHA-256 `f835422c829fab29f0cbd4cbc58ec2ad060ee01678cb51db5844419d9eb58732` |
| Structural comparison policy | SHA-256 `f8b675ab66fed4a33bce112dd50672eea4d81578168034a1589542bc702a4aad` |
| Comparison result | `equivalent=false`; 193 explained; 13 unexplained, with the same difference-ID set the owner reviewed and accepted; 0 unused explanations |
| Profile ledger implementation in built source | `transaction_ledger.py`; SHA-256 `89ade1cae60d6ebcfae55348580a80c2da045057d9163f6ac36aed6fec9eee80` |
| Independent profile review | **UNSATISFIED — cycle 4's `READY` verdict applies only to the failed historical Expose/image tuple. The loader and pre-handoff evidence-channel changes require a rebuilt image, rebound source/image/runbook identities, and a new independent review. Historical transcript: [`reviews/cycle-4.md`](./reviews/cycle-4.md)** |

The image digest binds every compiled-in runtime byte, including the rebuilt
loader that reads the embedded 54-byte, three-entry load list. The attended
preflight also requires the separate build evidence to re-attest every
declared runtime path and leaf hash; it may not infer leaf identity from
filenames or rebuild from the current working tree. The detailed build record is
[`docs/nothing-rung1-noncredit-image-build-record.md`](../../../docs/nothing-rung1-noncredit-image-build-record.md).

## Repository-verifiable facts and review limits

Two properties of the frozen source are directly reviewable in this
repository. At the frozen Expose commit named above,
`cmd_load_focaltech_touch_chain` opens and fully parses the embedded touch
load-list before insertion; it no longer uses the rejected compiled-in
six-entry order. The noncredit assembler also compares the parsed compiled
allowlist, runtime load-list, and staged touch-module set for exact equality,
and `run-nothing-rung1-unattended-build.sh` invokes that assembler in its real
assembly stage. These are source and pipeline-wiring facts, not claims that an
off-repository artifact contains the reviewed bytes.

The frozen review record has two disclosed, non-blocking limits. First, the
built `.boot.img` bytes and structural-comparison report are stored
off-repository. A repository-only reviewer therefore cannot confirm that the
pinned image SHA-256 was produced by exactly the reviewed source, or inspect
the report's bound result directly from this checkout. Second,
`scripts/test-n-silver-rung1-profile-pins.sh` is not wired into a CI aggregator;
the repository has no such aggregator for its device-lane `test-*.sh` scripts,
so this check is invoked manually. Cycle 4 ran the pin test directly and it
passed. Neither limit is a claim that the attended transaction has run, and
neither relaxes its live preflight or evidence gates.

## Rejected tuples and review disposition

The prior source commit
`c9266e908f32c43b488de58f5671c3736fb6e575` and image SHA-256
`264e12b03fba51297b658ae52ace37b7a75b7f9583269600aab4250e4d1dfa5f`
are **void**. They are retained here only as the identity of a rejected image;
they are not admissible substitutes for the corrected tuple.

The first independent review returned **`NOT READY`**. Its blocking finding was
that the image embedded a 103-byte, six-entry
`/expose-focaltech-touch-modules.load` with SHA-256
`970d893a3b80c8321c15f3320cd798b07429ef7dd1e04a436e8df14366676b9d`,
but `/expose-extra-modules/` staged only three of those named files. The other
three were already present in the recovered D3 load list at positions 170, 147,
and 14. Init would therefore look for unstaged files and was guaranteed to fail
at the touch stage.

Commit `15ed5e7f280612baba22273bf2c6328003c364f6` and image SHA-256
`cabf3caf16ccd958c7e5358109ff140d5077b77c5579152637ff897abeb856f5`
form the second **void** tuple. That commit removed the three redundant rows
from the embedded file and corrected a payload comment, and the image and
structural comparison were rebuilt. The source change was cosmetic: the
compiled
`cmd_load_focaltech_touch_chain` still contained the original six-entry array
and never read the file. The second independent review therefore also returned
**`NOT READY`**. The second rejected image's in-image list is 54 bytes and has SHA-256
`090457d4cb5b411ed5b266250dba7e010fb023cbe239b215308d10744c846af5`,
and names exactly the three modules staged under `/expose-extra-modules/`, but
the loader attempts `panel_event_notifier.ko`, `hapticdrv.ko`, and `bootinfo.ko`
as well. Those files are absent from that directory because the recovered D3
list already loads them at positions 170, 147, and 14.

The third tuple implements the source remediation. Its image stages exactly
`touchpanel_event_notify.ko`, `spi-msm-geni.ko`, and `ft3683g.ko`, plus the SGM
helper `expose_sgm_force_regulators.ko`. The embedded touch load list is 54
bytes and three entries, and the rebuilt loader reads that file to drive the
fully preparsed runtime order rather than using a compiled-in order. Assembly
verifies that the compiled allowlist, runtime list, and staged touch modules
agree exactly, and the ledger refuses closure without at least one regular
evidence file.

The third independent review returned **`NOT READY`** because the attended
runbook still pinned the first void tuple's Expose commit and image SHA-256.
That mismatch was fail-closed but made the procedure unusable and repeated the
same artifact/prose drift shape at the operator layer. The runbook was repaired
to bind the third tuple, and the profile/runbook/build-record equality check was
added before cycle 4. This finding remains part of the frozen record.

## Independent review record

All four transcripts are retained in-repository; the three rejected findings
remain evidence for why the final tuple and its operator path are frozen
together:

| Cycle | Verdict | Tuple or binding examined | Transcript |
| --- | --- | --- | --- |
| 1 | **`NOT READY`** | Expose `c9266e908f32c43b488de58f5671c3736fb6e575`; image SHA-256 `264e12b03fba51297b658ae52ace37b7a75b7f9583269600aab4250e4d1dfa5f`; staged-file/load-list mismatch | [`reviews/cycle-1.md`](./reviews/cycle-1.md) |
| 2 | **`NOT READY`** | Expose `15ed5e7f280612baba22273bf2c6328003c364f6`; image SHA-256 `cabf3caf16ccd958c7e5358109ff140d5077b77c5579152637ff897abeb856f5`; compiled loader ignored the corrected list | [`reviews/cycle-2.md`](./reviews/cycle-2.md) |
| 3 | **`NOT READY`** | Third tuple, but the attended runbook still bound cycle 1's void identities | [`reviews/cycle-3.md`](./reviews/cycle-3.md) |
| 4 | **`READY`** | Expose `76229b88365e80fa2e134c667df377c4638d9fcf`; image SHA-256 `5b754197b4d1b8872c7f5d035513939d61294d17c7b57fab89475105e0a4fca3` | [`reviews/cycle-4.md`](./reviews/cycle-4.md) |

Cycle 4's unqualified verdict satisfies only the independent-profile-review
freeze gate for that exact tuple and the reviewed operator contract. Its two
disclosed residuals are recorded in §Repository-verifiable facts and review
limits and are not papered over here.

## Operative contract

- Authority: LLP 0151 §Routine successor transaction binding and active LLP
  0157 rung 1 plus §Owner decisions. LLP 0150 is historical input only and
  supplies no phone authority, hours, or execution slot.
- Attended host: the local macOS operator host used by the runbook's CDC ACM
  capture. N-SILVER must be physically connected there for this transaction;
  the profile does not operate it remotely or treat the Linux build machine as
  the simultaneous USB host.
- Lane: N-SILVER serial `00339362A000940`; installed build `2601281407`; slot
  `_a`. All three must be observed again before boot.
- Payload in the frozen-candidate build:
  `src/phase0/nothing-builtin-init/payload/expose-rung1-n-silver-exact-touch-target.rc`
  at the frozen Expose commit named above.
- Touch staging/load-order input in the frozen-candidate build:
  `src/phase0/nothing-builtin-init/modules/expose-focaltech-touch-modules.load`
  at that same commit.
- SGM staging input:
  `src/phase0/nothing-builtin-init/modules/expose-sgm-force-modules.load` at
  that same commit.
- Claim ceiling: attended, assembled developer integration on N-SILVER;
  `llp_0147_developer_pixel_proof=false`, `llp_0151_credit=false`, no N-CLEAR
  credit, no LLP 0137 item-12 qualification, and no proof of the stock SGM
  sequence.
- Module rule: the `2603231635` archive may be attempted against installed
  build `2601281407` because D3 loaded that archive against that build, but
  every insertion uses `finit_module(..., flags=0)`. A vermagic, signature,
  or symbol-version refusal terminates the run.
- Input rule: `/sys/class/input/event*/device/name` must have exactly one
  `fts_ts` match. Zero and multiple matches are distinct terminal failures.
- Interaction rule: no touch before `touch=waiting`; then exactly one bare
  finger tap near the center of `INCREMENT`. No repeat tap and no synthetic
  event.
- Evidence rule: success needs agreement among the owner's visual observation,
  the Exact/input/DRM telemetry, and the complete profile-specific ACM and
  terminal ledger evidence.

The Exact identity above is the only admissible Exact source. The ambient
sibling Exact checkout at `1598d4af18693eba4ceba7a822819f3a69a22a74` does
not export the frozen session API and is not a substitute.

## LLP 0151 five-requirement audit

### 1. Historical closed transaction — satisfied

The closed bounded Plan is recorded only to prove that standing authority does
not reopen or extend it:

| Historical input | Bound record |
| --- | --- |
| Closed Plan | LLP 0150 accepted status-only blob `1e593d9a8d0f5528f5de3812a3f8fe84457a1609`; SHA-256 `fc7a0d97b9639f01f1d7d8e517d672c9508bbd4c9699e8a2e722def525e21670` |
| Acceptance record | `llp/acceptance-records/2026-07-26-llp-0150-acceptance.md`; Git blob `ebec101d4e51e39921827dba6760719ebb4b3724`; SHA-256 `e1e8b831ccac170eee20c4a5aa90b251a9626244b9cbbf43978f190ea8017195` |
| Terminal outcome | Outcome 2, `Reproducible blocker`, at the offline `presenter-install` boundary |
| Consumed slot | LLP 0150's sole execution slot; consumed at 2.94 additive person-hours; unused 3.06 hours extinguished |
| Ledger | `docs/exact-native-host-gate.md` §LLP 0150 append-only person-hour ledger and §terminal disposition |
| Terminal packet | `docs/exact-developer-pixel-runs/20260727T000021Z-ubuntu-24.04/`; `SHA256SUMS` SHA-256 `a8068a14ac311da4c06d12ca15513f6e194a7856d5408861cfe3fe06d7783e0c` |

None of those roots, units, nonces, evidence, hours, or the consumed slot is
reused. The N-SILVER D3 display run is technical precedent and a golden-image
input, not a claimed accepted-Plan slot or a substitute acceptance record.

### 2. Decision, profile, and source actually run — failed tuple recorded; rebinding pending

LLP 0151, the named profile, Exact commit `fc8775a…`, the two rejected
Expose/image tuples, and the third frozen-candidate tuple are recorded above.
Cycle 4 returned unqualified **`READY`** for the exact third tuple and bound the
then-current profile, source identities, runbook, ledger, and claim ceiling. The
candidate report contains exactly the same 13 unexplained difference IDs the
owner reviewed and accepted; none was added, removed, or changed. This freezes
the historical source and image identities. The image was run on 2026-08-06:
`fastboot boot` returned success, then the unit returned to the bootloader in
about 15 seconds with no ACM node and no owner tap. The exact pre-handoff reason
was not recoverable because both existing sinks were inaccessible to the
operator. The successor may not run until its new source and image identities
replace these pins everywhere and receive a fresh independent review.

### 3. Inherited re-attestation — contract satisfied; live gate pending

The attended procedure re-attests, immediately before the run:

- the exact lane, serial, product, installed build, active slot, bootloader
  mode, and unlocked state;
- the source, Exact, image, build-evidence, noncredit marker, module archive,
  module-list, compiler/kernel/certificate, comparison, and runtime leaf
  identities;
- temporary-boot-only operation, serial pinning, ACM-before-boot capture,
  the bounded return timeout, DRM/panel-before-touch ordering, flags-zero
  module insertion, unique `fts_ts` resolution, and the no-tap abort rules;
- the three-way evidence requirement and every noncredit claim ceiling.

These are complete profile obligations, not facts claimed about a run that has
not happened. Any failed re-attestation aborts before `fastboot boot` or before
the owner taps, as applicable.

### 4. Fresh identities — contract satisfied; live creation pending

Every run uses one new transaction ID:

```text
n-silver-rung1-exact-touch-v1-<YYYYMMDDTHHMMSSZ>-<16-lower-hex>
```

`transaction_ledger.py prepare` exclusively creates the fresh run root, ACM
evidence root, nonce, boot label, ACM label, and `ledger.v1.jsonl`; any
pre-existing root fails closed. The D3 `acm-163` root and all LLP 0150 roots,
units, names, evidence, and ledgers are read-only historical inputs. This
profile starts no systemd/transient service unit, so there is no unit name to
reuse; introducing one is outside this reviewed contract and requires a new
profile review.

### 5. Profile-only closure — contract satisfied; terminal record pending

The corrected `transaction_ledger.py close` can close exactly one fresh
transaction as
`passed`, `failed`, or `aborted`. It hashes the complete regular evidence set,
requires that set to contain at least one file, rejects symlinks and second
closure, and appends one fsynced terminal record.
It closes only the named transaction/profile. It cannot close or change the
lifecycle status of LLP 0151 or LLP 0157.

## Reopened freeze gate

Cycle 4 and the `5b754197…` image remain historical review/execution evidence,
but they no longer satisfy the freeze gate. The gate is **UNSATISFIED** until a
new image containing the multi-pass loader and shim-owned pre-handoff ACM
channel is built and structurally compared; the profile, runbook, and build
record are rebound to that source/image tuple; and a new independent review
returns unqualified `READY`. No further attended run is authorized by the old
freeze.

## Owner handoff at the phone

The attended session must follow
[`docs/nothing-rung1-n-silver-attended-run.md`](../../../docs/nothing-rung1-n-silver-attended-run.md),
especially [§What the owner does](../../../docs/nothing-rung1-n-silver-attended-run.md#what-the-owner-does),
[§Success](../../../docs/nothing-rung1-n-silver-attended-run.md#success),
[§Failure discriminator](../../../docs/nothing-rung1-n-silver-attended-run.md#failure-discriminator),
and [§Abort conditions](../../../docs/nothing-rung1-n-silver-attended-run.md#abort-conditions).

At the phone, the owner does only this:

1. connect N-SILVER to the local macOS operator host, put it in bootloader
   fastboot, and leave it connected;
2. watch without touching while the image starts and `Count: 0` stabilizes;
3. after the operator reads the live `touch=waiting` marker, tap the center of
   `INCREMENT` once with a bare finger; and
4. say whether the display visibly changed to `Count: 1`.

`Count: 1` is a pass only when the owner observation, real-touch telemetry,
second DRM commit/out-fence, payload completion, bootloader return, and closed
ledger all agree. `Count: 0` alone is a failed diagnostic whose exact meaning
comes from the runbook's last trustworthy telemetry row. A dark/unstable panel,
missing `touch=waiting`, stopped ACM capture, or prerequisite failure means do
not tap. A tap before `touch=waiting` makes the transaction invalid. No outcome
authorizes an improvised retry, flash, forced load, guessed event node,
synthetic panel event, or N-CLEAR credit claim.

<!-- @ref LLP 0151#routine-successor-transaction-binding — Candidate stays fail-closed until exact machine review, then uses fresh live bindings and profile-only closure. -->
<!-- @ref LLP 0157#owner-decisions — First rung-1 touch run is N-SILVER and tap-only. -->
