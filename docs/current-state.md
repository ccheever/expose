# Expose — Current State

<!-- @ref LLP 0138#workstream-e-restore-a-trustworthy-source-of-project-state — sole mutable program-state entry point -->

**Updated:** 2026-12-26 (Expose2-Astra) · **Owner:** Charlie Cheever ·
Update this page when program state changes; do not duplicate volatile status
in the README or LLPs. Every claim below cites a repo path or commit and a
date. Run-record dates are UTC; commit dates are author-local. Where the repo
is silent or contradicts itself, this page says so (see
[Known doc gaps](#known-doc-gaps)).

## Expose2-Astra

[LLP 0170](../llp/0170-expose2-astra.decision.md) records the new direction.
The [ARM64 experiment](../expose2-astra/README.md) boots our own freestanding
kernel in QEMU. On 2026-12-26, `python3 expose2-astra/check.py --exact` passed
five consecutive runs with Rust 1.93.1 for the guest, QEMU 8.2.2 and
Exact `f60cfa26c76e7b790756cf63d145ca4c7edcc644` on the host. One EL0 task
could mute the selected thread in a test UI. Broader, stale and repeated
requests were denied. Its kernel read faulted at the expected instruction.
The five calls in each Exact run used 28–29 virtual timer ticks under
instruction counting. This measures guest work only.

On 2026-12-26 Charlie chose Laser for the OS, starting with **Laser S**.
The [first port](../llp/0170-expose2-astra.decision.md#first-laser-milestone)
will run the [one-use grant decision](../expose2-astra/src/lib.rs) in
Laser S against the Rust baseline. No Laser code runs in this guest yet.
Next, measure foreground dispatch delays when an agent calls the same
service in a separate process. In parallel, establish boot handoff and
recovery contracts for Nothing Phone and Pixel. Neither phone has booted
this kernel. There is no guest display, device timing or production security
claim.

---

**Original Expose program.** The following sections preserve the Linux
program's 2026-10-06 snapshot at `354f968b`. Its milestones and blockers
apply to that implementation.

## Program identity and public posture

Expose is a new mobile OS whose official, primary UI foundation is Exact:
Rust core, no JVM, iOS-grade interaction quality, actually open source
(LLP 0141, Active). Exact Native is the proposed no-JavaScript system-UI
substrate (LLP 0144, still Draft). Expo/React Native is an optional secondary
compatibility tier. LLP 0166 (Draft, 2026-10-03) calls exact2 "the successor
to the Exact the earlier LLPs name". The phone images still pin the Exact
`fc8775a9` streaming lineage (LLP 0157 §6). No LLP yet says when or whether the
phone path moves to exact2.

Public posture (binding, LLP 0138 Workstream F): a **research and developer
OS program** that ships Community/developer artifacts only. It is not a
supported consumer phone. A product-channel Decision is still owed, with no
date (LLP 0154). The intended user and the hardware-currency requirement are
set by LLP 0155 (Active, 2026-08-04): people who want an outstanding phone
outside the Apple ecosystem, on the newest Android hardware, brought up in
months.

## Binding decisions

- **LLP 0137** (Accepted 2026-07-21): GKI plus pinned stock-KMI vendor modules
  for the Nothing 4a Pro under the Tier 3 fail-closed contract. Mainline is the
  destination, not a prerequisite.
- **LLP 0138** (Accepted 2026-07-21): convergence reset. Workstream B (stage0
  runner safety, items 1–12), D (CI spine) and E (this page) still apply.
- **LLP 0141** (Active 2026-07-25): Exact primary; Expo/RN secondary. Core
  releases do not wait on Expo conformance.
- **LLP 0151** (Active 2026-07-27): standing execution authority for routine
  work. Immediate outcome: Exact pixels on the Nothing Phone through
  Expose-controlled Linux userspace with no Android userspace in the pixel
  path. Destructive and attended device boundaries are unchanged.
- **LLP 0153** (Active 2026-08-04): storage in the trusted base for item-12
  sinks.
- **LLP 0154** (Active 2026-08-04): every dated gate is retired; the gates
  themselves stand.
- **LLP 0155** (Active 2026-08-04): who Expose is for; current-flagship
  hardware is a product requirement.
- **LLP 0157** (Active, revised 2026-09-26): the visceral checkpoint ladder.
  This is the owner-facing working track since 2026-08-04. It is a prioritized
  list, not a gate chain.
- Older spine: LLP 0005 (Rust), LLP 0104 (reference-phone exit criteria),
  LLP 0120 (D6 definition, Draft), LLP 0126 (machines and bench), LLP 0134
  (fleet safety).

## Active work

1. **LLP 0157 ladder on the Nothing Phone (4a) Pro fleet.** Every rung result
   so far is a temporary-boot (`fastboot boot`) `noncredit-diagnostic` image
   with module-signature enforcement off, except the rung-7b `boot_a` flash.
   None claims LLP 0137 item 12, LLP 0147 `DeveloperPixelProof` or LLP 0151
   credit (each rung record states this, e.g.
   `docs/exact-drm-pixel-runs/20260824T050029Z-n-black-rung6-fling-attended.md`).
2. **N-BLACK megapack demo** (LLP 0169, Active, 2026-10-06). One
   temporary-boot launcher image covering the proven native capabilities.
   Details in the [megapack section](#megapack-llp-0169).
3. **D6 on-device shell (LLP 0120) on N-CLEAR.** No terminal outcome is
   recorded and no LLP retires it. Its last gates passed were N0, E1, S1 and D4
   (run `011`, 2026-05-04). The old D3 blocker, "RM69260 video kickoff", is
   **obsolete as a display blocker**. The panel lights once the SGM38120 bias
   rails are powered (`docs/d6-fleet/runs/20260804T232040Z-n-silver-sgm-force-panel-lit.md`),
   and N-CLEAR has since presented Exact frames (rung 17, 2026-08-17; rung 16,
   2026-08-18). The integrated D6 shell image lineage (HID wrapper,
   `brightness-shell-setmaster-015`) was never rebuilt on that basis
   (`issues/20260809-nclear-display-discriminator-rebuild.md`, Open).

### Fleet (2026-10-06)

| Unit | Installed build | RAM | Role | Source |
| --- | --- | --- | --- | --- |
| N-CLEAR | `2601281407` | 12 GB | Telephony lane. Dual SIM: T-Mobile slot 0, Verizon slot 1 | LLP 0107; `docs/exact-drm-pixel-runs/20260823T0545Z-n-clear-rung17b-native-tmobile-ims-registered.md` |
| N-SILVER | `2601281407` | 12 GB (LLP 0169); LLP 0107 still says "TBD" | Audio, rung 10, megapack | LLP 0169 |
| N-PINK | `2602042215` | 12 GB | Wi-Fi/GPU rungs, acoustic peer | LLP 0107; LLP 0157 §13 |
| N-BLACK | `2603231635` | 12 GB | Rungs 6/12, megapack primary. Unlocked 2026-08-23 | LLP 0107; LLP 0169 |
| N-BLACK-CASE | EEA `2604241447` | 8 GB | Rung 7b, megapack | LLP 0107; LLP 0169 |

All five units are bootloader-unlocked (orange state).

### Per-front status

Status values: **works** (shown on device), **partial**, **blocked**,
**not started**. "Unit/build" is where the latest evidence ran.

| Front | Status | Unit / build | Latest evidence | Evidence path | Missing / blocker |
| --- | --- | --- | --- | --- | --- |
| Temporary boot | works | all five | 2026-10-06 | LLP 0169 §What the phones have shown | Non-credit diagnostic only; module signature enforcement off |
| Base image lineage | works | — | 2026-08-08 | `docs/exact-drm-pixel-runs/20260808T001422Z-n-silver-acm163-reproduced-build-attended-spotcheck.md` (rung 4) | The ACM-163 reproducible lineage is the base for every later image |
| Persistent rootfs (7a) | works | N-SILVER / 2601281407 | 2026-08-12 | LLP 0157 §7; LLP 0162 | `metadata` marker survived a power cycle. Bundle is on Builder 3, not in the repo |
| Untethered cold boot (7b) | works (one lineage) | N-BLACK-CASE / 2604241447 | 2026-08-23/24 | `docs/exact-drm-pixel-runs/20260823T234933Z-n-black-case-rung7b-untethered-cold-boot.md` | Stock restored after the run |
| Cable-free megapack images | **regressed** | all three megapack units | 2026-10-06 | `issues/20261006-megapack-cable-free-mode-boot-failure.md` (`354f968b`) | `final5-*-cold` images (`EXPOSE_CABLE_FREE=1`) bootloop, flashed or temporary. Stock `boot_a` restored |
| Update / recovery (7c) | not started | — | — | LLP 0157 §7c | A/B commit, rollback, factory reset, AVB trust-anchor Decision |
| Kernel | works | all | 2026-08-23 | LLP 0162 (kernel table); LLP 0157 | GKI `android-common-6.6` @ `3637f4904`, plus stock vendor modules (170–174-row closures). Nothing has published only a 6.1/SM7635 tree (`issues/20260817-rung10-…` §source analysis) |
| Display | works | all | 2026-08-04 first light; 2026-10-06 megapack | `docs/exact-drm-pixel-runs/20260805T011407Z-n-silver-exact-on-nothing-phone.md`; `docs/d6-fleet/runs/20260806T063000Z-stock-panel-supply-sequence.md` | Lit by `expose_sgm_force_regulators.ko` forcing rails with no load or sequencing; stock sequence is in DT but not implemented. The rung-7b recipe still loads the force path (`src/phase0/nothing-builtin-init/payload/expose-rung7b-n-black-case-cold-boot-target.rc`). Megapack: unverified, source not in `main` |
| Present rate / 120 Hz (rung 8) | partial | N-BLACK | 2026-10-06 | LLP 0169 §present path; `docs/d6-fleet/runs/20260804T232040Z-…` (120.3 Hz timing) | Timing generator measures 120.3 Hz. Megapack presents p50 15.4 ms (~60 Hz), CPU 420×933 scaled 3× |
| Brightness | works | N-BLACK | 2026-10-06 | LLP 0169 (extras: 25/50/75/100 %) | — |
| GPU composition (rung 15) | works (narrow) | N-PINK / 2602042215 | 2026-08-17 | LLP 0157 §15 | Turnip/KGSL composition byte-exact vs CPU. No GPU raster or zero-copy scanout. Not used by the megapack. Run record missing |
| Touch | works | N-SILVER, N-BLACK | 2026-08-06; soak 2026-10 | `docs/exact-drm-pixel-runs/20260806T212451Z-n-silver-real-touch-into-exact.md`; LLP 0169 (5,956-tap autopilot soak) | — |
| Scroll / fling (rungs 5, 6) | works | N-SILVER; N-BLACK | 2026-08-12; 2026-08-24 | LLP 0157 §5; `docs/exact-drm-pixel-runs/20260824T050029Z-n-black-rung6-fling-attended.md` | Tuning; `issues/20260823-n-black-case-scroll-overscroll-and-item-circulation.md` |
| On-screen keyboard (rung 12) | works | N-BLACK | 2026-08-24 | `docs/exact-drm-pixel-runs/20260824T052613Z-n-black-rung12-text-input-attended.md` | `issues/20260824-stage0-done-overlaps-text-keyboard.md` |
| Haptics | works | N-SILVER; megapack units | 2026-08-07 | `docs/exact-drm-pixel-runs/20260807T190921Z-n-silver-rt6010-stock-rtp-attended.md` | Uses a payload produced by the stock library (hapticdrv/RT6010 RTP) |
| Glyph | works (whole bank) | N-SILVER; megapack units | 2026-08-08 | `docs/exact-drm-pixel-runs/20260808T064711Z-n-silver-glyph-matrix-attended.md`; LLP 0169 table | No per-zone control. The armed controller is `0x21` on N-BLACK/N-BLACK-CASE but `0x20` on N-SILVER (`issues/20260808-glyph-0x21-client-unbound.md`) |
| Speaker (rung 11) | works | N-SILVER (2026-08-17); all three megapack units (2026-10-06) | 2026-10-06 | LLP 0157 §11; LLP 0169 | AGM/AudioReach native. Awinic speaker protection bounds loud or sustained playback by design. Run record missing; issue still Open |
| Earpiece / mic / call audio | partial | N-CLEAR | 2026-08-24 | `issues/20260823-rung17b-stage2-native-tmobile-call-audio.md` | Receiver graph verified unarmed (Image 210). The armed two-way Image 215 has never been run (held for an owner-attended acoustic run). No acoustic mic proof |
| Wi-Fi (rung 13) | works | N-PINK (2026-08-17); megapack units (2026-10-06) | 2026-10-06 | LLP 0157 §13; LLP 0169 (WPA2 and WPA3-SAE, `6f1c24ff`) | Rung-13 image used adjacent-build WLAN modules. Run record missing |
| Bluetooth (rung 18) | not started | — | — | LLP 0157 §18 | — |
| Cellular data (rung 17) | works | N-CLEAR / Verizon (2026-08-17); T-Mobile LTE on N-BLACK, N-BLACK-CASE, N-SILVER (2026-10-06) | 2026-10-06 | LLP 0157 §17; LLP 0169 tables | Megapack Cellular tile not wired, although LTE connects and fetches at boot (LLP 0169). Rung-17 run record missing |
| SMS (17c/17e) | partial | N-CLEAR / Verizon | 2026-08-23 | `docs/exact-drm-pixel-runs/20260823T021312Z-n-clear-rung17c-native-sms-delivered.md` | Native send delivered. Native receive and fleet round trip (17e) not done. No SMS over IMS on T-Mobile |
| VoLTE (17b) | partial | N-CLEAR | 2026-08-22 / 08-23 | `docs/exact-drm-pixel-runs/20260822T054314Z-n-clear-rung17b-native-ims-registered.md` (Verizon IMS, Image 180, service-770 DCM responder); `…20260823T0545Z-…tmobile-ims-registered.md` | T-Mobile outgoing call connects but is silent. No incoming call and no two-way audio. The Verizon line is not voice-provisioned (`…20260822T0900Z-…`) |
| Emergency calling (17d) | not started | — | — | LLP 0157 §17d | Needs a separate safety/carrier plan |
| Camera (rung 16) | partial | N-CLEAR / 2601281407 | 2026-08-18 | LLP 0157 §16 | IMX355 RAW10 preview frame matched by CWB readback. No ISP, capture or torch. Megapack tile not wired; Flashlight dropped (LLP 0169). LLP 0167 and the run record are missing |
| Sensors (rung 20) | unknown | N-PINK images (`…rung20-sensor-ui…-033`) | 2026-08-22 code | `49fa9c37` (host code); `@ref LLP 0168` in `tools/exact-native-host/src/main.rs` | No result recorded; LLP 0168 missing |
| GNSS (rung 19) | not started | — | — | LLP 0157 §19 | — |
| USB | partial | N-CLEAR | 2026-05-04 (host) | D4 run `011` (LLP 0120) | Gadget/ACM is the daily console. Host mode worked once (D4). No DisplayPort evidence. ACM re-enumerates ~10 s into a session (LLP 0169) |
| NFC | not inventoried | — | — | no repo evidence | — |
| Suspend / wake (rung 10) | **blocked (vendor)** | N-SILVER | 2026-08-25 | `issues/20260817-rung10-suspend-wake-attended-acceptance.md` (`dc77a7d8`, `7b38f514`) | Suspend entry solved. Resume hangs in the prebuilt `msm_drm.ko` DSI path ("Command transfer failed"). No host or userspace fix is possible; paused pending vendor display source |
| Power, thermal, charging, gauge, standby (9, 9b, 10b) | not started | — | — | LLP 0157 §9/9b/10b | Diagnostic rail forcing still on the display path |
| Verified boot | not started | all unlocked | — | LLP 0157 §7c; LLP 0068 | `avb_custom_key` support unknown; relock never attempted |
| Recovery / unbrick | partial | N-PINK (2026-04-27); N-SILVER readback (2026-08-06) | 2026-08-06 | LLP 0113; `docs/d6-fleet/runs/20260806T044529Z-n-silver-route-a-super-readback.md` | EDL works only with the third-party Filewale service package. Public programmers fail Sahara (LLP 0113 §2) |
| Debug | partial | — | 2026-10-06 | LLP 0169 §root causes | USB ACM console; `last_kmsg` via recovery. The ramoops reservation is safe on 12 GB units but kills the 8 GB N-BLACK-CASE before init. No UART; EUD not exercised (no repo evidence) |
| Fingerprint, TEE | research only | — | — | LLP 0012 | — |

**Image inputs.** The exact `2601281407` package was refused by Nothing on
2026-07-31
(`docs/d6-fleet/runs/20260731T090211Z-n-clear-2601281407-exact-package-unavailable-owner-report.md`).
It was replaced by N-SILVER EDL readbacks: slot A on 2026-04-14, and `super` +
`init_boot_a` on 2026-08-06, under Gate A-0 signed 2026-08-04
(`docs/d6-fleet/runs/20260804T113940Z-…-v2-device-sourced.md`). `2603231635`
comes from a local OTA payload, and `2602042215` from the Filewale unbrick
package (LLP 0113).

## Megapack (LLP 0169)

The megapack is one temporary-boot image for N-BLACK, assembled 2026-10-05/06
for a visiting Nothing executive (`9970a1c3`, `6197ecb9`). Its launcher tiles
are Tap & Feel, Scroll, Type, Sound, Wi-Fi and Brightness. Camera and Cellular
tiles exist but are not wired. Unattended validation passed on N-BLACK,
N-BLACK-CASE and N-SILVER (LLP 0169 tables).

- **Cable-free variant: broken.** The `final5-*-cold` images bootloop
  (`issues/20261006-megapack-cable-free-mode-boot-failure.md`). The demo runs
  instead as a tethered temporary boot of uncapped `-cold-diag`-style images,
  which keep running once unplugged.
- **Source is not in `main`.** The runner and bridge are in `main`
  (`scripts/megapack/`). The image build script, lab host and
  `scripts/build-final5-backup-tmp.sh` live only on builder-local branches on
  Builder 2/3 (LLP 0169 §How it is built; `megapack/integration`, `lab-feel`).
- The Android-hosted Expose apps (LLP 0166) are installed on the same phone.
  They are a different claim: Expose's renderer running on Android's OS.

## Non-hardware workstreams

| Front | Status | Latest | Evidence | Missing / blocker |
| --- | --- | --- | --- | --- |
| Host Rust product slice (`product/`) | active | 2026-09-29 | `product/` crates incl. new `backend-drm-linux-sys` (raw ioctl owner, `68ede264`, 2026-08-04) and `input-evdev` (`3ba8a5f5`). CPU text: Exposure Sans glyphs (`b1cc5a2b`), run shaping (`94fab63c`, 09-12), pixel-grid fitting (`f38e9f35`, 09-26), display-role fallback (`f360a126`, 09-29). Host-window gates passed 2026-07-25 (`docs/host-window.md`; `docs/host-window-runs/20260725T051642Z-ubuntu-24.04/`) | `main`'s exact-native-host does not build for Linux against the checked-in backends (`issues/20260823-exact-host-linux-backend-source-mismatch.md`, Open) |
| CI / `./dev check` (Workstream D) | red as of 2026-08-11; not re-run for this update | 2026-08-11 | `.github/workflows/check.yml`; `issues/20260811-input-file-identities-refreeze-drift.md` (Open) | Stale `INPUT_FILE_IDENTITIES` keep `python-exact-developer-runner` red. The verifier half was fixed (`96d22053`) |
| Exact / Exact Native host gates (LLP 0143, 0147–0150) | closed, Outcome 2 | 2026-07-27 | LLP 0149: terminal at Session A op 12 (`docs/exact-developer-pixel-runs/20260726T202050Z-ubuntu-24.04/`). LLP 0150: Session A passed, presenter install failed (`…/20260727T000021Z-ubuntu-24.04/`). LLP 0143: `docs/exact-native-host-runs/20260726T025650Z-credited-admission-outcome2/` | No Ubuntu `DeveloperPixelProof` and no successor attempt since 2026-07-27 (no commits under `docs/exact-developer-pixel-runs/`). The phone path supplies real-producer pixels only as noncredit |
| Expose UI layer on exact2, Android-hosted (LLP 0166, Draft) | research results in | 2026-10-03 | `exact2/` (`3f20bb10`, `ae656efb`); LLP 0166 §5 | Benchmarks against Views/Compose on two A069P phones under stock Android. Not an Expose OS boot path. LLP 0166's statement that the phones have no Expose display is stale (LLP 0169 follow-ups) |
| Typefaces (LLP 0158–0161, 0164, 0165) | active design work | 2026-09-29 | Exciting Black v18 and Lilt v10 (`19d9f6e9`, `7a50fee8`); Exposure Sans Original 10 (`dc087010`); LLP 0158 Active, others Draft | Program-relevant only through the CPU text path above. `issues/20260929-exciting-designer-finish.md` and `issues/20260914-exposure-original-03-…` Open |
| Expo/RN compatibility (Hermes/Fabric gate) | deferred | 2026-07-25 | `docs/hermes-fabric-host-gate.md` | Constrains future Expo claims only |
| Item 12 / Tier 3 stock-KMI qualification | partial | 2026-08-06 | `5fc33938`; `docs/d6-fleet/manifests/20260806-n-silver-2601281407-vendor_dlkm-modules-sha256.txt` | Exact-build modules extracted. The audit compiler still lacks the admission, sinks, governance, signature-policy and identity sections. Sink preconditions are unproven |

## Blockers (2026-10-06)

1. **Display resume (rung 10, and therefore standby and event wake).** The bug
   is in the source-less prebuilt `msm_drm.ko`. Fixing it needs vendor display
   source or a fixed module (`issues/20260817-rung10-…`, 2026-08-25).
2. **Cable-free megapack boot** (`issues/20261006-…`). Next step: temporary-boot
   `final5-nblack-cold` with the console restored and `EXPOSE_CABLE_FREE=1`.
3. **Megapack source not merged.** Builder 2/3 hold the only copy (LLP 0169
   follow-ups).
4. **Call audio and receive paths.** Image 215 waits on an owner-attended run;
   SMS receive and incoming calls are unstarted (`issues/20260823-rung17b-…`).
5. **Stock panel rail sequence.** Display depends on diagnostic forcing, which
   blocks rung 9 (`docs/d6-fleet/runs/20260806T063000Z-…`).
6. **Host build/CI hygiene.** Two Open issues listed above (Linux backend
   mismatch; identity refreeze).

## Next increments

- Root-cause the cable-free boot failure, then prove any flashed image with a
  physical power cycle on that exact image (`issues/20261006-…`).
- Merge the megapack branches into `main` (LLP 0169).
- Run Image 215 attended for two-way call audio. Port SMS and native receive
  to T-Mobile (17c/17e).
- Native-resolution GPU raster and zero-copy scanout to close rung 8
  (LLP 0169 follow-ups).
- Implement the stock panel supply sequence with loads, and drop forcing
  (rung 9).
- Write up the missing rung records and LLP 0167/0168 (see gaps).
- Keep rung 10 paused until vendor display source arrives.

## Support gates

- **Stage0 runner safety (LLP 0138 Workstream B items 1–11).** No status
  change is recorded since 2026-07-30. Write-capable payload rules remain.
- **Tier 3 item 12.** See the non-hardware table. Gate A-0 was signed
  2026-08-04; the 2026-08-05 cutoff was retired by LLP 0154.
- **Credit boundary.** Every ladder result is noncredit until item 12 passes.
  LLP 0151's immediate outcome (Exact pixels via Linux DRM, no Android
  userspace) has been demonstrated as noncredit since 2026-08-04
  (`docs/exact-drm-pixel-runs/20260805T011407Z-…`).
- **Destructive writes.** These need owner authorization per LLP 0151/0162.
  The megapack flash kit writes only `boot_a` (LLP 0169 §Flashing).

## Vendor (Nothing) asks

- 2026-07-31: Nothing refused to provide the `2601281407` service/full package
  (`docs/d6-fleet/runs/20260731T090211Z-…`).
- Drafted ask: `display-drivers` source or a fixed `msm_drm.ko` for the rung-10
  DSI resume defect (`issues/20260817-rung10-suspend-wake-attended-acceptance.md`,
  2026-08-25).
- 2026-10-06: the owner is in contact with Nothing's co-founder, who offered
  beta-program and driver access. This is from the owner's report; there is no
  repo record yet.

## Known doc gaps

Each item was checked against `354f968b` on 2026-10-06.

- **Missing rung write-ups.** LLP 0157 cites completion records for rungs 11,
  13, 15, 16 and 17 that are absent from the repo and from every branch
  (`docs/exact-drm-pixel-runs/20260817T181207Z-…rung11…`,
  `20260817T135813Z-…rung13…`, `20260817T215725Z-…rung15…`,
  `20260818T121348Z-…rung16…`, `20260817T200531Z-…rung17…`). No commits are
  dated 2026-08-17/18.
- **LLP 0167 (camera) and LLP 0168 (sensors) do not exist.** Both are
  referenced by `@ref` in `tools/exact-native-host/src/main.rs`. LLP 0157 §16
  says "See LLP 0166" for camera, but 0166 is now the exact2 UI-layer research.
- **Megapack source** is on Builder 2/3 branches, not merged (LLP 0169).
- **LLP 0157's rung table is stale against its own notes.** It still shows
  rungs 6 and 12 without completion and rung 11 as "weeks". The per-rung notes
  say 6 and 12 are complete (2026-08-24) and 11 complete (2026-08-17).
- **Rung-11 issue still Open.** `issues/20260812-rung11-audio-phase1-card-enumeration-blocked.md`
  says "Open (Phase 44)" and was last touched by `5773ef66` (2026-09-14). LLP
  0157 §11 cites a nonexistent `issues/closed/` copy, and the speaker works
  (LLP 0169).
- **Stale display doc.** `docs/nothing-phone-4a-pro-display-path-decision.md`
  was last changed 2026-05-03 and still describes the RM69260 kickoff blocker.
- **Stale fleet registry.** LLP 0107 lists N-SILVER capacity as TBD; LLP 0169
  says 12 GB.

## Evidence and recovery

- Ladder and per-rung evidence: LLP 0157; `docs/exact-drm-pixel-runs/`.
- Boot procedure: LLP 0162. Megapack runbook and flash kit: LLP 0169.
- Fleet: LLP 0107. Machines and bench: LLP 0126 (private operator detail in
  `docs/build-infrastructure.md`; do not publish).
- Recovery: LLP 0113 (Pink field guide), LLP 0103; `docs/d6-fleet/lanes/`.
- Historical D6/display evidence: `docs/d6-fleet/`,
  `docs/d6-on-device-shell-demo.md`.
