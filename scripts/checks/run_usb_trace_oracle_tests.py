#!/usr/bin/env python3
"""Fallback runner for tools/usb-trace-oracle/test_decode.py when pytest is
not installed.

The tests are plain pytest-style functions whose only fixture is `tmp_path`,
so they can be driven directly: import the module and call each `test_*`
function with a fresh temporary directory. `./dev check` prefers real pytest
when available and uses this only as the no-pytest fallback.
"""

from __future__ import annotations

import importlib.util
import inspect
import sys
import tempfile
import traceback
from pathlib import Path

TEST_PATH = (
    Path(__file__).resolve().parents[2]
    / "tools" / "usb-trace-oracle" / "test_decode.py"
)


def main() -> int:
    spec = importlib.util.spec_from_file_location("test_decode", TEST_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["test_decode"] = module
    spec.loader.exec_module(module)

    tests = [
        (name, fn)
        for name, fn in sorted(vars(module).items())
        if name.startswith("test_") and inspect.isfunction(fn)
    ]
    if not tests:
        print("no test_* functions found in", TEST_PATH)
        return 1

    failures = 0
    for name, fn in tests:
        params = inspect.signature(fn).parameters
        try:
            with tempfile.TemporaryDirectory() as tmp:
                kwargs = {}
                if "tmp_path" in params:
                    kwargs["tmp_path"] = Path(tmp)
                fn(**kwargs)
            print(f"  PASS {name}")
        except Exception:
            failures += 1
            print(f"  FAIL {name}")
            traceback.print_exc()

    print(f"usb-trace-oracle: {len(tests) - failures}/{len(tests)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
