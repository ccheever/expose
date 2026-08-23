# N-CLEAR rung 17c: native SMS delivered to a real phone (Image 194)

**Date:** 2026-08-23
**Device:** N-CLEAR (`00339362A001843`, Nothing Phone (4a) Pro, Verizon 311480, slot _a)
**Image:** `bootimg-nclear-rung17b-ims-dcm-discovery-sms-from-acm163-194`,
boot.img SHA-256 `dc19386ddab1e342e8787d2c0ca13d04a4bac8f57563d85977fb8a93d1dc01f1`,
source Builder 2 `~/expose-build/nclear-source-ims-dcm-call-181` (branch `ims-dcm-call-181`)
**Evidence:** `/home/ccheever/n-clear-rung17b-dcm-discovery-call/runs/20260823T021312Z`
**Credit:** none (discovery image: module-signature protection disabled). This is a
real delivered native telephony transaction, but not a rung-credit capsule.

## Result

The native Expose stack — **no Android userspace** — registered IMS and **sent an
SMS that was delivered to a real external phone** (the operator's AT&T line,
`+16505216131`, consenting). The recipient confirmed the exact message text:
"Expose OS: first native SMS, no Android. Hi Charlie! -Claude". This is the first
native telephony transaction from Expose to reach an external phone.

Transcript:
```
sms_init step=0 msg=0x0032 status=0    (Set Routes)
sms_init step=1 msg=0x0001 status=0    (Set Event Report)
sms_init step=2 msg=0x0047 status=0
sms_init step=3 msg=0x004d status=0
sms_init step=4 msg=0x005c status=0
sms_init step=5 msg=0x0048 status=1 qmi_error=52  (transport-status getter; harmless)
sms_init step=6 msg=0x004a status=1 qmi_error=52  (transport-status getter; harmless)
sms_init step=7 msg=0x004c status=0    (subscription bind)
sms_init step=8 msg=0x0045 status=0    (subscription bind)
sms_init step=9 msg=0x003d status=0
sms_init step=10 msg=0x003c status=0
sms phase=raw-send status=0 qmi_error=0 pdu_bytes=74 message_reference_seen=1 message_reference=1
sms result=submitted
```
Stock kernel restored (2601281407, slot _a); Wi-Fi restored.

## How it was solved

1. Native WMS Raw Send (0x0020, format 6, GSM SMS-SUBMIT PDU) alone returned
   QMI error 47 (UNKNOWN_ERROR) across default-SMSC / SMS-on-IMS / explicit-SMSC
   variants (Images 191-193). The format was correct; the modem rejected it
   because a fresh WMS client had not done the SMS-subsystem setup.
2. A full-body stock SMS oracle (`scripts/run-n-clear-stock-sms-fullbody-oracle.sh`
   + v4 WMS-inclusive trace kernel `scripts/n-clear-qmi-fullbody-oracle-trace-v4.patch`,
   run `20260823T020329Z`, triggered headlessly via `service call isms 5`)
   captured stock's exact pre-send WMS sequence: Set Routes (0x0032), Set Event
   Report (0x0001), 0x0047, several getters, subscription binds (0x004c/0x0045),
   0x003d, 0x003c, then Raw Send (0x0020). Stock's Raw Send format matched the
   native one byte-for-byte (format 6, SMSC=0, same SUBMIT PDU shape).
3. Image 194 replays that init sequence verbatim on the native WMS client before
   the Raw Send. The modem then accepted the send and returned message
   reference 1.

## Line/voice context (unchanged)

The same N-CLEAR line is **not voice-provisioned** (stock and native both release
outbound calls during setup; `carrier_volte_available_bool=false`; SMS+LTE only),
so voice-call completion still awaits Verizon Advanced Calling on the account.
SMS on this line rides IMS, which is why the native IMS registration work was the
prerequisite for this SMS.

## Trigger note

The stock SMS oracle was triggered with `service call isms 5 i32 1 s16
com.android.shell s16 expose s16 +1650... s16 null s16 "<text>" null null i32 1
i64 0` (shell UID holds SEND_SMS); the device has no default SMS app so this
binder path replaced UI automation. That test also confirmed the line receives
SMS.
