#!/usr/bin/env python3
"""Stage0 recipe validator (LLP 0138 Workstream B items 4, 5, 6, 8).

Parses every tracked .rc recipe, validates it against a command registry
(commands.json) whose command names and arity are cross-checked against the C
runner's dispatch table, classifies each recipe's risk, enforces the raw-block
declaration contract, and emits a per-recipe manifest suitable for the item-8
bundle manifest.

Fail-closed philosophy: anything the validator cannot prove safe is an error.

    python3 validate.py                 # validate the tracked corpus, human report
    python3 validate.py --json          # machine-readable manifests + summary
    python3 validate.py --strict        # exit nonzero if any recipe has errors
    python3 validate.py FILE [FILE...]  # validate specific recipe files

@ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys

import cdispatch

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
C_PATH = os.path.join(
    REPO, "src", "phase0", "nothing-builtin-init", "payload", "expose-tool.c"
)
REGISTRY_PATH = os.path.join(HERE, "commands.json")

# Mirrors the parser line buffer in expose-tool.c main() (char line[1024]).
# A physical line with more content bytes than this is rejected by the runner
# (item 1); catch it statically here too.
LINE_BUFFER = 1024
MAX_LINE_CONTENT = LINE_BUFFER - 2  # room for trailing newline + NUL

RISK_ORDER = [
    "read_only",
    "runtime_mutation",
    "persistent_filesystem_write",
    "raw_block_write",
]
RISK_RANK = {name: i for i, name in enumerate(RISK_ORDER)}


class RegistryError(Exception):
    pass


def load_registry(path=REGISTRY_PATH):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def check_registry_in_sync(registry, c_path=C_PATH):
    """Fail if commands.json and the C dispatch table disagree.

    Keeps the registry honest: it may not omit a command the runner dispatches,
    may not list a command the runner does not have, and may not declare an
    arity that differs from the C.
    """
    dispatch = cdispatch.parse_dispatch(c_path)
    reg = registry["commands"]
    c_names = set(dispatch)
    reg_names = set(reg)

    problems = []
    for name in sorted(c_names - reg_names):
        problems.append("registry missing command present in C: %s" % name)
    for name in sorted(reg_names - c_names):
        problems.append("registry lists command absent from C: %s" % name)
    for name in sorted(c_names & reg_names):
        if reg[name].get("arity") != dispatch[name]:
            problems.append(
                "arity drift for %s: registry=%r C=%r"
                % (name, reg[name].get("arity"), dispatch[name])
            )
    for name, entry in reg.items():
        if entry.get("risk") not in RISK_RANK:
            problems.append("invalid risk class for %s: %r" % (name, entry.get("risk")))
        arity = entry.get("arity", {})
        if arity.get("kind") == "exact":
            minimum_arity = min(arity.get("values", [-1]))
        else:
            minimum_arity = arity.get("min", -1)
        out_arg = entry.get("out_arg")
        out_args = entry.get("out_args", [])
        if (not isinstance(out_args, list) or
                any(not isinstance(idx, int) or isinstance(idx, bool)
                    for idx in out_args) or
                len(out_args) != len(set(out_args))):
            problems.append("invalid out_args for %s: %r" % (name, out_args))
        if out_arg is not None and out_args:
            problems.append("%s declares both out_arg and out_args" % name)
        for idx in ([out_arg] if out_arg is not None else []) + (
                out_args if isinstance(out_args, list) else []):
            if (not isinstance(idx, int) or isinstance(idx, bool) or idx < 0 or
                    idx >= minimum_arity):
                problems.append(
                    "output argument index for %s is not present in every arity: %r"
                    % (name, idx)
                )
        for idx, values in entry.get("enum_args", {}).items():
            try:
                int(idx)
            except (TypeError, ValueError):
                problems.append("invalid enum argument index for %s: %r" % (name, idx))
            if not values or len(values) != len(set(values)):
                problems.append("invalid enum argument values for %s[%s]: %r" %
                                (name, idx, values))
        for idx, bounds in entry.get("numeric_ranges", {}).items():
            try:
                numeric_idx = int(idx)
            except (TypeError, ValueError):
                problems.append("invalid numeric range index for %s: %r" % (name, idx))
                continue
            if numeric_idx not in entry.get("numeric_args", []):
                problems.append(
                    "numeric range index for %s[%s] is not a numeric argument"
                    % (name, idx)
                )
            if (not isinstance(bounds, dict) or
                    set(bounds) != {"min", "max"} or
                    not isinstance(bounds.get("min"), int) or
                    not isinstance(bounds.get("max"), int) or
                    bounds.get("min", 0) > bounds.get("max", -1)):
                problems.append("invalid numeric range for %s[%s]: %r" %
                                (name, idx, bounds))
    if problems:
        raise RegistryError("; ".join(problems))
    return dispatch


def is_c_number(token):
    """True if token parses the way expose-tool.c parse_size/parse_offset do.

    parse_* use strtoul/strtoull with base 0 (decimal, 0x hex, leading-0 octal)
    and reject trailing garbage. Python int(token, 0) matches closely enough for
    a static malformed-number check.
    """
    try:
        int(token, 0)
        return True
    except (ValueError, TypeError):
        return False


def resolve_write_target(path):
    """Python port of stage0_resolve_write_target() in expose-tool.c.

    Symlink-safe: realpath the path; if the leaf does not exist, realpath the
    parent directory and re-append the basename so a symlinked directory in the
    chain is still collapsed. Returns the resolved absolute path, or None if it
    is not resolvable / not absolute.
    """
    if not path or not path.startswith("/"):
        return None
    if os.path.lexists(path):
        return os.path.realpath(path)
    parent = os.path.dirname(path)
    base = os.path.basename(path)
    if not base:
        return None
    if os.path.lexists(parent):
        return os.path.join(os.path.realpath(parent), base)
    # Neither leaf nor parent exists on this host (the normal case for device
    # paths like /sys/... on a dev laptop): fall back to the literal path so the
    # static prefix check still runs.
    return os.path.normpath(path)


def destination_allowed(path, allowlist):
    resolved = resolve_write_target(path)
    if resolved is None:
        return False, None
    for prefix in allowlist:
        if resolved.startswith(prefix) or resolved == prefix.rstrip("/"):
            return True, resolved
    return False, resolved


def parse_raw_block_declare(comment):
    """Parse a `# raw-block-declare k=v k=v ...` directive into a dict."""
    body = comment.lstrip("#").strip()
    if not body.startswith("raw-block-declare"):
        return None
    fields = {}
    for tok in body.split()[1:]:
        if "=" in tok:
            k, v = tok.split("=", 1)
            fields[k] = v
    return fields


def hard_prerequisite(optional_prefix, command):
    """A line the runner would stop on if it failed (item 3).

    Not a hard prerequisite when the line carries the `optional:` prefix or the
    command is a `-optional` variant (returns 0 on failure).
    """
    return not optional_prefix and not command.endswith("-optional")


def validate_recipe(path, registry, dispatch):
    reg = registry["commands"]
    allowlist = registry["allowlisted_write_prefixes"]
    required_fields = set(registry["raw_block_required_fields"])

    raw = open(path, "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    text = raw.decode("utf-8", errors="replace")

    errors = []
    warnings = []
    destinations = set()
    raw_block_writes = []
    risk_hist = {r: 0 for r in RISK_ORDER}
    command_lines = 0
    fail_fast_lines = 0
    pending_declare = None  # raw-block-declare seen on the preceding comment line

    for lineno, physical in enumerate(text.split("\n"), start=1):
        line = physical.rstrip("\r")
        content = line.rstrip()

        if len(line.rstrip("\n")) > MAX_LINE_CONTENT:
            errors.append(
                "line %d: exceeds parser buffer (%d > %d bytes); runner rejects "
                "and never interprets the tail" % (lineno, len(line), MAX_LINE_CONTENT)
            )

        stripped = content.strip()
        if stripped.startswith("#"):
            decl = parse_raw_block_declare(stripped)
            if decl is not None:
                pending_declare = (lineno, decl)
            continue
        if stripped == "":
            continue

        optional_prefix = False
        exec_line = stripped
        if exec_line.startswith("optional:"):
            optional_prefix = True
            exec_line = exec_line[len("optional:"):].strip()
            if exec_line == "" or exec_line.startswith("#"):
                pending_declare = None
                continue

        tokens = exec_line.split()
        command = tokens[0]
        args = tokens[1:]
        argc = len(args)
        declare = pending_declare
        pending_declare = None

        if command not in reg:
            errors.append("line %d: unknown command %r" % (lineno, command))
            continue

        command_lines += 1
        entry = reg[command]
        arity = entry["arity"]
        if not cdispatch.arity_accepts(arity, argc):
            errors.append(
                "line %d: %s got argc=%d, expected %s"
                % (lineno, command, argc, cdispatch.arity_describe(arity))
            )

        for idx in entry.get("numeric_args", []):
            if idx < argc and not is_c_number(args[idx]):
                errors.append(
                    "line %d: %s argument %d (%r) is not a valid number"
                    % (lineno, command, idx, args[idx])
                )

        for raw_idx, bounds in entry.get("numeric_ranges", {}).items():
            idx = int(raw_idx)
            if idx < argc and is_c_number(args[idx]):
                value = int(args[idx], 0)
                if value < bounds["min"] or value > bounds["max"]:
                    errors.append(
                        "line %d: %s argument %d (%r) is outside the inclusive "
                        "range %d..%d"
                        % (lineno, command, idx, args[idx], bounds["min"],
                           bounds["max"])
                    )

        for raw_idx, admitted in entry.get("enum_args", {}).items():
            idx = int(raw_idx)
            if idx < argc and args[idx] not in admitted:
                errors.append(
                    "line %d: %s argument %d (%r) is not in the fixed allowlist %r"
                    % (lineno, command, idx, args[idx], admitted)
                )

        risk = entry["risk"]
        risk_hist[risk] += 1
        if hard_prerequisite(optional_prefix, command):
            fail_fast_lines += 1

        # Collect and (for byte writes) allowlist-check destinations. dest_arg
        # carries the command's dest_kind; out_arg/out_args are evidence byte
        # writes via write_payload_output_file. Only "write"-kind targets pass
        # through the runner destination guard, so only those are checked here;
        # mount points and chmod/chown targets are recorded but not byte-gated.
        dest_checks = []
        if entry.get("dest_arg") is not None:
            dest_checks.append((entry["dest_arg"], entry.get("dest_kind", "write")))
        if entry.get("out_arg") is not None:
            dest_checks.append((entry["out_arg"], "write"))
        for out_idx in entry.get("out_args", []):
            dest_checks.append((out_idx, "write"))
        for idx, kind in dest_checks:
            if idx < argc:
                dest = args[idx]
                if dest.startswith("/"):
                    if risk != "read_only":
                        destinations.add(dest)
                    if kind == "write":
                        ok, resolved = destination_allowed(dest, allowlist)
                        if not ok:
                            errors.append(
                                "line %d: %s destination %r resolves outside the "
                                "write allowlist (resolved=%s)"
                                % (lineno, command, dest, resolved)
                            )
        if entry.get("hidden_dest"):
            destinations.add("(internal:%s)" % (entry.get("note", command)))

        # item 6: raw-block writes must carry a full declaration.
        if risk == "raw_block_write":
            target = args[entry["dest_arg"]] if entry["dest_arg"] < argc else None
            offset = (
                args[entry["offset_arg"]]
                if entry.get("offset_arg") is not None and entry["offset_arg"] < argc
                else None
            )
            declared_fields = declare[1] if declare else {}
            missing = sorted(required_fields - set(declared_fields))
            record = {
                "line": lineno,
                "command": command,
                "target": target,
                "offset": offset,
                "declared": not missing,
                "missing_fields": missing,
            }
            raw_block_writes.append(record)
            if missing:
                errors.append(
                    "line %d: raw_block_write %s to %s lacks required declaration "
                    "fields %s (add a preceding `# raw-block-declare ...` with "
                    "target/offset/length/preimage-hash/postimage-hash/"
                    "recovery-artifact/operator-authorization)"
                    % (lineno, command, target, missing)
                )
            else:
                # sanity: declared target/offset must match the command
                if declared_fields.get("target") not in (None, target):
                    errors.append(
                        "line %d: raw-block-declare target %r != command target %r"
                        % (lineno, declared_fields.get("target"), target)
                    )

    max_risk = "read_only"
    for r in RISK_ORDER:
        if risk_hist[r]:
            max_risk = r

    manifest = {
        "recipe": os.path.relpath(path, REPO),
        "sha256": sha,
        "max_risk_class": max_risk,
        "risk_histogram": risk_hist,
        "destinations": sorted(destinations),
        "raw_block_writes": raw_block_writes,
        "command_lines": command_lines,
        "fail_fast_lines": fail_fast_lines,
        "errors": errors,
        "warnings": warnings,
    }
    return manifest


def tracked_recipes():
    out = subprocess.check_output(
        ["git", "-C", REPO, "ls-files", "*.rc"], text=True
    )
    # tools/stage0-check/tests/ holds deliberately-invalid fixture recipes that
    # exercise the validator's error paths; they must never be counted as
    # corpus failures.
    return [
        os.path.join(REPO, p)
        for p in out.split("\n")
        if p.strip() and not p.startswith("tools/stage0-check/tests/")
    ]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("recipes", nargs="*", help="recipe files (default: tracked corpus)")
    ap.add_argument("--registry", default=REGISTRY_PATH)
    ap.add_argument("--c", dest="c_path", default=C_PATH)
    ap.add_argument("--json", action="store_true", help="emit JSON manifests")
    ap.add_argument("--manifest-out", help="write per-recipe manifests to this dir")
    ap.add_argument("--strict", action="store_true", help="exit nonzero on any error")
    args = ap.parse_args(argv)

    registry = load_registry(args.registry)
    try:
        dispatch = check_registry_in_sync(registry, args.c_path)
    except RegistryError as exc:
        print("REGISTRY OUT OF SYNC WITH C: %s" % exc, file=sys.stderr)
        return 2

    recipes = args.recipes or tracked_recipes()
    manifests = [validate_recipe(p, registry, dispatch) for p in recipes]

    if args.manifest_out:
        os.makedirs(args.manifest_out, exist_ok=True)
        for m in manifests:
            name = m["recipe"].replace("/", "__") + ".manifest.json"
            with open(os.path.join(args.manifest_out, name), "w") as fh:
                json.dump(m, fh, indent=2, sort_keys=True)
                fh.write("\n")

    total_errors = sum(len(m["errors"]) for m in manifests)
    clean = sum(1 for m in manifests if not m["errors"])
    risk_dist = {r: 0 for r in RISK_ORDER}
    for m in manifests:
        risk_dist[m["max_risk_class"]] += 1

    if args.json:
        print(json.dumps({"manifests": manifests, "summary": {
            "recipes": len(manifests),
            "clean": clean,
            "errors": total_errors,
            "max_risk_distribution": risk_dist,
        }}, indent=2, sort_keys=True))
    else:
        for m in manifests:
            if m["errors"]:
                print("FAIL %s (max_risk=%s)" % (m["recipe"], m["max_risk_class"]))
                for e in m["errors"]:
                    print("   - %s" % e)
        print("")
        print("registry: %d commands, in sync with C" % len(registry["commands"]))
        print("recipes:  %d total, %d clean, %d with errors"
              % (len(manifests), clean, len(manifests) - clean))
        print("max-risk distribution: %s"
              % ", ".join("%s=%d" % (r, risk_dist[r]) for r in RISK_ORDER))
        print("total errors: %d" % total_errors)

    if args.strict and total_errors:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
