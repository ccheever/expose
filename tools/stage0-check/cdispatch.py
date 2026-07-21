"""Parse the Stage0 runner dispatch table out of expose-tool.c.

The validator uses this to keep commands.json mechanically in sync with the C
runner: the set of command names (and their accepted argument counts) is
recovered from the `strcmp(command, "...") == 0 && argc == N` dispatch idiom in
run_command(), never hand-maintained. If C and registry drift, validation
fails.

@ref LLP 0138#workstream-b-make-privileged-stage0-execution-fail-safely
"""

import re

# Commands dispatched before the argv[] tokenizer runs; they consume the rest of
# the line themselves, so argc is not checked in the C and arity is variadic.
PRE_TOKENIZE = {
    "log": {"kind": "variadic", "min": 0},
    "write-file-line-rest": {"kind": "variadic", "min": 3},
    "write-file-line-rest-optional": {"kind": "variadic", "min": 3},
}


def parse_dispatch(c_path):
    """Return {command_name: arity_spec} parsed from run_command()."""
    text = open(c_path, "r", encoding="utf-8", errors="replace").read()
    m = re.search(
        r"static int run_command\(int line_number, char \*line\) \{"
        r"(.*?)\n    kmsgf\(\"event=payload_unknown_command",
        text,
        re.S,
    )
    if not m:
        raise RuntimeError("could not locate run_command dispatch body")
    body = m.group(1)

    out = {}
    for mm in re.finditer(r'strcmp\(command, "([^"]+)"\) == 0(.*?)\{', body, re.S):
        name = mm.group(1)
        cond = mm.group(2)
        if name in PRE_TOKENIZE:
            out[name] = PRE_TOKENIZE[name]
            continue
        exact = sorted(int(x) for x in re.findall(r"argc == (\d+)", cond))
        ge = re.search(r"argc >= (\d+)", cond)
        stride = re.search(r"\(argc - (\d+)\) % 2\) == 0", cond)
        if ge and stride:
            out[name] = {
                "kind": "stride",
                "base": int(stride.group(1)),
                "min": int(ge.group(1)),
                "step": 2,
            }
        elif exact:
            out[name] = {"kind": "exact", "values": exact}
        elif "argc" not in cond:
            out[name] = {"kind": "variadic", "min": 0}
        else:
            raise RuntimeError("unrecognized arity condition for %s: %r" % (name, cond))
    return out


def arity_accepts(spec, argc):
    kind = spec["kind"]
    if kind == "exact":
        return argc in spec["values"]
    if kind == "variadic":
        return argc >= spec.get("min", 0)
    if kind == "stride":
        return argc >= spec["min"] and (argc - spec["base"]) % spec["step"] == 0
    raise RuntimeError("unknown arity kind %r" % kind)


def arity_describe(spec):
    kind = spec["kind"]
    if kind == "exact":
        return "argc in {%s}" % ",".join(str(v) for v in spec["values"])
    if kind == "variadic":
        return "variadic (min %d)" % spec.get("min", 0)
    if kind == "stride":
        return "argc>=%d and (argc-%d) even" % (spec["min"], spec["base"])
    return repr(spec)


if __name__ == "__main__":
    import sys

    d = parse_dispatch(sys.argv[1])
    for name in sorted(d):
        print(name, arity_describe(d[name]))
    print("total", len(d))
