# Native voice on T-Mobile: oracle findings and port plan

**Date:** 2026-08-23
**Oracle:** N-SILVER (`00339362A000940`, single-SIM T-Mobile 310260), stock MO VoLTE
call to N-PINK captured under the v3 full-body trace kernel
(`/home/ccheever/n-silver-stock-call-fullbody-oracle/runs/20260823T040116Z`).
N-SILVER restored to stock; all fleet phones healthy/idle.

## Confirmed

- T-Mobile VoLTE call setup works fully on these unlocked Nothing phones (stock):
  the MO call progressed `CC_IN_PROGRESS(4) -> ORIGINATION(1, VOICE_IP/LTE) ->
  ALERTING(5)` (far end rang) `-> DISCONNECTING(8) -> END(9)`, ~18 s. IMSA
  registered (state 1 at 12.4 s, state 2 at 14.1 s).
- Earlier (owner-confirmed): stock phone-to-phone call (N-PINK->N-SILVER) and
  stock N-PINK->owner's AT&T line both connected. `carrier_volte_available_bool=true`
  for the T-Mobile sub. So native voice is achievable here (Verizon blocked it).

## Subscription / carrier map (N-CLEAR dual-SIM)

- **T-Mobile**: Android subId 2, physical slot 0 ("SIM 1"), PLMN **310260** ->
  QMI subscription **1** (primary/slot-0).
- Verizon: subId 1, slot 1 ("SIM 2"), 311480 -> QMI subscription 2.
- Single-SIM T-Mobile phones (N-SILVER/N-PINK): T-Mobile is the only sub.

## Exact T-Mobile deltas vs the Verizon native image (Image 180/194)

From the oracle bodies:
- **IMS DCM (770) PDP_ACTIVATE_REQ** APN = `ims` (bytes `...14 00 03 696d73 ...`),
  vs Verizon `vzwims`. Same DCM contract shape (cookie 0x10=100, instance 0x12=2,
  0x13=1); the native DCM responder just answers with the same-shaped RSP+IND.
- **IMS WDS Start (svc1 0x0020)**: family 0x19=6 (IPv6), 3GPP profile 0x31=**2**
  (Verizon used 1), 0x32=0xff, call-type 0x35=1; earlier owner TLV 0x14="linklocal".
- **Internet APN**: T-Mobile `fast.t-mobile.com` (Verizon `VZWINTERNET`).
- **PLMN**: 310260 (Verizon 311480).
- **QMI subscription binding**: bind subscription 1 (slot 0) for T-Mobile, vs the
  Verizon image's `EXPOSE_QMI_PROVISIONED_BINDING=2`.

## Port work required (native voice, no Android) — substantial, multi-cycle

1. Retarget `expose-qmi-cellular.c` + the generated target: PLMN 310260, IMS APN
   `ims`, internet APN `fast.t-mobile.com`, 3GPP profile 2, subscription binding 1,
   and `validate_compiled_call_target` constants (currently hardcoded VZW*).
2. Retarget the native IMS-DCM responder's PDP_ACTIVATE response/indication to the
   T-Mobile APN/params.
3. Rebuild + iterate IMS-reg -> DCM -> Voice dial on a T-Mobile phone (native
   registration mechanism already proven on Verizon, Image 180).
4. **Call audio** for an actual two-way conversation: the native AudioReach/AGM
   graph (`expose-agm-call-audio.c`) has never been verified end-to-end; a native
   call could connect silent before this is done. This is the largest remaining
   subsystem (ADSP/FastRPC/AGM/ACDB) and is the true rung-17b credit gate.

## Status summary

Voice works on the fleet over T-Mobile (stock, owner-confirmed). Native voice
without Android is the full rung-17b native call: native IMS registration is
proven; the remaining build is the T-Mobile retarget above plus the native
call-audio graph. That is a focused multi-cycle build, not a one-step change.
