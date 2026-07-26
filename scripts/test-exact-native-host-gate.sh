#!/usr/bin/env bash
# Host/static fixtures only. This command never invokes the credited build.
#
# @ref LLP 0143#hermetic-integration-build — ordinary verification exercises
# the fail-closed admission logic without discovering, fetching, compiling, or
# executing owner-approved integration inputs.

set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONDONTWRITEBYTECODE=1

python3 -B -m unittest discover \
  -s "$repo_root/tools/exact-native-host" \
  -p 'test_*.py' \
  -v
