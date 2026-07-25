#!/usr/bin/env python3
"""Compare Stage0 validator JSON from stdin with the known-failure baseline.

The JSON intentionally travels over stdin rather than an environment variable
or argument: the tracked recipe corpus can exceed Linux's execve(2) ARG_MAX.
Malformed input and unreadable baselines fail closed with a nonzero exit.

@ref LLP 0138#workstream-d-establish-one-engineering-verification-spine
"""

import argparse
import json
import os
import sys


def classify(data, baseline_lines):
    """Return newly failing and newly passing recipe basenames."""
    manifests = data["manifests"]
    if not isinstance(manifests, list):
        raise TypeError("'manifests' must be a list")

    failing = {
        os.path.basename(manifest["recipe"])
        for manifest in manifests
        if manifest.get("errors")
    }
    baseline = set()
    for line in baseline_lines:
        line = line.strip()
        if line and not line.startswith("#"):
            baseline.add(line.split(" — ")[0].strip())

    return sorted(failing - baseline), sorted(baseline - failing)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline")
    args = parser.parse_args(argv)

    try:
        data = json.load(sys.stdin)
        with open(args.baseline, encoding="utf-8") as baseline_file:
            new, stale = classify(data, baseline_file)
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        print("stage0 baseline classifier: %s" % error, file=sys.stderr)
        return 2

    print("NEW:" + ",".join(new))
    print("STALE:" + ",".join(stale))
    return 0


if __name__ == "__main__":
    sys.exit(main())
