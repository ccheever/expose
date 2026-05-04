# 20260504T152542Z P-MUSTANG Claim Plan Source Ref

Lane: `P-MUSTANG`
Attention: unattended / no-device handoff hygiene
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Objective

Make the next attended `018` claim/lock handoff identify the source revision
that the board rows and filesystem lock owner files are tied to. The attended
launcher already blocks stale local/remote checkouts before execution; this
change makes the dry-run claim plan itself carry the same source identity for
review and wake-up handoff.

## Change

`scripts/print-p-mustang-018-claim-plan.sh` now emits:

```text
local_repo=/Users/ccheever/projects/expose
source_ref=<local git HEAD>
source_ref_status=local_git_head
```

and each generated lock owner body includes:

```text
source_ref=<local git HEAD>
```

For fixture stability, `P_MUSTANG_CLAIM_PLAN_SOURCE_REF` can override the git
HEAD value in tests.

## Verification

```text
bash -n scripts/print-p-mustang-018-claim-plan.sh scripts/test-p-mustang-018-claim-plan.sh
./scripts/test-p-mustang-018-claim-plan.sh
PASS p-mustang-018-claim-plan
./scripts/print-p-mustang-018-claim-plan.sh --since 2026-05-04T16:00:00Z --minutes 45 | sed -n '1,38p'
```

The smoke output showed `source_ref_status=local_git_head` and the current
P-MUSTANG source ref while remaining `plan_result=DRY_RUN_PRINT_ONLY`,
`phone_run_authorized=no`, `mutates_board=no`, `mutates_locks=no`, and
`touches_phone=no`.
