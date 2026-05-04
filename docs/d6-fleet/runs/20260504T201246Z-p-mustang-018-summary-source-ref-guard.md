# P-MUSTANG 018 Summary Source-Ref Guard

**Date:** 2026-05-04T20:12:46Z  
**Lane:** P-MUSTANG / Porcelain `58160DLCQ001ZL`  
**Attention class:** Unattended / no-device  
**Author:** Codex P-MUSTANG

## Summary

Porcelain remains blocked from D6 by the attended 018 run and the broader D6
manifest gaps, but the no-device status path had a stale-artifact blind spot:
the selected 018 dry-run summary could be older than the checker source ref
while `lane_status` still advanced toward attended claims.

The P-MUSTANG status checker now fails closed when the selected 018 summary has
no `source_ref` or a `source_ref` that does not match
`mustang_018_source_ref`. It emits:

- `mustang_018_summary_source_ref_matches=yes|no|missing`
- `018_summary_source_ref_missing`
- `018_summary_source_ref_mismatch`

Those gaps set `mustang_018_attended_preflight_status=BLOCKED_018_GATES`, and
the final lane classifier now preserves that as
`lane_status=BLOCKED_P_MUSTANG_018_GATES` instead of reporting readiness for
claims. The blocker summarizer also labels this as a source-ref blocker under
`source_ref_blockers=018_summary_source_ref`.

Follow-up: the final lane classifier also distinguishes claims/locks that are
held by another lane from merely missing P-MUSTANG claims. If the preflight gaps
name another `N-*` or `P-*` holder, Porcelain reports
`lane_status=BLOCKED_P_MUSTANG_018_OTHER_LANE_CLAIMS_OR_LOCKS` and
`next_p_mustang_action=wait_for_other_lane_claims_release_then_claim_p_mustang_018`.
This avoids telling the Porcelain lane to claim over an active Green/Lavender/
Nothing lane.

Follow-up: the local attended launcher dry-run wrapper now copies the remote
018 `source_ref` and `source_ref_status` into its `remote_*` fields. Without
those fields, a newer local wrapper could be selected over the raw dry-run
summary and then fail the guard as `018_summary_source_ref_missing`, even
though the remote dry-run itself was source-ref current. The fixture
`local_wrapper_dryrun_remote` covers that selection path.

Follow-up: summary selection now prefers a source-ref-current raw or local
wrapper summary over a newer stale summary. This keeps a stale launcher wrapper
from masking a current raw dry-run, while still failing closed when neither
summary matches the current checkout. The fixture
`raw_current_over_stale_wrapper` covers that fallback.

Follow-up: P-MUSTANG status now reports the latest Green 018 summary's
`mtime`, `age_seconds`, `stale`, and `stale_threshold_seconds`. This is passive
read-only visibility for the Green 018 lane: it lets Porcelain distinguish
"new unreviewed Green 018 signal" from "old running/stale Green 018 artifact"
without touching Green, board rows, locks, or phones.

## Live No-Device Check

Command:

```sh
scripts/check-p-mustang-lane-status.sh --status-file /tmp/p-mustang-status-source-ref-guard.txt
```

Result after the guard:

```text
mustang_018_summary_source_ref=missing
mustang_018_source_ref=f7c705ca270e94164f138cc00fc3c3a7d8f6cf49
mustang_018_summary_source_ref_matches=missing
mustang_018_attended_preflight_status=BLOCKED_018_GATES
mustang_018_attended_preflight_gaps=018_summary_source_ref_missing,...
next_p_mustang_action=refresh_p_mustang_018_dry_run_or_status_source_ref
lane_status=BLOCKED_P_MUSTANG_018_GATES
```

This was a host-only status check. No `adb`, `fastboot`, cable-dependent probe,
board edit, lock write, phone reboot, or `say` command was run.

## Verification

```text
bash -n scripts/check-p-mustang-lane-status.sh scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/test-p-mustang-018-blocker-summary.sh
scripts/test-p-mustang-018-attended-preflight.sh
scripts/test-p-mustang-018-blocker-summary.sh
for t in $(rg --files scripts | rg '^scripts/test-p-mustang-.*\.sh$' | sort); do "$t" || exit $?; done
```

All passed.
