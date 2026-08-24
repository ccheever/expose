# N-BLACK-CASE rung 7b: untethered cold boot

**Date:** 2026-08-23/24 UTC
**Device:** N-BLACK-CASE (`00333366J002730`, Nothing Phone (4a) Pro Black
8/128, EEA `2604241447`), Bones USB `2-1.1`
**Candidate:** `rung7b-cold-boot-012.img`, size `100663296`, SHA-256
`fb7c6b002649a22658185c19d21e22bb4b21b967b7cb3dcee961fa500e392377`
**Runner:** `scripts/run-n-black-case-rung7b-attended.sh`
**Evidence:**
`/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-black-case-7b/bundles/`
on Bones
**Result:** LLP 0157 rung 7 stage 7b passed; exact stock restored
**Credit ceiling:** stage0/noncredit. This is not LLP 0137 item 12, LLP 0151
on-device credit, `DeveloperPixelProof`, or rung 7c.

## Result

N-BLACK-CASE reached the Expose direct-scroll list after the owner physically
powered the phone off, disconnected USB, and pressed Power. No host command
occurred between power-off and the on-panel observation. The owner's report
was: “i saw the list on N-BLACK-CASE.” That is the human oracle required by
LLP 0162 §6.5 and completes the untethered-cold-boot half of rung 7.

The bounded candidate then returned to bootloader fastboot. The runner wrote
the exact published `2604241447` stock image back to `boot_a` and verified the
full stock fingerprint, slot `a`, stock kernel fragment, unlocked state, boot
completion, and battery level `100`.

## Candidate 012

Candidates through 010 carried a host-native x86-64 Exact gate and could not
execute on the AArch64 phone. Candidate 011 corrected that architecture but
its static gate tested the host-owned DONE hit before authenticated scroll
routing, so a real first contact could end the session. Candidate 012 changes
one AArch64 instruction in that device-proven host: the `tbnz` at file offset
`0x36d584` becomes `nop`. The deterministic, input-hash-pinned transform is
`scripts/patch-n-black-case-rung7b-disable-done.py`.

The resulting static host SHA-256 is
`481942b60afe22faa08e554657e9beaf69c52de8f775c43d32c51529adb0a262`.
Candidate 012 otherwise retains candidate 011's init
(`b1bfca815bd13481c464cd66d9162e8316bae677a0afb22e5471f0b9da7ed0b8`),
payload
(`ff098ca9ab2e428cea1c9406dd3c31c0893a02ba022ec4f1f77ed84b25ac98b9`),
static AArch64 payload tool
(`a19562f8013a6efe8a6a677c3fefd9853183abb58465a98b0e8011b216dd7a03`),
exact `2604241447` donor, and 174-row installed-release module closure.

## Evidence sequence

| Phase | Bundle | Evidence |
| --- | --- | --- |
| Attended temporary validation | `20260823T234301Z-temporary-boot` | Owner saw the list move under real drags. ACM recorded 367 accepted scroll events, including 348 `moved` events, and 396 accepted atomic DRM submissions with no `result=failed` or `error=` record. Candidate returned to fastboot after 339 seconds and exact stock was verified. `summary.txt` SHA-256 `045feb39b8a2cedc49b7b437c0881dfdef951a30881113689c2ee276d9d2f6a5`; `acm.log` SHA-256 `ddba2d2655937298565d14a7a4bbb675eaa2d712f8dea73e6620d99364efd6da`. |
| Persistent install | `20260823T234933Z-flash` | Serial, product, slot, lock state, bootloader-fastboot state, `boot_a` size, candidate hash, stock hash, fingerprint, kernel, and battery were rechecked. The only mutation was `fastboot -s 00333366J002730 flash boot_a <candidate>`. `summary.txt` SHA-256 `63e3ef5e66ef6abf627a33086d64e94c8dc94a57200ad79c95ebb4d6b49c0b91`. |
| Human boundary | host-command-free interval | Owner selected Power off, disconnected USB, pressed Power, and observed the Expose list on the built-in panel. |
| Exact-stock restore | `20260824T000636Z-restore` | The only mutation was the exact stock `boot_a` write, SHA-256 `9fd6503e2e8fd464b76cb1ce890050be2d0f8dec725bca86fdf935dac484beb6`. Android returned as build `2604241447`, slot `a`, fingerprint `Nothing/FroggerProEEA/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2604241447:user/release-keys`, with kernel fragment `6.6.92-android15-8-g3637f4904cf5-ab13944661-4k`. `summary.txt` SHA-256 `605212a212026f23805671d3a3d7df674153e57280fad6348f0986ac7b5000b9`. |

## Interaction caveat

During temporary validation the owner reported that upward drag approximately
scrolled the list, while downward drag appeared to move the whole scroll view
and items circulated oddly. This does not negate stage 7b's cold-boot oracle,
but it is not a polished direct-manipulation result. Follow-up is tracked in
`issues/20260823-n-black-case-scroll-overscroll-and-item-circulation.md`.
