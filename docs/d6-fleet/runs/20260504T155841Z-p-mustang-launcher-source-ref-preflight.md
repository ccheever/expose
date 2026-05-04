# 20260504T155841Z P-MUSTANG Launcher Source-Ref Preflight Surface

Lane: `P-MUSTANG`
Attention: unattended / no-device launcher hygiene
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Objective

Carry the source-ref blocker fields from the remote no-device preflight into
the Mac attended launcher summary. The blocker summarizer can now distinguish
stale lock source refs, but the launcher previously copied only generic
operator, gate, board, and lock blocker fields.

## Change

`scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute` now
copies these fields after its remote no-device preflight:

```text
execute_preflight_summary_source_ref=...
execute_preflight_source_ref=...
execute_preflight_source_ref_status=...
execute_preflight_source_ref_blocker=...
execute_preflight_source_ref_blockers=...
```

## Verification

```text
bash -n scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
git diff --check -- scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute --hook-timeout 1 --allow-local-launcher-dirty
```

The launcher exited before the remote runner, phone path, or `say` prompt:

```text
local_summary=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20260504T155841Z/summary.txt
execute_preflight_attended_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
execute_preflight_gap_count=17
execute_preflight_summary_result=BLOCKED
execute_preflight_summary_source_ref=953fcaa9a49db514c65f2daace57758e3a0a3e27
execute_preflight_source_ref=0376a36cd5da7cfa10980f001913859a35f2506e
execute_preflight_source_ref_status=local_git_head
execute_preflight_source_ref_blocker=no
execute_preflight_source_ref_blockers=none
result=BLOCKED_REMOTE_ATTENDED_PREFLIGHT
```

The source refs reflect the current pre-commit checkout at verification time:
the selected dry-run summary was older, while the remote status checker
correctly used the current build-machine checkout as the expected claim/lock
source ref.
