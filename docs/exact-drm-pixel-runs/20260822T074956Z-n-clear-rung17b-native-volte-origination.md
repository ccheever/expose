# N-CLEAR rung 17b: native VoLTE origination reaches the network (Image 185)

**Date:** 2026-08-22
**Device:** N-CLEAR (`00339362A001843`, Nothing Phone (4a) Pro, Verizon 311480), Minisforum USB `3-1`
**Image:** `bootimg-nclear-rung17b-ims-dcm-discovery-call-from-acm163-185`,
boot.img SHA-256 `812ca8f6580a087c43ea3e2441da45292bcee9c27efd168101d8d6d31b773542`,
source Builder 2 `~/expose-build/nclear-source-ims-dcm-call-181` (branch `ims-dcm-call-181`)
**Runner:** `scripts/run-n-clear-rung17b-dcm-discovery-call.sh` + `tools/rung17b/discovery_dial_controller.py`
**Evidence:** `/home/ccheever/n-clear-rung17b-dcm-discovery-call/runs/20260822T074956Z`
**Credit:** none. Discovery-only: no AP audio graph, no incoming leg, module-signature protection disabled.

## Result

The native (no-Android) stack registered IMS, took a nonce-bound attended dial
permit over the Stage0 console, and **placed a real outgoing VoLTE call** to a
reviewed consenting non-emergency peer (compiled E.164 literal, digit count 12,
never sent over the console). The modem accepted the dial and ran call setup;
the call was then released by the network during setup, before alerting. The
operator confirmed the callee line did nothing (no ring, no missed call).

This is the first native outgoing VoLTE origination on this hardware. It is not
a connected call.

## Call-state sequence (QMI Voice service 9, from the transcript)

| record | state | call_type | mode | dir | source |
|---|---|---|---|---|---|
| dial response | — | — | — | — | `voice_dial ... status=0 qmi_error=0 call_id_present=1` |
| indication | 4 CC_IN_PROGRESS | 0 VOICE | 6 | MO | modem |
| indication | 1 ORIGINATION | 2 VOICE_IP | 4 LTE | MO | modem; remote party matched the compiled peer (`peer_identity_verified=1`) |
| query | 1 ORIGINATION | 2 VOICE_IP | 4 LTE | MO | native |
| indication | 9 END | 2 VOICE_IP | 4 LTE | MO | modem |

`generation_failed=0` (the call-generation guard accepted every record as a
coherent MO VoLTE call to the expected peer). **No state 5 (ALERTING) and no
state 3 (CONVERSATION) ever appeared**, so the network released the call during
origination — it never rang the far end. Connect polling then timed out at 45 s;
the discovery hang-up path issued one End Call and confirmed the call table was
empty; exact stock kernel restored.

## Interpretation

The modem's IMS registered (see the 20260822T054314Z record) and accepted a
VoLTE origination toward the exact target, so native dial control is correct.
The release during setup, with no ALERTING, is the signature of the IMS core
declining to complete the INVITE — most likely because the call's media plane
or a Voice/IMS-service step that stock performs around dial was not offered by
the native path. This diagnostic image sent only Voice `0x0003` call-event
registration and the sole Voice Dial `0x0020`; it hosts the IMS DCM service
(770) but not the AP-hosted IMS RTP service (40, `ims_rtp_daemon` in stock),
and it starts no AudioReach media graph.

## Next

Capture a **stock outgoing VoLTE call** with the full-body oracle kernel
(`scripts/n-clear-qmi-fullbody-oracle-trace-v2.patch`) dialing Verizon's own
nonpersonal `#832` test service, and diff the Voice service (9), IMS RTP (40),
and IMSS/IMSA bodies around dial against this native origination to identify the
missing setup step. That is discovery-only (stock, Verizon test number) and does
not call any person.
