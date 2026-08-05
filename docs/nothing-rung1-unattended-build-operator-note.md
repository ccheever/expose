# N-SILVER rung-1 unattended build operator note

The unattended runner is
`tools/run-nothing-rung1-unattended-build.sh`. It is a host-only build: run it
as `ccheever` on Hetzner Builder 2 (`expose-builder-pixel`, public IPv4
`91.98.185.209`). It refuses a different hostname/IP, creates failing command
guards for Android device tools and host module loaders, and never invokes a
phone command.

## Required environment

Create `/home/ccheever/nothing-rung1.env` on Builder 2 with mode `0600`.
Every Minisforum path must be absolute. The values marked `FILL IN` are not
inferable from this repository and must name the surviving reviewed inputs.

```sh
EXPOSE_COMMIT=FILL_IN_40_HEX_COMMIT
EXACT_REPO_URL=FILL_IN_CREDENTIAL_FREE_GIT_URL

MINISFORUM_SSH=build-machine
MF_KERNEL_SOURCE=/home/ccheever/expose-build/kernel/android-common-6.6-2025-07_r10
MF_KERNEL_OUT=FILL_IN_ACM_151_OUT_TREE
MF_KERNEL_CONFIG="$MF_KERNEL_OUT/.config"
MF_ABI_SYMLIST="$MF_KERNEL_OUT/abi_symbollist.raw"

MF_VENDOR_ARCHIVE=/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635
VENDOR_DLKM_RELATIVE=FILL_IN_RELATIVE_PATH_TO_DIRECTORY_CONTAINING_ft3683g.ko
MF_STOCK_BOOT=/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/boot.img
MF_GOLDEN_IMAGE=/home/ccheever/vblank-run/exactphone163.img
MF_SYSTEM_TRUSTED_KEYS=/home/ccheever/expose-build/firmware/nothing-4a-pro/module-signing-certs/from-stock-kernel/cert-00-020a9b00.pem

MF_D3_MODULE_LIST=/home/ccheever/n-silver-rung1/reviewed/expose-modules.tsv
MF_D3_MODULE_DIR=FILL_IN_REVIEWED_D3_MODULE_CLOSURE_DIRECTORY
MF_D3_AUX_INPUTS=FILL_IN_REVIEWED_D3_AUX_TSV
```

`MF_D3_MODULE_LIST` is the reviewed three-field
`filename<TAB>module_name<TAB>arguments` TSV. `MF_D3_MODULE_LIST`,
`MF_D3_MODULE_DIR`, and `MF_D3_AUX_INPUTS` remain hard requirements. The owner
authorization substitutes only the `acm-151` config
and ABI symbollist for the unavailable `acm-163` pair; it does not authorize
reconstructing the reviewed D3 plans. The auxiliary TSV may be empty, but the
reviewed empty file must exist. Its source paths are copied read-only and
rewritten into a separate Builder-2-local TSV; the original TSV is retained
and hashed.

Optional variables and defaults are:

```sh
RUNG1_WORK_ROOT=/home/ccheever/expose-rung1-unattended
MIN_FREE_GIB=500
MAKE_JOBS="$(nproc)"
MODULE_SIG_PROTECT=true
KBUILD_BUILD_TIMESTAMP='Sat Aug 16 00:04:49 UTC 2025'
NONCREDIT_BUILD_ROOT=/home/ccheever/expose-build
```

Do not put a token or password in `EXACT_REPO_URL`; the script logs commands
and rejects credential-bearing HTTP URLs. Use an SSH remote with a preloaded
key, or a credential-free HTTPS URL. Git terminal prompting is disabled.
Builder 2 must already have Rust/Cargo `1.93.1`, the
`aarch64-unknown-linux-musl` Rust target, `aarch64-linux-gnu-gcc`, and the
ordinary kernel build packages. Preflight stops before remote copying if any
of those are absent.

## Detached invocation

Copy the script and env file to Builder 2, then start it as `ccheever`. One
exact pattern from an operator machine is:

```sh
scp tools/run-nothing-rung1-unattended-build.sh \
  root@91.98.185.209:/home/ccheever/run-nothing-rung1-unattended-build.sh
scp /local/path/nothing-rung1.env \
  root@91.98.185.209:/home/ccheever/nothing-rung1.env

ssh root@91.98.185.209 \
  'chown ccheever:ccheever /home/ccheever/run-nothing-rung1-unattended-build.sh /home/ccheever/nothing-rung1.env && chmod 0755 /home/ccheever/run-nothing-rung1-unattended-build.sh && chmod 0600 /home/ccheever/nothing-rung1.env'

ssh root@91.98.185.209 \
  "sudo -iu ccheever bash -c 'set -a; . /home/ccheever/nothing-rung1.env; set +a; nohup setsid /home/ccheever/run-nothing-rung1-unattended-build.sh </dev/null >/home/ccheever/nothing-rung1-launcher.log 2>&1 & echo \$!'"
```

The second SSH command prints the detached PID and returns. No TTY or prompt
is needed after the keys and host keys are prepared.

## Outputs and resume

The default durable root is `/home/ccheever/expose-rung1-unattended`:

- command log: `logs/commands.utc.log`;
- per-stage status and completion records: `run/stages/`;
- download, source, transfer, and substitution evidence: `run/evidence/`;
- candidate image: `run/noncredit-image-output/*.noncredit-diagnostic.boot.img`;
- comparator output: `run/acm-163-structural-comparison.json`;
- consolidated report: `run/nothing-rung1-unattended-report.json`;
- incomplete build directories retained on retry: `run/failed-attempts/`.

Resume with the same detached invocation and the same environment file.
Preflight always reruns. Completed stages are skipped only after their
completion evidence and output hashes revalidate. An incomplete leaf or
assembly attempt is moved under `failed-attempts/` before a fresh attempt; it
is not deleted.

Every hard failure exits nonzero and writes/refreshes the consolidated report.
A structural policy failure is intentionally special: comparator exit `1`
means the JSON comparison was produced, the comparison stage is complete, the
report enumerates explained/unexplained differences and unused explanations,
and the runner then exits `1`. Comparator exit `2` or another unexpected code
is a build failure. The runner never edits or broadens the checked-in policy.

## Download pins and remaining uncertainty

No package name or mutable "latest" toolchain URL is guessed:

- musl GCC comes from WireGuard's dated `20240917` toolchain set. The script
  first verifies the set's `SHA256SUMS` against the checksum pinned by upstream
  WireGuard/Linux selftests, then verifies the archive against that manifest;
- Android clang comes from the existing Expose pin: AOSP prebuilts commit
  `42d100b025eb5f4a41781348016c148e9e912cf9`, path `clang-r510928`, Android
  build `11368308`.

The AOSP Gitiles archive has no independently published archive SHA-256 in
this repository. The immutable commit/path URL is the source pin; the runner
records the first downloaded archive's SHA-256 and requires the same bytes on
resume. This is the one download-verification step that is source-identity
pinned but not backed by a second published archive checksum.

The other unattended uncertainties are operator inputs, not silent fallbacks:
the Exact remote must be reachable without prompting; the precise `acm-151`
out-tree and reviewed D3 paths must be supplied; and
`VENDOR_DLKM_RELATIVE` must match the copied archive layout. Any mistake stops
at its stage with the report intact.
