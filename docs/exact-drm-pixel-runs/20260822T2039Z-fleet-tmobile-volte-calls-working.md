# Fleet VoLTE calls working over T-Mobile (stock) — phone-to-phone and to an external line

**Date:** 2026-08-22
**Devices:** N-PINK (`003163628001520`, +1 650-468-1718), N-SILVER (`00339362A000940`,
+1 650-444-6497) — both single-SIM T-Mobile (310260); N-CLEAR keeps Verizon in SIM 2.
**Host:** Minisforum `100.126.225.7` (all three attached via ADB).

## Result

With T-Mobile SIMs in slot 1, **stock Android VoLTE calls work on the Nothing
phones**, both of the ways the owner asked for:

1. **Phone-to-phone:** N-PINK dialed N-SILVER (`+16504446497`); it rang as HD
   Voice (`prop=[HD]`, VoLTE), the owner answered N-SILVER, and a live call held
   ~24 s (N-PINK off-hook / N-SILVER connected) before ending.
2. **Fleet -> external:** N-PINK dialed the owner's AT&T line
   (`+16505216131`); state went DIALING -> ACTIVE when the owner answered
   (owner-confirmed "it called me").

## Why this matters

The Verizon line could not place a voice call (stock or native) because
`carrier_volte_available_bool=false` for that SIM and Verizon has no CS
fallback. On the **T-Mobile** sub the same phones report
`carrier_volte_available_bool=true`, `availableServices=[VOICE,SMS,VIDEO]`,
VoPS support 2, and IMS/IWLAN registered. T-Mobile also does not IMEI-whitelist
VoLTE. So the network no longer blocks voice on these unlocked devices — which
means **native voice (the Expose stack) is now achievable here**, unlike on
Verizon.

## Scope of these calls

These were **stock Android** calls (the proof that the fleet + T-Mobile do VoLTE,
and the oracle basis for the native port). They are not yet the native Expose
stack placing the call.

## Next: port the native call path from Verizon to T-Mobile

The native client (`expose-qmi-cellular.c`) and its target are Verizon-specific:
`validate_compiled_call_target` hardcodes PLMN 311480 / VZWIMS / VZWADMIN /
VZWINTERNET / rmnet_data1/2 and binds subscription 2; the IMS-DCM contract and
target manifest were captured on Verizon. Porting to T-Mobile needs: a T-Mobile
full-body call oracle (v3 trace kernel, a T-Mobile call), retargeting the
carrier constants + subscription binding to slot 1 / subId 1 / PLMN 310260 /
T-Mobile IMS+internet APNs, and re-running the IMS-DCM registration and call
path. The registration mechanism itself is already proven (Verizon Image 180);
this is a retarget + fresh oracle, not new architecture.

All phones left idle on stock.
