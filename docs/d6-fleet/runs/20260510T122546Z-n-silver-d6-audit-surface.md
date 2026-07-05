# 20260510T122546Z N-SILVER D6 Audit Surface

Lane: `N-SILVER`
Attention: host-only / completion audit
Status: Audit tooling added; current result is `FAIL_D6_INCOMPLETE`

## Context

The active objective is to use Cynthion to get N-SILVER to D6. The current
transport state is still blocked: phone serial `00339362A000940` is absent
from build-machine ADB and fastboot, while the N-SILVER Cynthion analyzer is
present and selected dry-runs are guarded.

Because a Cynthion-ready transport state is not a D6 result, this adds an
explicit N-SILVER D6 audit surface.

## Files Added

- `scripts/audit-n-silver-d6-completion.sh`
- `docs/d6-fleet/templates/n-silver-d6-claimed-run.manifest.template`

The audit wrapper reuses the existing Nothing D6 completion auditor with:

```text
EXPECTED_LANE=N-SILVER
EXPECTED_SERIAL=00339362A000940
EXPECTED_PRODUCT=FroggerPro
```

The manifest template leaves every unproven D6 gate set to `no`.

## Local Audit

Command:

```text
scripts/audit-n-silver-d6-completion.sh --manifest docs/d6-fleet/templates/n-silver-d6-claimed-run.manifest.template
```

Result:

```text
pass_count=4
gap_count=25
audit_result=FAIL_D6_INCOMPLETE
```

The passing gates are only the manifest identity fields: manifest present,
lane, serial, and product. The actual D6 gates are gaps:

- Expose kernel active
- Expose PID 1
- no stock init
- host-repeatable boot
- built-in display text
- physical keyboard shell input and echo
- rootfs write/readback
- reboot persistence
- power-cycle persistence
- image/source/partition/recovery documentation
- non-operator reproduction
- evidence/control transition
- reviewed D6 rootfs bundle

## Build-Machine Audit

The build-machine checkout did not yet have the shared Nothing D6 audit helper
scripts, so the host-only dependencies were copied there before the remote
audit:

- `scripts/audit-n-pink-d6-completion.sh`
- `scripts/review-nothing-d6-metadata-rootfs-bundle.sh`
- `scripts/audit-n-silver-d6-completion.sh`
- `docs/d6-fleet/templates/n-silver-d6-claimed-run.manifest.template`

Remote audit output:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-status/n-silver-d6-audit-20260510T122546Z.txt
```

Remote result:

```text
pass_count=4
gap_count=25
audit_result=FAIL_D6_INCOMPLETE
```

## Interpretation

N-SILVER is not D6. The Cynthion work only improved selected analyzer control,
status visibility, and the ability to notice a transport change. It does not
cover D6's required display, keyboard echo, rootfs persistence, recovery, or
reproduction gates.

The next action is unchanged: recover or cable-check Silver until
`00339362A000940` is visible on build-machine ADB or fastboot, then run only a
serial-pinned passive inventory.
