#!/usr/bin/env bash
# Single entry point for the Stage0 recipe-validator test suite.
# LLP 0138 Workstream B item 11.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Regenerate the registry so its command list/arity is proven in sync with the
# C runner before the tests run (the validator also enforces this at runtime).
python3 "$here/gen_registry.py"

# Fixture + logic tests.
python3 "$here/tests/run_tests.py"

# Corpus smoke: validate every tracked recipe. Non-strict so a raw-block policy
# failure in the current corpus does not abort the suite; run_tests.py asserts
# the expected failures explicitly.
echo ""
echo "== corpus validation =="
python3 "$here/validate.py"
