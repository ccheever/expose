# 20260510T131918Z N-SILVER Passive Transport Window

Lane: `N-SILVER`
Attention: unattended / passive Cynthion analyzer capture
Status: Zero target packets; transport still absent after capture

## Context

N-SILVER remained absent from build-machine ADB and fastboot while the selected
N-SILVER Cynthion analyzer was present and guarded dry-runs passed. I ran one
bounded analyzer capture to see whether the target side produced any USB traffic
during a short cable-check window.

## Command Shape

The capture used the selected N-SILVER analyzer serial and preserved target
power:

```text
/home/ccheever/expose-build/tools/cynthion-venv/bin/python scripts/cynthion-analyzer-headless-capture.py capture --serial 2a3a4adf30c460de --speed auto --duration 45 --power preserve --output /home/ccheever/expose-build/cynthion/20260510T131918Z-n-silver-passive-transport-window/n-silver-passive-transport-window.pcap --execute
```

This was an analyzer-only capture. It did not run ADB shell, reboot, flash,
`fastboot boot`, switch bitstreams, start Packetry, or change Cynthion target
power.

## Result

Capture output:

```text
selected analyzer bus=7 address=17 serial=2a3a4adf30c460de hardware=r1.4 protocol=1.1
supported_speeds=auto,low,full,high
capture starting speed=auto duration_s=45.000 output=/home/ccheever/expose-build/cynthion/20260510T131918Z-n-silver-passive-transport-window/n-silver-passive-transport-window.pcap
capture stopped packets=0 pcap=/home/ccheever/expose-build/cynthion/20260510T131918Z-n-silver-passive-transport-window/n-silver-passive-transport-window.pcap
first_events:
  0ns Capture started at High Speed (480 Mbps)
event_counts:
  1 Capture started at High Speed (480 Mbps)
```

The pcap is header-only:

```text
24 /home/ccheever/expose-build/cynthion/20260510T131918Z-n-silver-passive-transport-window/n-silver-passive-transport-window.pcap
```

## Post-Capture Status

Fresh status at `2026-05-10T13:20:18Z`:

```text
silver_adb_state=absent
silver_fastboot_present=no
cynthion_present=yes
cynthion_dry_run_guarded=yes
lane_status=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
d6_audit_result=FAIL_D6_INCOMPLETE
```

## Interpretation

This reinforces the current blocker: the selected analyzer can start and stop,
but it is seeing no target-side traffic because N-SILVER is still missing from
host transport. The next meaningful action remains cable-check or physical
recovery until serial `00339362A000940` appears, followed only by the
serial-pinned passive inventory wrapper.
