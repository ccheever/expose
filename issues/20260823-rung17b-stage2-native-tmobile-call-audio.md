# Rung 17b Stage 2 — native T-Mobile call audio (AudioReach/AGM two-way voice)

**Opened:** 2026-08-23
**Status:** open (multi-cycle build; needs attended acoustic verification)
**Depends on:** Stage 1 (native T-Mobile VoLTE call rings + connects) — DONE, see
`docs/exact-drm-pixel-runs/20260823T0545Z-n-clear-rung17b-native-tmobile-ims-registered.md`
and memory [[rung17b-ims-dcm-discovery]].

## Where Stage 1 left off

The native Expose stack (no Android on N-CLEAR) now places a VoLTE call on
T-Mobile that reaches ORIGINATION -> ALERTING -> CONVERSATION and ends cleanly
(run 20260823T055145Z). The call is **silent**: no audio graph is brought up, so
there is no RX/TX voice path. Source: Builder-2 branch `ims-dcm-call-tmobile-195`.

## The Stage-2 gap (concrete)

1. **The call image starts no audio process.** The discovery-call recipe
   `src/phase0/nothing-builtin-init/payload/expose-rung17b-n-clear-ims-dcm-call-discovery-target.rc`
   brings up only the modem/QMI stack. `expose-agm-call-audio.c` (the native
   AudioReach Graph Manager client — links `agm_api.h` + tinyalsa, no PAL/HAL/
   Binder) is a separate program that is never launched during the call.
2. **No call<->audio coordination.** The AGM graph must start when the QMI Voice
   call is in CONVERSATION(3), using the modem's active-call VSID, and must tear
   down on END(9). Today the two are unaware of each other.
3. **Audio config must be T-Mobile-correct.** `expose-agm-call-audio.c` pulls
   RX/TX sessions, AIFs, VSID, and ACDB/QWSP from the generated target
   (`EXPOSE_RUNG17B_AUDIO_*`) under `EXPOSE_RUNG17B_CALL_ENABLED`, else uses
   diagnostic MMode1 defaults (RX session 106, TX 108, VSID 0x11c05000, MI2S
   speaker route, `QRD_kera_acdb_cal.acdb` / `QRD_kera_workspaceFileXml.qwsp`).
   Confirm the MMode1 tuple + speaker/mic route captured on N-SILVER (rung 11,
   Image 287, acoustically proven) applies to the in-call voice path on N-CLEAR.
4. **ADSP/CDSP + FastRPC + ACDB.** The voice graph runs on the ADSP; verify the
   FastRPC channel, ACDB/QWSP staging (`/expose-acdbdata`), and that the modem
   voice (CDSP) is routed to the AGM RX/TX graph for the active VSID.

## Plan

1. **Stock in-call audio oracle** (discovery-only): capture the AGM/ACDB/voice
   graph setup during a stock T-Mobile call on N-SILVER/N-PINK (the AGM graph +
   VSID + mixer route the stock stack programs when a VoLTE call is active).
   Reuse the rung-11 audio capture tooling + a call.
2. **Integrate the AGM graph into the call image.** Start the call-audio graph
   from the connected-call path (or a coordinated child) with the modem's active
   VSID; hold the call long enough to bring the graph up and log
   `agm_*`/mixer acknowledgements. A call to voicemail stays connected long
   enough for graph-open verification (short of two-way audio).
3. **Two-way voice** (the rung-17b credit gate): route mic->TX and RX->speaker,
   then **attended acoustic verification** with the owner (like rung 11 Image
   287) — this step cannot be done unattended.

## Operational notes (from Stage 1)

- Precede every armed native run with a stock **airplane-mode de-register**
  (`settings put global airplane_mode_on 1` + broadcast, wait ~25 s) so the IMS
  WDS Start does not get qmi_error 14 (stale IMPU binding); clear airplane mode
  after stock restore. Or implement clean native IMS teardown to remove the need.
- General cellular *data* on T-Mobile needs 464XLAT/CLAT for IPv4 (separate);
  Stage-1 decoupled the dial from the general-data proof via
  `EXPOSE_RUNG17B_TMOBILE_STAGE1_SKIP_GENERAL_DATA` (discovery-dial arm only).
- Peer for a live connected call: a consenting T-Mobile fleet phone (N-SILVER
  `+16504446497`), compiled literal, never on the console; arm with
  `DISCOVERY_DIAL_ARMED=1`. Keep every run exact-stock-restored.
