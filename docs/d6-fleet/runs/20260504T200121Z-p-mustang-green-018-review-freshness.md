# P-MUSTANG Green 018 Review Freshness Surface

Date: 2026-05-04T20:01:21Z
Lane: P-MUSTANG / Porcelain
Scope: no-device status logic

## Summary

P-MUSTANG status already falls back from `p-green-module-bind-audit-018-runs/latest`
to the newest reviewed Green 018 packet when `latest` has no `review.txt`.
That preserved useful cross-lane evidence, but it also hid whether the reviewed
packet was current for the latest Green 018 artifact.

After the Google CPM refresh, Green's latest 018 summaries use the corrected
artifact hashes, while the reviewed `20260504T191646Z` packet was produced by
the older pre-`google_cpm` image. The old review is still useful historical
evidence, but it should not be mistaken for a current review of the corrected
018 artifact.

## Change

`scripts/check-p-mustang-lane-status.sh` now writes freshness fields for Green
018 review selection:

```text
green_module_bind_audit_018_latest_summary=...
green_module_bind_audit_018_latest_result=...
green_module_bind_audit_018_latest_review_present=yes|no
green_module_bind_audit_018_latest_probe_init_boot_expected_sha256=...
green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256=...
green_module_bind_audit_018_review_current=yes|no
green_module_bind_audit_018_review_freshness_result=...
```

When status has to use a reviewed fallback because `latest` is newer and
unreviewed, the review is marked:

```text
green_module_bind_audit_018_review_current=no
green_module_bind_audit_018_review_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY
```

This keeps Porcelain from over-trusting stale Green evidence while still
showing what the older reviewed run taught us. It does not authorize any phone
run.

## Verification

```text
bash -n scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh
scripts/test-p-mustang-018-attended-preflight.sh
scripts/test-p-mustang-status-d6-manifest.sh
for t in $(rg --files scripts | rg '^scripts/test-p-mustang-.*\.sh$' | sort); do "$t" || exit $?; done
```

The attended-preflight fixture now covers the exact stale-fallback shape:
latest Green 018 has corrected artifact hashes and no review; the selected
reviewed fallback is marked not current.
