# N-CLEAR rung 17b: native T-Mobile IMS registration (no Android); Stage-1 dial blocked by IMS re-registration throttle

**Date:** 2026-08-23
**Device:** N-CLEAR (`00339362A001843`, Nothing Phone (4a) Pro, dual-SIM: T-Mobile
310260 in slot 0 / QMI subscription 1, Verizon 311480 in slot 1 / QMI
subscription 2), Minisforum USB `3-1`.
**Source:** Builder-2 (`expo-build-1000`) `~/expose-build/nclear-source-ims-dcm-call-181`,
new branch **`ims-dcm-call-tmobile-195`**, HEAD `d2e73826` (5 commits off
`ims-dcm-call-181` @ `a03d6f05`).
**Images:** 195-199, `bootimg-nclear-rung17b-ims-dcm-discovery-call-from-acm163-19x`.
**Credit:** none (discovery diagnostic; module-signature protection disabled).
Every run no-dial-safe and exact-stock-restored.

## Result

The native Expose stack (no Android userspace) **registered IMS on N-CLEAR's
T-Mobile line** after the Verizon->T-Mobile retarget:

```
admin_wds result=connected ... mux=1 family=ipv6 subscription=global   (APN linkloca)
ims_control phase=private-ipv4 status=accepted
ims_wds phase=start status=0 qmi_error=0   (family 6, 3GPP profile 2, no APN)
ims_wds result=owner-connected ... mux=2 family=ipv6 subscription=secondary interface=rmnet_data1
ims_dcm ... request ... APN "ims" (03696d73)   (modem now does T-Mobile IMS DCM)
imsa_registration ... registration=2 technology=1
imsa_voice ... service=2 technology=1
imsa_ready registration=registered service=available technology=wwan
```

Run: `~/n-clear-rung17b-dcm-discovery-call/runs/20260823T051500Z` (image 197,
boot.img SHA-256 `83c661976ce2047350e02e9133732d18963a3cd49a145ce9ca2dd059ac1b32c9`).
This is the native T-Mobile analogue of the Verizon registration (Image 180) and
the Stage-1 registration prerequisite.

## The T-Mobile retarget (vs the Verizon native image)

Provisioned subscription flips from Verizon slot-1/secondary to T-Mobile
slot-0/primary:
- voice / IMSS / IMSA / NAS bind subscription **1 -> 0**
  (`EXPOSE_QMI_PROVISIONED_BINDING`).
- WDS / DSD / QoS / IMS-control bind subscription **2 -> 1**; internet WDS binding **2 -> 1**.
- UIM physical slot **2 -> 1** (credited path only).
- IMS WDS Start 3GPP profile **1 -> 2** (oracle-confirmed).
- Internet APN `VZWINTERNET` -> `fast.t-mobile.com`.
- Admin/first PDN APN `VZWADMIN` -> **`linkloca`** (T-Mobile oracle: an admin-style
  Start, family 6, ext-tech 0x8888, connects before the IMS Start). The port
  plan's "drop the VZWADMIN gate" was wrong for T-Mobile: without this PDN the
  IMS Start returns qmi_error 14 (CALL_FAILED). Restored + retargeted.
- IMS-DCM (service 770) responder is **carrier-agnostic** and unchanged: it
  echoes the modem's cookie/instance and returns the live IMS-interface IPv6.
- Two Verizon-specific "expected-failure" IMS probes now tolerate T-Mobile,
  which *succeeds* where Verizon returns a fixed qmi_error: `ims_control`
  private-ipv4 (T-Mobile result 0 vs Verizon error 43) and `ims_link_observer`
  settings-ipv4 (vs error 15).

## Stage-1 dial: blocked by IMS re-registration throttle (not a code defect)

The dial gate was assembled (general internet-data proof decoupled for Stage-1,
because T-Mobile IPv4 data needs 464XLAT/CLAT — a separate rung-17 subsystem —
while the VoLTE call rides the IMS bearer on mux 2 / IPv6). But after the first
native IMS registration (051500Z), **every subsequent boot's IMS WDS Start fails
qmi_error 14 (CALL_FAILED), call-end-reason type 3 (INTERNAL)**, across 8 in-code
retries (~30 s) and full stock reboots between runs (runs 052523Z, 052918Z,
053721Z, 054456Z). Images 198/199 are identical to 197 upstream of the IMS Start,
so this is modem/network state, not code: the abrupt temp-boot teardown does no
clean SIP de-REGISTER, so the T-Mobile IMS core keeps the IMPU's stale binding
and throttles re-registration until it expires (~10-60 min). The armed run
(054456Z) correctly placed **no** call (prerequisites_ok=0 -> gate closed);
N-SILVER stayed idle throughout.

## Next

- Land the Stage-1 dial in a fresh IMS-registration window (after the binding
  expires, or via a clean native IMS teardown / registration reuse). Peer is a
  consenting T-Mobile fleet phone (N-SILVER `+16504446497`); the number is a
  compiled literal and never crosses the console; arm with `DISCOVERY_DIAL_ARMED=1`.
- Stage-2 call audio (native AudioReach/AGM graph, `expose-agm-call-audio.c`)
  remains the largest unbuilt subsystem and the true rung-17b credit gate.
- General cellular *data* on T-Mobile needs 464XLAT/CLAT for IPv4.

Runner: `~/run-n-clear-rung17b-dcm-discovery-call.sh` (Minisforum). Image 199
(retry + data-decouple) boot.img SHA-256
`c10703bc90a9508e309c87fde66981ce3c64c0a1e42906f2ae665c775b56f273`.
