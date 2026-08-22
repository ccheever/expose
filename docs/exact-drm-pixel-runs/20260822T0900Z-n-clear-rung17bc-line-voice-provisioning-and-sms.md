# N-CLEAR rung 17b/17c: line voice-provisioning finding + native SMS attempts

**Date:** 2026-08-22
**Device:** N-CLEAR (`00339362A001843`, Nothing Phone (4a) Pro, Verizon 311480, slot _a)
**Credit:** none. Discovery-only images (module-signature protection disabled).

## The line cannot place voice calls (stock or native)

Both the native VoLTE origination (Image 185) and **stock Android's own dialer**
(full-body oracles to `#832` and to a real number) collapse identically:
`CC_IN_PROGRESS(4) -> ORIGINATION(1) -> END(9)` in ~0.5-1 s, no ALERTING(5),
no CONVERSATION(3). The native call's modem end reason was **309**. Stock
telephony state for this SIM:

- CS domain over LTE: `availableServices=[VOICE,SMS,VIDEO]`, VoPS support = 2,
  registrationState HOME on Verizon (311480).
- **`carrier_volte_available_bool = false`** in the device carrier config, and
  Verizon has no 2G/3G CS fallback.
- Operator report: this line has only ever done SMS + LTE data; never a voice call.

Conclusion: the N-CLEAR SIM/line is **not voice-provisioned** (or the device's
carrier config disables VoLTE for it), so no software on this phone completes an
outbound voice call. The native origination path is correct and reaches the
network — it is blocked by line provisioning, not by the Expose stack. To
complete a native voice call: enable Verizon Advanced Calling/VoLTE on the
account (and, because stock disables VoLTE for this device, the native path is
then the likely route), or use a voice-provisioned SIM.

N-PINK has **no SIM** (ABSENT), so it is not an alternative for calls.

## Native SMS attempts (Images 190-193)

The line does support SMS (operator-confirmed; `availableServices` includes SMS).
Added a native MO SMS path: WMS (service 5) Raw Send (0x0020), TLV 0x01 =
{format 6 (GSM/WCDMA), u16-length-prefixed SMS-SUBMIT PDU}, gated by the same
attended nonce permit as the dial. The permit and send now work end to end, but
the modem rejects every variant with **QMI error 47 (UNKNOWN_ERROR)**, no GSM
RP/TP cause TLV:

- 190: buffered-recipe bug (no live console) — fixed.
- 191: default SMSC (00), no IMS flag -> error 47.
- 192: + SMS-on-IMS TLV 0x13 = 1 -> error 47.
- 193: explicit Verizon SMSC `+19037029920` (read from the RIL log) -> error 47.

The generic UNKNOWN_ERROR with no cause means the modem refuses the send before a
network attempt, i.e. an SMS init/format detail is missing. Pinning it needs the
exact stock WMS Raw Send as an oracle; the v4 full-body trace kernel
(`scripts/n-clear-qmi-fullbody-oracle-trace-v4.patch`, adds WMS service 5) is
built for that, but this phone has **no default SMS app**, so triggering a stock
SMS to capture is not straightforward (needs driving `isms` or installing a
minimal sender).

## State

N-CLEAR restored to exact stock (2601281407, slot _a) after every run; Wi-Fi
restored. Native source lineage on Builder 2:
`~/expose-build/nclear-source-ims-dcm-call-181` (branch `ims-dcm-call-181`).

## Next

1. Voice: enable Advanced Calling on the Verizon line (account action), then
   retry the native call — the origination path already reaches the network.
2. SMS: capture stock WMS Raw Send (drive `isms` or a minimal APK) with the v4
   trace kernel, then match the exact init/format; or provide a SIM whose SMS
   raw-send the modem accepts.
