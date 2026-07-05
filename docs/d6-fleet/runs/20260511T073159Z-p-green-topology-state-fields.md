# P-GREEN Topology State Fields

Time: 2026-05-11T07:31:59Z
Lane: P-GREEN
Mode: read-only tooling/handoff update; no capture, phone command, flash,
reboot, or cable move.

## Summary

Added explicit topology-state fields to the P-GREEN Cynthion readiness output
and generated handoff packets:

```text
diagnostic_a_preflight_scope=software_only
diagnostic_a_physical_topology_confirmed=no
diagnostic_b_preflight_scope=software_only
diagnostic_b_physical_topology_confirmed=no
```

The handoff generator now surfaces those as:

```text
preflight_scope=software_only
physical_topology_confirmed=no
```

This makes the generated operator packets match the run-card warning that
`diagnostic_*_preflight_ready=yes` is not physical bench confirmation.

## Evidence

- Readiness status:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-readiness/p-green-cynthion-readiness-20260511T073143Z.txt`
- Diagnostic A packet:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T073152Z-diagnostic-A/operator-handoff.md`
- Diagnostic B packet:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T073159Z-diagnostic-B/operator-handoff.md`

Validation:

```text
bash -n scripts/check-p-green-cynthion-readiness.sh scripts/print-p-green-cynthion-operator-handoff.sh
PASS p-green-cynthion-wrapper-guards
git diff --check
```

## Current Blocker

P-GREEN remains waiting for operator confirmation of the Diagnostic A
pre-capture topology:

```text
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET C -> Linux build-machine
Cynthion TARGET A -> empty
P-GREEN           -> direct Linux build-machine USB / ADB
```
