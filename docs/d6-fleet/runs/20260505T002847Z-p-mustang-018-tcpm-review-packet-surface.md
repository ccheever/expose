# 20260505T002847Z P-MUSTANG 018 TCPM Review Packet Surface

Lane: `P-MUSTANG`
Attention: unattended
Status: source-only hardening, phone still blocked
Classification: attended 018 review-packet field propagation

## Purpose

P-MUSTANG remains blocked for physical progress until the operator is present
and the board/lock state authorizes the attended 018 module/bind audit. The
last useful no-device result classified the TCPM/TCPC evidence that should
guide that attended audit: `tcpm_debug_mux_host`, `tcpm_debug_pd_traffic`,
`tcpm_debug_usb_comm_false`, `tcpm_debug_usb_comm_true`,
`tcpc_regmap_present`, and `tcpc_regmap_range_0_95`.

This change keeps those fields visible in the future attended packet instead
of leaving them buried in the reviewer output. That makes the next attended
window easier to audit without adding any phone action.

## Changes

- `scripts/run-p-mustang-module-bind-audit-018-attended-local.sh` preserves the
  TCPM/TCPC classifier fields from the remote review packet.
- `scripts/check-p-mustang-lane-status.sh` exposes the same fields in the
  Porcelain lane status.
- `scripts/summarize-p-mustang-018-blocker.sh` includes the fields in the
  blocker summary.
- The blocker-summary and attended-preflight tests now assert the TCPM/TCPC
  fields survive the wrapper, status, and summary path.

## Verification

```text
for f in scripts/run-p-mustang-module-bind-audit-018-attended-local.sh scripts/check-p-mustang-lane-status.sh scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-blocker-summary.sh scripts/test-p-mustang-018-attended-preflight.sh; do bash -n "$f" || exit $?; done
scripts/test-p-mustang-018-blocker-summary.sh
scripts/test-p-mustang-018-attended-preflight.sh
for t in $(rg --files scripts | rg '^scripts/test-p-mustang-.*\.sh$' | sort); do "$t" || exit $?; done
git diff --check -- scripts/run-p-mustang-module-bind-audit-018-attended-local.sh scripts/check-p-mustang-lane-status.sh scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-blocker-summary.sh scripts/test-p-mustang-018-attended-preflight.sh
```

No phone, ADB, fastboot, board claim, or lock mutation was used.

## Result

P-MUSTANG still cannot advance D6 physically while the operator is away and
the shared claims/locks are held elsewhere. The next Porcelain physical action
remains the board-authorized attended 018 module/bind audit, but the packet now
surfaces the TCPM/TCPC discriminator fields needed to interpret that run.
