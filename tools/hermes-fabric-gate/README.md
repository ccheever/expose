# Hermes/Fabric gate input verifier

<!-- @ref LLP 0138#bounded-hermesfabric-gate — dependency acquisition is a
named, reproducible proof boundary with a hard effort cap. -->

This directory freezes the reviewed upstream identities for the bounded
Hermes/Fabric host proof. The verifier is deliberately offline and uses only
the Python standard library plus local `git` queries when source paths are
supplied.

Run the currently admitted static check:

```sh
python3 tools/hermes-fabric-gate/verify.py --phase static
```

Ask whether the frozen lock is still deliberately unresolved:

```sh
python3 tools/hermes-fabric-gate/verify.py --phase build-ready
```

That command must fail while any supply-chain input is `UNSET`. The intended
eventual activation also requires the exact source trees and artifacts, rather
than trusting digest-shaped strings:

```sh
python3 tools/hermes-fabric-gate/verify.py \
  --phase build-ready \
  --react-native-source /path/to/react-native \
  --hermes-source /path/to/hermes \
  --base-image-index /path/to/registry-index.json \
  --base-oci-layout /path/to/base-image.oci \
  --derived-oci-layout /path/to/derived-image.oci \
  --derived-toolchain-probe /path/to/toolchain-probe.json \
  --gradle-distribution /path/to/gradle-9.3.1-bin.zip \
  --gradle-verification-metadata /path/to/verification-metadata.xml \
  --gradle-artifact-cache /path/to/gradle-artifacts \
  --native-tarball-manifest /path/to/native-tarballs.json \
  --native-tarball-cache /path/to/native-tarballs
```

The artifact-schema validators hash the pinned registry index and the complete
base and derived single-platform `linux/amd64` OCI layouts. Every layer must be
a valid tar
archive, every config `diff_id` must match its uncompressed layer, the derived
layer list must extend the exact base layer list, and the reviewed toolchain
labels must match the lock. The candidate toolchain-probe schema binds its
claimed values to the derived digest. The validators also hash and open the
pinned Gradle ZIP, require one actual content-addressed cache file for every
SHA-256 artifact in non-empty Gradle verification metadata with no extras, and
require the exact nine-name native-tarball closure to be retained, hashed, and
opened as archives with no extra cache entries.

The current slice intentionally cannot report `build-ready` PASS. The four
dynamic pins are duplicated as reviewed `UNSET` values inside `verify.py`, and
a separate code fence remains false even after hypothetical dual pin edits.
The first real acquisition change must add a producer that executes the exact
derived image and records complete tool identities, derive the Gradle/native
allowlists from the pinned sources, add an end-to-end activated positive
fixture plus tamper negatives, and only then update both pin copies and the
fence. The schema-level positive fixture is non-credit and does not bypass this
boundary.

To attest already-present source checkouts without fetching anything:

```sh
python3 tools/hermes-fabric-gate/verify.py \
  --phase static \
  --react-native-source /path/to/react-native \
  --hermes-source /path/to/hermes
```

The source checks require the supplied path to be the exact Git top level,
reject modified, untracked, ignored, assume-unchanged, skip-worktree, and
symlink/gitlink state, require regular-file and executable-mode parity, hash
every raw tracked worktree file against the index without running clean
filters, verify exact tag and commit objects, and inspect the pinned lockfile,
package, Hermes
bytecode version, Android, Gradle, CMake, Node, and Yarn declarations. They are
optional in `static` phase and mandatory in an eventual activated
`build-ready`. An ambient `CMAKE_VERSION` is accepted only when it is exactly
`3.30.5`. Static mode rejects build-artifact options rather than labeling them
verified without checking them.

The builder preflight is static and read-only by default, so it reports OCI
executor candidates but always fails admission. After an executor is installed
and a bounded local OCI scratch build is authorized, the explicit mode is:

```sh
tools/hermes-fabric-gate/builder-preflight.sh --active-oci-probe
```

That mode may contact a local daemon or initialize rootless tool storage. It
must perform and export an actual network-disabled, `FROM scratch`,
`linux/amd64` build; version/help responses, executable paths, writable
sockets, or a one-ID user namespace alone do not pass. Docker is forced through
the validated local Unix socket, an isolated config, and the local default
builder and verifies the local rootfs export; Podman is forced to
`--remote=false` and verifies an OCI-archive export. The command-contract
fixtures cover those controls and build/export arguments without contacting an
OCI executor. This proves a functional local builder, not the still-fenced
derived-image acquisition.

Run the fixtures:

```sh
python3 -m unittest discover -s tools/hermes-fabric-gate -p 'test_*.py' -v
bash tools/hermes-fabric-gate/tests/test-builder-preflight.sh
```
