#!/usr/bin/env python3
"""Black-box host fixtures for the stock-KMI audit compiler.

The ``.ko`` files are inert byte fixtures.  These tests exercise inventory,
closure, identity, policy, evidence, and canonical-output behavior only; they
never invoke a device or a kernel module syscall.

@ref LLP 0137#stock-kmi-kernel-module-contract — executable positive and
negative fixtures guard the Tier 3 manifest gate.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Callable


TOOL = Path(__file__).with_name("stock_kmi_check.py")
MAX_EVIDENCE_BYTES = 2 * 1024 * 1024
MAX_METADATA_BYTES = 2 * 1024 * 1024
MAX_RUNTIME_ARTIFACT_BYTES = 128 * 1024 * 1024
REQUIRED_ENV_KEYS = [
    "STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256",
    "STOCK_KMI_EXPECTED_KMI_SHA256",
    "STOCK_KMI_EXPECTED_ABI_SHA256",
    "STOCK_KMI_EXPECTED_COMPILER_SHA256",
    "STOCK_KMI_COMPILER",
    "STOCK_KMI_STOCK_BUILD",
    "STOCK_KMI_KERNEL_SOURCE_SHA256",
    "STOCK_KMI_BOOT_CHAIN_SHA256",
    "STOCK_KMI_MODULE_SIGNING_CERT_SHA256",
    "STOCK_KMI_EMERGENCY_SINK0_KIND",
    "STOCK_KMI_EMERGENCY_SINK0_PATH",
    "STOCK_KMI_EMERGENCY_SINK1_KIND",
    "STOCK_KMI_EMERGENCY_SINK1_PATH",
    "STOCK_KMI_EMERGENCY_SINK1_MAJOR",
    "STOCK_KMI_EMERGENCY_SINK1_MINOR",
    "STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256",
    "STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256",
]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pin(key: str, value: str) -> dict[str, str]:
    return {
        "reviewed": value,
        "observed": value,
        "evidence_id": f"identity-{key}-001",
    }


def boot_chain_digest(roots: list[dict[str, Any]]) -> str:
    inventory = {
        "schema": "stock-kmi-boot-chain-inventory-v1",
        "roots": [
            {
                "artifact_id": row["artifact_id"],
                "artifact_sha256": row["artifact_sha256"],
                "id": row["id"],
                "kind": row["kind"],
                "partition": row["partition"],
                "slot": row["slot"],
                "state": row["state"],
            }
            for row in sorted(roots, key=lambda item: item["id"])
        ],
    }
    encoded = (
        json.dumps(
            inventory,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        )
        + "\n"
    ).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


def evidence_ids(spec: dict[str, Any]) -> set[str]:
    result: set[str] = set()
    for pair in spec["identity"].values():
        result.add(pair["evidence_id"])
    result.add(spec["boot_chain"]["dlkm_discovery_evidence_id"])
    result.add(spec["boot_chain"]["vendor_fragment_discovery_evidence_id"])
    result.add(spec["governance"]["gate_a0"]["evidence_id"])
    for row in spec["governance"]["accepted_platform_firmware"]:
        result.add(row["evidence_id"])
    result.add(spec["governance"]["update_security"]["evidence_id"])
    result.add(spec["governance"]["lifecycle_gate"]["evidence_id"])
    for root in spec["boot_chain"]["roots"]:
        result.add(root["evidence_id"])
        for declaration in root["metadata"].values():
            if declaration["state"] == "absent":
                result.add(declaration["evidence_id"])
    for row in spec["dependency_resolutions"]:
        result.add(row["evidence_id"])
    for row in spec["cycle_justifications"]:
        result.add(row["evidence_id"])
    for row in spec["subsystems"]:
        result.add(row["evidence_id"])
    for row in spec["artifacts"]:
        result.add(row["compliance"]["evidence_id"])
    for row in spec["admission"]["modules"]:
        if row["empirical"]["evidence_id"] is not None:
            result.add(row["empirical"]["evidence_id"])
        result.add(row["signature_evidence_id"])
    for row in spec["firmware"]:
        result.add(row["evidence_id"])
        result.add(row["compliance"]["evidence_id"])
    for row in spec["evidence_sinks"]:
        result.add(row["proof_id"])
        if row["provisioning"] is not None:
            result.add(row["provisioning"]["evidence_id"])
    result.discard("pending")
    return result


def populate_evidence_catalog(root: Path, spec: dict[str, Any]) -> None:
    evidence_dir = root / "evidence"
    evidence_dir.mkdir(exist_ok=True)
    catalog: list[dict[str, str]] = []
    existing = {
        row["id"]: row for row in spec.get("evidence_catalog", [])
    }
    for evidence_id in sorted(evidence_ids(spec)):
        if evidence_id in existing:
            catalog.append(existing[evidence_id])
            continue
        proof = evidence_dir / f"{evidence_id}.txt"
        proof.write_text(
            f"reviewed proof artifact for {evidence_id}\n",
            encoding="ascii",
        )
        catalog.append(
            {
                "id": evidence_id,
                "path": proof.relative_to(root).as_posix(),
                "sha256": digest(proof),
            }
        )
    spec["evidence_catalog"] = catalog


def absent_metadata(label: str) -> dict[str, Any]:
    return {
        "modules_dep": {
            "state": "absent",
            "evidence_id": f"{label}-modules-dep-absent",
        },
        "modules_softdep": {
            "state": "absent",
            "evidence_id": f"{label}-modules-softdep-absent",
        },
        "modules_load": {
            "state": "absent",
            "evidence_id": f"{label}-modules-load-absent",
        },
        "ueventd": {
            "state": "absent",
            "evidence_id": f"{label}-ueventd-absent",
        },
    }


def absent_root(
    root_id: str,
    kind: str,
    partition: str,
    *,
    state: str = "absent",
) -> dict[str, Any]:
    return {
        "id": root_id,
        "kind": kind,
        "partition": partition,
        "slot": "_a",
        "state": state,
        "artifact_id": f"{root_id}-container",
        "artifact_sha256": "absent" if state == "absent" else "9" * 64,
        "container_path": None,
        "directory": None,
        "evidence_id": f"{root_id}-inventory-proof",
        "metadata": absent_metadata(root_id),
    }


def make_fixture(root: Path) -> dict[str, Any]:
    module_root = root / "vendor-kernel-boot"
    module_root.mkdir(parents=True)
    dependency = module_root / "dep.ko"
    display = module_root / "display.ko"
    dependency.write_bytes(b"fixture dependency module\n")
    display.write_bytes(b"fixture display module\n")
    modules_dep = module_root / "modules.dep"
    modules_dep.write_text("dep.ko:\ndisplay.ko: dep.ko\n", encoding="utf-8")
    modules_load = module_root / "modules.load"
    modules_load.write_text("display.ko\n", encoding="utf-8")

    firmware_dir = root / "firmware-source"
    firmware_dir.mkdir()
    firmware = firmware_dir / "panel.bin"
    firmware.write_bytes(b"fixture panel firmware\n")

    roots = [
        absent_root("boot-a", "boot", "boot", state="non-module-bearing"),
        {
            "id": "vkb-a",
            "kind": "vendor_kernel_boot",
            "partition": "vendor_kernel_boot",
            "slot": "_a",
            "state": "module-bearing",
            "artifact_id": "vkb-a-container",
            "artifact_sha256": "8" * 64,
            "container_path": None,
            "directory": "vendor-kernel-boot",
            "evidence_id": "vkb-a-inventory-proof",
            "metadata": {
                "modules_dep": {
                    "state": "present",
                    "path": "modules.dep",
                    "sha256": digest(modules_dep),
                },
                "modules_softdep": {
                    "state": "absent",
                    "evidence_id": "vkb-a-softdep-absent",
                },
                "modules_load": {
                    "state": "present",
                    "path": "modules.load",
                    "sha256": digest(modules_load),
                },
                "ueventd": {
                    "state": "absent",
                    "evidence_id": "vkb-a-ueventd-absent",
                },
            },
        },
        absent_root("vendor-boot-a", "vendor_boot", "vendor_boot", state="non-module-bearing"),
        absent_root("init-boot-a", "init_boot", "init_boot", state="non-module-bearing"),
        absent_root("vendor-dlkm-a", "dlkm", "vendor_dlkm"),
        absent_root("system-dlkm-a", "dlkm", "system_dlkm"),
        absent_root("odm-dlkm-a", "dlkm", "odm_dlkm"),
        absent_root("system-ext-dlkm-a", "dlkm", "system_ext_dlkm"),
        absent_root("product-dlkm-a", "dlkm", "product_dlkm"),
        absent_root(
            "vendor-ramdisk-fragments-a",
            "vendor_ramdisk_fragment",
            "vendor_boot",
        ),
    ]

    containers = root / "containers"
    containers.mkdir()
    for row in roots:
        if row["state"] == "absent":
            continue
        container = containers / f"{row['id']}.img"
        container.write_bytes(
            f"reviewed container artifact for {row['id']}\n".encode("ascii")
        )
        row["container_path"] = container.relative_to(root).as_posix()
        row["artifact_sha256"] = digest(container)

    identity = {
        "stock_build": pin("stock-build", "Pong-U2.6-260128"),
        "kernel_release": pin("kernel-release", "5.4.210-qgki-gfixture"),
        "kernel_source_sha256": pin("kernel-source", "1" * 64),
        "kernel_config_sha256": pin("kernel-config", "2" * 64),
        "compiler": pin("compiler-name", "clang-18.0.0"),
        "compiler_sha256": pin("compiler-binary", "3" * 64),
        "kmi_sha256": pin("kmi", "4" * 64),
        "abi_sha256": pin("abi", "5" * 64),
        "slot": pin("slot", "_a"),
        "boot_chain_sha256": pin(
            "boot-chain-inventory", boot_chain_digest(roots)
        ),
        "bootconfig_sha256": pin("bootconfig", "7" * 64),
        "bootloader_version": pin("bootloader-version", "00324-PAKALA-1"),
        "cmdline_sha256": pin("cmdline", "0" * 64),
        "device_tree_sha256": pin("device-tree", "a" * 64),
        "module_signing_cert_sha256": pin("module-signing-cert", "b" * 64),
        "vbmeta_device_state": pin("vbmeta-device-state", "unlocked"),
        "vbmeta_sha256": pin("vbmeta-digest", "c" * 64),
        "verified_boot_state": pin("verified-boot-state", "orange"),
    }

    spec = {
        "schema": "stock-kmi-audit-v1",
        "evidence_catalog": [],
        "governance": {
            "gate_a0": {
                "determination": "affirmative",
                "lawful_source": "authorized",
                "extraction_static_analysis": "authorized",
                "modified_environment_execution": "authorized",
                "provider_exposure": "restricted",
                "evidence_handling": "approved",
                "second_operator_path": "single_operator",
                "legacy_evidence": "retrospective_record",
                "evidence_id": "gate-a0-owner-determination-001",
            },
            "accepted_platform_firmware": [
                {
                    "artifact_id": "fixture-bootloader-firmware",
                    "component": "fixture bootloader firmware",
                    "load_stage": "bootloader",
                    "sha256": "e" * 64,
                    "evidence_id": "platform-firmware-inventory-001",
                }
            ],
            "update_security": {
                "owner": "Expose kernel substrate owner",
                "review_trigger": "OTA or security advisory",
                "evidence_id": "update-security-owner-001",
            },
            "lifecycle_gate": {
                "owner": "Expose device support owner",
                "action": "device_demotion",
                "trigger": "unsupported OTA or failed support-tier test",
                "evidence_id": "lifecycle-gate-001",
            },
        },
        "identity": identity,
        "boot_chain": {
            "inventory_complete": True,
            "dlkm_partitions_complete": True,
            "vendor_ramdisk_fragments_complete": True,
            "dlkm_discovery_evidence_id": "dlkm-discovery-001",
            "vendor_fragment_discovery_evidence_id": "vendor-fragment-discovery-001",
            "roots": roots,
        },
        "artifacts": [
            {
                "kernel_name": "dep",
                "source_root_id": "vkb-a",
                "path": "dep.ko",
                "sha256": digest(dependency),
                "artifact_id": "vkb-dep",
                "compliance": {
                    "source_class": "stock_binary",
                    "license_expression": "GPL-2.0-only",
                    "provenance": "fixture-vendor-kernel-boot-container",
                    "redistribution": "restricted",
                    "evidence_id": "vkb-dep-provenance-001",
                },
            },
            {
                "kernel_name": "display",
                "source_root_id": "vkb-a",
                "path": "display.ko",
                "sha256": digest(display),
                "artifact_id": "vkb-display",
                "compliance": {
                    "source_class": "stock_binary",
                    "license_expression": "GPL-2.0-only",
                    "provenance": "fixture-vendor-kernel-boot-container",
                    "redistribution": "restricted",
                    "evidence_id": "vkb-display-provenance-001",
                },
            },
        ],
        "dependency_resolutions": [],
        "cycle_justifications": [],
        "subsystems": [
            {
                "id": "display",
                "rationale": "DSI panel and SDE display root for the D6 tranche",
                "root_modules": ["vkb-display"],
                "evidence_id": "display-root-review-001",
            }
        ],
        "admission": {
            "load_order": ["vkb-dep", "vkb-display"],
            "modules": [
                {
                    "kernel_name": "dep",
                    "artifact_id": "vkb-dep",
                    "source_root_id": "vkb-a",
                    "source_path": "dep.ko",
                    "staged_path": "/lib/modules/stock-kmi/dep.ko",
                    "args": "",
                    "expected_parameters": {},
                    "dependency_closed": True,
                    "empirical": {
                        "status": "dependency_only",
                        "method": "dependency_graph",
                        "evidence_id": None,
                    },
                    "expected_sig_ok": True,
                    "signature_evidence_id": "dep-signature-classification-001",
                },
                {
                    "kernel_name": "display",
                    "artifact_id": "vkb-display",
                    "source_root_id": "vkb-a",
                    "source_path": "display.ko",
                    "staged_path": "/lib/modules/stock-kmi/display.ko",
                    "args": "panel=fixture",
                    "expected_parameters": {"panel": "fixture"},
                    "dependency_closed": True,
                    "empirical": {
                        "status": "necessary",
                        "method": "request_module",
                        "evidence_id": "display-request-module-001",
                    },
                    "expected_sig_ok": True,
                    "signature_evidence_id": "display-signature-classification-001",
                },
            ],
        },
        "firmware": [
            {
                "request_path": "qcom/panel.bin",
                "source_path": "firmware-source/panel.bin",
                "staged_path": "/lib/firmware/qcom/panel.bin",
                "sha256": digest(firmware),
                "requester_module": "display",
                "request_timing": "synchronous",
                "evidence_id": "panel-firmware-request-001",
                "compliance": {
                    "source_class": "stock_binary",
                    "license_expression": "LicenseRef-Nothing-Stock-Firmware",
                    "provenance": "fixture-stock-firmware-container",
                    "redistribution": "restricted",
                    "evidence_id": "panel-firmware-provenance-001",
                },
            }
        ],
        "signature_policy": {
            "module_sig_protect": True,
            "firmware_fallback_disabled": True,
            "expected_taint": 0,
        },
        "evidence_sinks": [
            {
                "index": 0,
                "kind": "pmsg",
                "path": "/dev/pmsg0",
                "independence_id": "reserved-ramoops-region",
                "proof_id": "sink-pmsg-retrieval-001",
                "pre_transaction": True,
                "required_modules": [],
                "provisioning": None,
            },
            {
                "index": 1,
                "kind": "reserved_memory",
                "path": "/dev/expose-emergency-record",
                "independence_id": "boot-artifact-record",
                "proof_id": "sink-boot-record-retrieval-001",
                "pre_transaction": True,
                "required_modules": [],
                "provisioning": {
                    "major": 240,
                    "minor": 0,
                    "driver_builtin": True,
                    "sysfs_identity_sha256": "f" * 64,
                    "evidence_id": "sink1-device-provisioning-001",
                },
            },
        ],
    }
    populate_evidence_catalog(root, spec)
    return spec


class StockKmiAuditFixtures(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="stock-kmi-audit-test.")
        self.root = Path(self.temp.name)
        self.spec = make_fixture(self.root)
        self.spec_path = self.root / "audit.json"
        self.output = self.root / "out"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write_spec(self, spec: dict[str, Any] | None = None) -> None:
        self.spec_path.write_text(
            json.dumps(spec or self.spec, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    def run_compile(
        self,
        *,
        mode: str = "creditable",
        output: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        self.write_spec()
        return subprocess.run(
            [
                sys.executable,
                str(TOOL),
                "compile",
                "--spec",
                str(self.spec_path),
                "--mode",
                mode,
                "--output-dir",
                str(output or self.output),
            ],
            text=True,
            capture_output=True,
            check=False,
        )

    def assert_rejected(
        self,
        needle: str,
        mutation: Callable[[dict[str, Any]], None],
        *,
        mode: str = "creditable",
    ) -> None:
        mutation(self.spec)
        result = self.run_compile(mode=mode)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn(needle, result.stderr)
        self.assertFalse((self.output / "runtime.manifest").exists())

    def rewrite_modules_dep(self, text: str) -> None:
        path = self.root / "vendor-kernel-boot" / "modules.dep"
        path.write_text(text, encoding="utf-8")
        root = self.root_by_id("vkb-a")
        root["metadata"]["modules_dep"]["sha256"] = digest(path)

    def root_by_id(self, root_id: str) -> dict[str, Any]:
        return next(
            row
            for row in self.spec["boot_chain"]["roots"]
            if row["id"] == root_id
        )

    def refresh_boot_chain_pin(self) -> None:
        value = boot_chain_digest(self.spec["boot_chain"]["roots"])
        pair = self.spec["identity"]["boot_chain_sha256"]
        pair["reviewed"] = value
        pair["observed"] = value

    def add_evidence(self, evidence_id: str) -> None:
        proof = self.root / "evidence" / f"{evidence_id}.txt"
        proof.write_text(
            f"reviewed proof artifact for {evidence_id}\n",
            encoding="ascii",
        )
        self.spec["evidence_catalog"].append(
            {
                "id": evidence_id,
                "path": proof.relative_to(self.root).as_posix(),
                "sha256": digest(proof),
            }
        )

    def catalog_row(self, evidence_id: str) -> dict[str, str]:
        return next(
            row
            for row in self.spec["evidence_catalog"]
            if row["id"] == evidence_id
        )

    def make_vendor_dlkm_module_bearing(
        self, filename: str, contents: bytes, kernel_name: str
    ) -> None:
        directory = self.root / "vendor-dlkm"
        directory.mkdir()
        module = directory / filename
        module.write_bytes(contents)
        modules_dep = directory / "modules.dep"
        modules_dep.write_text(f"{filename}:\n", encoding="utf-8")
        container = self.root / "containers" / "vendor-dlkm-a.img"
        container.write_bytes(b"reviewed vendor_dlkm container\n")
        root = next(
            row
            for row in self.spec["boot_chain"]["roots"]
            if row["id"] == "vendor-dlkm-a"
        )
        root.update(
            {
                "state": "module-bearing",
                "artifact_sha256": digest(container),
                "container_path": container.relative_to(self.root).as_posix(),
                "directory": "vendor-dlkm",
                "metadata": {
                    "modules_dep": {
                        "state": "present",
                        "path": "modules.dep",
                        "sha256": digest(modules_dep),
                    },
                    "modules_softdep": {
                        "state": "absent",
                        "evidence_id": "vendor-dlkm-softdep-absent",
                    },
                    "modules_load": {
                        "state": "absent",
                        "evidence_id": "vendor-dlkm-load-absent",
                    },
                    "ueventd": {
                        "state": "absent",
                        "evidence_id": "vendor-dlkm-ueventd-absent",
                    },
                },
            }
        )
        self.spec["artifacts"].append(
            {
                "kernel_name": kernel_name,
                "source_root_id": "vendor-dlkm-a",
                "path": filename,
                "sha256": digest(module),
                "artifact_id": f"vendor-dlkm-{kernel_name}",
                "compliance": {
                    "source_class": "stock_binary",
                    "license_expression": "GPL-2.0-only",
                    "provenance": "fixture-vendor-dlkm-container",
                    "redistribution": "restricted",
                    "evidence_id": f"vendor-dlkm-{kernel_name}-provenance",
                },
            }
        )
        populate_evidence_catalog(self.root, self.spec)
        self.refresh_boot_chain_pin()

    def test_positive_creditable_outputs_are_canonical_and_deterministic(self) -> None:
        first = self.run_compile()
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        self.assertIn("label=CREDITABLE", first.stdout)
        manifest = (self.output / "runtime.manifest").read_bytes()
        self.assertTrue(manifest.endswith(b"\n"))
        lines = manifest.decode().splitlines()
        self.assertEqual(lines[0], "stock-kmi-manifest-v1")
        self.assertEqual(lines[1], "mode\tcreditable")
        identity_lines = [line for line in lines if line.startswith("identity\t")]
        self.assertEqual(identity_lines, sorted(identity_lines))
        policy_index = next(i for i, line in enumerate(lines) if line.startswith("policy\t"))
        self.assertGreater(policy_index, max(lines.index(line) for line in identity_lines))
        module_lines = [line for line in lines if line.startswith("module\t")]
        self.assertEqual([line.split("\t")[1] for line in module_lines], ["0", "1"])
        self.assertTrue(all(line.endswith("\tsig_ok=1") for line in module_lines))
        firmware_lines = [
            line for line in lines if line.startswith("firmware\t")
        ]
        self.assertEqual(len(firmware_lines), 1)
        self.assertEqual(firmware_lines[0].split("\t")[-1], "synchronous")
        self.assertTrue(lines[-1] == "end\t2\t1\t1")

        copy_rows = (self.output / "copy-plan.tsv").read_text().splitlines()
        self.assertEqual(len(copy_rows), 3)
        for row in copy_rows:
            fields = row.split("\t")
            self.assertEqual(len(fields), 4)
            self.assertIn(fields[0], {"module", "firmware"})
            self.assertTrue(Path(fields[1]).is_absolute())
            self.assertTrue(fields[2].startswith("/lib/"))
            self.assertRegex(fields[3], r"^[0-9a-f]{64}$")

        env_lines = (self.output / "build.env").read_text().splitlines()
        self.assertEqual(
            [line.split("=", 1)[0] for line in env_lines],
            REQUIRED_ENV_KEYS,
        )
        self.assertTrue(all("'" not in line and "$" not in line for line in env_lines))
        report = json.loads((self.output / "audit-report.json").read_text())
        self.assertTrue(report["creditable"])
        self.assertEqual(report["qualification_label"], "creditable")
        self.assertEqual(
            report["inventory"]["boot_chain_sha256"],
            self.spec["identity"]["boot_chain_sha256"]["reviewed"],
        )
        self.assertTrue(report["evidence_catalog"])
        self.assertTrue(
            all(row["uses"] for row in report["evidence_catalog"])
        )
        self.assertTrue(
            all(row["container_path"] is not None for row in report["inventory"]["roots"]
                if row["state"] != "absent")
        )
        self.assertTrue(
            all(row["proof_id"] != row["proof_sha256"]
                for row in report["evidence_sinks"])
        )
        self.assertEqual(
            report["audited_union"][0]["source_class"], "stock_binary"
        )
        self.assertEqual(
            report["audited_union"][0]["empirical_status"],
            "dependency_only",
        )
        self.assertEqual(
            report["firmware"][0]["redistribution"], "restricted"
        )
        manifest_checker = os.environ.get("STOCK_KMI_MANIFEST_CHECKER")
        if manifest_checker:
            checked = subprocess.run(
                [manifest_checker, str(self.output / "runtime.manifest")],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(
                checked.returncode,
                0,
                checked.stdout + checked.stderr,
            )

        first_outputs = {
            name: (self.output / name).read_bytes()
            for name in (
                "runtime.manifest",
                "copy-plan.tsv",
                "build.env",
                "audit-report.json",
            )
        }
        second_output = self.root / "out-second"
        second = self.run_compile(output=second_output)
        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        for name, expected in first_outputs.items():
            self.assertEqual((second_output / name).read_bytes(), expected)

    def test_qualification_pending_is_labeled_non_creditable(self) -> None:
        self.spec["admission"]["modules"][0]["empirical"] = {
            "status": "pending",
            "method": "pending",
            "evidence_id": "pending",
        }
        self.spec["evidence_sinks"][0]["proof_id"] = "pending"
        result = self.run_compile(mode="qualification")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("label=NON-CREDITABLE", result.stdout)
        manifest = (self.output / "runtime.manifest").read_text()
        self.assertTrue(manifest.startswith("stock-kmi-manifest-v1\nmode\tqualification\n"))
        report = json.loads((self.output / "audit-report.json").read_text())
        self.assertFalse(report["creditable"])
        self.assertEqual(report["qualification_label"], "non-creditable-qualification")
        self.assertEqual(report["audited_union"][0]["empirical_status"], "pending")

    def test_qualification_allows_pending_signature_proof_but_is_not_creditable(
        self,
    ) -> None:
        self.spec["admission"]["modules"][0]["signature_evidence_id"] = "pending"
        result = self.run_compile(mode="qualification")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads((self.output / "audit-report.json").read_text())
        self.assertFalse(report["creditable"])
        self.assertEqual(
            report["audited_union"][0]["signature_evidence_id"],
            "pending",
        )

    def test_sig_ok_false_class_is_emitted_and_reported(self) -> None:
        self.spec["admission"]["modules"][0]["expected_sig_ok"] = False
        result = self.run_compile()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        module_line = next(
            line
            for line in (self.output / "runtime.manifest").read_text().splitlines()
            if line.startswith("module\t0\t")
        )
        self.assertTrue(module_line.endswith("\tsig_ok=0"))
        report = json.loads((self.output / "audit-report.json").read_text())
        self.assertFalse(report["audited_union"][0]["expected_sig_ok"])

    def test_missing_empirical_evidence_catalog_entry_is_rejected(self) -> None:
        evidence_id = "display-request-module-001"
        self.spec["evidence_catalog"] = [
            row
            for row in self.spec["evidence_catalog"]
            if row["id"] != evidence_id
        ]
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("is absent from evidence_catalog", result.stderr)

    def test_missing_root_inventory_evidence_catalog_entry_is_rejected(self) -> None:
        self.spec["boot_chain"]["roots"][0]["evidence_id"] = "not-cataloged"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("not-cataloged", result.stderr)

    def test_missing_metadata_absence_evidence_catalog_entry_is_rejected(self) -> None:
        self.spec["boot_chain"]["roots"][0]["metadata"]["modules_softdep"][
            "evidence_id"
        ] = "not-cataloged"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("not-cataloged", result.stderr)

    def test_missing_subsystem_evidence_catalog_entry_is_rejected(self) -> None:
        self.spec["subsystems"][0]["evidence_id"] = "not-cataloged"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("not-cataloged", result.stderr)

    def test_missing_signature_class_evidence_is_rejected(self) -> None:
        self.spec["admission"]["modules"][0][
            "signature_evidence_id"
        ] = "not-cataloged"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("not-cataloged", result.stderr)

    def test_signature_class_must_be_boolean(self) -> None:
        self.spec["admission"]["modules"][0]["expected_sig_ok"] = 1
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("expected_sig_ok: expected boolean", result.stderr)

    def test_module_compliance_evidence_is_required(self) -> None:
        self.spec["artifacts"][0]["compliance"][
            "evidence_id"
        ] = "not-cataloged"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("not-cataloged", result.stderr)

    def test_firmware_compliance_evidence_is_required(self) -> None:
        self.spec["firmware"][0]["compliance"]["evidence_id"] = "not-cataloged"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("not-cataloged", result.stderr)

    def test_pending_compliance_is_non_creditable(self) -> None:
        compliance = self.spec["artifacts"][0]["compliance"]
        compliance.update(
            {
                "source_class": "pending",
                "license_expression": "pending",
                "provenance": "pending",
                "redistribution": "pending",
                "evidence_id": "pending",
            }
        )
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("pending compliance classification is non-creditable", result.stderr)

    def test_qualification_allows_pending_compliance(self) -> None:
        compliance = self.spec["firmware"][0]["compliance"]
        compliance.update(
            {
                "source_class": "pending",
                "license_expression": "pending",
                "provenance": "pending",
                "redistribution": "pending",
                "evidence_id": "pending",
            }
        )
        result = self.run_compile(mode="qualification")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads((self.output / "audit-report.json").read_text())
        self.assertFalse(report["creditable"])
        self.assertEqual(report["firmware"][0]["source_class"], "pending")

    def test_pending_signature_class_evidence_is_non_creditable(self) -> None:
        self.spec["admission"]["modules"][0]["signature_evidence_id"] = "pending"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("pending evidence is non-creditable", result.stderr)

    def test_evidence_digest_mismatch_is_rejected(self) -> None:
        self.catalog_row("display-request-module-001")["sha256"] = "f" * 64
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("SHA-256 mismatch", result.stderr)

    def test_missing_evidence_artifact_is_rejected(self) -> None:
        row = self.catalog_row("display-request-module-001")
        (self.root / row["path"]).unlink()
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("missing file", result.stderr)

    def test_empty_evidence_artifact_is_rejected(self) -> None:
        row = self.catalog_row("display-request-module-001")
        proof = self.root / row["path"]
        proof.write_bytes(b"")
        row["sha256"] = digest(proof)
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("proof artifact is empty", result.stderr)

    def test_oversize_evidence_artifact_rejected_before_hashing(self) -> None:
        row = self.catalog_row("display-request-module-001")
        proof = self.root / row["path"]
        with proof.open("r+b") as handle:
            handle.truncate(MAX_EVIDENCE_BYTES + 1)
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn(
            f"proof artifact exceeds {MAX_EVIDENCE_BYTES} bytes",
            result.stderr,
        )

    def test_symlink_evidence_artifact_is_rejected(self) -> None:
        row = self.catalog_row("display-request-module-001")
        proof = self.root / row["path"]
        target = self.root / "real-proof.txt"
        target.write_bytes(proof.read_bytes())
        proof.unlink()
        proof.symlink_to(target)
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("symlinks are not attested inputs", result.stderr)

    def test_duplicate_evidence_artifact_alias_is_rejected(self) -> None:
        first = self.catalog_row("display-request-module-001")
        second = self.catalog_row("dep-signature-classification-001")
        second["path"] = first["path"]
        second["sha256"] = first["sha256"]
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("proof artifact already cataloged", result.stderr)

    def test_root_container_digest_mismatch_is_rejected(self) -> None:
        self.spec["boot_chain"]["roots"][0]["artifact_sha256"] = "f" * 64
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("container_path: SHA-256 mismatch", result.stderr)

    def test_missing_root_container_artifact_is_rejected(self) -> None:
        root = self.spec["boot_chain"]["roots"][0]
        (self.root / root["container_path"]).unlink()
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("container_path: missing file", result.stderr)

    def test_empty_root_container_artifact_is_rejected(self) -> None:
        root = self.spec["boot_chain"]["roots"][0]
        container = self.root / root["container_path"]
        container.write_bytes(b"")
        root["artifact_sha256"] = digest(container)
        self.refresh_boot_chain_pin()
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("container artifact is empty", result.stderr)

    def test_absent_root_cannot_claim_a_container(self) -> None:
        root = self.root_by_id("vendor-dlkm-a")
        root["container_path"] = "containers/vkb-a.img"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("absent roots must use null", result.stderr)

    def test_required_stock_boot_root_cannot_be_omitted(self) -> None:
        self.spec["boot_chain"]["roots"] = [
            row
            for row in self.spec["boot_chain"]["roots"]
            if row["id"] != "boot-a"
        ]
        self.refresh_boot_chain_pin()
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("exactly one boot root for partition boot", result.stderr)

    def test_boot_chain_identity_is_derived_not_trusted(self) -> None:
        pair = self.spec["identity"]["boot_chain_sha256"]
        pair["reviewed"] = "f" * 64
        pair["observed"] = "f" * 64
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "does not match deterministic reviewed root inventory digest",
            result.stderr,
        )

    def test_root_inventory_change_invalidates_boot_chain_identity(self) -> None:
        self.spec["boot_chain"]["roots"][0]["artifact_id"] = "changed-vkb-artifact"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "does not match deterministic reviewed root inventory digest",
            result.stderr,
        )

    def test_identity_mismatch_rejected(self) -> None:
        self.assert_rejected(
            "identity.stock_build: reviewed/observed mismatch",
            lambda spec: spec["identity"]["stock_build"].update(
                {"observed": "Pong-U2.6-wrong"}
            ),
        )

    def test_identity_requires_cataloged_evidence(self) -> None:
        self.spec["identity"]["stock_build"]["evidence_id"] = "not-cataloged"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("not-cataloged", result.stderr)

    def test_gate_a0_requires_cataloged_owner_determination(self) -> None:
        self.spec["governance"]["gate_a0"]["evidence_id"] = "not-cataloged"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("not-cataloged", result.stderr)

    def test_pending_gate_a0_is_non_creditable(self) -> None:
        self.spec["governance"]["gate_a0"]["determination"] = "pending"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("pending determination is non-creditable", result.stderr)

    def test_qualification_allows_pending_governance(self) -> None:
        gate = self.spec["governance"]["gate_a0"]
        gate.update(
            {
                "determination": "pending",
                "lawful_source": "pending",
                "extraction_static_analysis": "pending",
                "modified_environment_execution": "pending",
                "provider_exposure": "pending",
                "evidence_handling": "pending",
                "second_operator_path": "pending",
                "legacy_evidence": "pending",
                "evidence_id": "pending",
            }
        )
        lifecycle = self.spec["governance"]["lifecycle_gate"]
        lifecycle.update(
            {
                "owner": "pending",
                "action": "pending",
                "trigger": "pending",
                "evidence_id": "pending",
            }
        )
        result = self.run_compile(mode="qualification")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads((self.output / "audit-report.json").read_text())
        self.assertFalse(report["creditable"])
        self.assertEqual(
            report["governance"]["gate_a0"]["determination"], "pending"
        )

    def test_platform_firmware_inventory_cannot_be_empty(self) -> None:
        self.spec["governance"]["accepted_platform_firmware"] = []
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("explicit inventory is required", result.stderr)

    def test_platform_firmware_must_be_pre_expose(self) -> None:
        self.spec["governance"]["accepted_platform_firmware"][0][
            "load_stage"
        ] = "stage0"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("not demonstrably pre-Expose", result.stderr)

    def test_pending_identity_evidence_is_non_creditable(self) -> None:
        self.spec["identity"]["kernel_release"]["evidence_id"] = "pending"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("pending evidence is non-creditable", result.stderr)

    def test_qualification_allows_pending_identity_evidence(self) -> None:
        self.spec["identity"]["kernel_release"]["evidence_id"] = "pending"
        result = self.run_compile(mode="qualification")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads((self.output / "audit-report.json").read_text())
        self.assertFalse(report["creditable"])
        identity = {
            row["key"]: row for row in report["identity"]
        }
        self.assertEqual(identity["kernel_release"]["evidence_id"], "pending")

    def test_kmi_mismatch_rejected(self) -> None:
        self.assert_rejected(
            "identity.kmi_sha256: reviewed/observed mismatch",
            lambda spec: spec["identity"]["kmi_sha256"].update(
                {"observed": "f" * 64}
            ),
        )

    def test_wrong_slot_artifact_rejected(self) -> None:
        self.assert_rejected(
            "wrong-slot artifact",
            lambda spec: spec["boot_chain"]["roots"][0].update({"slot": "_b"}),
        )

    def test_additional_discovered_dlkm_root_is_inventoried(self) -> None:
        self.spec["boot_chain"]["roots"].append(
            absent_root("vendor-extra-dlkm-a", "dlkm", "vendor_extra_dlkm")
        )
        populate_evidence_catalog(self.root, self.spec)
        self.refresh_boot_chain_pin()
        result = self.run_compile()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads((self.output / "audit-report.json").read_text())
        self.assertIn(
            "vendor_extra_dlkm",
            {row["partition"] for row in report["inventory"]["roots"]},
        )

    def test_dlkm_discovery_requires_cataloged_evidence(self) -> None:
        self.spec["boot_chain"]["dlkm_discovery_evidence_id"] = "not-cataloged"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("not-cataloged", result.stderr)

    def test_vendor_fragment_discovery_requires_cataloged_evidence(self) -> None:
        self.spec["boot_chain"][
            "vendor_fragment_discovery_evidence_id"
        ] = "not-cataloged"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("not-cataloged", result.stderr)

    def test_every_root_requires_ueventd_declaration(self) -> None:
        self.spec["boot_chain"]["roots"][0]["metadata"].pop("ueventd")
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("missing key(s): ueventd", result.stderr)

    def test_present_ueventd_metadata_is_hashed_and_reported(self) -> None:
        ueventd = self.root / "vendor-kernel-boot" / "ueventd.rc"
        ueventd.write_text("/dev/example 0600 root root\n", encoding="ascii")
        self.root_by_id("vkb-a")["metadata"]["ueventd"] = {
            "state": "present",
            "path": "ueventd.rc",
            "sha256": digest(ueventd),
        }
        result = self.run_compile()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads((self.output / "audit-report.json").read_text())
        self.assertIn(
            "ueventd",
            {row["kind"] for row in report["inventory"]["metadata"]},
        )

    def test_compressed_module_is_rejected_by_manifest_v1(self) -> None:
        self.make_vendor_dlkm_module_bearing(
            "compressed.ko.xz", b"not actually compressed\n", "compressed"
        )
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("compressed modules are unsupported", result.stderr)

    def test_missing_dependency_rejected(self) -> None:
        self.rewrite_modules_dep("dep.ko:\ndisplay.ko: missing.ko\n")
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("unresolved dependency missing.ko", result.stderr)

    def test_oversize_metadata_rejected_before_hashing(self) -> None:
        modules_dep = self.root / "vendor-kernel-boot" / "modules.dep"
        with modules_dep.open("r+b") as handle:
            handle.truncate(MAX_METADATA_BYTES + 1)
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn(
            f"metadata exceeds {MAX_METADATA_BYTES} bytes", result.stderr
        )

    def test_signature_policy_off_rejected(self) -> None:
        self.assert_rejected(
            "module_sig_protect: must be true",
            lambda spec: spec["signature_policy"].update(
                {"module_sig_protect": False}
            ),
        )

    def test_pending_audit_rejected_in_creditable_mode(self) -> None:
        def mutate(spec: dict[str, Any]) -> None:
            spec["admission"]["modules"][1]["empirical"] = {
                "status": "pending",
                "method": "pending",
                "evidence_id": "display-bench-pending",
            }

        self.assert_rejected("pending empirical status is non-creditable", mutate)

    def test_subsystem_root_cannot_be_dependency_only(self) -> None:
        self.spec["admission"]["modules"][1]["empirical"] = {
            "status": "dependency_only",
            "method": "dependency_graph",
            "evidence_id": None,
        }
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("subsystem root vkb-display cannot be dependency_only", result.stderr)

    def test_dependency_only_cannot_claim_empirical_evidence(self) -> None:
        self.spec["admission"]["modules"][0]["empirical"][
            "evidence_id"
        ] = "display-request-module-001"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("dependency_only must use evidence_id=null", result.stderr)

    def test_pending_sink_proof_rejected_in_creditable_mode(self) -> None:
        self.assert_rejected(
            "pending evidence is non-creditable",
            lambda spec: spec["evidence_sinks"][1].update({"proof_id": "pending"}),
        )

    def test_sink_proof_requires_cataloged_artifact(self) -> None:
        self.spec["evidence_sinks"][1]["proof_id"] = "not-cataloged"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("not-cataloged", result.stderr)

    def test_sink_proof_artifacts_must_be_distinct(self) -> None:
        first = self.catalog_row("sink-pmsg-retrieval-001")
        second = self.catalog_row("sink-boot-record-retrieval-001")
        second_path = self.root / second["path"]
        second_path.write_bytes((self.root / first["path"]).read_bytes())
        second["sha256"] = digest(second_path)
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("proof artifacts must be independent", result.stderr)

    def test_sink_zero_must_be_pmsg0(self) -> None:
        self.spec["evidence_sinks"][0]["path"] = "/dev/other-pmsg"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("sink 0 must be pmsg at /dev/pmsg0", result.stderr)

    def test_sink_one_must_not_be_pmsg(self) -> None:
        self.spec["evidence_sinks"][1]["kind"] = "pmsg"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "sink 1 must be reserved_memory at /dev/expose-emergency-record",
            result.stderr,
        )

    def test_sink_one_requires_exact_reserved_memory_path(self) -> None:
        self.spec["evidence_sinks"][1]["path"] = "/dev/other-reserved-memory"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "sink 1 must be reserved_memory at /dev/expose-emergency-record",
            result.stderr,
        )

    def test_sink_one_requires_builtin_driver(self) -> None:
        self.spec["evidence_sinks"][1]["provisioning"][
            "driver_builtin"
        ] = False
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("driver_builtin: must be true", result.stderr)

    def test_sink_one_rejects_reserved_major_zero(self) -> None:
        self.spec["evidence_sinks"][1]["provisioning"]["major"] = 0
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("major: invalid dev_t component", result.stderr)

    def test_sink_one_rejects_major_outside_linux_dev_t(self) -> None:
        self.spec["evidence_sinks"][1]["provisioning"]["major"] = 4096
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("major: invalid dev_t component", result.stderr)

    def test_sink_one_requires_valid_sysfs_identity_digest(self) -> None:
        self.spec["evidence_sinks"][1]["provisioning"][
            "sysfs_identity_sha256"
        ] = "not-a-digest"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("expected lowercase SHA-256", result.stderr)

    def test_sink_one_provisioning_requires_cataloged_evidence(self) -> None:
        self.spec["evidence_sinks"][1]["provisioning"][
            "evidence_id"
        ] = "not-cataloged"
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("not-cataloged", result.stderr)

    def test_sink_zero_cannot_have_provisioning(self) -> None:
        self.spec["evidence_sinks"][0]["provisioning"] = copy.deepcopy(
            self.spec["evidence_sinks"][1]["provisioning"]
        )
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("sink 0 must use null", result.stderr)

    def test_firmware_digest_mismatch_rejected(self) -> None:
        self.assert_rejected(
            "SHA-256 mismatch",
            lambda spec: spec["firmware"][0].update({"sha256": "0" * 64}),
        )

    def test_deferred_firmware_is_rejected_in_every_v1_mode(self) -> None:
        for timing in ("late", "asynchronous"):
            for mode in ("qualification", "creditable"):
                with self.subTest(timing=timing, mode=mode):
                    self.spec["firmware"][0]["request_timing"] = timing
                    result = self.run_compile(mode=mode)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(
                        "stock-kmi-manifest-v1 supports only synchronous",
                        result.stderr,
                    )

    def test_missing_firmware_rejected(self) -> None:
        (self.root / "firmware-source" / "panel.bin").unlink()
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("missing file", result.stderr)

    def test_oversize_firmware_artifact_rejected_before_hashing(self) -> None:
        firmware = self.root / "firmware-source" / "panel.bin"
        with firmware.open("r+b") as handle:
            handle.truncate(MAX_RUNTIME_ARTIFACT_BYTES + 1)
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn(
            f"runtime artifact exceeds {MAX_RUNTIME_ARTIFACT_BYTES} bytes",
            result.stderr,
        )

    def test_empty_firmware_artifact_is_rejected(self) -> None:
        firmware = self.root / "firmware-source" / "panel.bin"
        firmware.write_bytes(b"")
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("runtime artifact is empty", result.stderr)

    def test_cross_root_duplicate_name_and_path_are_inventoried(self) -> None:
        self.make_vendor_dlkm_module_bearing("dep.ko", b"wrong root dep\n", "dep")
        result = self.run_compile()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads((self.output / "audit-report.json").read_text())
        duplicate_rows = [
            row
            for row in report["inventory"]["artifacts"]
            if row["kernel_name"] == "dep"
        ]
        self.assertEqual(
            {row["source_root_id"] for row in duplicate_rows},
            {"vkb-a", "vendor-dlkm-a"},
        )

    def test_union_cannot_select_two_artifacts_with_same_kernel_name(self) -> None:
        self.make_vendor_dlkm_module_bearing("dep.ko", b"alternate dep\n", "dep")
        self.spec["subsystems"][0]["root_modules"].append("vendor-dlkm-dep")
        self.spec["admission"]["load_order"] = [
            "vkb-dep",
            "vendor-dlkm-dep",
            "vkb-display",
        ]
        alternate = copy.deepcopy(self.spec["admission"]["modules"][0])
        alternate.update(
            {
                "artifact_id": "vendor-dlkm-dep",
                "source_root_id": "vendor-dlkm-a",
                "source_path": "dep.ko",
                "staged_path": "/lib/modules/stock-kmi/vendor-dep.ko",
                "empirical": {
                    "status": "necessary",
                    "method": "controlled_failure",
                    "evidence_id": "display-request-module-001",
                },
            }
        )
        self.spec["admission"]["modules"].insert(1, alternate)
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("selects multiple artifacts named dep", result.stderr)

    def test_wrong_root_resolution_rejected_when_local_artifact_exists(self) -> None:
        self.make_vendor_dlkm_module_bearing("wrong.ko", b"wrong root\n", "wrong")
        self.spec["dependency_resolutions"] = [
            {
                "from_root_id": "vkb-a",
                "from_module": "display",
                "dependency_path": "dep.ko",
                "to_root_id": "vendor-dlkm-a",
                "to_path": "wrong.ko",
                "rationale": "negative fixture deliberately selects the wrong root",
                "evidence_id": "wrong-root-negative-fixture",
            }
        ]
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("wrong-root override", result.stderr)

    def test_cross_root_resolution_requires_cataloged_evidence(self) -> None:
        self.make_vendor_dlkm_module_bearing(
            "provider.ko", b"reviewed provider\n", "provider"
        )
        self.rewrite_modules_dep(
            "dep.ko:\ndisplay.ko: dep.ko missing/provider.ko\n"
        )
        self.spec["dependency_resolutions"] = [
            {
                "from_root_id": "vkb-a",
                "from_module": "display",
                "dependency_path": "missing/provider.ko",
                "to_root_id": "vendor-dlkm-a",
                "to_path": "provider.ko",
                "rationale": "reviewed cross-root selection",
                "evidence_id": "not-cataloged",
            }
        ]
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("not-cataloged", result.stderr)

    def test_explicit_multi_root_dependency_resolution_is_admitted(self) -> None:
        self.make_vendor_dlkm_module_bearing(
            "provider.ko", b"reviewed provider\n", "provider"
        )
        self.rewrite_modules_dep(
            "dep.ko:\ndisplay.ko: dep.ko missing/provider.ko\n"
        )
        self.spec["dependency_resolutions"] = [
            {
                "from_root_id": "vkb-a",
                "from_module": "display",
                "dependency_path": "missing/provider.ko",
                "to_root_id": "vendor-dlkm-a",
                "to_path": "provider.ko",
                "rationale": "selected provider from the inventoried vendor_dlkm root",
                "evidence_id": "provider-cross-root-review-001",
            }
        ]
        self.add_evidence("provider-cross-root-review-001")
        self.spec["admission"]["load_order"] = [
            "vkb-dep",
            "vendor-dlkm-provider",
            "vkb-display",
        ]
        self.spec["admission"]["modules"].insert(
            1,
            {
                "kernel_name": "provider",
                "artifact_id": "vendor-dlkm-provider",
                "source_root_id": "vendor-dlkm-a",
                "source_path": "provider.ko",
                "staged_path": "/lib/modules/stock-kmi/provider.ko",
                "args": "",
                "expected_parameters": {},
                "dependency_closed": True,
                "empirical": {
                    "status": "necessary",
                    "method": "leave_one_out",
                    "evidence_id": "provider-leave-one-out-001",
                },
                "expected_sig_ok": True,
                "signature_evidence_id": "provider-signature-classification-001",
            },
        )
        self.add_evidence("provider-leave-one-out-001")
        self.add_evidence("provider-signature-classification-001")
        result = self.run_compile()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        module_rows = [
            line
            for line in (self.output / "runtime.manifest").read_text().splitlines()
            if line.startswith("module\t")
        ]
        self.assertEqual(
            [row.split("\t")[2] for row in module_rows],
            ["dep", "provider", "display"],
        )
        self.assertEqual(module_rows[-1].split("\t")[6], "dep,provider")

    def test_argument_without_effective_parameter_attestation_is_rejected(self) -> None:
        self.assert_rejected(
            "lacks an expected_parameters attestation",
            lambda spec: spec["admission"]["modules"][1].update(
                {"expected_parameters": {}}
            ),
        )

    def test_admission_outside_exact_closure_is_rejected(self) -> None:
        def mutate(spec: dict[str, Any]) -> None:
            spec["admission"]["load_order"].append("not_in_inventory")

        self.assert_rejected("is not the exact audited closure", mutate)

    def test_missing_module_artifact_rejected(self) -> None:
        (self.root / "vendor-kernel-boot" / "display.ko").unlink()
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("missing file", result.stderr)

    def test_oversize_module_artifact_rejected_before_hashing(self) -> None:
        module = self.root / "vendor-kernel-boot" / "display.ko"
        with module.open("r+b") as handle:
            handle.truncate(MAX_RUNTIME_ARTIFACT_BYTES + 1)
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn(
            f"runtime artifact exceeds {MAX_RUNTIME_ARTIFACT_BYTES} bytes",
            result.stderr,
        )

    def test_empty_module_artifact_is_rejected(self) -> None:
        module = self.root / "vendor-kernel-boot" / "display.ko"
        module.write_bytes(b"")
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("runtime artifact is empty", result.stderr)

    def test_non_sha256_module_pin_rejected(self) -> None:
        self.assert_rejected(
            "expected lowercase SHA-256",
            lambda spec: spec["artifacts"][0].update({"sha256": "a" * 40}),
        )

    def test_missing_identity_rejected(self) -> None:
        self.assert_rejected(
            "missing required key(s): abi_sha256",
            lambda spec: spec["identity"].pop("abi_sha256"),
        )

    def test_missing_runtime_vbmeta_identity_rejected(self) -> None:
        self.assert_rejected(
            "missing required key(s): vbmeta_sha256",
            lambda spec: spec["identity"].pop("vbmeta_sha256"),
        )

    def test_invalid_vbmeta_device_state_rejected(self) -> None:
        self.assert_rejected(
            "identity.vbmeta_device_state",
            lambda spec: spec["identity"]["vbmeta_device_state"].update(
                {"reviewed": "sealed", "observed": "sealed"}
            ),
        )

    def test_invalid_verified_boot_state_rejected(self) -> None:
        self.assert_rejected(
            "identity.verified_boot_state",
            lambda spec: spec["identity"]["verified_boot_state"].update(
                {"reviewed": "purple", "observed": "purple"}
            ),
        )

    def test_ambiguous_identity_rejected(self) -> None:
        self.assert_rejected(
            "ambiguous placeholder",
            lambda spec: spec["identity"]["stock_build"].update(
                {"reviewed": "unknown", "observed": "unknown"}
            ),
        )

    def test_unjustified_dependency_cycle_rejected(self) -> None:
        self.rewrite_modules_dep("dep.ko: display.ko\ndisplay.ko: dep.ko\n")
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("lack explicit justification", result.stderr)

    def test_justified_cycle_still_rejected_when_v1_cannot_linearize_it(self) -> None:
        self.rewrite_modules_dep("dep.ko: display.ko\ndisplay.ko: dep.ko\n")
        self.spec["cycle_justifications"] = [
            {
                "modules": ["vkb-dep", "vkb-display"],
                "rationale": "fixture models a reviewed metadata cycle",
                "evidence_id": "cycle-review-001",
            }
        ]
        self.add_evidence("cycle-review-001")
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertIn("cannot be represented by stock-kmi-manifest-v1", result.stderr)

    def test_output_is_not_created_after_validation_failure(self) -> None:
        self.output.mkdir()
        marker = self.output / "keep"
        marker.write_text("untouched\n", encoding="utf-8")
        self.spec["signature_policy"]["module_sig_protect"] = False
        result = self.run_compile()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(marker.read_text(), "untouched\n")
        self.assertFalse((self.output / "runtime.manifest").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
