#!/usr/bin/env python3
"""Build a stock-kmi-audit-v1 spec from an extracted device readback.

@ref LLP 0137#stock-kmi-kernel-module-contract — item 12's necessity audit
needs one `artifacts` record per `.ko` in every module-bearing root, each
pinned to a SHA-256 the compiler recomputes.

This exists because the inputs finally do: the 2026-08-06 N-SILVER readback
captured `super` and `init_boot_a` for the exact installed build
`2601281407`. Every earlier probe carried `2603231635` modules, which is the
wrong-build substitution the audit is meant to eliminate.

Compliance fields are emitted as `pending`, which the compiler accepts only in
`--mode qualification`. Turning them into real classifications is owner work
under Gate A-0, not something a generator should invent.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

CHUNK = 1 << 20
MAX_MODULE_BYTES = 128 << 20


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(CHUNK)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def metadata_entry(directory: str, relative: str, evidence_id: str) -> dict:
    """One of the four required metadata inputs, present or explicitly absent."""
    full = os.path.join(directory, relative)
    if os.path.isfile(full):
        return {"state": "present", "path": relative, "sha256": sha256_file(full)}
    return {"state": "absent", "evidence_id": evidence_id}


def collect_modules(directory: str, root_id: str, prefix: str) -> list[dict]:
    """Every .ko beneath a module-bearing root needs exactly one record.

    Compressed variants are inventoried by the compiler but rejected at
    compile time, because Stage0 loads with flags zero. They are reported
    here rather than silently dropped.
    """
    records: list[dict] = []
    compressed: list[str] = []
    for base, _dirs, files in os.walk(directory):
        for name in sorted(files):
            if name.endswith((".ko.gz", ".ko.xz", ".ko.zst")):
                compressed.append(name)
                continue
            if not name.endswith(".ko"):
                continue
            full = os.path.join(base, name)
            size = os.path.getsize(full)
            if size == 0 or size > MAX_MODULE_BYTES:
                raise SystemExit(f"{full}: size {size} outside the permitted range")
            relative = os.path.relpath(full, directory)
            kernel_name = name[: -len(".ko")].replace("-", "_")
            records.append(
                {
                    "kernel_name": kernel_name,
                    "source_root_id": root_id,
                    "path": relative,
                    "sha256": sha256_file(full),
                    "artifact_id": f"{prefix}-{kernel_name}",
                    "compliance": {
                        "source_class": "stock_binary",
                        "license_expression": "pending",
                        "provenance": "pending",
                        "redistribution": "pending",
                        "evidence_id": "pending",
                    },
                }
            )
    if compressed:
        print(
            f"note: {len(compressed)} compressed module(s) present and not "
            f"emitted; compilation would reject them: {', '.join(compressed[:4])}",
            file=sys.stderr,
        )
    return records


def build_root(spec: dict) -> dict:
    """Assemble one root record, hashing its container as the compiler will."""
    root = {
        "id": spec["id"],
        "kind": spec["kind"],
        "partition": spec["partition"],
        "slot": spec["slot"],
        "state": spec["state"],
        "artifact_id": spec["artifact_id"],
        "evidence_id": spec["evidence_id"],
    }
    if spec["state"] == "absent":
        root.update(
            {
                "artifact_sha256": "absent",
                "container_path": None,
                "directory": None,
                "metadata": {
                    key: {"state": "absent", "evidence_id": spec["evidence_id"]}
                    for key in ("modules_dep", "modules_softdep", "modules_load", "ueventd")
                },
            }
        )
        return root

    container = spec["container_path"]
    root["container_path"] = container
    root["artifact_sha256"] = sha256_file(container)

    if spec["state"] == "non-module-bearing":
        root["directory"] = None
        root["metadata"] = {
            key: {"state": "absent", "evidence_id": spec["evidence_id"]}
            for key in ("modules_dep", "modules_softdep", "modules_load", "ueventd")
        }
        return root

    directory = spec["directory"]
    root["directory"] = directory
    ev = spec["evidence_id"]
    root["metadata"] = {
        "modules_dep": metadata_entry(directory, "lib/modules/modules.dep", ev),
        "modules_softdep": metadata_entry(directory, "lib/modules/modules.softdep", ev),
        "modules_load": metadata_entry(directory, "lib/modules/modules.load", ev),
        "ueventd": metadata_entry(directory, "etc/ueventd.rc", ev),
    }
    return root


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roots", required=True, help="JSON file describing roots")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    with open(args.roots) as handle:
        declared = json.load(handle)

    roots: list[dict] = []
    artifacts: list[dict] = []
    for spec in declared["roots"]:
        roots.append(build_root(spec))
        if spec["state"] == "module-bearing":
            artifacts.extend(
                collect_modules(spec["directory"], spec["id"], spec["artifact_prefix"])
            )

    spec_out = {
        "schema": "stock-kmi-audit-v1",
        "inventory": {
            "inventory_complete": declared.get("inventory_complete", False),
            "dlkm_partitions_complete": declared.get("dlkm_partitions_complete", False),
            "vendor_ramdisk_fragments_complete": declared.get(
                "vendor_ramdisk_fragments_complete", False
            ),
            "dlkm_discovery_evidence_id": declared["dlkm_discovery_evidence_id"],
            "vendor_fragment_discovery_evidence_id": declared[
                "vendor_fragment_discovery_evidence_id"
            ],
            "roots": roots,
        },
        "artifacts": sorted(artifacts, key=lambda r: (r["source_root_id"], r["path"])),
        "subsystems": declared.get("subsystems", []),
    }

    with open(args.output, "w") as handle:
        json.dump(spec_out, handle, indent=2, sort_keys=True)
        handle.write("\n")

    bearing = sum(1 for r in roots if r["state"] == "module-bearing")
    print(
        f"wrote {args.output}: {len(roots)} roots "
        f"({bearing} module-bearing), {len(artifacts)} module artifacts"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
