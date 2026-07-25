#!/usr/bin/python3
"""Allow Cargo's rustc identity queries while denying compilation.

Cargo resolution and metadata may ask the selected compiler for its version,
target configuration, or target specification. The authorized LLP 0143
acquisition transaction needs those answers but may not compile, link, or
execute the integration target. This wrapper is installed as the transaction's
generated `RUSTC_WRAPPER`.

@ref LLP 0143#initial-integration-input-approval — enforce the pre-compilation
stop mechanically rather than relying on operator intent.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


DENIED_FLAGS = (
    "--emit",
    "--extern",
    "--out-dir",
    "-L",
    "-l",
    "-o",
)

ADMITTED_PRINTS = {
    "cfg",
    "crate-name",
    "file-names",
    "split-debuginfo",
    "sysroot",
    "target-libdir",
}
ADMITTED_QUERY_CRATE_TYPES = {
    "bin",
    "cdylib",
    "dylib",
    "proc-macro",
    "rlib",
    "staticlib",
}


def is_denied(argument: str) -> bool:
    return any(argument == flag or argument.startswith(flag + "=") for flag in DENIED_FLAGS)


def is_admitted_query(arguments: list[str]) -> bool:
    if arguments in (["-vV"], ["-V"], ["--version"], ["--version", "--verbose"]):
        return True
    if not arguments or any(is_denied(argument) for argument in arguments):
        return False

    # Cargo combines target selection with compiler-print queries. Its
    # canonical target-information query names stdin as `-`, but has no emit
    # mode or output path; admit only that exact query-shaped use.
    index = 0
    saw_print = False
    saw_stdin = False
    saw_query_crate_name = False
    saw_query_crate_type = False
    while index < len(arguments):
        argument = arguments[index]
        if argument == "--print":
            if index + 1 >= len(arguments) or arguments[index + 1] not in ADMITTED_PRINTS:
                return False
            saw_print = True
            index += 2
        elif argument.startswith("--print="):
            if argument.removeprefix("--print=") not in ADMITTED_PRINTS:
                return False
            saw_print = True
            index += 1
        elif argument == "--target":
            if index + 1 >= len(arguments):
                return False
            index += 2
        elif argument.startswith("--target="):
            index += 1
        elif argument == "--crate-name":
            if index + 1 >= len(arguments) or arguments[index + 1] != "___":
                return False
            saw_query_crate_name = True
            index += 2
        elif argument == "--crate-type":
            if (
                index + 1 >= len(arguments)
                or arguments[index + 1] not in ADMITTED_QUERY_CRATE_TYPES
            ):
                return False
            saw_query_crate_type = True
            index += 2
        elif argument.startswith("--crate-type="):
            if argument.removeprefix("--crate-type=") not in ADMITTED_QUERY_CRATE_TYPES:
                return False
            saw_query_crate_type = True
            index += 1
        elif argument == "-Wwarnings":
            index += 1
        elif argument == "-":
            if saw_stdin:
                return False
            saw_stdin = True
            index += 1
        elif argument == "--cfg":
            if index + 1 >= len(arguments):
                return False
            index += 2
        else:
            return False
    query_shape = saw_stdin or saw_query_crate_name or saw_query_crate_type
    return saw_print and (
        not query_shape or (saw_stdin and saw_query_crate_name and saw_query_crate_type)
    )


def main() -> int:
    if len(sys.argv) < 2:
        print("RUSTC_QUERY_DENIED missing-real-rustc", file=sys.stderr)
        return 86
    real_rustc = Path(sys.argv[1])
    arguments = sys.argv[2:]
    if not real_rustc.is_absolute() or not real_rustc.is_file():
        print("RUSTC_QUERY_DENIED invalid-real-rustc", file=sys.stderr)
        return 86
    if not is_admitted_query(arguments):
        print("RUSTC_QUERY_DENIED compilation-or-unknown-query", file=sys.stderr)
        return 86
    environment = {
        "HOME": os.environ.get("HOME", "/nonexistent"),
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "",
        "TZ": "UTC",
    }
    try:
        completed = subprocess.run(
            [str(real_rustc), *arguments],
            check=False,
            env=environment,
        )
    except OSError as exc:
        print(f"RUSTC_QUERY_DENIED exec-failed={exc}", file=sys.stderr)
        return 86
    return completed.returncode


if __name__ == "__main__":
    sys.exit(main())
