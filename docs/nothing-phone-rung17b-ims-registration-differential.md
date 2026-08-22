# Rung 17b: stock-vs-native IMS-registration differential

**Date:** 2026-08-21  
**Author:** Charlie Cheever / Claude  
**Device:** N-CLEAR (Nothing Phone 4a Pro, Verizon)  
**Related:** LLP 0157 §17b, LLP 0019, LLP 0104, LLP 0156  
**Status:** Superseded 2026-08-22 — the modem->AP IMS DCM contract (QMI service 770) was missing from every native image; see the update below before the historical sections

## 2026-08-22 update: the modem asks the AP to activate the IMS PDP

The earlier differential only classified AP->modem traffic. Re-reading the
retained stock header traces for rows whose peer service was *unresolved*
showed that those rows are modem-side clients calling **AP-hosted** QMI
servers (pd-mapper, rmtfs, the kernel IPA service, syshealth, `ssgtzd`,
`ims_rtp_daemon`, and one more). In the 2026-08-18 `wds-private` oracle the
unclassified server in `imsdaemon` (threads `binder:<pid>_N`) received a
request `0x0020` from the modem at 9.669 s, immediately bound WDS/QoS and
issued the IMS `Start Network` (IPv6, profile 1, mux 2), and after CONNECTED
sent the modem a 79-byte `0x0020` *indication* at 9.716 s. IMSA state 1
followed at 9.727 s.

Static identification: `/vendor/lib64/lib-imscommon.so` (linked by
`/vendor/bin/imsdaemon`) defines `imsdcm_qmi_idl_service_object_v01` —
**QMI IMS DCM ("IMS Data Connection Manager"), service id 770 (0x302)**,
hosted with `qmi_csi`. Its message table: requests 0x0020-0x0034 (17),
indications 0x0020, 0x0022, 0x0024, 0x0025, 0x002b, 0x002f, 0x0030. Handler
strings name `PDP_ACTIVATE`, `PDP_DEACTIVATE`, `LINK_ADDR`,
`GET_IP_ADDRESS`, `REGISTER_APP_STATE`, `SERVICE_ENABLE_STATUS`,
`SUB_DESTROY_INSTANCE`, `WLAN_TZ`, `ADDRESS_CHANGE_IND`.

A full-body stock capture (`scripts/run-n-clear-stock-fullbody-oracle.sh`
with kernel patch `scripts/n-clear-qmi-fullbody-oracle-trace-v2.patch`,
run `20260822T052345Z`, Wi-Fi off) recorded the complete exchange. Times are
kernel-monotonic seconds; addresses are redacted here:

| t (s) | dir | msg | meaning (ids from `imsd` logcat) | body |
|---:|---|---|---|---|
| 7.773-7.780 | modem->AP ×3 | `0x0023` | `LINK_ADDR_REQ` (id 35) | TLV 0x01 len 32 = `{u16 tag, u16 1, u16 0, u8 len=25, "fe80::<modem link-local>"}`; TLV 0x10 u32 0/1/1; TLV 0x11 u32 0/0/1. AP answers result-only success. |
| 7.809-7.820 | modem->AP | `0x0034` ×4, `0x0023` ×4, `0x002e` | `SERVICE_ENABLE_STATUS_REQ` (id 52): TLV 0x01 `{u32 mask=15 or 0, u32 0}`, TLV 0x10 u32 instance 2 or 1; `0x002e`: TLV 0x10 u8 1, TLV 0x11 u32 0 | all answered result-only success |
| 9.616 | modem->AP | `0x0020` | `PDP_ACTIVATE_REQ` (id 32) | TLV 0x01 len 23 = `{u8 6, "vzwims", u32 0, u32 2, u32 1, u16 1, u16 0xffff}`; TLV 0x10 u32 100 (cookie); 0x11 u32 1; 0x12 u32 2; 0x13 u32 2 |
| 9.617 | AP->modem | `0x0020` resp | `PDP_ACTIVATE_RSP` | result 0; TLV 0x10 u8 **pdp_id=0x15**; TLV 0x11 u32 100 (cookie echo); TLV 0x12 u32 2 (instance echo) |
| 9.63-9.69 | AP->modem | WDS | AP binds mux 2, starts the IPv6 IMS bearer, reads settings | (as before) |
| 9.676 | AP->modem | `0x0020` **ind** | `PDP_ACTIVATE_IND` | TLV 0x02 result 0; TLV 0x01 u8 0x15; TLV 0x10 u32 100; TLV 0x11 len 44 = `{u32 1, u8 len=39, "<global IPv6 of the IMS PDN>"}`; TLV 0x12 u32 2 |
| 9.687 | modem | IMSA `0x0023` ind | **registration state 1** | |
| 10.340 | modem | IMSA | state 2 | |
| 17.767 | modem->AP | `0x0033` | `SUB_DESTROY_INSTANCE_REQ` (id 51), TLV 0x01 u32 1 | result-only success |

Every prior native image reproduced the AP->modem half of this boot and
hosted no service 770. The modem IMS stack therefore never asked for, and
never learned about, an IMS PDN; the unsolicited native bearer idled until
the network released it. The first native treatment is a forked responder
in `expose-qmi-cellular.c` (`EXPOSE_RUNG17B_IMS_DCM_SERVER`, builder arm
`--ims-dcm-discovery`, Image 180, source lineage on Builder 2
`~/expose-build/nclear-source-ims-dcm-180`) that acknowledges every DCM
request, answers `PDP_ACTIVATE_REQ` with the stock-shaped response, and sends
the `PDP_ACTIVATE_IND` once the mux-2 IMS interface carries its global IPv6
lease.

### Image 180 result

Run `20260822T054314Z` (Minisforum `~/n-clear-rung17b-dcm-discovery/runs/`):
the modem sent the same LINK_ADDR / SERVICE_ENABLE_STATUS / `0x002e`
prologue to the native responder, then `PDP_ACTIVATE_REQ`; the responder
answered (pdp_id 0x15, cookie 100, instance 2), the main client's IMS bearer
came up and was configured on `rmnet_data1`, the responder sent
`PDP_ACTIVATE_IND` with the global IPv6 lease, and the next IMSA poll read
**registration=2**. The post-registering DFS socket handshake completed (4
batches), the modem sent `SUB_DESTROY_INSTANCE`, and the final observer
reported **`imsa_ready registration=registered service=available
technology=wwan`** with the general data bearer retained. Stock kernel
restored. Full record:
`docs/exact-drm-pixel-runs/20260822T054314Z-n-clear-rung17b-native-ims-registered.md`.

The v6-v37 conclusion that "no semantics-capable wire mismatch remains" was
wrong only in scope: it covered AP->modem traffic. The modem->AP half of the
IMS boot was never hosted natively. Rung 17b remains open (no call, no
audio, no credit), but the registration wall is gone.


## Finding

The long v6-v36 diagnostic sequence should stop, but the stock trace does not
prove the initially proposed architectural conclusion.

Stock Android registers IMS and completes a VoLTE call. The current native
path brings up the IMS bearer but never reaches IMSA state 1 or 2. That is a
real capability gap. It is not, however, evidence that stock performs a
missing service-49 IMS-provisioning write or that an Android-hosted SIP stack
is necessarily required:

- decimal QMI service 49 is IPA, not IMS Settings;
- service-49 message `0x0021` is the kernel-owned IPA modem-driver
  initialization request, and the same named operation succeeds in native;
- the identified stock service-33 and service-36 messages are IMSA client
  controls and PDC reads, not the claimed IMS-registration/config writes;
- service 68 is Qualcomm OTT link-capacity telemetry and service 73 is DINS
  data policy; neither is an IMS-registration service; and
- on each late target-associated WMS stream, service-5 message `0x004a` is a
  status getter sent after a modem indication, not a demonstrated registration
  trigger.

The stock MMTel path is modem-offloaded: Android's IMS service reaches
`libqcrilNrImsModule.so`, which controls modem IMSS/IMSA/UIM/Voice services.
No AP SIP REGISTER, AKA, IKE, or IPsec implementation was found on that path.
The remaining problem is therefore a native modem-control edge, not evidence
that a prohibited Android SIP stack must be imported.

## What is proved

The stock oracle reaches IMSA registered state, connects Voice Dial, and
retains two-way call audio. The hardware, modem firmware, SIM, carrier account,
and stock software combination can therefore place the target VoLTE call.

The native diagnostics consistently fail before IMS registration:
`imsa_registration_max=0`, no WWAN voice-available sample, and the IMS WDS
bearer eventually disconnects. Those observations prove that the current
native sequence is insufficient. They do not identify the missing cause.

The v6-v36 reducers and host-side projections increasingly classified the
same failure. Their treatments did not produce state 1 or 2 or identify a
transaction with documented IMS-registration semantics. Continuing that line
would be evidence refinement rather than movement toward the call.

## Corrected QMI differential

| QMI service | Stock evidence before first IMSA state 1 | Native coverage | Supported conclusion |
|---:|---|---|---|
| 33 (IMSA) | `0x0033` bind, `0x0022` indication registration, and empty `0x0021` service-status read | Opens 33, binds the provisioned subscription, registers the two principal indications, and reads IMSA state | The larger stock `0x0022` carries more indication-control bytes/TLVs; the exact flags and values were not retained. It is not an identified IMS configuration payload or SIP registration command. There is a fidelity gap, not a demonstrated missing mutator. |
| 36 (PDC) | `0x0020` register, `0x0022` Get Selected Config, and `0x0028` Get Config Info | Registers and performs the same read-only selected-config discovery | The pre-state-1 trace contains neither `0x0023` Set Selected Config nor `0x0027` Activate Config. Stock inspects active carrier configuration; this trace does not show it changing or activating one. |
| 49 (IPA) | Early 189-byte `0x0021`; later `0x0037` filter install | Vendor `ipam.ko` owns `0x0021`; the native producer reproduces the relevant `0x0037` filter write | Qualcomm defines `0x0021` as `QMI_IPA_INIT_MODEM_DRIVER_REQ_V01` and `0x0037` as Install Filter Rule Ex. These are IPA data-plane operations, not IMS provisioning. |
| 68 (QMI OTT v1.7) | Subscription bind `0x20`, LCE indication controls `0x22`, uplink/downlink report-criteria setters `0x23/0x28`, and indication-triggered capacity getters `0x2c/0x27`; the full criteria bursts begin after state 2 | Not opened by `expose-qmi-cellular` | This is link-capacity telemetry. Some messages change runtime reporting, but none supplies IMS/APN/SIP/PDC provisioning or a supported registration cause. |
| 73 (QMI DINS) | Subscription bind `0x29`, IWLAN-capability publication `0x2b`, periodic AP datapath publication `0x2f`; `0x31/0x32/0x35` indication/capability/recommendation traffic begins after state 2 | Not opened by `expose-qmi-cellular` | This is data-policy/AP-performance choreography. The periodic `0x2f` crosses both IMSA transitions and is not a one-shot registration trigger. DINS should not be added as an IMS treatment on this evidence. |

The identification comes from the shipped Qualcomm service objects, symbols,
strings, and call sites: service `0x44` exports the OTT v1.7 service object and
link-capacity handlers; service `0x49` exports the DINS service object and
named indication/capability/AP-information operations. The names are not
guesses from process `comm` values.

The final stock/native data-policy chain is also closed. The native producer
matches stock's IMS WDS Start transaction and TLVs, passive CONNECTED
indication, byte-identical 696-byte IPA `0x0037` default filter, five ordered
DFS requests, and same-owner post-DFS Current Settings transaction. Stock
finishes that read at `9.715` and enters IMSA state 1 at `9.727`; native has
completed the same sequence and remained at state 0. No semantics-capable
wire mismatch remains in that slice.

The public schemas corroborate the known-service classifications:

- [libqmi IMSA schema](https://raw.githubusercontent.com/linux-mobile-broadband/libqmi/main/data/qmi-service-imsa.json)
  names `0x0021` Get IMS Services Status, `0x0022` Register Indications,
  and `0x0033` Bind;
- [libqmi PDC schema](https://raw.githubusercontent.com/linux-mobile-broadband/libqmi/main/data/qmi-service-pdc.json)
  distinguishes `0x0022` Get Selected Config and `0x0028` Get Config Info
  from mutators `0x0023` Set Selected Config and `0x0027` Activate Config;
  and
- Qualcomm's [IPA QMI IDL](https://android.googlesource.com/kernel/msm/+/19181fc386f3789282f70790bdd3d05eb63a8db4/include/uapi/linux/ipa_qmi_service_v01.h)
  defines service-49 `0x0021` as modem IPA-driver initialization, while the
  [kernel sender](https://android.googlesource.com/kernel/msm/+/d57a1dd3479a3060ada2fa862b8bfab1c1d33288/drivers/platform/msm/ipa/ipa_v3/ipa_qmi_service.c)
  constructs and sends that request.

The retained successful native rung-17 log contains one unique
`Sending QMI_IPA_INIT_MODEM_DRIVER_REQ_V01` event and one matching successful
response, each captured twice by overlapping reducers, with no bad-response or
send-error row. The same IPA-init operation is therefore present in the native
kernel path; byte equivalence to stock's 189-byte frame was not measured. The
purported IMS write was misclassified.

## Image 171: no causal result and mismatched stock topology

Image 171 was built to add one empty WMS service-5 `0x004a` request after the
retained DFS prefix and before IMSA observation. It was not built to dial or
send the reserved second IMS WDS Start.

- boot-image SHA-256:
  `7f0fa32fefb49d0e199cb4e2b8005de411f535c8effeaa0c1b74229a5bb3c6ae`
- admission SHA-256:
  `d537460e2ce5b4c25f0577af1d3f69cf4772502066b807f4c2f90a467f5143e4`
- sole run:
  `/home/ccheever/n-clear-rung17b-ims-diagnostic-171-v37-wms-transport-registration-query/runs/20260821T235231Z.nclear-ims.87Gfs6`

The run produced no semantic IMS result. `failure-result.txt` records
`primary_exit_status=1`, `final_exit_status=1`, `acm_exit_status=13`,
`reducer_exit_status=1`, `reducer_status_validation=closed`,
`child_outcome=reducer-closed-acm-auxiliary-failure`, and
`stock_state=restored-and-proved`. Its digest-bound `reducer-status.txt`
contains the fieldless public code `wms_transport_registration_contract`, and
`ims-summary.txt` is empty. The contract failed before IMS observation. It
therefore establishes neither WMS query success nor an IMSA state outcome and
must not be described as a modem rejection. Exact stock restoration
independently matched kernel SHA-256
`145da45aeccd8cddb2d5b5f2cd15b24bddddcf3d98e66a810ac6e822c55579ab`.

The later read-only trace review also showed that the treatment did not match
stock topology. Stock has long-lived WMS client traffic that includes bind and
indication-registration requests. In both inspected successful captures, the
late target-associated receiving stream observes modem indication `0x004b`
before the response-correlated empty getter `0x004a`; IMSA state 1 follows
about eight to nine milliseconds later. An earlier successful `0x004a` also
exists on the other WMS stream. The public
[WMS schema](https://raw.githubusercontent.com/linux-mobile-broadband/libqmi/main/data/qmi-service-wms.json)
identifies `0x004a` as Get Transport Network Registration Status and `0x004b`
as the matching indication. This ordering is consistent with reactive
readback after a shared upstream event, not evidence that the getter initiates
IMS registration.

Image 171 was built instead to open a fresh, late, unbound client, send only
the getter, and drop the returned status value on a structurally valid
response. Its reducer contract also could not admit a nonzero IMSA state as
success. The refused run does not establish that those runtime steps
completed. Even a valid negative could only reject “one late unbound getter is
sufficient”; this refusal did not reach that semantic observation. V37 is
frozen and must not be retried or expanded into another WMS variant.

## Architectural boundary and exact control API

The stock ownership trace and binary call graph now choose the first of those
architectures. `org.codeaurora.ims/.ImsService` calls QTI's IMS radio service;
`qcrilNrd` loads `libqcrilNrImsModule.so`; that module sends QMI IMSS/IMSA/UIM
requests to a modem-resident MMTel implementation. UIM authentication is
brokered to the modem/UICC. This does not make every proprietary policy input
known, but it rules out “an AP SIP engine must be imported” as the current
wall.

The same stock module supplies one exact documented registration control:
IMSS message `0x008f`, Set IMS Services Enabled Setting. Its one-field IMS
service-enable request is TLV `0x18`, length 1, Boolean true:
`18 01 00 01`. IMSS message `0x0090` reads the current setting; on this stock
IDL the registration-service Boolean is response TLV `0x19`, length 1. This is
a typed setting, not an opaque carrier blob.

It is not a recovered stock boot trigger. In the matched oracle IMSA reaches
state 1 at `9.813`, state 2 at `10.509`, and the first captured `0x008f` is
only at `12.217`. The setter is therefore eligible only as an explicitly
labeled native action-edge hypothesis.

## Decision and stop condition

The v36 systemd-helper and v37 WMS lanes remain stopped; image 171 must not be
retried. Services 68/73 and the matched WDS/IPA/DFS chain are closed as IMS
hypotheses.

One fresh matched experiment is authorized. Both arms use the retained,
provisioned secondary IMSS owner after the matched post-DFS boundary, read
`0x0090`, and require a present Boolean true baseline. The reserve arm sends
no setter but advances exactly one local QMI transaction cursor; the treatment
arm consumes the corresponding transaction with exactly one `0x008f` true
request. Both complete the same monotonic 250 ms interval, re-read `0x0090`,
require true, and then run at most 60 one-second state-1/state-2 observations
followed by at most 16 three-second registered/voice-ready observations. A
false, missing, duplicate, malformed, or non-Boolean baseline refuses before
any write. No disable request is permitted; the intended value delta is zero.

The runner is reserve-first. It releases send only after an exact reserve
receipt proves baseline true, 60 state-0 observations, no call or rung credit,
one of the admitted complete state-0 endpoints, exact-stock restoration, and
the same admitted pair manifest, source commit, reducer, runner, and stock
kernel. Any reserve IMSA progress, disabled baseline, invalid evidence, or
unproved restoration stops the pair. A send positive after that valid reserve
can establish an action-edge
effect but cannot retroactively claim stock causality. A clean send timeout
rules out this true-to-true reassertion as sufficient within the frozen
schedule; it does not justify another evidence projection or an opaque
transaction replay. Rung 17b remains open until the native path is registered
and the actual bidirectional call acceptance in LLP 0157 passes.

## Runtime result

The reserve image was built from clean source commit
`513ee9d30ce309aa8033f6f6fdebf2348c830cd4`. Its boot-image SHA-256 is
`3676efd96b11724f19de64f6b416c22506891da9d91ac10b47af0540e93218a6`;
the reserve build-identity SHA-256 is
`a60d5f3b44ec017510ed38c553670faac4b5dc8cece5e51f930ee4e93171c50a`;
and the shared pair-manifest SHA-256 is
`a589dd20c6037cfd8840e78314c4cd675302b0357c29528215e67ed60616b8c4`.

The sole reserve run is retained at
`/home/ccheever/n-clear-rung17b-imss-enable-edge-reserve-513ee9d30ce3-image172/runs/20260822T021804Z.reserve.1fEDUD`.
It refused as `phase=reducer-contract`. The reducer published no summary,
the runner published neither `result.txt` nor `LATEST`, and the failure receipt
records `stock_state=restored-and-proved` and `raw_retention=none`. No raw ACM
stream was retained. This is an invalid evidence run: it establishes neither
the baseline `0x0090` value, reserve action completion, nor any IMSA outcome.
Per the frozen reserve-first contract, image 173 remains unrun and no treatment
claim, clean-negative claim, retry, call credit, or rung credit follows.

## Fresh v2 release contract

Image 172 did not establish a modem endpoint, but the source path explains one
producer-realizable reason its generic reducer could refuse: the non-fixed
observer can finish with the inherited strict persistent-bearer disconnect,
emit its complete terminal records, and return one. The original edge reducer
admitted only registered/ready or a survived state-0 timeout. Re-running 172
would not resolve that mismatch and is forbidden.

A fresh host-contract successor therefore leaves the modem experiment
unchanged and admits the complete existing endpoint. The explicit policy
`target-disconnect-or-clean-state0-v2` plus `reserve` selects image 174; the
same policy plus `send` selects image 175. Omitting the policy preserves the
historical 172/173 meaning. Each arm has one durable, no-follow,
create-exclusive attempt latch created before temporary boot. Once that latch
exists, neither a valid outcome nor an infrastructure failure permits a
same-arm retry. A host-only refusal before latch creation consumes no physical
attempt and may be corrected only while the latch is still absent and all
current gates pass; its durable receipt says `attempt_consumed=no` and
`retry_allowed=true` rather than pretending the phone was touched.

Reserve can release send only after a true baseline and post-readback, the
single reserved transaction, 60 state-0 PRE rows, exact bootstrap terminals,
exact-stock restoration, and one of two committed state-0 endpoints:
`target-disconnected-state0` or `survived-window-state0`. The former requires
the exact source-reachable final disconnect position and target tuple, then the
entire expected failed-child wrapper and PID1 completion suffix through tick
10 and EOF. It does not admit a generic child failure or an arbitrary bearer
loss.

Treatment is compared on separate bearer and IMS axes. The five complete
treatment endpoints are target-disconnected/state 0, survived-window/state 0,
target-disconnected/registration progress,
survived-window/registration progress, and registered plus voice-ready. The
result commits one of ten control/treatment rows with an effect class of
neutral, progress, ready, regression, or mixed. In particular, a treatment
that changes only bearer survival is retained as evidence rather than rejected
for differing from control. Invalid, partial, non-target, or
wrapper-incomplete evidence still publishes no semantic result. Both arms
remain no-dial and no-credit and must restore the exact stock kernel.

This v2 pair exists to execute the already-reviewed typed `0x008f` treatment
once, not to create another chain of diagnostic reducers. Its runtime result
must be recorded here before any further registration hypothesis is opened.

## Image 174: consumed, restored, and unclassified

The fresh v2 reserve boot-image SHA-256 was
`e3545303094f6140da6603f8c2d9e34088b862b4495e670786c9fa528f67eae8`;
its build-identity SHA-256 was
`79c1b2d70749f91b9631b9a20dca306023a72ca069074153e07dd2c6f0c7d69e`.
Its sole physical attempt is retained at:

```text
/home/ccheever/n-clear-rung17b-imss-enable-v2-reserve-image174/runs/20260822T034919Z.reserve.hWc43I
```

The capture child exited zero, but the reducer refused its input before
publishing a semantic summary. `imss-summary.txt` is zero bytes; no
`result.txt`, `commit.txt`, or `LATEST` was published; and the only reducer
status was the generic closed sentinel. The failure receipt has SHA-256
`fb4f9f2051ab88c88f36c7142099be321a199a20f4336b88a3820a773666e3b6`
and records `phase=reducer-contract`, `attempt_consumed=yes`,
`stock_state=restored-and-proved`, `retry_allowed=false`, and
`raw_retention=none`. The permanent `ATTEMPTED` object has SHA-256
`32666882ff5aa49217808b10af442ef0fb7d1b00667befe6adfe83e9ac301456`.
Independent post-run proof matched exact stock-kernel SHA-256
`145da45aeccd8cddb2d5b5f2cd15b24bddddcf3d98e66a810ac6e822c55579ab`.
Image 174 cannot be retried, and image 175 remains unrun.

This is an unclassified evidence refusal, not a modem endpoint. Because no raw
ACM bytes were retained and the v2 reducer exposed no subordinate error code,
the run does not establish which record it rejected. Static producer/reducer
review found three plausible contract gaps: CRLF record endings, producer-valid
final `UINT32_MAX` service/technology sentinels, and a stage-0 tick that may be
emitted before control dispatch. Those are source-level candidates only; none
is attributed as the cause of the image-174 refusal.

## Fresh v3 closed-parser contract

One fresh host-contract pair corrects those bounded parser/sentinel gaps
without changing the modem action, owner, timing, no-dial boundary, reserve
release endpoints, or the exact two-control-by-five-treatment comparison
matrix. The explicit policy `closed-parser-and-sentinel-v3` plus `reserve`
selects image 176; the same policy plus `send` selects image 177. Omitting the
policy retains the non-aliased historical 172/173 meaning, while the exact v2
policy retains the 174/175 meaning, but today's source refuses both historical
generations before any build mutation. Their generation-matched artifacts must
come only from frozen commits
`513ee9d30ce309aa8033f6f6fdebf2348c830cd4` and
`e22aaa554479ef9cb22f202e59d2486419a3e043`, respectively. This prevents a
historical identity from being bundled with the v3-only runner. The v3
experiment identity is
`closed-parser-and-sentinel-control-v3`; runner summary/reducer, pair, launch,
result, commit, and failure schemas advance to v3. The durable attempt object
remains `nclear-imss-enable-edge-attempt-v1`, because the one-physical-attempt
action policy is unchanged.

The v3 parser contract is
`crlf-uint32-sentinels-pre-dispatch-tick-closed-v1`. Reducer failures use a
separate privacy-closed contract,
`single-allowlisted-code-no-raw-v1`: stderr must be exactly one ASCII line of
the form `imss_enable_contract code=<allowlisted-token>`. A valid token alone
is copied into `failure-result.txt`; the transient stderr file is deleted.
Unknown tokens, malformed lines, or multiline stderr are classified only as
`reducer-unclosed`, with `reducer_failure_code=absent`; their bytes are not
retained or echoed. All one-shot latch, serial/USB pinning, FIFO-only ACM,
artifact hash, reserve-result, exact-stock restoration, and no-credit gates
remain in force.

This v3 authorization does not convert the image-174 refusal into a causal
finding and does not authorize a repeat of any consumed arm. Image 177 remains
held until a committed image-176 control receipt passes the unchanged release
contract.
