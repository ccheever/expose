# LLP 0117: Alternative Reference Device Candidates

**Type:** Research
**Status:** Draft
**Systems:** Device Support, Hardware, Telephony, Camera, Graphics, Distribution
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-28
**Related:** LLP 0058, LLP 0059, LLP 0087, LLP 0088, LLP 0091, LLP 0099, LLP 0105, LLP 0107, LLP 0108

## Summary

The Nothing Phone (4a) Pro was selected as the Expose reference device in part by exclusion — it sits at a near-optimum of bootloader openness, Qualcomm + Turnip GPU, QMI/QRTR modem path, and a flagship-feeling product optic. Bring-up has been harder than hoped (LLP 0107, LLP 0114), so it is worth recording what the realistic alternatives look like before any future re-evaluation, and worth doing it on file rather than as chat so the comparison is reproducible.

This document evaluates three alternative device families against the Three Bars framework from LLP 0091:

- **Fairphone 5** — easiest device on Bars A/B and the friendliest OEM, but loses on perf and flagship optic.
- **Sony Xperia 1 V / 1 VI** — only candidate that could plausibly match the Nothing as a flagship target, but the post-unlock camera-key penalty directly attacks LLP 0091's flagship-camera bar.
- **OnePlus 6T (SD 845)** — a Linux-mobile reference *bench device*, not a viable 2026 product.

The bottom-line recommendation is to **keep the Nothing Phone (4a) Pro as the primary** but to:

1. Schedule a small probe to measure the actual post-unlock camera penalty on a current Xperia, since that single fact decides whether Sony is a serious flagship alternative.
2. Treat the Fairphone 5 as the leading candidate for a *second* Qualcomm device that proves the abstraction boundaries hold (per LLP 0091 Phase 2), not as a primary replacement.
3. Treat OnePlus 6T as an optional bench reference, useful where the goal is validating Mesa/Turnip or telephony stack pieces independent of bring-up risk.

## Why this question is worth writing down

Three properties of the Nothing Phone (4a) Pro have made it the right reference device:

- bootloader unlock works without OEM cooperation
- the SoC sits in the Qualcomm + Adreno + Turnip lineage, so the open Vulkan path is real
- QMI over QRTR is the only realistic open telephony base for a phone today

The main schedule risk is therefore not "wrong device family" but "this individual unit / fleet has been less cooperative than hoped" — see LLP 0107 (device fleet status) and LLP 0114 (cross-machine boot probe plan). That is a different problem from picking a different device, but it makes the question worth writing down explicitly so the alternatives are not re-evaluated from scratch under schedule pressure.

The framing this document uses is the same as LLP 0091:

- **Bar A** — boot and render
- **Bar B** — real phone viability (calls, VoLTE, suspend, battery, camera, audio routing)
- **Bar C** — supported-product viability (firmware path, certification, maintenance)

Plus one explicit *product-optic* dimension that LLP 0091 mentions but does not score: whether the device looks and feels like a serious 2026 flagship. Expose is not a hobbyist OS; the reference device must read as such.

## Candidate 1: Fairphone 5

**SoC:** Qualcomm QCM6490 (industrial variant of Snapdragon 778G+, 6 nm)
**GPU:** Adreno 642L — Turnip-class
**Display:** 6.46" OLED 90 Hz
**Camera:** 50 MP main + 50 MP ultrawide; competent but not flagship-class
**Other:** headphone jack, microSD, user-replaceable battery, IP55, 5-year warranty, 8+ year SW commitment

### What is genuinely good for Expose

- Officially unlockable bootloader using a Fairphone-supplied unlock code — this is a *blessed* path, not a tolerated one.
- Multiple third-party OS vendors ship official builds (/e/OS, CalyxOS, iodéOS), proving the unlock and re-flash path is durable.
- The OEM is genuinely on the side of alternative-OS work in a way that is rare among phone makers.
- Long device lifetime fits the Expose brand — the device will still be receiving Fairphone-tier security updates years into Expose's life.
- QCM6490 sits in the same Adreno + Turnip lineage as the Nothing's SD 7s Gen 3, so the GPU work largely transfers.

### Where it loses against the Nothing

- **Performance:** mid-range industrial SoC. Acceptable for a daily driver, weak as a flagship reference.
- **Camera:** noticeably below 2026 flagship expectations; cannot anchor LLP 0091's flagship-camera bar.
- **Modem maturity:** QCM6490 is less battle-tested in mainline / community work than the SD 7-series, even though the QMI/QRTR fundamentals are the same.
- **Product optic:** a Fairphone reads as principled-but-modest. That is a plus for sustainability messaging and a minus for "Expose is a credible alternative to iPhone and Pixel."

### Realistic role

Best as a **second Qualcomm device** that proves Expose's `ModemBackend` / `CameraBackend` / `AudioRoutingBackend` abstractions hold across two SoCs and OEM stacks (per LLP 0091 Phase 2). Not a primary replacement.

## Candidate 2: Sony Xperia (Open Devices line)

**Likely candidates:** Xperia 1 V (SD 8 Gen 2), Xperia 5 V (SD 8 Gen 2), Xperia 1 VI (SD 8 Gen 3)
**GPU:** Adreno 740 / 750 — Turnip-class
**Display:** flagship OLED, 4K on the 1-series
**Camera:** flagship class *stock* — Sony's image processing is one of the strongest stories on Android
**Other:** headphone jack, microSD, audio quality emphasis

### What is genuinely good for Expose

- Sony runs the only real OEM-blessed **Open Devices** program — published AOSP build instructions, kernel sources, official unlock path.
- Adreno + Turnip path is solid.
- Flagship hardware: the device by itself is a credible "this is a serious phone" object.
- Sony has historically merged community kernel work upstream and behaves well on documentation.

### The critical caveat

**Unlocking the bootloader on Xperia wipes DRM keys, which Sony uses for camera tuning data.** Post-unlock the camera output degrades — in practice this has shown up over many years as:

- loss of Sony's bundled image-processing pipeline
- weaker low-light and HDR behavior
- color-science differences relative to the locked-bootloader stock experience

Severity varies by model and generation, but it is a documented and persistent complaint. Given LLP 0091's flagship-camera bar (§"What Is Truly Existential Right Now", item 3), this directly attacks a load-bearing requirement.

This is the single fact that decides whether Sony is a serious alternative or not.

### Other risks

- Sony's modem stack is Qualcomm but their HALs and firmware bundling are their own thing; the QMI/QRTR work that transfers from Nothing → Fairphone may transfer less cleanly to Xperia.
- Lower postmarketOS daily-driver maturity than the OnePlus 6T-class devices.
- US carrier certification and band coverage are weaker than Pixel / Samsung / Nothing.

### Realistic role

The only candidate in this document that could plausibly **replace** the Nothing as the flagship reference target — *if and only if* the camera-after-unlock penalty is empirically tolerable on a current model. That is a measurement, not an opinion. Recommended next step: a bounded probe (see Open Questions).

## Candidate 3: OnePlus 6T (Snapdragon 845, 2018)

**SoC:** Snapdragon 845
**GPU:** Adreno 630 — fully mature Turnip support
**Modem:** QMI/QRTR with broad mainline kernel coverage
**Camera:** dated by 2026 standards
**Other:** original OnePlus generation when the company actively encouraged unlocking

### What is genuinely good

- Probably the most mature Linux-mobile phone in existence: mainline kernel support, mature Mesa/Turnip, postmarketOS daily-drivers exist, telephony works, suspend works.
- The historically cleanest device for testing stack pieces in isolation.

### What disqualifies it as a product target

- Seven-year-old hardware. Aged camera, no 5G, batteries are EOL on most units, performance below 2026 mid-range.
- No serious 2026 product can be built on it.

### Realistic role

A **bench device**, not a target. Useful where the goal is validating Mesa/Turnip or QMI behavior independent of bring-up risk on the primary device. Borrowing one for the build lab is cheap and sometimes diagnostic.

## What about newer OnePlus

OnePlus's later devices (OnePlus 9, 10, 11, 12, 13) are flagship-class on hardware but:

- Bootloader unlock policy has tightened, region by region. Some models are effectively unlock-hostile in some regions.
- Mainline kernel and Mesa coverage is sparser than the SD 845-era devices.
- OEM stance is indifferent at best.

A current OnePlus device is therefore not easier than the Nothing; it is harder, with fewer of the upsides. Not pursued in this document.

## Scoring against the Three Bars

| Device | Bar A: boot + render | Bar B: real phone | Bar C: supportable | Flagship optic | OEM stance |
|---|---|---|---|---|---|
| **Nothing 4a Pro** *(current)* | High (Adreno + Turnip, unlock works) | Medium (QMI mature; bring-up in progress) | Medium | Modern, design-forward | Neutral |
| **Fairphone 5** | High | Medium-low (modest perf, less proven QCM6490 modem maturity) | Higher than most (long SW life, blessed unlock) | Principled, not flagship | **Friendly** |
| **Xperia 1 V / 1 VI** | High | Medium-high *if camera survives unlock*, low if not | Medium (US carrier weakness) | **Flagship** | **Friendly** |
| **OnePlus 6T** | High (most mature) | Medium for an old device, unsuitable as 2026 product | Low (EOL) | None — bench only | Indifferent |

## Recommendation

Keep the Nothing Phone (4a) Pro as the primary reference device. The cost of switching primary devices mid-bring-up is high, the alternatives all carry their own risk surfaces, and the Nothing's hardest blockers are unit / fleet operational issues (LLP 0107, LLP 0114) rather than fundamental device-family problems.

Adopt the following positioning for the alternatives:

1. **Fairphone 5** — the leading candidate for a planned *second* Qualcomm device once Nothing reaches Bar B. Its main role is to keep the abstraction boundaries honest before any MediaTek work is attempted (per LLP 0091 Phase 2 / Phase 3).
2. **Xperia 1 V / 1 VI** — promote to "serious alternative" only after a deliberate measurement of the post-unlock camera penalty on a current model. Until that measurement exists, treat as an interesting research target, not a contingency plan.
3. **OnePlus 6T** — optional bench reference. Acquire one when stack-isolation diagnostic value justifies it.

## Open Questions

1. **Xperia post-unlock camera measurement.** What is the actual perceptual delta between locked-bootloader and unlocked-bootloader Xperia 1 V / 1 VI camera output in 2026? Is it a deal-breaker against LLP 0091's flagship-camera bar, or is it a manageable v1 cost?
2. **QCM6490 modem maturity.** How close is the QMI/QRTR + rmtfs stack on QCM6490 to the SD 7s Gen 3 baseline? Is "Fairphone is the second Qualcomm device" cheaper than "another SD 7-class device"?
3. **MediaTek tradeoff.** If the goal is *strategic scale* (LLP 0091 Phase 3) rather than *abstraction validation* (Phase 2), does the second-device slot belong to a MediaTek device instead of a Fairphone? These are different programs, and conflating them is the failure mode this document is trying to avoid.
4. **Trigger condition.** What concrete Nothing Phone failure mode would justify revisiting the primary-device choice? This document assumes the answer is "almost none" — but writing the trigger down explicitly would prevent the question from being re-litigated under schedule pressure.
