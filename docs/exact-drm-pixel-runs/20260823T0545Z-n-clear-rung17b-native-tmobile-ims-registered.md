# N-CLEAR rung 17b: native T-Mobile VoLTE call connects and rings (no Android) — Stage-1 checkpoint met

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

## Stage-1 checkpoint MET: native VoLTE call rang and connected (run 20260823T055145Z)

The native Expose stack (no Android on N-CLEAR) placed a **VoLTE call from
N-CLEAR's T-Mobile line to a consenting fleet phone (N-SILVER, `+16504446497`,
compiled literal, never on the console)** and it **rang the far end and
connected**:

```
imsa_ready registration=registered service=available technology=wwan
voice_preflight phase=after-data clean=1
EXPOSE_RUNG17B_DIAL_READY_V1 dial=546e319e...        (nonce-bound challenge)
controller event=dial_go_sent nonce=546e319e24f3     (attended permit)
voice_dial target=automated-test-peer digits=12 status=0 call_id_present=1
  MO voice states: state=1 ORIGINATION -> state=5 ALERTING (~30 s) -> state=3 CONVERSATION
voice_conversation_verified tuple=mo-lte-voice uninterrupted=true
voice_end status=0 qmi_error=0 response_id_verified=1 call_id_match=1   (clean native hangup)
```

Independently on **N-SILVER**: `mCallState=1 mRingingCallState=5` (RINGING) from
05:52:45 to 05:53:14 (~29 s), coincident with N-CLEAR's ALERTING, then the call
connected (N-SILVER's T-Mobile voicemail answered after ~30 s of ringing) and
N-SILVER returned to idle when native ended the call. The call is **silent** —
Stage-2 call audio (native AudioReach/AGM graph) is not built yet — but the VoLTE
**signaling is complete end to end**: origination, far-end alerting, connect, and
clean teardown. (The Verizon attempt, Image 185, never reached ALERTING.)

### What unblocked it: a clean IMS de-register before the native boot

After N-CLEAR's *first* native T-Mobile IMS registration, every later boot's IMS
WDS Start failed qmi_error 14 (CALL_FAILED, call-end-reason type 3 INTERNAL)
across 8 in-code retries and full stock reboots — the abrupt temp-boot teardown
does no clean SIP de-REGISTER, so the T-Mobile IMS core kept a stale IMPU binding
and rejected re-registration. Forcing a clean de-register first — toggle stock
into **airplane mode** (`mVoiceRegState=3 POWER_OFF`), which sends the SIP
de-REGISTER and releases the binding — then temp-booting native into the clean
IMS-core state made the IMS WDS Start succeed on attempt 0. **Operational
recipe:** before an armed native run, `settings put global airplane_mode_on 1` +
broadcast `AIRPLANE_MODE state=true`, wait ~25 s for de-register, launch the
runner (native ignores the Android setting and brings the radio up itself); after
stock restore, clear airplane mode (`airplane_mode_on 0`). N-CLEAR was returned
exactly to stock (build 2601281407, airplane off, both SIMs IN_SERVICE, idle).

Image 199 boot.img SHA-256 `c10703bc90a9508e309c87fde66981ce3c64c0a1e42906f2ae665c775b56f273`.
Armed run: `~/n-clear-rung17b-dcm-discovery-call/runs/20260823T055145Z`
(DISCOVERY_DIAL_ARMED=1).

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

## Stage-1 dial: the IMS re-registration behaviour (now handled)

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

- Stage-1 is met (call rings + connects). To reproduce reliably, precede each
  armed native run with the airplane-mode de-register above, or implement a clean
  native IMS teardown / registration reuse so no external de-register is needed.
- Stage-2 call audio (native AudioReach/AGM graph, `expose-agm-call-audio.c`)
  remains the largest unbuilt subsystem and the true rung-17b credit gate.
- General cellular *data* on T-Mobile needs 464XLAT/CLAT for IPv4.

Runner: `~/run-n-clear-rung17b-dcm-discovery-call.sh` (Minisforum). Image 199
(retry + data-decouple) boot.img SHA-256
`c10703bc90a9508e309c87fde66981ce3c64c0a1e42906f2ae665c775b56f273`.
