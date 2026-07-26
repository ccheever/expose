# LLP 0148 pre-execution blocker

**Outcome:** Reproducible blocker

**Boundary:** frozen implementation review, before implementation commit,
transfer, Ubuntu transaction, build, package mutation, presenter, or attended
session

Accepted LLP 0148 specified Ready operation 29 as
`ComputeLayout(0, 393, 852)`. The frozen implementation retained Expose's
fixed `320 x 240` viewport in the positive fixture, gate, real Exact session,
adapter, renderer, and Interactive frame. Pinned Exact transports that
caller-owned viewport into the counter root style and `ComputeLayout`.

An independent exact-hash review therefore returned `NOT READY`. Changing the
shared dimensions would also change Interactive, adapter, renderer, window,
and hit-testing behavior outside LLP 0148's Ready-only authority. No remote
transaction was started. The only bounded next experiment is a newly reviewed
and owner-accepted Plan that corrects the normative viewport identity while
leaving those shared dimensions unchanged.

`receipt.v1.json` is the canonical terminal record.
`source-trace.v1.json` records the pinned static proof.
`implementation-review.v1.json` records the frozen candidate and independent
verdict. `SHA256SUMS` closes this packet.

Validate from this directory:

```sh
shasum -a 256 -c SHA256SUMS
jq -e '
  .format == "exact-developer-pixel-proof-pre-execution-blocker-v1" and
  .outcome == "Reproducible blocker" and
  .failure.code == "READY_VIEWPORT_PLAN_MISMATCH" and
  .execution.remote_transaction_started == false and
  .execution.remote_mutation == false and
  .teardown.status == "NOT_APPLICABLE_NO_PROCESS_STARTED" and
  .llp_0143_credited_admission == false and
  .pinned_real_producer_host_credit == false and
  .retroactive_credit_permitted == false
' receipt.v1.json
```

This packet is integrity-valid static blocker evidence. The runner's full
`exact-developer-pixel-proof-v1` validator is intentionally inapplicable:
calling `run` merely to manufacture its started schema would have crossed the
known-invalid LLP 0148 execution boundary.
