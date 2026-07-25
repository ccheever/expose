#!/usr/bin/env bash
#
# Read-only admission probe for an Ubuntu Hermes/Fabric build host.
#
# The default mode deliberately does not invoke an OCI client: commands such as
# `docker info` and `podman info` can contact a daemon or initialize per-user
# storage. Default mode reports candidates but never admits them. The explicit
# `--active-oci-probe` mode performs a bounded local, network-disabled scratch
# build and export and is the only mode capable of returning admission=PASS.
#
# @ref LLP 0138#bounded-hermesfabric-gate — Bound dependency/build admission

set -u
set -o pipefail

readonly EX_HOST_UNSUPPORTED=64
readonly EX_REQUIRED_COMMAND_MISSING=65
readonly EX_OCI_UNAVAILABLE=69
readonly OCI_UNAVAILABLE_LINE='FAIL code=OCI_EXECUTION_UNAVAILABLE exit=69 message="OCI execution unavailable: no local executor was actively verified without privilege escalation"'

readonly -a HOST_REQUIRED_COMMANDS=(
  awk
  cat
  curl
  df
  env
  getconf
  git
  grep
  id
  mktemp
  mkdir
  python3
  rm
  sed
  sha256sum
  stat
  tar
  timeout
  uname
  xz
)

readonly -a OCI_COMMANDS=(
  docker
  podman
  buildah
  buildctl
  nerdctl
  skopeo
  containerd
  ctr
  runc
  crun
  apptainer
  singularity
)

probe_os_release_value() {
  local key=$1

  awk -F= -v wanted="$key" '
    $1 == wanted {
      value = substr($0, index($0, "=") + 1)
      sub(/^"/, "", value)
      sub(/"$/, "", value)
      print value
      exit
    }
  ' /etc/os-release 2>/dev/null
}

probe_os_id() {
  probe_os_release_value ID
}

probe_os_version() {
  probe_os_release_value VERSION_ID
}

probe_arch() {
  uname -m 2>/dev/null
}

probe_cpu_count() {
  getconf _NPROCESSORS_ONLN 2>/dev/null
}

probe_memory_kib() {
  awk '$1 == "MemTotal:" { print $2; exit }' /proc/meminfo 2>/dev/null
}

probe_workspace_path() {
  local requested=${HFG_WORKSPACE_ROOT:-/var/cache/expose-build}

  if [[ -d "$requested" ]]; then
    printf '%s\n' "$requested"
  else
    printf '/\n'
  fi
}

probe_disk_available_kib() {
  local path=$1

  df -Pk -- "$path" 2>/dev/null | awk 'NR == 2 { print $4; exit }'
}

probe_command_path() {
  local name=$1
  local path

  path=$(command -v "$name" 2>/dev/null || :)
  if [[ -n "$path" && -x "$path" ]]; then
    printf '%s\n' "$path"
    return 0
  fi
  return 1
}

probe_proc_value() {
  local path=$1

  if [[ -r "$path" ]]; then
    cat -- "$path" 2>/dev/null
  else
    printf 'unknown\n'
  fi
}

probe_userns_clone_setting() {
  probe_proc_value /proc/sys/kernel/unprivileged_userns_clone
}

probe_userns_max() {
  probe_proc_value /proc/sys/user/max_user_namespaces
}

probe_userns_apparmor_restriction() {
  probe_proc_value /proc/sys/kernel/apparmor_restrict_unprivileged_userns
}

probe_userns_execution() {
  local unshare_path

  unshare_path=$(probe_command_path unshare || :)
  if [[ -z "$unshare_path" ]]; then
    printf 'unavailable\n'
    return
  fi

  # Process-local only: no mount, file, network, or persistent namespace state.
  if "$unshare_path" --user --map-root-user true >/dev/null 2>&1; then
    printf 'yes\n'
  else
    printf 'no\n'
  fi
}

probe_uid() {
  id -u 2>/dev/null
}

probe_user_name() {
  id -un 2>/dev/null
}

probe_subid_entry() {
  local path=$1
  local user_name=$2

  if [[ -r "$path" ]] &&
    awk -F: -v user_name="$user_name" '$1 == user_name { found = 1 } END { exit !found }' "$path"; then
    printf 'yes\n'
  else
    printf 'no\n'
  fi
}

probe_docker_host_kind() {
  case ${DOCKER_HOST:-} in
    '')
      printf 'unset\n'
      ;;
    unix://*)
      printf 'unix\n'
      ;;
    *)
      # Never print an endpoint that could contain credentials.
      printf 'remote-disallowed\n'
      ;;
  esac
}

probe_accessible_docker_socket() {
  local uid
  local runtime_dir
  local docker_host_path=
  local -a candidates=()
  local candidate

  uid=$(probe_uid)
  runtime_dir=${XDG_RUNTIME_DIR:-/run/user/$uid}

  if [[ ${DOCKER_HOST:-} == unix://* ]]; then
    docker_host_path=${DOCKER_HOST#unix://}
    candidates+=("$docker_host_path")
  elif [[ -n ${DOCKER_HOST:-} ]]; then
    return 1
  fi

  candidates+=(
    "$runtime_dir/docker.sock"
    /run/docker.sock
    /var/run/docker.sock
  )

  for candidate in "${candidates[@]}"; do
    if [[ -S "$candidate" && -r "$candidate" && -w "$candidate" ]]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  return 1
}

probe_accessible_containerd_socket() {
  local uid
  local runtime_dir
  local -a candidates
  local candidate

  uid=$(probe_uid)
  runtime_dir=${XDG_RUNTIME_DIR:-/run/user/$uid}
  candidates=(
    "$runtime_dir/containerd/containerd.sock"
    /run/containerd/containerd.sock
  )

  for candidate in "${candidates[@]}"; do
    if [[ -S "$candidate" && -r "$candidate" && -w "$candidate" ]]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  return 1
}

print_required_commands() {
  local name
  local path

  printf 'requirements.host_commands="%s"\n' "${HOST_REQUIRED_COMMANDS[*]}"
  printf '%s\n' \
    'requirements.derived_image_commands="cc c++ cmake=3.30.5 ninja node=22.14.0 yarn=1.22.22 java javac ./gradlew=9.3.1"'

  for name in "${HOST_REQUIRED_COMMANDS[@]}"; do
    path=$(probe_command_path "$name" || :)
    printf 'command.required name=%s path=%s\n' "$name" "${path:-MISSING}"
  done
}

missing_required_commands() {
  local name
  local -a missing=()

  for name in "${HOST_REQUIRED_COMMANDS[@]}"; do
    if ! probe_command_path "$name" >/dev/null; then
      missing+=("$name")
    fi
  done

  printf '%s\n' "${missing[*]}"
}

print_oci_tools() {
  local name
  local path

  for name in "${OCI_COMMANDS[@]}"; do
    path=$(probe_command_path "$name" || :)
    printf 'oci.tool name=%s path=%s\n' "$name" "${path:-MISSING}"
  done
}

select_oci_candidate() {
  local userns_execution=$1
  local subuid=$2
  local subgid=$3
  local uid=$4
  local path
  local socket

  path=$(probe_command_path docker || :)
  socket=$(probe_accessible_docker_socket || :)
  if [[ -n "$path" && -n "$socket" ]]; then
    printf 'docker\n'
    return
  fi

  if [[ "$uid" == 0 ||
    ("$userns_execution" == yes && "$subuid" == yes && "$subgid" == yes) ]] &&
    probe_command_path podman >/dev/null; then
    printf 'podman\n'
    return
  fi

  printf 'none\n'
}

probe_multi_id_mapping() {
  local executable=$1
  local mapping

  mapping=$(timeout 15 "$executable" unshare cat /proc/self/uid_map 2>/dev/null) ||
    return 1
  awk '
    NF == 3 && $3 ~ /^[0-9]+$/ && ($3 + 0) > 0 { ranges += 1 }
    END { exit !(ranges >= 2) }
  ' <<<"$mapping"
}

probe_required_id_mapping() {
  local executable=$1

  [[ "$(probe_uid)" == 0 ]] || probe_multi_id_mapping "$executable"
}

run_timed() {
  timeout "$@"
}

write_active_probe_context() {
  local root=$1

  mkdir -m 700 "$root/docker-config"
  printf 'FROM scratch\nCOPY probe.txt /probe.txt\n' >"$root/Containerfile"
  printf 'hermes-fabric-builder-probe-v1\n' >"$root/probe.txt"
}

run_docker_build_probe() {
  local executable=$1
  local socket=$2
  local root=$3
  local output="$root/probe-rootfs"

  [[ "$socket" == /* && -S "$socket" ]] || return 1
  run_timed 60 env \
    -u BUILDKIT_HOST \
    -u BUILDX_BUILDER \
    -u DOCKER_CONTEXT \
    "DOCKER_CONFIG=$root/docker-config" \
    "$executable" \
    --host "unix://$socket" \
    buildx build \
    --builder default \
    --file "$root/Containerfile" \
    --network=none \
    --output "type=local,dest=$output" \
    --platform linux/amd64 \
    --progress=plain \
    "$root" >/dev/null 2>&1 &&
    [[ -f "$output/probe.txt" && ! -L "$output/probe.txt" ]] &&
    [[ "$(cat -- "$output/probe.txt")" == 'hermes-fabric-builder-probe-v1' ]]
}

probe_docker_build() {
  run_docker_build_probe "$@"
}

run_podman_build_probe() {
  local executable=$1
  local root=$2
  local tag=$3
  local output="$root/probe-image.oci.tar"
  local observed
  local status=1

  if run_timed 60 env \
    -u CONTAINER_CONNECTION \
    -u CONTAINER_HOST \
    "$executable" \
    --remote=false \
    build \
    --file "$root/Containerfile" \
    --format oci \
    --network=none \
    --platform linux/amd64 \
    --tag "$tag" \
    "$root" >/dev/null 2>&1; then
    observed=$(
      run_timed 15 env \
        -u CONTAINER_CONNECTION \
        -u CONTAINER_HOST \
        "$executable" \
        --remote=false \
        image inspect \
        --format '{{.Os}} {{.Architecture}}' "$tag" 2>/dev/null || :
    )
    if [[ "$observed" == 'linux amd64' ]] &&
      run_timed 30 env \
        -u CONTAINER_CONNECTION \
        -u CONTAINER_HOST \
        "$executable" \
        --remote=false \
        save \
        --format oci-archive \
        --output "$output" \
        "$tag" >/dev/null 2>&1 &&
      [[ -s "$output" ]] &&
      tar -tf "$output" 2>/dev/null | grep -qx 'index.json'; then
      status=0
    fi
  fi
  run_timed 15 env \
    -u CONTAINER_CONNECTION \
    -u CONTAINER_HOST \
    "$executable" \
    --remote=false \
    image rm --force "$tag" >/dev/null 2>&1 || :
  return "$status"
}

probe_podman_build() {
  run_podman_build_probe "$@"
}

probe_active_executor() {
  local executor=$1
  local docker_socket=$2
  local executable
  local probe_root
  local tag
  local status=1

  executable=$(probe_command_path "$executor" || :)
  [[ -n "$executable" ]] || return 1
  probe_root=$(mktemp -d "${TMPDIR:-/tmp}/expose-hfg-oci-probe.XXXXXX") ||
    return 1
  tag="localhost/expose-hfg-preflight-$(probe_uid)-$$"
  write_active_probe_context "$probe_root"
  case "$executor" in
    docker)
      probe_docker_build "$executable" "$docker_socket" "$probe_root" && status=0
      ;;
    podman)
      if probe_required_id_mapping "$executable" &&
        probe_podman_build "$executable" "$probe_root" "$tag"; then
        status=0
      fi
      ;;
  esac
  rm -rf -- "$probe_root"
  return "$status"
}

main() {
  local active_probe=0
  local os_id
  local os_version
  local arch
  local cpu_count
  local memory_kib
  local workspace_path
  local disk_available_kib
  local userns_clone
  local userns_max
  local userns_apparmor
  local userns_execution
  local uid
  local user_name
  local subuid
  local subgid
  local docker_socket
  local containerd_socket
  local candidate
  local executor=none
  local missing

  if [[ $# -gt 1 || ( ${1:-} != --active-oci-probe && $# -ne 0 ) ]]; then
    printf 'usage: %s [--active-oci-probe]\n' "${BASH_SOURCE[0]}" >&2
    return "$EX_HOST_UNSUPPORTED"
  fi
  if [[ ${1:-} == --active-oci-probe ]]; then
    active_probe=1
  fi

  os_id=$(probe_os_id)
  os_version=$(probe_os_version)
  arch=$(probe_arch)
  cpu_count=$(probe_cpu_count)
  memory_kib=$(probe_memory_kib)
  workspace_path=$(probe_workspace_path)
  disk_available_kib=$(probe_disk_available_kib "$workspace_path")

  printf 'preflight.version=1\n'
  if [[ "$active_probe" -eq 1 ]]; then
    printf 'preflight.mutation_policy=local-oci-scratch-build\n'
    printf 'oci.probe_mode=active\n'
  else
    printf 'preflight.mutation_policy=read-only\n'
    printf 'oci.probe_mode=static-report-only\n'
  fi
  printf 'host.os_id=%s\n' "${os_id:-unknown}"
  printf 'host.os_version=%s\n' "${os_version:-unknown}"
  printf 'host.arch=%s\n' "${arch:-unknown}"
  printf 'host.cpu_online=%s\n' "${cpu_count:-unknown}"
  printf 'host.memory_kib=%s\n' "${memory_kib:-unknown}"
  printf 'host.workspace=%s\n' "$workspace_path"
  printf 'host.disk_available_kib=%s\n' "${disk_available_kib:-unknown}"

  print_required_commands

  userns_clone=$(probe_userns_clone_setting)
  userns_max=$(probe_userns_max)
  userns_apparmor=$(probe_userns_apparmor_restriction)
  userns_execution=$(probe_userns_execution)
  uid=$(probe_uid)
  user_name=$(probe_user_name)
  subuid=$(probe_subid_entry /etc/subuid "$user_name")
  subgid=$(probe_subid_entry /etc/subgid "$user_name")

  printf 'user.uid=%s\n' "${uid:-unknown}"
  printf 'user.name=%s\n' "${user_name:-unknown}"
  printf 'userns.unprivileged_clone=%s\n' "${userns_clone:-unknown}"
  printf 'userns.max_namespaces=%s\n' "${userns_max:-unknown}"
  printf 'userns.apparmor_restricted=%s\n' "${userns_apparmor:-unknown}"
  printf 'userns.execution=%s\n' "$userns_execution"
  printf 'userns.subuid=%s\n' "$subuid"
  printf 'userns.subgid=%s\n' "$subgid"

  print_oci_tools
  docker_socket=$(probe_accessible_docker_socket || :)
  containerd_socket=$(probe_accessible_containerd_socket || :)
  printf 'oci.docker_host=%s\n' "$(probe_docker_host_kind)"
  printf 'oci.docker_socket=%s\n' "${docker_socket:-UNAVAILABLE}"
  printf 'oci.containerd_socket=%s\n' "${containerd_socket:-UNAVAILABLE}"

  candidate=$(select_oci_candidate "$userns_execution" "$subuid" "$subgid" "$uid")
  printf 'oci.executor_candidate=%s\n' "$candidate"

  if [[ "$os_id" != ubuntu || "$os_version" != 24.04 || "$arch" != x86_64 ]]; then
    printf 'oci.executor=none\n'
    printf 'admission=FAIL\n'
    printf 'FAIL code=HOST_UNSUPPORTED exit=%d message="required host is Ubuntu 24.04 x86_64; observed %s %s %s"\n' \
      "$EX_HOST_UNSUPPORTED" "${os_id:-unknown}" "${os_version:-unknown}" "${arch:-unknown}" >&2
    return "$EX_HOST_UNSUPPORTED"
  fi

  missing=$(missing_required_commands)
  if [[ -n "$missing" ]]; then
    printf 'oci.executor=none\n'
    printf 'admission=FAIL\n'
    printf 'FAIL code=REQUIRED_COMMAND_MISSING exit=%d message="missing required host command(s): %s"\n' \
      "$EX_REQUIRED_COMMAND_MISSING" "$missing" >&2
    return "$EX_REQUIRED_COMMAND_MISSING"
  fi

  if [[ "$active_probe" -eq 1 && "$candidate" != none ]] &&
    probe_active_executor "$candidate" "$docker_socket"; then
    executor=$candidate
  fi
  printf 'oci.executor=%s\n' "$executor"

  if [[ "$executor" == none ]]; then
    printf 'admission=FAIL\n'
    printf '%s\n' "$OCI_UNAVAILABLE_LINE" >&2
    return "$EX_OCI_UNAVAILABLE"
  fi

  printf 'admission=PASS\n'
}

if [[ ${HFG_PREFLIGHT_LIBRARY:-0} != 1 ]]; then
  main "$@"
fi
