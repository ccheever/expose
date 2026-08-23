#!/usr/bin/env python3
"""Host-runnable tests for the Stage0 recipe validator (LLP 0138 item 11).

Covers the host-testable behaviors directly and documents which safety
behaviors are only observable on-device (they are asserted here at the level of
the shared logic the C and validator implement identically).

Run via ../run-tests.sh (or `python3 run_tests.py`).

@ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely
"""

import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.dirname(HERE)
FIX = os.path.join(HERE, "fixtures")
sys.path.insert(0, TOOL)

import cdispatch  # noqa: E402
import validate  # noqa: E402

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    status = "PASS" if cond else "FAIL"
    line = "%s  %s" % (status, name)
    if detail and not cond:
        line += "  -- %s" % detail
    print(line)


def load():
    registry = validate.load_registry()
    dispatch = validate.check_registry_in_sync(registry)  # raises on desync
    return registry, dispatch


def run_fixture(name, registry, dispatch):
    return validate.validate_recipe(os.path.join(FIX, name), registry, dispatch)


def has_error(manifest, needle):
    return any(needle in e for e in manifest["errors"])


def main():
    registry, dispatch = load()
    check("registry in sync with C dispatch table", True)
    check("all commands classified (109)", len(registry["commands"]) == 109,
          "got %d" % len(registry["commands"]))

    for command_name in ["remount-path-rw", "remount-path-ro"]:
        command = registry["commands"][command_name]
        check("%s has two-argument runtime-mount shape" % command_name,
              command["arity"] == {"kind": "exact", "values": [2]}
              and command["risk"] == "runtime_mutation"
              and command["dest_arg"] == 1
              and command["dest_kind"] == "mount"
              and command["numeric_args"] == [],
              repr(command))

    scroll_command = registry["commands"]["run-exact-drm-touch"]
    check("direct-scroll selector arity is admitted",
          7 in scroll_command["arity"]["values"], str(scroll_command["arity"]))
    check("s1b marker eight-argument arity is admitted",
          8 in scroll_command["arity"]["values"], str(scroll_command["arity"]))
    scroll_recipe = os.path.join(
        validate.REPO, "src", "phase0", "nothing-builtin-init", "payload",
        "expose-rung5-n-silver-scroll-target.rc")
    scroll_manifest = validate.validate_recipe(scroll_recipe, registry, dispatch)
    check("rung5 direct-scroll recipe parses clean", not scroll_manifest["errors"],
          str(scroll_manifest["errors"]))
    run_target_admitted = scroll_command["enum_args"]["6"]
    check("registry carries the run_target scene allowlist at argv[6]",
          run_target_admitted == ["counter", "direct-scroll", "text-input"],
          repr(run_target_admitted))
    text_input_recipe = os.path.join(
        validate.REPO, "src", "phase0", "nothing-builtin-init", "payload",
        "expose-rung12-n-black-text-input-target.rc")
    text_input_manifest = validate.validate_recipe(
        text_input_recipe, registry, dispatch)
    check("rung12 text-input recipe parses clean",
          not text_input_manifest["errors"],
          str(text_input_manifest["errors"]))

    m = run_fixture("ok_noncredit_module_list.rc", registry, dispatch)
    check("noncredit module-list command parses clean", not m["errors"],
          str(m["errors"]))
    check("noncredit module-list command is runtime mutation",
          m["max_risk_class"] == "runtime_mutation", m["max_risk_class"])

    # -- item 4/5: clean read-only recipe -------------------------------------
    m = run_fixture("ok_readonly.rc", registry, dispatch)
    check("ok_readonly parses clean", not m["errors"], str(m["errors"]))
    check("ok_readonly max risk == read_only", m["max_risk_class"] == "read_only",
          m["max_risk_class"])

    # -- stage 7a: fixed marker selector and persistent classification --------
    m = run_fixture("ok_s1b_marker_mode.rc", registry, dispatch)
    check("S1b marker eight-argument form parses clean", not m["errors"],
          str(m["errors"]))
    check("S1b marker runner is classified for persistent writes",
          m["max_risk_class"] == "persistent_filesystem_write",
          m["max_risk_class"])
    admitted = registry["commands"]["run-exact-drm-touch"]["enum_args"]["7"]
    check("registry carries the exact S1b marker allowlist at argv[7]",
          admitted == ["off", "s1b-dry", "s1b-mark", "s1b-readmark"],
          repr(admitted))

    m = run_fixture("bad_s1b_marker_mode.rc", registry, dispatch)
    check("unadmitted S1b marker mode rejected",
          has_error(m, "not in the fixed allowlist"), str(m["errors"]))

    payload_dir = os.path.join(
        validate.REPO, "src", "phase0", "nothing-builtin-init", "payload")
    s1b_recipes = {
        mode: os.path.join(
            payload_dir, "expose-rung7a-n-silver-s1b-%s-target.rc" % mode)
        for mode in ["dry", "mark", "readmark"]
    }
    s1b_manifests = {
        mode: validate.validate_recipe(path, registry, dispatch)
        for mode, path in s1b_recipes.items()
    }
    check("S1b dry/mark/readmark recipes parse clean",
          all(not manifest["errors"] for manifest in s1b_manifests.values()),
          repr({mode: manifest["errors"]
                for mode, manifest in s1b_manifests.items()}))

    def mount_state_lines(path):
        prefixes = ("mount-block-", "remount-path-", "umount-path")
        with open(path, "r", encoding="utf-8") as recipe:
            return [line.strip() for line in recipe if line.startswith(prefixes)]

    expected_rw_path = [
        "mount-block-ro metadata_stage /dev/block/by-name/metadata /expose-metadata f2fs -",
        "remount-path-rw metadata_rw /expose-metadata",
        "remount-path-ro metadata_ro /expose-metadata",
        "umount-path-optional metadata_done /expose-metadata",
    ]
    dry_mounts = mount_state_lines(s1b_recipes["dry"])
    mark_mounts = mount_state_lines(s1b_recipes["mark"])
    check("S1b dry and mark share the exact rw-capable mount path",
          dry_mounts == expected_rw_path and mark_mounts == expected_rw_path,
          "dry=%r mark=%r" % (dry_mounts, mark_mounts))

    expected_readmark_path = [
        "mount-block-ro metadata_ro /dev/block/by-name/metadata /expose-metadata f2fs -",
        "umount-path-optional metadata_ro_done /expose-metadata",
    ]
    readmark_mounts = mount_state_lines(s1b_recipes["readmark"])
    check("S1b readmark remains read-only", readmark_mounts == expected_readmark_path,
          repr(readmark_mounts))

    # -- item 1: truncated / over-length line ---------------------------------
    m = run_fixture("truncated_line.rc", registry, dispatch)
    check("over-length line rejected", has_error(m, "exceeds parser buffer"),
          str(m["errors"]))

    # -- item 2: argument overflow --------------------------------------------
    m = run_fixture("overflow_args.rc", registry, dispatch)
    check("argument overflow rejected", has_error(m, "expected"), str(m["errors"]))

    # -- malformed numbers -----------------------------------------------------
    m = run_fixture("malformed_number.rc", registry, dispatch)
    check("malformed number rejected", has_error(m, "not a valid number"),
          str(m["errors"]))

    # -- forbidden path (allowlist) -------------------------------------------
    m = run_fixture("forbidden_path.rc", registry, dispatch)
    check("forbidden write destination rejected",
          has_error(m, "outside the write allowlist"), str(m["errors"]))

    # -- item 6: missing raw-block declaration --------------------------------
    m = run_fixture("missing_rawblock_fields.rc", registry, dispatch)
    check("raw-block write without declaration rejected",
          has_error(m, "lacks required declaration"), str(m["errors"]))
    check("raw-block recipe max risk == raw_block_write",
          m["max_risk_class"] == "raw_block_write", m["max_risk_class"])

    # -- item 6: satisfied raw-block declaration (non-vacuous pass) ------------
    m = run_fixture("rawblock_declared.rc", registry, dispatch)
    check("raw-block write with full declaration passes", not m["errors"],
          str(m["errors"]))
    check("declared raw-block recorded in manifest",
          m["raw_block_writes"] and m["raw_block_writes"][0]["declared"],
          str(m["raw_block_writes"]))

    # -- item 3: optional: prefix / fail-fast accounting ----------------------
    m = run_fixture("optional_prefix.rc", registry, dispatch)
    check("optional_prefix parses clean", not m["errors"], str(m["errors"]))
    # 4 command lines (2 log + 2 write); the optional:-prefixed write is not a
    # hard prerequisite, so exactly one line is excluded from fail_fast_lines.
    check("optional: line excluded from fail-fast count",
          m["command_lines"] == 4 and m["fail_fast_lines"] == 3,
          "cmd=%d ff=%d" % (m["command_lines"], m["fail_fast_lines"]))

    # -- item 7: symlink-safe destination resolution (path substitution) ------
    with tempfile.TemporaryDirectory() as td:
        # realpath the sandbox so the allowlist prefix is itself canonical (on
        # macOS /var is a symlink to /private/var, which the resolver collapses).
        td = os.path.realpath(td)
        allowed = os.path.join(td, "allowed")
        forbidden = os.path.join(td, "forbidden")
        os.makedirs(allowed)
        os.makedirs(forbidden)
        allowlist = [allowed + "/"]
        # A symlink inside the allowed dir pointing at a forbidden target must
        # be collapsed to the forbidden path and then rejected.
        link = os.path.join(allowed, "link")
        target = os.path.join(forbidden, "secret")
        open(target, "w").close()
        os.symlink(target, link)
        ok, resolved = validate.destination_allowed(link, allowlist)
        check("symlinked destination collapses to real target (rejected)",
              (not ok) and resolved == os.path.realpath(target),
              "ok=%s resolved=%s" % (ok, resolved))
        # A not-yet-existing leaf under a symlinked directory resolves via the
        # parent (the freshly-created-output-file case).
        dirlink = os.path.join(allowed, "dirlink")
        os.symlink(forbidden, dirlink)
        newfile = os.path.join(dirlink, "newfile.txt")
        ok, resolved = validate.destination_allowed(newfile, allowlist)
        check("new file under symlinked dir resolves via parent (rejected)",
              (not ok) and resolved.startswith(os.path.realpath(forbidden)),
              "ok=%s resolved=%s" % (ok, resolved))
        # Control: a real path under the allowed dir is accepted.
        good = os.path.join(allowed, "good.txt")
        ok, resolved = validate.destination_allowed(good, allowlist)
        check("plain allowed destination accepted", ok, "resolved=%s" % resolved)

    # -- C-side guard presence (behaviors only executable on-device) ----------
    csrc = open(validate.C_PATH, "r", encoding="utf-8", errors="replace").read()
    for marker, label in [
        ("event=payload_line_too_long", "item 1 over-length kmsg event"),
        ("event=payload_arg_overflow", "item 2 arg-overflow kmsg event"),
        ("event=payload_fail_fast_stop", "item 3 fail-fast kmsg event"),
        ('strncmp(exec_line, "optional:", 9)', "item 3 optional: prefix parse"),
        ("event=payload_write_denied", "item 7 destination-denied kmsg event"),
        ("stage0_write_destination_allowed", "item 7 allowlist guard"),
        ('strcmp(run_target, "direct-scroll")', "direct-scroll closed selector"),
        ('setenv("EXPOSE_RUN_TARGET", run_target, 1)', "direct-scroll environment admission"),
        ("reason=run_target_combination", "direct-scroll mode-combination rejection"),
        ("realpath(path, resolved)", "item 7 symlink-safe resolution"),
        ("EXPOSE_MARKER_MODE", "stage 7a marker environment guard"),
    ]:
        check("C runner contains %s" % label, marker in csrc, marker)

    # -- regression guard over the tracked corpus -----------------------------
    recipes = validate.tracked_recipes()
    manifests = {os.path.basename(p): validate.validate_recipe(p, registry, dispatch)
                 for p in recipes}
    failing = {n: m for n, m in manifests.items() if m["errors"]}
    check("corpus: raw-block recipes fail item 6",
          all(has_error(failing.get(n, {"errors": []}), "lacks required declaration")
              for n in ["expose-metadata-write-test.rc",
                        "expose-drm-rm69260-foreground-keyboard-host-evidence-target.rc"]),
          str(list(failing)))

    total = len(RESULTS)
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    print("")
    print("%d/%d checks passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
