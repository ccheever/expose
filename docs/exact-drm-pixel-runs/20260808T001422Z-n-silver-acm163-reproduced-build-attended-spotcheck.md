# N-SILVER attended spot-check of the reproduced ACM-163 build (rung 4)

**Run:** 2026-08-08T00:14:22Z

**Device:** N-SILVER, serial `00339362A000940`

**Image:** the Builder 2 reproduction of
`bootimg-exactphone-n-silver-rt6010-stock-rtp-from-acm163-185`, built by the
pinned path in `docs/nothing-acm163-reproducible-build.runbook.md`

**Image SHA-256:**
`17c5c9410e67e8b5ffea165c7a5bcefcf5906b123f5630908c8f63d837cdf816`
(byte-identical to the artifact the owner felt haptics from on 2026-08-07)

**Artifact provenance:** rebuilt 2026-08-07T22:27:05Z on Builder 2
`expose-builder-pixel` (EPYC 9454P) from pinned inputs; staged
Builder 2 → operator Mac → Minisforum with SHA-256 verified at every hop
(`/home/ccheever/rung4-reproduced-spotcheck/boot.img`, provenance note
alongside). The attended runner independently re-verified the pinned SHA-256
before booting.

**Evidence directory:**
`ccheever@100.126.225.7:/home/ccheever/n-silver-rt6010-stock-rtp-185/runs/20260808T001422Z`

## Outcome

Rung 4 is complete. The reproduced artifact — not the original build — was
temporarily booted on N-SILVER and repeated the full proof with the owner
present: 21 genuine `fts_ts` taps committed through Exact, each with one
bounded RT6010 stock-RTP pulse, on Exposure Sans text. The owner reported all
three observations positive: real curved text, the count advancing under his
finger, and a felt click on each accepted tap ("yep all looks good"). Two
pointer downs missed the button and were retryable, per the established
envelope.

Because the artifact is byte-identical to the image that already produced all
three results, this run was a confirmation of the pinned construction path,
not a new interaction experiment. That is exactly what the rung asked for: a
clean, pinned, documented build path that reproduces the known-good boot and
repeats tap, text, and haptic proof.

## Decisive evidence

- `text_rasterizer_selected=yes`
- `real_touch_exact_transaction_passed=yes`
- `rt6010_stock_rtp_armed=yes`
- `haptic_software_pulse=rt6010-rtp-playback-confirmed-stopped`
- `accepted_exact_taps=21`, `missed_pointer_taps=2`
- `payload_done script=/expose-rc lines=76 failures=0`,
  `stage0_payload_exit ... status=0`
- owner physical report: text, count advance, and per-tap buzz all confirmed

## Claim boundary and recovery

The artifact remains stage0 noncredit with the
`2603231635-plus-exact-2601281407-touch-haptics-config` module-archive
mismatch explicitly acknowledged. Reproducibility makes that mismatch stable
and auditable; it does not resolve it. No LLP 0137 item 12, LLP 0147
developer-pixel, or LLP 0151 credit is claimed.

The image was temporarily booted and never flashed. The runner returned
N-SILVER to stock; post-run checks read state `device` and incremental
`2601281407`.

## Consequences

- The rung-1 construction path retirement recorded in
  `issues/20260807-rung4-initramfs-regression.md` stands, now backed by a
  hardware confirmation of its replacement.
- Follow-ups remain open in that issue: a permanent home for the ACM-163
  `.config`/`abi_symbollist.raw` pins, and the short-cmdline discriminating
  rebuild of the retired path's payload.
