# Ubuntu Exact R4 selection recovery v1

This directory contains the local, commit-bound implementation candidate for
the named LLP 0151 execution profile
`ubuntu-exact-r4-selection-recovery-v1`.

The profile has one narrow purpose: after a separately reviewed successor
copied-admindir descriptor probe succeeds, rehearse the exact inverse selection
write against that copied dpkg database, observe the quarantined live host,
perform at most one live
`/usr/bin/dpkg --no-triggers --set-selections`, and prove the repaired state
while leaving both quarantine controls in place.

The earlier v1 copied-state probe is consumed and failed before its APT phase
because two copied UID-42 directories had mode `0700`. It is historical
failure evidence only. This candidate is deliberately hard-disabled in its
local executor, inline bootstrap, and remote launcher until the successor
probe's reviewed profile identifier, fresh copied-admindir root, and terminal
evidence identities replace the explicit placeholders. It cannot credit or
consume the v1 probe root.

## Claim boundary

The profile may:

- create fresh profile-specific source, journal, log, and evidence objects;
- execute the frozen fixture against a second temporary copy of the probe's
  already-copied dpkg admindir;
- run the frozen controller in `preflight`, `repair`, and a second `preflight`
  mode;
- perform the controller's one write-sealed-memfd inverse selection write; and
- make read-only package-state, lock, process, service, and evidence
  observations.

The successful admitted transaction path cannot:

- run controller `finalize`;
- unlink, replace, or create `/usr/sbin/policy-rc.d`;
- start, stop, enable, disable, mask, or unmask a service;
- run APT, remove, purge, configure, unpack, or trigger a package;
- run a presenter or claim V5 restoration or pixel evidence; or
- invoke `adb`, `fastboot`, a phone, or any other device interface.

On a failure path, the frozen controller may only reassert the existing
deny-direction quarantine: it can stop one of the already-quarantined package
units if that unit escaped, and it can recreate the exact deny policy if that
policy disappeared during an admitted repair entry. It never restores service
availability. The successful transaction path performs neither operation.

Success means only that the 159 admitted selection records moved from the
reviewed dirty `ri` state to the reviewed repaired `ii` state and that the
original quarantine policy inode and five stopped package-manager units remain
exact. It does not restore the V5 filesystem closure; all 159 presenter
packages remain installed.

## Frozen implementation inputs

The following files are copied byte-for-byte from the retained frozen-source
artifacts under `/Users/ccheever/expose-build`:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `llp0151-r4-selection-recovery.py` | 223,478 | `6963ec6d52fea023035aeb5233a110bd09cbff3ebaf62cd3a04211a208d79f1d` |
| `llp0151-r4-selection-recovery-fixture.py` | 181,121 | `8adf37a67e3e68f606aabb2ebcae277ccb232ac63e3f25329dd0e67e7310e072` |

These are a new frozen tuple. The controller and fixture now use bounded
native/interpreter/shell classification, including shell option arguments,
long options, clusters, and an explicit `--` boundary. The profile also
requires exact integer types for monotonic receipts and other numeric
authorities. Reviews of `542d0d…` / `20681e…`, `9328c1…` / `a5525e…`, or the
superseded `f13bc8…` complete tuple do not transfer to these bytes. The
executor requires the new committed bytes to match these identities, and the
complete profile requires fresh independent review.

## Components

- `executor.py` is the local no-retry SSH orchestrator. It reads every
  transferred byte from the asserted source commit, creates a durable local
  journal before remote mutation, uses an inline hash-attested bootstrap, and
  never retries an ambiguous command.
- `remote_bootstrap.py` is executed from its committed bytes before any remote
  profile file exists. It provides observation-only host preflight, fresh-root
  creation, and bounded O_EXCL same-byte receipt of the fixed artifact set.
- `remote_launcher.py` validates and freezes independent rehearsal/live source
  copies, runs the four exact transient-unit phases, durably arms the one
  repair, and never performs cleanup or finalization.
- `terminal_validator.py` consumes sealed controller evidence and re-attests
  the terminal live quarantine.
- `test_profile.py` contains local/static and adversarial fixtures. It never
  opens a network connection or invokes a remote host.

The launcher returns the complete terminal-validator record, not only a
status. The local executor recomputes that record's digest, validates its
exact nested repair/postflight/live shapes and roots, joins the repair
manifest and live admin identity, and joins the exact launcher/validator
transfer identities to the ordered cumulative receipts. This keeps the
committed, hash-attested remote code as the exhaustive filesystem-evidence
consumer while preventing a placeholder or incomplete summary from reaching
the local `COMPLETE` boundary.

## Source-commit and review boundary

`execute` accepts only a 40-hex source commit that is simultaneously local
`HEAD` and the local `origin/main` ref. It requires every profile path to be
identical to that commit while permitting unrelated dirty files elsewhere in
the worktree. The source commit, artifact manifest, bootstrap identity,
transport identity, transaction identifier, and every command attempt are
recorded in monotonic local and remote journals.

This directory is an implementation candidate until its complete committed
tuple and command/evidence contract receive fresh independent reviews. Exact
digests are machine provenance under LLP 0151; they do not require owner
approval. It is also blocked on the successor copied-admindir probe contract.
No file here currently authorizes execution, finalization, or a device
operation.

<!-- @ref LLP 0151#routine-successor-transaction-binding — Fresh profile, commit, roots, and ledger. -->
<!-- @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Repair the admitted R4 failure without widening it. -->
<!-- @ref LLP 0151#human-stop-boundary — Final policy unlink and device work are excluded. -->
