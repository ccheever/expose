# N-CLEAR rung 17b: native IMS registration with voice available (Image 180)

**Date:** 2026-08-22
**Device:** N-CLEAR (`00339362A001843`, Nothing Phone (4a) Pro, Verizon PLMN 311480), Minisforum USB `3-1`
**Image:** `bootimg-nclear-rung17b-ims-dcm-discovery-no-dial-from-acm163-180`,
boot.img SHA-256 `4e985333b9f3086ec980cad51b6b6df9696acf3b11db4aa07b80bfc99a44d785`,
source Builder 2 `~/expose-build/nclear-source-ims-dcm-180` (branch `ims-dcm-180`)
**Runner:** `scripts/run-n-clear-rung17b-dcm-discovery.sh`
**Evidence:** `/home/ccheever/n-clear-rung17b-dcm-discovery/runs/20260822T054314Z` on the Minisforum
**Credit:** none. No-dial diagnostic image, module-signature protection disabled, discovery-only.

## Result

For the first time a native (no Android userspace) image on this hardware
reached IMSA **registration state 2 (registered)** with **voice service
available over WWAN**, on Verizon, with the general-purpose cellular data
bearer retained alongside the IMS bearer. The phone returned to fastboot on
its own after the bounded run and the exact stock kernel was re-verified.

The only change from the ~40 earlier no-dial images that all sat at state 0:
the QMI client forks a child that hosts QMI service **770 (IMS DCM)** on the
AP and implements the contract observed in the 2026-08-22 stock full-body
oracle (see `docs/nothing-phone-rung17b-ims-registration-differential.md`).

## Sequence (transcript line numbers from `acm.log`; addresses redacted)

| line | record |
|---:|---|
| — | `ims_dcm result=published service=770 instance=1 node=1` (before MSS starts) |
| 310-345 | modem (node 0, port 126) sends `0x0023` LINK_ADDR ×3, `0x0034` SERVICE_ENABLE_STATUS ×2, `0x0023` ×4, `0x002e`, `0x0034` ×2 — each acknowledged with a result-only success |
| 535-537 | modem sends `0x0020` PDP_ACTIVATE_REQ (61 bytes, APN `vzwims`); responder answers 32 bytes: result 0, pdp_id 0x15, cookie 100, instance 2 (`pdp-activate-accepted`) |
| 599 | main client: IMS WDS `Start Network` accepted |
| 603 | `ims_wds result=owner-connected … interface=rmnet_data1` |
| 628 | `ims_link result=ok … interface=rmnet_data1 mux=2 prefix=64 mtu=1428` |
| 634 | `imsa_pre_sockets attempt=0 status=1` (first poll, response not yet parseable) |
| 635-636 | responder sends `0x0020` PDP_ACTIVATE_IND (79 bytes) with the global IPv6 lease: `pdp_id=21 cookie=100 instance=2 address_chars=39` |
| 637 | **`imsa_pre_sockets attempt=1 status=0 qmi_error=0 registration=2 technology=1 registration_present=1`** |
| 642-671 | DFS socket-query handshake: 4 indication batches (1, 32, 4, 24 modem items) replied; `idle-complete` |
| 668-670 | modem sends `0x0033` SUB_DESTROY_INSTANCE (instance 1), acknowledged |
| 790-792 | **`imsa_registration … registration=2 technology=1`; `imsa_voice … service=2 technology=1`; `imsa_ready registration=registered service=available technology=wwan`** |
| — | `rung17b_general_data result=connected general_owner_fd=35 ims_bearer=separate` |
| — | `voice_dial_gate prerequisites_ok=0` (dial compile-time disabled); `ims_dcm result=done handled=14 activations=1 pending=0`; `ims_dcm result=stopped exit=0` |

Timeline: `fastboot boot` 05:43:26Z → returned to fastboot 05:45:23Z → stock
kernel verified 05:45:49Z.

## Comparison with stock

Stock (`20260822T052345Z` full-body oracle): PDP_ACTIVATE_REQ at 9.616 s,
response 9.617 s, WDS start by the same process, PDP_ACTIVATE_IND 9.676 s,
IMSA state 1 at 9.687 s, state 2 at 10.340 s. Native: the modem sent
PDP_ACTIVATE_REQ *before* the main client's own WDS start (it was already
scheduled), the responder acknowledged immediately, the bearer came up on
the main client's schedule, and the indication went out as soon as the
mux-2 interface carried its global address; the next 1-second poll already
read state 2.

## What this does and does not establish

- Establishes: the native modem-control path can register IMS and reach
  voice-available on this carrier; the missing piece was the AP-hosted IMS
  DCM contract, a shape-3 wire protocol, not an Android policy stack.
- Does not establish: an outgoing or incoming call, call audio, incoming
  delivery from idle, or any rung credit. The dial path remains compile-time
  disabled in this image family.

## Follow-ups

1. Reproduced: run `20260822T054700Z` of the same image gave the identical sequence (14 DCM requests, one activation, indication sent, `registration=2` on poll 1, `imsa_ready registration=registered service=available technology=wwan`, general data retained, stock kernel restored 05:49:36Z).
2. Drop the QRTR control-port notifications from the responder's log (noise
   only).
3. Decide the attended call plan: the `#832` Verizon test service used by the
   stock oracle is the natural first native outgoing call; incoming and audio
   follow LLP 0157 §17b's acceptance.
