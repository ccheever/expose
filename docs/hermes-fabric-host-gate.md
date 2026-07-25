# Bounded Hermes/Fabric Host Gate

<!-- @ref LLP 0138#bounded-hermesfabric-gate — this pre-registration fixes
the five-person-day proof boundary before dependency acquisition or integration
work starts -->

**Status:** closed under LLP 0138's permitted Outcome 2; the host/static
checkpoint is complete and the runtime round trip is deferred

**Owner:** Charlie Cheever, with agent implementation support

**Total proof budget:** closed at 1.44 person-days; 3.56 days were unspent and
released

**Phone/device scope:** none

This gate asked one narrow question: can a pinned Hermes/React Native Fabric
component render into an app-runtime-owned surface that the Expose host
composites, receive one input event through the Expose input boundary, run
application logic, and produce a visible state change?

It is Expo-tier substrate evidence under LLP 0141. It is not an Exact-kernel
experiment, a phone display result, or a substitute for N-CLEAR D3/D6. Its
closure gates only a future supported Expo/React Native compatibility claim;
it does not gate core Expose, Exact, or Exact Native releases.

## Outcome-2 disposition

The permitted Outcome 2 is the checked-in host-runnable verifier, preflight,
synthetic integration boundary, and negative fixtures that stop reproducibly
at the earliest named boundary: **pinned upstream dependency/build**. The
runtime evidence class remains `SyntheticNonCredit`; no complete
Hermes/Fabric/Yoga round trip is claimed.

- **Observed:** the exact frozen inputs and activation fence are enforced, but
  the four derived artifact identities remain `UNSET`.
- **Expected for a runtime claim:** a reviewed derived image and dependency
  closure, followed by the pinned C++ Fantom/HBC runner, descriptor freeze,
  Yoga mount extraction, and process-bound Expose handshake.
- **Owner:** Charlie Cheever.
- **Next experiment if separately reauthorized:** perform a fresh build-host
  capacity and executor check, produce the exact derived OCI layout and
  allowlists, activate the fence in one reviewed change, then run the retained
  round-trip recipe below.
- **Dated follow-up:** 2026-08-12, as an owner decision on whether to allocate
  a new gate. The date does not automatically reopen this closed budget.

## Effort accounting and admission

One person-day is eight person-hours. Every gate-directed source read, design,
dependency operation, build, implementation, test, review, and debug session
counts. Human and agent time both count; concurrent workers are summed rather
than collapsed to wall time. Waiting for authorization or an external state
change does not count.

The ledger is append-only after this draft first becomes a committed artifact:
never rewrite an earlier charge; add a correction row. The first row is a
conservative reconstructed charge for the pin/reuse research, drafting, and
parallel reviews already performed after the deterministic base existed. This
closes the loophole where useful “preparation” silently sits outside the
five-day cap.

| Date (UTC) | Work | Workers | Person-hours | Cumulative days | Remaining days |
|---|---|---|---:|---:|---:|
| 2026-07-25 | RN/Hermes/Fantom pins, local reuse audit, gate draft and reviews | Codex plus delegated agents | 4.0 | 0.50 | 4.50 |
| 2026-07-25 | Offline pin/artifact verifier, builder admission probe, and pinned-image/source inspection | Codex plus delegated agents | 1.5 | 0.69 | 4.31 |
| 2026-07-25 | Synthetic non-credit Fabric adapter, framed protocol, input causality, scene teardown, and negative fixtures | Codex plus delegated agent review | 2.0 | 0.94 | 4.06 |
| 2026-07-25 | Verifier hardening, mandatory-gate integration, reconciliation, and review reserve | Codex | 0.5 | 1.00 | 4.00 |
| 2026-07-25 | Dual fail-closed review and supply-chain/executor hardening | Codex plus delegated agent review | 1.0 | 1.13 | 3.87 |
| 2026-07-25 | Final provenance, exact-checkout, local-executor, and activation-fence review/fixes | Codex plus delegated agent review | 1.5 | 1.31 | 3.69 |
| 2026-07-25 | Raw-byte/type/mode source attestation and local-export compatibility closure | Codex plus delegated agent review | 1.0 | 1.44 | 3.56 |

```text
budget_accounting_started_at=2026-07-25T03:00:00Z (conservative reconstructed bound)
dependency_or_build_started_at=
execution_start_commit=8e5bbf75e412519f45337993e7cccda8eb53fb78
operator=Codex under Charlie Cheever
person_days_used=1.44
person_days_remaining=0.00 (gate closed; 3.56 unspent days released)
```

Admission requires:

1. Scenario v2 has an attended M5 observation showing readable `EXPOSE`,
   `OK`, and input-driven `ACK`. **Satisfied 2026-07-25T03:37:58Z**; see
   `docs/host-window.md`.
2. The host-window implementation is committed, and the experiment starts from
   a clean checkout of that exact commit.
3. The Ubuntu 24.04 Xfce/X11 host-window run in
   `docs/host-window-linux-validation.md` has passed, or the owner records why
   the independent Hermes/Fabric build environment is admitted first. In
   either case, no adjacent Linux release silently substitutes. **Satisfied
   by attended run `20260725T051642Z`; see
   `docs/host-window-runs/20260725T051642Z-ubuntu-24.04/`.**
4. The exact upstream identities below are present and verified before build.
5. Use of an `expo-build-*` host follows the project's standing build-host
   authorization: each dispatch still requires a fresh capacity,
   repository-state, and platform check. Normal project-scoped dependency,
   package/tool, OCI, build, and verification work is covered without
   per-host approval. No phone is connected or addressed.

The pre-registered latest admission/start date was **2026-08-03**, with an
Outcome-2 deadline of **2026-08-05**. Outcome 2 instead closed early on
2026-07-25 at the dependency/build boundary. These historical dates no longer
authorize acquisition, provisioning, or execution.

## Frozen upstream identities

The gate pins the latest published stable release reviewed on 2026-07-24, not
an RC, nightly, moving branch, or newly created unpublished patch tag:

```text
react_native_tag=v0.86.0
react_native_tag_object=72258ddf7b0b795bbafcbeb5930620b6500c7a06
react_native_commit=a632f9efe24bac8b3a113c78469948f55bde0f5d
react_native_package=0.86.0
react=19.2.3
hermes_variant=v1
hermes_tag=hermes-v250829098.0.14
hermes_commit=cb5bb3342f43d378cc2653e2ac9077a282b97637
hermes_compiler=250829098.0.14
hermes_bytecode_version=98
yarn=1.22.22
node=22.14.0
android_compile_sdk=36
android_target_sdk=36
android_build_tools=36.0.0
android_ndk=27.1.12297006
android_gradle_plugin=8.12.0
cmake=3.30.5
linux_build_image=reactnativecommunity/react-native-android
linux_build_image_index=sha256:24ca7ab5a70ec0b78a81bdc5eeea5924c2531531d53971b6f2321aff08446c36
linux_amd64_manifest=sha256:10ab6f44862b9fb9c1c64fb94566ce9f3c11f5a016f9061ef1a38f30a6bcc76f
rn_yarn_lock_sha256=bdec14f873dacabff123ec077883a90f2a15271f68353dc1060f9ebc4ddf339d
gradle=9.3.1
gradle_wrapper_properties_sha256=a180163249c7252412ddaee1c7adcf59f6494b1183136f690fbd9a3b8aaed00e
gradle_distribution_sha256=b266d5ff6b90eada6dc3b20cb090e3731302e553a27c5d3e4df1f0d76beaff06
derived_build_image_digest=UNSET
derived_toolchain_probe_sha256=UNSET
gradle_verification_metadata_sha256=UNSET
native_tarball_manifest_sha256=UNSET
```

React Native's version page identifies 0.86 as the latest stable/active line,
and the published `v0.86.0` release resolves to the pinned source commit:

- <https://reactnative.dev/versions.html>
- <https://github.com/react/react-native/releases/tag/v0.86.0>
- <https://github.com/react/react-native/commit/a632f9efe24bac8b3a113c78469948f55bde0f5d>

React Native 0.86.0 pins Hermes V1 and its matching compiler in the release
tree:

- <https://github.com/react/react-native/blob/v0.86.0/packages/react-native/sdks/.hermesv1version>
- <https://github.com/react/react-native/blob/v0.86.0/packages/react-native/package.json>
- <https://reactnative.dev/architecture/bundled-hermes>

The release also contains `hermes-v0.17.0` as the legacy opt-out. It is not
admitted here: React Native 0.84 made Hermes V1 the default, and this gate must
not accidentally test a different engine variant. A `v0.86.1` tag appeared on
the review date without a published GitHub release; it is deliberately not
substituted. Any repin requires an explicit edit to this document before the
first dependency/build operation; its review effort is charged to the ledger.

The Node pin is the default in React Native 0.86.0's checked-in setup action;
the Yarn pin comes from its root package manifest. Android, NDK, AGP, and CMake
values come from the pinned release's version catalog and Fantom build file:

- <https://github.com/react/react-native/blob/v0.86.0/.github/actions/setup-node/action.yml>
- <https://github.com/react/react-native/blob/v0.86.0/package.json>
- <https://github.com/react/react-native/blob/v0.86.0/packages/react-native/gradle/libs.versions.toml>
- <https://github.com/react/react-native/blob/v0.86.0/private/react-native-fantom/build.gradle.kts>

The OCI index and Linux/amd64 manifest above are the exact resolution of the
official workflow's otherwise-floating build image on 2026-07-24. The image
configuration reports source revision
`d806ca5f91ca2f723f913c494e8141a5361092a1` and creation time
`2026-06-19T09:44:07Z`. Execution uses the digest, never `:latest`.

Static inspection also proves that the pinned upstream image is not itself the
admitted build environment: it contains Android platform/build-tools 37 rather
than the frozen 36/36.0.0 pair, lacks packages required by the pinned Fantom
action, and caches `fmt` 11.0.2 while React Native 0.86.0 requests 12.1.0.
Therefore the derived image is mandatory rather than an optional optimization.

The first charged dependency step creates a derived image with exact package
versions instead of replaying the upstream action's moving `apt update`. It
fills `derived_build_image_digest` before the React Native build. A checked
input manifest must also verify the pinned RN `yarn.lock` before
`yarn install --frozen-lockfile`, the Gradle wrapper and official distribution
checksum, Gradle dependency verification metadata, every native tarball
URL/SHA-256, and the Hermes source/artifact ref. The actual build consumes only
that manifest and content-addressed cache. Capturing hashes after an
unconstrained build does not qualify.

## Current implementation and stop boundary

The checked-in host/static slice deliberately stops before dependency
acquisition:

- `tools/hermes-fabric-gate/input.lock` and `verify.py` duplicate and verify
  every reviewed pin, including Hermes bytecode version 98. `static` phase is
  offline. Exact source checks bind the canonical Git top level, reject
  modified/untracked/ignored/index-bypass state, symlinks, and gitlinks;
  require regular-file/executable-mode parity; and hash every raw tracked
  worktree file against the index without clean filters. Static mode rejects
  build-only artifact arguments.
- The artifact-schema validators require the pinned Gradle ZIP, actual
  content-addressed Gradle/native artifact closures, the pinned base registry
  index/layout, and a structurally loadable derived layout whose exact layer
  prefix is that base. They verify every tar layer and config `diff_id` plus a
  digest-bound candidate toolchain record. These validators are framework,
  not provenance: the four dynamic pins remain duplicated reviewed `UNSET`
  values, and a separate false activation fence prevents `build-ready` even
  after lock/code pin edits. Activation requires an exact-image producer,
  source-derived Gradle/native allowlists, and an end-to-end positive/tamper
  fixture in the same reviewed change.
- `builder-preflight.sh` is read-only and fixture-tested. The 2026-07-25
  observation on `expo-build-1000` found Ubuntu 24.04 x86_64 with ample
  CPU/RAM/disk and the native compiler tools, but did not find Docker, Podman,
  Buildah, nerdctl, or an equivalent executor at that time. The host reported
  the AppArmor unprivileged-user-namespace restriction enabled and the
  independent ephemeral `unshare` probe failed; the probe does not claim that
  AppArmor is the unique cause. This is a historical, exact-run observation,
  not a claim about the host's current executor availability or capacity.
  Static mode can only report candidates and never admits one; a separate
  explicit active mode must perform and export an actual network-disabled,
  `FROM scratch`, `linux/amd64` build. Docker is bound to the validated local
  Unix socket, isolated config, and local default builder and verifies a
  rootfs export; Podman is forced non-remote and verifies an OCI-archive
  export. Command-contract fixtures cover those controls and the build/export
  arguments. This is executor preflight, not derived-image acquisition.
- `product/fabric-adapter` is an Expose-owned, local, length-delimited boundary
  for the exact synthetic two-node proof shape. It admits only the five frozen
  mutation classes, one owner/root/surface, one router-issued event, one
  successful `click` frame, one handler acknowledgement in the same newer
  mount, synchronized `READY`/`ACK` pixels and semantics, and a final ordered
  Remove/Delete teardown. Malformed ordering, cross-owner use, unknown
  descriptors, extra events, topology drift, frame corruption, and pipe-write
  failure stop atomically or poison the session.
- The only implemented runtime evidence class is `SyntheticNonCredit`. These
  fixtures prove the Rust rejection boundary; they cannot report gate `PASS`.
  A creditable class remains impossible until the pinned C++ runner is spawned
  and process-bound, the real source/HBC and descriptor-manifest bytes are
  externally hashed, and actual Fabric/Yoga mount and handler records traverse
  the protocol.

The Outcome-2 stop boundary is therefore **pinned upstream dependency/build**.
The work stopped before any remote mutation: no source clone, package install,
image pull/build, Yarn/Gradle resolution, or Fantom compile started. Only the
read-only preflight ran. No current executor blocker is asserted.

If the owner later authorizes a new runtime gate, first perform the standing
project capacity/repository/platform checks. Then install or otherwise provide
an admitted OCI executor on the selected build host, build and retain the
reviewed derived OCI layout, implement the exact-image toolchain producer,
derive and retain source-based Gradle/native allowlists and closures, add the
activated end-to-end fixture, and fill the four `UNSET` values while removing
the explicit activation fence in one reviewed change before compiling. This
paragraph is a retained reactivation recipe, not active authorization.

## Baseline: prove the pinned upstream stack

Use React Native's experimental Fantom runner as the fastest reproducible
baseline. Fantom runs JavaScript on Hermes with the cross-platform Fabric,
Yoga, C++ TurboModule, and Bridgeless stack and mounts Fabric output into a
mock host tree:

- <https://github.com/react/react-native/blob/v0.86.0/private/react-native-fantom/__docs__/README.md>
- <https://github.com/react/react-native/blob/v0.86.0/.github/actions/build-fantom-runner/action.yml>

The baseline runs from a clean checkout of the pinned React Native commit on
Ubuntu 24.04 x86_64. It records the exact OS/compiler/CMake/Node/Yarn inputs,
verifies the pinned refs, performs the upstream `@react-native/fantom` build,
and runs a minimal optimized Hermes-bytecode fixture containing `Pressable`,
`View`, `Text`, and a press-driven state update. The fixture uses a percentage
child dimension inside a fixed parent; the asserted child bounds must be
Yoga-produced and must drive the resulting Expose rectangle. A hardcoded
rectangle does not prove Yoga crossed the boundary.

This baseline is necessary but cannot pass the Expose gate. Upstream explicitly
limits Fantom to React Native internals and mounts results into a mock UI tree;
an upstream-only Fantom assertion is neither an app-owned Expose surface nor
visible Expose pixels.

## Expose integration fixture

The smallest admitted fixture is one React component. `Pressable` is the
JavaScript component that owns `onPress`; in the pinned renderer it produces
an `RN:View`. Its `Text` child appears in Fantom output as an
`rn-paragraph`/raw-text structure:

```text
root:    app-owned Fabric surface, viewport 160x80
child:   Pressable/View(width=50%, height=50%, background=green)
text:    Text("READY")
input:   one routed Expose Pointer(Down), correlated by event_id
target:  Yoga hit-test resolves the Pressable's RN:View Fabric tag
bridge:  exactly one pinned Fabric native "click" dispatch
handler: Hermes onPress records event_id and sets acknowledged=true
updated: View(background=blue) + paragraph text "ACK"
```

The complete proof chain is:

```text
pinned JS/Hermes bytecode
  -> Fabric component/shadow tree
  -> Yoga layout
  -> Fabric mount transaction for one app-owned surface
  -> bounded Expose mount adapter
  -> expose-scene transaction
  -> existing headless/window renderer
  -> first deterministic frame hash and visible READY
  -> native or sampled Pointer(Down) carrying trace event_id
  -> expose-input router resolves the app-owned surface
  -> adapter hit-tests Yoga bounds to the RN:View Fabric tag
  -> pinned Fabric native "click" dispatch with event_id
  -> Hermes onPress-only acknowledgement of the same event_id
  -> later Fabric/Yoga commit and monotonically newer mount revision
  -> expose-scene transaction
  -> distinct deterministic frame hash and visible ACK
```

The adapter may begin from Fantom's tester mounting/event machinery, but it
must be Expose-owned code with an explicit boundary. It accepts only the
minimal pinned `RN:View`/paragraph content and
Create/Insert/Update/Remove/Delete mutation set, rejects unknown components or
operations, and maps one Fabric root to stable Expose surface/layer IDs.
Baseline instrumentation freezes the exact component descriptors seen before
the adapter is compiled; an unexpected raw-text or other descriptor requires a
documented allowlist amendment, not permissive handling. The adapter does not
create a second product scene or input vocabulary.

“App-owned” has an observable meaning even though `expose-scene::Surface`
does not yet store an owner field. The boundary keeps an
`AppInstanceId -> Fabric root -> SurfaceId` ownership table; only that runtime
may create, update, or destroy the mapping, and runtime teardown destroys its
surface. The Expose host owns presentation/backing resources but only
composites the app's admitted revisions. Pass evidence includes create,
update, and teardown records plus a negative fixture proving that an unknown or
different app instance cannot mutate the surface.

The first implementation may use a simple length-delimited local process
transport between the pinned C++ runner and the Rust host. That transport is
experiment scaffolding, not the future LLP 0058 shared-memory compositor
protocol. Process exit, malformed records, unknown tags/props, duplicate
creates, missing parents, and out-of-order revisions fail the fixture rather
than being ignored.

Rendered and semantic status must remain synchronized: the initial Expose
semantic dump contains `READY`, the post-input dump contains `ACK`, and the
two frame hashes differ. The only allowed source of the `ACK` transaction is a
newer Fabric mount revision after the Hermes handler acknowledgement. A
negative fixture runs the same Expose event with the Fabric runner disabled
and proves no `ACK` scene transaction or pixel change occurs.

`global.HermesInternal` must be present. The optimized fixture records the
source-bundle SHA-256, HBC SHA-256 and header/version inspection, compiler
identity, and runtime assertion that the HBC—not only the source bundle—was
executed.

## Pass evidence

`PASS` requires one reproducible host command from a clean Expose checkout
that records:

1. Expose commit/status and lockfile hash.
2. React Native tag object/peeled commit and Hermes V1 tag/commit.
3. The checked input-manifest hash, derived image digest, frozen-install proof,
   and host OS, architecture, compiler, CMake, Node, Yarn, and build mode.
4. Fixture source-bundle/HBC hashes and HBC header/compiler/runtime proof.
5. A successful pinned upstream Hermes/Fabric/Yoga baseline, including the
   nontrivial Yoga-produced bounds.
6. App instance, Fabric root, Expose surface ID, ordered mount revisions, and
   create/update/teardown ownership proof.
7. Pre-input `READY` frame hash plus semantic dump.
8. One `event_id` traced through Expose routing, Fabric target/dispatch, the
   Hermes-handler-only acknowledgement, and the subsequent mount revision.
9. Post-input `ACK` frame hash plus semantic dump.
10. Negative cross-owner and no-Fabric/no-manufactured-`ACK` fixtures.
11. A headless deterministic pass and an attended host-window observation.

The evidence packet includes complete commands/logs and window-only images for
`READY` and `ACK`. It states that this is host-only evidence.

## Closed budget and retained boundary taxonomy

The gate closed at 1.44 person-days under permitted Outcome 2; the 3.56 unspent
days are no longer an active allocation. If a separately authorized successor
attempt does not complete the round trip, this retained reproducer taxonomy
requires it to stop at exactly one named boundary:

1. pinned upstream dependency/build;
2. Hermes bytecode start;
3. Fabric/Yoga initial commit;
4. mount-transaction extraction;
5. Expose scene application;
6. Expose input routing;
7. Fabric event injection;
8. Hermes handler execution;
9. Fabric update commit; or
10. updated Expose pixels.

The closure record above supplies the earliest boundary, observed and expected
values, owner, next experiment, uncertainties, consumed effort, and dated
follow-up. A partial Fantom test is useful evidence but is not silently
promoted to the complete round trip.

## Explicit exclusions

This five-day gate does not include:

- a phone, Android runtime/device/vendor integration, `adb`, `fastboot`, D3,
  D6, or item-12 credit (Fantom's host build may use its pinned Android
  SDK/NDK/AGP and `ReactAndroid` source machinery);
- Expo SDK modules, TurboModule breadth, Metro developer workflow, or a
  published Expo-app conformance claim;
- GPU/Vulkan/Skia work or the production shared-memory compositor transport;
- broad React Native component, accessibility, performance, fuzz, or
  sanitizer coverage;
- Exact protocol rendering or claiming that ibex supplies Fabric/Yoga; and
- repinning to an RC, nightly, moving branch, or unpublished patch tag.

Local Exact/ibex code may inform Hermes lifetime and host-ABI design, but LLP
0141 keeps the Exact and Expo execution tiers distinct. The proof under this
gate is the pinned React Native Hermes/Fabric/Yoga path.
