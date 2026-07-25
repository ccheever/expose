#!/usr/bin/env bash

set -euo pipefail

TEST_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
readonly TEST_DIR
readonly PREFLIGHT="$TEST_DIR/../builder-preflight.sh"
readonly EXPECTED_OCI_FAILURE='FAIL code=OCI_EXECUTION_UNAVAILABLE exit=69 message="OCI execution unavailable: no local executor was actively verified without privilege escalation"'

export HFG_PREFLIGHT_LIBRARY=1
# shellcheck source=/dev/null
source "$PREFLIGHT"
unset HFG_PREFLIGHT_LIBRARY

tests_run=0
fixture_status=0
fixture_output=
fixture_oci=
fixture_os_id=
fixture_os_version=
fixture_arch=
fixture_missing_command=
fixture_probe_mode=
fixture_active_success=

fail() {
  printf 'not ok - %s\n' "$*" >&2
  exit 1
}

assert_status() {
  local expected=$1

  [[ "$fixture_status" == "$expected" ]] ||
    fail "expected status $expected, got $fixture_status; output: $fixture_output"
}

assert_contains() {
  local expected=$1

  [[ "$fixture_output" == *"$expected"* ]] ||
    fail "missing output <$expected>; output: $fixture_output"
}

contract_root=$(mktemp -d "${TMPDIR:-/tmp}/expose-hfg-builder-contract.XXXXXX")
readonly contract_root
readonly contract_log="$contract_root/commands.log"
readonly contract_archive_root="$contract_root/archive"
readonly contract_socket="$contract_root/docker.sock"
trap 'rm -rf -- "$contract_root"' EXIT
mkdir -p "$contract_archive_root"
printf '{}\n' >"$contract_archive_root/index.json"
python3 - "$contract_socket" <<'PY'
import socket
import sys

server = socket.socket(socket.AF_UNIX)
server.bind(sys.argv[1])
server.close()
PY

make_contract_archive() {
  local output=$1

  tar -cf "$output" -C "$contract_archive_root" index.json
}

# Replace only the command runner so the production command construction,
# output checks, and local-executor constraints remain under test.
run_timed() {
  local duration=$1
  local output=
  local output_kind=
  local previous=
  local argument

  shift
  printf 'duration=%s\n' "$duration" >>"$contract_log"
  for argument in "$@"; do
    printf 'arg=%s\n' "$argument" >>"$contract_log"
    case "$argument" in
      type=oci,dest=*)
        output=${argument#type=oci,dest=}
        output_kind=archive
        ;;
      type=local,dest=*)
        output=${argument#type=local,dest=}
        output_kind=local
        ;;
      *)
        if [[ "$previous" == --output ]]; then
          output=$argument
          output_kind=archive
        fi
        ;;
    esac
    previous=$argument
  done
  printf 'command-end\n' >>"$contract_log"

  if [[ " $* " == *" image inspect "* ]]; then
    printf 'linux amd64\n'
  fi
  case "$output_kind" in
    archive)
      make_contract_archive "$output"
      ;;
    local)
      mkdir -p "$output"
      printf 'hermes-fabric-builder-probe-v1\n' >"$output/probe.txt"
      ;;
  esac
}

assert_contract_arg() {
  local expected=$1

  grep -Fxq "arg=$expected" "$contract_log" ||
    fail "active probe omitted contract argument <$expected>"
}

write_active_probe_context "$contract_root"
: >"$contract_log"
run_docker_build_probe /fixture/bin/docker "$contract_socket" "$contract_root" ||
  fail "Docker command-contract probe failed"
assert_contract_arg "unix://$contract_socket"
assert_contract_arg BUILDKIT_HOST
assert_contract_arg BUILDX_BUILDER
assert_contract_arg DOCKER_CONTEXT
assert_contract_arg "DOCKER_CONFIG=$contract_root/docker-config"
assert_contract_arg buildx
assert_contract_arg build
assert_contract_arg --builder
assert_contract_arg default
assert_contract_arg --network=none
assert_contract_arg --platform
assert_contract_arg linux/amd64
assert_contract_arg "type=local,dest=$contract_root/probe-rootfs"
tests_run=$((tests_run + 1))

: >"$contract_log"
rm -f -- "$contract_root/probe-image.oci.tar"
run_podman_build_probe \
  /fixture/bin/podman \
  "$contract_root" \
  localhost/expose-hfg-contract ||
  fail "Podman command-contract probe failed"
assert_contract_arg --remote=false
assert_contract_arg CONTAINER_CONNECTION
assert_contract_arg CONTAINER_HOST
assert_contract_arg build
assert_contract_arg --network=none
assert_contract_arg --platform
assert_contract_arg linux/amd64
assert_contract_arg save
assert_contract_arg oci-archive
assert_contract_arg "$contract_root/probe-image.oci.tar"
tests_run=$((tests_run + 1))

# These replace probes called indirectly by main().
# shellcheck disable=SC2329
probe_os_id() {
  printf '%s\n' "$fixture_os_id"
}

# shellcheck disable=SC2329
probe_os_version() {
  printf '%s\n' "$fixture_os_version"
}

# shellcheck disable=SC2329
probe_arch() {
  printf '%s\n' "$fixture_arch"
}

# shellcheck disable=SC2329
probe_cpu_count() {
  printf '96\n'
}

# shellcheck disable=SC2329
probe_memory_kib() {
  printf '263000000\n'
}

# shellcheck disable=SC2329
probe_workspace_path() {
  printf '/fixture/work\n'
}

# shellcheck disable=SC2329
probe_disk_available_kib() {
  printf '1000000000\n'
}

# shellcheck disable=SC2329
probe_uid() {
  printf '1000\n'
}

# shellcheck disable=SC2329
probe_user_name() {
  printf 'fixture\n'
}

# shellcheck disable=SC2329
probe_userns_clone_setting() {
  printf '1\n'
}

# shellcheck disable=SC2329
probe_userns_max() {
  printf '65536\n'
}

# shellcheck disable=SC2329
probe_userns_apparmor_restriction() {
  printf '0\n'
}

# shellcheck disable=SC2329
probe_userns_execution() {
  printf 'yes\n'
}

# shellcheck disable=SC2329
probe_subid_entry() {
  printf 'yes\n'
}

# shellcheck disable=SC2329
probe_command_path() {
  local name=$1

  if [[ "$name" == "$fixture_missing_command" ]]; then
    return 1
  fi
  case "$name:$fixture_oci" in
    docker:docker|docker:docker-cli-only)
      printf '/fixture/bin/docker\n'
      ;;
    podman:podman)
      printf '/fixture/bin/podman\n'
      ;;
    buildah:buildah)
      printf '/fixture/bin/buildah\n'
      ;;
    nerdctl:nerdctl)
      printf '/fixture/bin/nerdctl\n'
      ;;
    buildctl:nerdctl)
      printf '/fixture/bin/buildctl\n'
      ;;
    docker:*|podman:*|buildah:*|buildctl:*|nerdctl:*|skopeo:*|\
      containerd:*|ctr:*|runc:*|crun:*|apptainer:*|singularity:*)
      return 1
      ;;
    *)
      printf '/fixture/bin/%s\n' "$name"
      ;;
  esac
}

# shellcheck disable=SC2329
probe_accessible_docker_socket() {
  if [[ "$fixture_oci" == docker ]]; then
    printf '/fixture/run/docker.sock\n'
    return 0
  fi
  return 1
}

# shellcheck disable=SC2329
probe_accessible_containerd_socket() {
  if [[ "$fixture_oci" == nerdctl ]]; then
    printf '/fixture/run/containerd.sock\n'
    return 0
  fi
  return 1
}

# shellcheck disable=SC2329
probe_docker_host_kind() {
  printf 'unset\n'
}

# shellcheck disable=SC2329
probe_docker_build() {
  [[ "$fixture_active_success" == yes ]]
}

# shellcheck disable=SC2329
probe_podman_build() {
  [[ "$fixture_active_success" == yes ]]
}

# shellcheck disable=SC2329
probe_required_id_mapping() {
  [[ "$fixture_active_success" == yes ]]
}

run_fixture() {
  fixture_oci=$1
  fixture_os_id=${2:-ubuntu}
  fixture_os_version=${3:-24.04}
  fixture_arch=${4:-x86_64}
  fixture_missing_command=${5:-}
  fixture_probe_mode=${6:-static}
  fixture_active_success=${7:-no}

  set +e
  if [[ "$fixture_probe_mode" == active ]]; then
    fixture_output=$(main --active-oci-probe 2>&1)
  else
    fixture_output=$(main 2>&1)
  fi
  fixture_status=$?
  set -e
  tests_run=$((tests_run + 1))
}

run_fixture docker ubuntu 24.04 x86_64 '' active yes
assert_status 0
assert_contains 'oci.probe_mode=active'
assert_contains 'oci.executor_candidate=docker'
assert_contains 'oci.executor=docker'
assert_contains 'admission=PASS'

run_fixture podman ubuntu 24.04 x86_64 '' active yes
assert_status 0
assert_contains 'oci.executor=podman'
assert_contains 'admission=PASS'

run_fixture buildah ubuntu 24.04 x86_64 '' active yes
assert_status 69
assert_contains 'oci.executor_candidate=none'
assert_contains 'oci.executor=none'
assert_contains "$EXPECTED_OCI_FAILURE"

run_fixture nerdctl ubuntu 24.04 x86_64 '' active yes
assert_status 69
assert_contains 'oci.executor_candidate=none'
assert_contains 'oci.executor=none'
assert_contains "$EXPECTED_OCI_FAILURE"

run_fixture none
assert_status 69
assert_contains 'oci.probe_mode=static-report-only'
assert_contains 'oci.executor_candidate=none'
assert_contains 'oci.executor=none'
assert_contains "$EXPECTED_OCI_FAILURE"

run_fixture docker
assert_status 69
assert_contains 'oci.executor_candidate=docker'
assert_contains 'oci.executor=none'
assert_contains "$EXPECTED_OCI_FAILURE"

run_fixture docker ubuntu 24.04 x86_64 '' active no
assert_status 69
assert_contains 'oci.executor_candidate=docker'
assert_contains 'oci.executor=none'
assert_contains "$EXPECTED_OCI_FAILURE"

run_fixture docker-cli-only
assert_status 69
assert_contains 'oci.tool name=docker path=/fixture/bin/docker'
assert_contains "$EXPECTED_OCI_FAILURE"

run_fixture docker debian 12 x86_64 '' active yes
assert_status 64
assert_contains 'code=HOST_UNSUPPORTED'

run_fixture docker ubuntu 24.04 x86_64 sha256sum active yes
assert_status 65
assert_contains 'code=REQUIRED_COMMAND_MISSING'
assert_contains 'sha256sum'

printf 'ok - builder preflight fixtures (%d cases)\n' "$tests_run"
