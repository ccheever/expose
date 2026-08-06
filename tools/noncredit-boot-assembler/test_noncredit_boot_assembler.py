#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import gzip
import importlib.util
import json
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


TOOL_PATH = Path(__file__).with_name("noncredit_boot_assembler.py")
REPOSITORY_ROOT = TOOL_PATH.resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT / "tools"))
from focaltech_touch_loader import (  # noqa: E402
    parse_loader_allowlist,
    verify_loader_and_load_order,
    verify_staged_touch_modules,
)

SPEC = importlib.util.spec_from_file_location("noncredit_boot_assembler", TOOL_PATH)
assert SPEC is not None and SPEC.loader is not None
TOOL = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = TOOL
SPEC.loader.exec_module(TOOL)


def pad4(data: bytes) -> bytes:
    return data + b"\x00" * ((-len(data)) % 4)


def newc_entry(
    name: str,
    mode: int,
    payload: bytes = b"",
    *,
    inode: int = 1,
    mtime: int = 0,
    nlink: int = 1,
) -> bytes:
    encoded_name = name.encode() + b"\x00"
    fields = (
        inode,
        mode,
        0,
        0,
        nlink,
        mtime,
        len(payload),
        0,
        0,
        0,
        0,
        len(encoded_name),
        0,
    )
    header = b"070701" + b"".join(f"{field:08x}".encode() for field in fields)
    return pad4(header + encoded_name) + pad4(payload)


def make_cpio(
    files: dict[str, tuple[int, bytes]],
    *,
    directories: dict[str, int] | None = None,
    mtime: int = 0,
) -> bytes:
    rows = []
    directory_modes: dict[str, int] = {}
    for path in files:
        parts = Path(path).parts[:-1]
        for index in range(1, len(parts) + 1):
            directory_modes["/".join(parts[:index])] = 0o755
    directory_modes.update(directories or {})
    inode = 1
    for directory, mode in sorted(directory_modes.items()):
        rows.append(
            newc_entry(
                directory,
                stat.S_IFDIR | mode,
                inode=inode,
                mtime=mtime,
                nlink=2,
            )
        )
        inode += 1
    for path, (mode, payload) in sorted(files.items()):
        rows.append(
            newc_entry(path, stat.S_IFREG | mode, payload, inode=inode, mtime=mtime)
        )
        inode += 1
    rows.append(newc_entry("TRAILER!!!", 0, inode=inode, mtime=mtime))
    return b"".join(rows)


def make_boot(
    files: dict[str, tuple[int, bytes]],
    cmdline: list[str],
    *,
    banner: str = "Linux version 6.6.92-test #1 SMP",
    directories: dict[str, int] | None = None,
    mtime: int = 0,
) -> bytes:
    kernel = banner.encode() + b"\n" + make_cpio(
        files, directories=directories, mtime=mtime
    )
    header = bytearray(TOOL.BOOT_PAGE_SIZE)
    header[:8] = TOOL.BOOT_MAGIC
    struct.pack_into("<4I", header, 8, len(kernel), 0, 0, TOOL.BOOT_V4_HEADER_SIZE)
    struct.pack_into("<I", header, 40, 4)
    encoded_cmdline = " ".join(cmdline).encode()
    if len(encoded_cmdline) >= 1536:
        raise AssertionError("fixture cmdline too long")
    header[44 : 44 + len(encoded_cmdline)] = encoded_cmdline
    struct.pack_into("<I", header, 1580, 0)
    return bytes(header) + kernel + b"\x00" * ((-len(kernel)) % TOOL.BOOT_PAGE_SIZE)


def make_boot_with_kernel(kernel: bytes, cmdline: list[str]) -> bytes:
    header = bytearray(TOOL.BOOT_PAGE_SIZE)
    header[:8] = TOOL.BOOT_MAGIC
    struct.pack_into("<4I", header, 8, len(kernel), 0, 0, TOOL.BOOT_V4_HEADER_SIZE)
    struct.pack_into("<I", header, 40, 4)
    encoded_cmdline = " ".join(cmdline).encode()
    header[44 : 44 + len(encoded_cmdline)] = encoded_cmdline
    struct.pack_into("<I", header, 1580, 0)
    return bytes(header) + kernel + b"\x00" * ((-len(kernel)) % TOOL.BOOT_PAGE_SIZE)


def pinned(path: Path) -> dict[str, object]:
    data = path.read_bytes()
    return {
        "path": str(path.resolve()),
        "sha256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
    }


class InspectAndCompareTests(unittest.TestCase):
    def test_inspection_extracts_header_banner_and_builtin_archive(self) -> None:
        image = make_boot(
            {"expose-init": (0o755, b"init")},
            ["rdinit=/expose-init", "init=/expose-init", "expose.probe=fixture", "panic=30"],
        )
        inspected = TOOL.inspect_boot_image_bytes(image)
        self.assertEqual(inspected["boot_header"]["header_version"], 4)
        self.assertEqual(inspected["boot_header"]["ramdisk_size"], 0)
        self.assertEqual(inspected["kernel"]["banner"], "Linux version 6.6.92-test #1 SMP")
        self.assertEqual(
            TOOL.entry_map(inspected)["/expose-init"]["sha256"],
            hashlib.sha256(b"init").hexdigest(),
        )

    def test_inspection_accepts_repeated_identical_kernel_banner(self) -> None:
        banner = b"Linux version 6.6.92-repeated-fixture #1 SMP"
        kernel = banner + b"\x00middle\x00" + banner + b"\n" + make_cpio(
            {"expose-init": (0o755, b"init")}
        )
        image = make_boot_with_kernel(
            kernel,
            ["rdinit=/expose-init", "init=/expose-init", "expose.probe=repeated"],
        )
        inspected = TOOL.inspect_boot_image_bytes(image)
        self.assertEqual(inspected["kernel"]["banner"], banner.decode("ascii"))

    def test_inspection_selects_materialized_banner_over_template(self) -> None:
        template = b"Linux version 6.6.92-template-fixture # SMP"
        instance = b"Linux version 6.6.92-template-fixture #1 SMP"
        kernel = template + b"\x00middle\x00" + instance + b"\n" + make_cpio(
            {"expose-init": (0o755, b"init")}
        )
        image = make_boot_with_kernel(
            kernel,
            ["rdinit=/expose-init", "init=/expose-init", "expose.probe=template"],
        )
        inspected = TOOL.inspect_boot_image_bytes(image)
        self.assertEqual(inspected["kernel"]["banner"], instance.decode("ascii"))

    def test_inspection_rejects_conflicting_kernel_banners_with_values(self) -> None:
        first = "Linux version 6.6.92-first-fixture #1 SMP"
        second = "Linux version 6.6.92-second-fixture #2 SMP"
        kernel = (
            first.encode()
            + b"\x00middle\x00"
            + second.encode()
            + b"\n"
            + make_cpio({"expose-init": (0o755, b"init")})
        )
        image = make_boot_with_kernel(
            kernel,
            ["rdinit=/expose-init", "init=/expose-init", "expose.probe=conflict"],
        )
        with self.assertRaises(TOOL.ContractError) as raised:
            TOOL.inspect_boot_image_bytes(image)
        message = str(raised.exception)
        self.assertIn("conflicting kernel banners found", message)
        self.assertIn(first, message)
        self.assertIn(second, message)

    def test_inspection_accepts_embedded_gzip_with_trailing_kernel_bytes(self) -> None:
        archive = make_cpio({"expose-init": (0o755, b"init")})
        kernel = (
            b"Linux version 6.6.92-gzip #1 SMP\n"
            + gzip.compress(archive, mtime=0)
            + b"trailing-kernel-section"
        )
        image = make_boot_with_kernel(
            kernel,
            ["rdinit=/expose-init", "init=/expose-init", "expose.probe=gzip", "panic=30"],
        )
        inspected = TOOL.inspect_boot_image_bytes(image)
        self.assertEqual(inspected["initramfs"]["compression"], "gzip")

    def test_assembly_diagnostic_inspection_retains_regular_file_nlink(self) -> None:
        archive = b"".join(
            (
                newc_entry(
                    TOOL.MARKER_PATH.lstrip("/"),
                    stat.S_IFREG | 0o444,
                    b"marker",
                    nlink=2,
                ),
                newc_entry("expose-init", stat.S_IFREG | 0o755, b"init", inode=2),
                newc_entry("TRAILER!!!", 0, inode=3),
            )
        )
        image = make_boot_with_kernel(
            b"Linux version 6.6.92-hardlink-diagnostic #1 SMP\n" + archive,
            ["rdinit=/expose-init"],
        )

        inspected = TOOL.inspect_boot_image_bytes(
            image, allow_regular_file_hardlinks=True
        )

        self.assertEqual(TOOL.entry_map(inspected)[TOOL.MARKER_PATH]["nlink"], 2)

    def test_comparison_requires_exact_explanations_and_ignores_cpio_metadata(self) -> None:
        base_cmdline = [
            "rdinit=/expose-init",
            "init=/expose-init",
            "expose.probe=golden",
            "panic=30",
        ]
        golden = make_boot({"expose-init": (0o755, b"init")}, base_cmdline, mtime=1)
        candidate = make_boot(
            {
                "expose-init": (0o755, b"init"),
                "expose-noncredit-image.json": (0o444, b"{}\n"),
            },
            [
                "rdinit=/expose-init",
                "init=/expose-init",
                "expose.probe=candidate-noncredit",
                "panic=30",
                "expose.image_class=noncredit-diagnostic",
            ],
            mtime=999,
        )
        golden_inspection = TOOL.inspect_boot_image_bytes(golden)
        candidate_inspection = TOOL.inspect_boot_image_bytes(candidate)
        differences = TOOL.structural_differences(golden_inspection, candidate_inspection)
        difference_ids = [row["id"] for row in differences]
        self.assertFalse(any("mtime" in identifier for identifier in difference_ids))

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            golden_path = root / "golden.img"
            candidate_path = root / "candidate.img"
            golden_path.write_bytes(golden)
            candidate_path.write_bytes(candidate)
            policy_path = root / "policy.json"
            policy = {
                "schema_version": 1,
                "golden": {
                    "name": "fixture-golden",
                    "sha256": hashlib.sha256(golden).hexdigest(),
                },
                "explanations": [
                    {
                        "difference_id": identifier,
                        "reason": "Fixture deliberately changes this exact structural field.",
                    }
                    for identifier in difference_ids
                ],
            }
            policy_path.write_text(json.dumps(policy), encoding="utf-8")
            report, equivalent = TOOL.compare_images(golden_path, candidate_path, policy_path)
            self.assertTrue(equivalent)
            self.assertFalse(report["unexplained_differences"])
            self.assertFalse(report["unused_explanations"])

            policy["explanations"] = policy["explanations"][1:]
            policy_path.write_text(json.dumps(policy), encoding="utf-8")
            report, equivalent = TOOL.compare_images(golden_path, candidate_path, policy_path)
            self.assertFalse(equivalent)
            self.assertEqual(len(report["unexplained_differences"]), 1)

    def test_scoped_module_mode_explanation_is_narrow_and_stale_checked(self) -> None:
        cmdline = ["rdinit=/expose-init", "init=/expose-init", "expose.probe=fixture"]
        golden = make_boot(
            {
                "expose-init": (0o755, b"init"),
                "lib/firmware/outside.bin": (0o644, b"outside"),
                "lib/modules/content.ko": (0o644, b"before!"),
                "lib/modules/matched.ko": (0o644, b"matched"),
                "lib/modules/modules.dep": (0o644, b"metadata"),
                "lib/modules/wrong-transition.ko": (0o600, b"wrong"),
            },
            cmdline,
        )
        candidate = make_boot(
            {
                "expose-init": (0o755, b"init"),
                "lib/firmware/outside.bin": (0o444, b"outside"),
                "lib/modules/content.ko": (0o444, b"after!!"),
                "lib/modules/matched.ko": (0o444, b"matched"),
                "lib/modules/modules.dep": (0o444, b"metadata"),
                "lib/modules/wrong-transition.ko": (0o444, b"wrong"),
            },
            cmdline,
        )
        differences = TOOL.structural_differences(
            TOOL.inspect_boot_image_bytes(golden),
            TOOL.inspect_boot_image_bytes(candidate),
        )
        scoped_ids = {
            "initramfs.changed:/lib/modules/content.ko:mode",
            "initramfs.changed:/lib/modules/matched.ko:mode",
        }
        expected_unexplained = {
            "initramfs.changed:/lib/firmware/outside.bin:mode",
            "initramfs.changed:/lib/modules/content.ko:sha256",
            "initramfs.changed:/lib/modules/modules.dep:mode",
            "initramfs.changed:/lib/modules/wrong-transition.ko:mode",
        }
        scope = {
            "match": {
                "kind": "initramfs-mode-transition",
                "entry_kind": "file",
                "path_prefix": "/lib/modules/",
                "path_suffix": ".ko",
                "before": "0644",
                "after": "0444",
            },
            "reason": "Fixture deliberately hardens only matching module modes to read-only.",
        }
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            golden_path = root / "golden.img"
            candidate_path = root / "candidate.img"
            policy_path = root / "policy.json"
            golden_path.write_bytes(golden)
            candidate_path.write_bytes(candidate)
            policy = {
                "schema_version": 1,
                "golden": {
                    "name": "fixture-golden",
                    "sha256": hashlib.sha256(golden).hexdigest(),
                },
                "scoped_explanations": [scope],
                "explanations": [
                    {
                        "difference_id": difference["id"],
                        "reason": "Fixture deliberately explains this exact non-scope difference.",
                    }
                    for difference in differences
                    if difference["id"] not in scoped_ids | expected_unexplained
                ],
            }
            policy_path.write_text(json.dumps(policy), encoding="utf-8")

            report, equivalent = TOOL.compare_images(
                golden_path, candidate_path, policy_path
            )

            self.assertFalse(equivalent)
            self.assertEqual(
                {
                    difference["id"]
                    for difference in report["unexplained_differences"]
                },
                expected_unexplained,
            )
            self.assertEqual(
                {
                    difference["id"]
                    for difference in report["explained_differences"]
                    if "scope" in difference
                },
                scoped_ids,
            )
            self.assertFalse(report["unused_explanations"])

            stale_policy = {
                **policy,
                "explanations": [],
            }
            stale_policy_path = root / "stale-policy.json"
            stale_policy_path.write_text(json.dumps(stale_policy), encoding="utf-8")
            report, equivalent = TOOL.compare_images(
                golden_path, golden_path, stale_policy_path
            )
            self.assertFalse(equivalent)
            self.assertEqual(len(report["unused_explanations"]), 1)
            self.assertEqual(report["unused_explanations"][0]["scope"], scope["match"])

            ambiguous_policy = json.loads(json.dumps(policy))
            ambiguous_policy["explanations"].append(
                {
                    "difference_id": sorted(scoped_ids)[0],
                    "reason": "Fixture deliberately creates an ambiguous exact explanation.",
                }
            )
            ambiguous_policy_path = root / "ambiguous-policy.json"
            ambiguous_policy_path.write_text(
                json.dumps(ambiguous_policy), encoding="utf-8"
            )
            with self.assertRaisesRegex(
                TOOL.ContractError, "ambiguous comparison explanations"
            ):
                TOOL.compare_images(golden_path, candidate_path, ambiguous_policy_path)

    def test_d3_proposal_extracts_modules_and_nonmodules_without_reviewing_them(self) -> None:
        image = make_boot(
            {
                "etc/panel/firmware.bin": (0o444, b"firmware"),
                "expose-init": (0o755, b"init"),
                "lib/modules/alpha.ko": (0o444, b"alpha-module"),
                "lib/modules/zeta.ko": (0o444, b"zeta-module"),
            },
            ["rdinit=/expose-init", "init=/expose-init", "expose.probe=proposal"],
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            image_path = root / "golden.img"
            output_dir = root / "proposal"
            image_path.write_bytes(image)

            proposal_path = TOOL.propose_d3_inputs(image_path, output_dir)
            proposal = json.loads(proposal_path.read_text(encoding="ascii"))
            self.assertEqual(
                proposal["classification"],
                "proposal-derived-from-artifact-not-reviewed-contract",
            )
            self.assertEqual(
                (output_dir / "d3-module-list.proposed-from-artifact").read_text(
                    encoding="ascii"
                ),
                "alpha.ko\nzeta.ko\n",
            )
            self.assertEqual(
                (
                    output_dir
                    / "d3-module-closure.proposed-from-artifact"
                    / "alpha.ko"
                ).read_bytes(),
                b"alpha-module",
            )
            auxiliary_rows = (
                output_dir / "d3-auxiliary-inputs.proposed-from-artifact.tsv"
            ).read_text(encoding="utf-8")
            self.assertIn("\t/etc/panel/firmware.bin\t0444\t8\t", auxiliary_rows)
            self.assertIn("\t/expose-init\t0755\t4\t", auxiliary_rows)
            self.assertIn(
                "NOT A REVIEWED D3 CONTRACT",
                (output_dir / "PROPOSAL-DERIVED-FROM-ARTIFACT.txt").read_text(
                    encoding="ascii"
                ),
            )


class AssemblerTests(unittest.TestCase):
    def test_structure_rejection_names_every_non_root_owned_entry(self) -> None:
        manifest = mock.Mock()
        manifest.marker.return_value = {"schema_version": 1}
        manifest.cmdline.return_value = ("rdinit=/expose-init",)
        manifest.initramfs = ()
        marker_bytes = TOOL.canonical_json(manifest.marker())
        marker = {
            "gid": 0,
            "kind": "file",
            "mode": "0444",
            "nlink": 1,
            "path": TOOL.MARKER_PATH,
            "sha256": hashlib.sha256(marker_bytes).hexdigest(),
            "size": len(marker_bytes),
            "uid": 0,
        }
        inspection = {
            "boot_header": {
                "cmdline_tokens": ["rdinit=/expose-init"],
                "header_version": 4,
                "ramdisk_size": 0,
            },
            "initramfs": {
                "entries": [
                    marker,
                    {
                        "gid": 0,
                        "kind": "directory",
                        "mode": "0755",
                        "nlink": 2,
                        "path": "/builder-uid",
                        "size": 0,
                        "uid": 1000,
                    },
                    {
                        "gid": 1000,
                        "kind": "directory",
                        "mode": "0755",
                        "nlink": 2,
                        "path": "/builder-gid",
                        "size": 0,
                        "uid": 0,
                    },
                ]
            },
        }

        with self.assertRaises(TOOL.ContractError) as raised:
            TOOL.verify_assembled_structure(manifest, inspection)

        message = str(raised.exception)
        self.assertIn("non-root-owned entries", message)
        self.assertIn('"path":"/builder-uid"', message)
        self.assertIn('"path":"/builder-gid"', message)
        self.assertIn('"uid":1000', message)
        self.assertIn('"gid":1000', message)

    def test_structure_rejection_reports_marker_field_differences(self) -> None:
        manifest = mock.Mock()
        manifest.marker.return_value = {"schema_version": 1}
        manifest.cmdline.return_value = ("rdinit=/expose-init",)
        manifest.initramfs = ()
        marker_bytes = TOOL.canonical_json(manifest.marker())
        actual_marker = {
            "gid": 0,
            "kind": "file",
            "mode": "0444",
            "nlink": 1,
            "path": TOOL.MARKER_PATH,
            "sha256": "0" * 64,
            "size": len(marker_bytes),
            "uid": 0,
        }
        inspection = {
            "boot_header": {
                "cmdline_tokens": ["rdinit=/expose-init"],
                "header_version": 4,
                "ramdisk_size": 0,
            },
            "initramfs": {"entries": [actual_marker]},
        }

        with self.assertRaises(TOOL.ContractError) as raised:
            TOOL.verify_assembled_structure(manifest, inspection)

        message = str(raised.exception)
        self.assertIn('"differing_keys":["sha256"]', message)
        self.assertIn('"expected_entry":', message)
        self.assertIn('"actual_entry":', message)
        self.assertIn('"field_differences":{"sha256":', message)

    def test_structure_rejection_reports_expected_and_actual_file_sets(self) -> None:
        manifest = mock.Mock()
        manifest.marker.return_value = {"schema_version": 1}
        manifest.cmdline.return_value = ("rdinit=/expose-init",)
        manifest.initramfs = ()
        marker_bytes = TOOL.canonical_json(manifest.marker())
        marker = {
            "gid": 0,
            "kind": "file",
            "mode": "0444",
            "nlink": 1,
            "path": TOOL.MARKER_PATH,
            "sha256": hashlib.sha256(marker_bytes).hexdigest(),
            "size": len(marker_bytes),
            "uid": 0,
        }
        rogue = {
            **marker,
            "path": "/undeclared",
            "sha256": hashlib.sha256(b"rogue").hexdigest(),
            "size": 5,
        }
        inspection = {
            "boot_header": {
                "cmdline_tokens": ["rdinit=/expose-init"],
                "header_version": 4,
                "ramdisk_size": 0,
            },
            "initramfs": {"entries": [marker, rogue]},
        }

        with self.assertRaises(TOOL.ContractError) as raised:
            TOOL.verify_assembled_structure(manifest, inspection)

        message = str(raised.exception)
        self.assertIn('"differing_keys":["unknown_paths"]', message)
        self.assertIn(f'"expected_file_paths":["{TOOL.MARKER_PATH}"]', message)
        self.assertIn(
            f'"actual_file_paths":["{TOOL.MARKER_PATH}","/undeclared"]',
            message,
        )

    def test_touch_delta_and_comparison_policy_name_the_same_modules(self) -> None:
        source_path = (
            REPOSITORY_ROOT
            / "src/phase0/nothing-builtin-init/payload/expose-tool.c"
        )
        load_order_path = (
            REPOSITORY_ROOT
            / "src/phase0/nothing-builtin-init/modules/expose-focaltech-touch-modules.load"
        )
        touch_list = verify_loader_and_load_order(source_path, load_order_path)
        self.assertEqual(
            [module.filename for module in parse_loader_allowlist(source_path)],
            [
                "touchpanel_event_notify.ko",
                "spi-msm-geni.ko",
                "ft3683g.ko",
            ],
        )
        policy = json.loads(
            (TOOL_PATH.parent / "acm-163-comparison-policy.json").read_text(
                encoding="utf-8"
            )
        )
        scoped = TOOL.parse_scoped_explanations(policy)
        self.assertEqual(
            [row["match"] for row in scoped],
            [
                {
                    "after": "0444",
                    "before": "0644",
                    "entry_kind": "file",
                    "kind": "initramfs-mode-transition",
                    "path_prefix": "/lib/modules/",
                    "path_suffix": ".ko",
                }
            ],
        )
        prefix = "initramfs.added:/expose-extra-modules/"
        exact_ids = {row["difference_id"] for row in policy["explanations"]}
        self.assertNotIn(
            "initramfs.changed:/expose-exact-native-host-gate:sha256", exact_ids
        )
        policy_modules = sorted(
            row["difference_id"].removeprefix(prefix)
            for row in policy["explanations"]
            if row["difference_id"].startswith(prefix)
        )
        self.assertEqual(policy_modules, sorted(touch_list))

    def test_touch_loader_rejects_load_order_or_staging_drift(self) -> None:
        source_path = (
            REPOSITORY_ROOT
            / "src/phase0/nothing-builtin-init/payload/expose-tool.c"
        )
        load_order_path = (
            REPOSITORY_ROOT
            / "src/phase0/nothing-builtin-init/modules/expose-focaltech-touch-modules.load"
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            mismatched_order = root / "touch.load"
            mismatched_order.write_bytes(
                load_order_path.read_bytes() + b"panel_event_notifier.ko\n"
            )
            with self.assertRaisesRegex(ValueError, "name different modules"):
                verify_loader_and_load_order(source_path, mismatched_order)

            staged = root / "staged"
            staged.mkdir()
            ordered = verify_loader_and_load_order(source_path, load_order_path)
            for filename in ordered:
                (staged / filename).write_bytes(b"fixture")
            verify_staged_touch_modules(staged, ordered)
            (staged / "bootinfo.ko").write_bytes(b"fixture")
            with self.assertRaisesRegex(ValueError, "differ from staged"):
                verify_staged_touch_modules(staged, ordered)

    def test_module_list_rejects_ambiguous_or_malformed_rows(self) -> None:
        valid = b"msm_drm.ko\tmsm_drm\tdsi_display0=fixture:\n"
        rows = TOOL.parse_module_load_list(valid, "fixture")
        self.assertEqual(rows[0].module_name, "msm_drm")
        with self.assertRaisesRegex(TOOL.ContractError, "exactly filename"):
            TOOL.parse_module_load_list(b"msm_drm.ko msm_drm\n", "fixture")
        with self.assertRaisesRegex(TOOL.ContractError, "repeats"):
            TOOL.parse_module_load_list(valid + valid, "fixture")

    def test_assembler_stages_positive_marker_and_distinct_name(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            kernel_source = root / "kernel"
            kernel_source.mkdir()
            subprocess.run(["git", "init", "-q", str(kernel_source)], check=True)
            subprocess.run(
                ["git", "-C", str(kernel_source), "config", "user.email", "fixture@example.com"],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(kernel_source), "config", "user.name", "Fixture"],
                check=True,
            )
            (kernel_source / "README").write_text("fixture\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(kernel_source), "add", "README"], check=True)
            subprocess.run(
                ["git", "-C", str(kernel_source), "commit", "-q", "-m", "fixture"],
                check=True,
            )
            commit = subprocess.check_output(
                ["git", "-C", str(kernel_source), "rev-parse", "HEAD"], text=True
            ).strip()

            inputs = root / "inputs"
            (inputs / "clang" / "bin").mkdir(parents=True)
            config = inputs / "config"
            abi = inputs / "abi"
            clang = inputs / "clang" / "bin" / "clang"
            cert = inputs / "cert.pem"
            stock = inputs / "stock.img"
            expose_init = inputs / "expose-init"
            expose_init_runtime = inputs / "expose-init-runtime"
            expose_tool = inputs / "expose-tool"
            expose_rc = inputs / "expose-rc"
            module_list = inputs / "expose-modules.load"
            display_module = inputs / "msm_drm.ko"
            for path, data in (
                (config, b"CONFIG_FIXTURE=y\n"),
                (abi, b"symbol\n"),
                (clang, b"fixture-clang\n"),
                (cert, b"fixture-cert\n"),
                (expose_init, b"init"),
                (expose_init_runtime, b"init-runtime"),
                (expose_tool, b"tool"),
                (
                    expose_rc,
                    b"read-file-chunks noncredit_image_marker /expose-noncredit-image.json 4096 512 /tmp/expose-control/noncredit-image-marker.json\n"
                    b"load-noncredit-module-list d3_display_closure /expose-modules.load /lib/modules\n",
                ),
                (
                    module_list,
                    b"msm_drm.ko\tmsm_drm\tdsi_display0=fixture:\n",
                ),
                (display_module, b"fixture-module"),
            ):
                path.write_bytes(data)
            module_metadata: dict[str, Path] = {}
            for name in sorted(TOOL.MODULE_ROOT_METADATA_ALLOWLIST):
                path = inputs / name
                path.write_bytes(f"fixture {name}\n".encode("ascii"))
                module_metadata[name] = path
            stock.write_bytes(
                make_boot_with_kernel(
                    b"Linux version 6.6.92-stock #1 SMP\nstock-kernel-without-expose-init",
                    ["console=ttyMSM0"],
                )
            )
            build_root = root / "build-root"
            build_root.mkdir()
            builder_script = TOOL_PATH.resolve().parents[2] / "scripts" / "build-nothing-phone-source-kernel-boot-probe.sh"
            manifest = {
                "schema_version": 1,
                "artifact": {
                    "name": "fixture-rung-noncredit-diagnostic",
                    "probe_tag": "fixture-rung-noncredit",
                },
                "claims": {
                    "image_class": "noncredit-diagnostic",
                    "llp_0137_item_12_qualified": False,
                    "llp_0147_developer_pixel_proof": False,
                    "llp_0151_credit": False,
                },
                "build_identities": {
                    "module_archive_build": "archive-2",
                    "installed_build": "installed-1",
                    "relation": "mismatch-acknowledged",
                },
                "kernel": {
                    "source_dir": str(kernel_source),
                    "commit": commit,
                    "archive_sha256": TOOL.git_archive_sha256(kernel_source, commit),
                    "config": pinned(config),
                    "abi_symbollist": pinned(abi),
                    "clang_dir": str((inputs / "clang").resolve()),
                    "clang": pinned(clang),
                    "system_trusted_keys": pinned(cert),
                    "build_user": "fixture",
                    "build_host": "fixture-noncredit",
                    "build_timestamp": "Thu Jan 1 00:00:00 UTC 1970",
                    "module_sig_protect": True,
                },
                "stock_boot": pinned(stock),
                "builder": {
                    "driver": "nothing-source-kernel-v1",
                    "script": pinned(builder_script),
                    "expose_build_root": str(build_root),
                    "make_jobs": 1,
                },
                "initramfs": {
                    "entries": [
                        {"kind": "directory", "destination": "/dev", "mode": "0755", "uid": 0, "gid": 0},
                        {"kind": "directory", "destination": "/proc", "mode": "0755", "uid": 0, "gid": 0},
                        {"kind": "directory", "destination": "/sys", "mode": "0755", "uid": 0, "gid": 0},
                        {"source": pinned(expose_init), "destination": "/expose-init", "mode": "0755"},
                        {"source": pinned(expose_init_runtime), "destination": "/expose-init-runtime", "mode": "0755"},
                        {"source": pinned(expose_tool), "destination": "/expose-tool", "mode": "0755"},
                        {"source": pinned(expose_rc), "destination": "/expose-rc", "mode": "0644"},
                        {"source": pinned(module_list), "destination": "/expose-modules.load", "mode": "0444"},
                        {"source": pinned(display_module), "destination": "/lib/modules/msm_drm.ko", "mode": "0444"},
                    ]
                    + [
                        {
                            "source": pinned(module_metadata[name]),
                            "destination": f"/lib/modules/{name}",
                            "mode": "0444",
                        }
                        for name in sorted(module_metadata)
                    ]
                },
                "boot": {
                    "header_version": 4,
                    "ramdisk_size": 0,
                    "cmdline": [
                        "rdinit=/expose-init",
                        "init=/expose-init",
                        "expose.probe=fixture-rung-noncredit",
                        "panic=30",
                    ],
                },
                "module_loading": {
                    "force_load": False,
                    "list_path": "/expose-modules.load",
                    "module_root": "/lib/modules",
                    "ordered_count": 1,
                },
            }
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            missing_mount = json.loads(json.dumps(manifest))
            missing_mount["initramfs"]["entries"] = [
                entry
                for entry in missing_mount["initramfs"]["entries"]
                if entry["destination"] != "/proc"
            ]
            missing_mount_path = root / "missing-mount-directory.json"
            missing_mount_path.write_text(json.dumps(missing_mount), encoding="utf-8")
            with self.assertRaisesRegex(
                TOOL.ContractError, "omits required mount directory /proc"
            ):
                TOOL.validate_manifest(missing_mount_path)
            unhashed = json.loads(json.dumps(manifest))
            del unhashed["initramfs"]["entries"][3]["source"]["sha256"]
            unhashed_path = root / "unhashed-manifest.json"
            unhashed_path.write_text(json.dumps(unhashed), encoding="utf-8")
            with self.assertRaisesRegex(TOOL.ContractError, "keys differ"):
                TOOL.validate_manifest(unhashed_path)

            unknown_metadata = inputs / "modules.unrecognized"
            unknown_metadata.write_bytes(b"must remain rejected\n")
            unknown_manifest = json.loads(json.dumps(manifest))
            unknown_manifest["initramfs"]["entries"].append(
                {
                    "source": pinned(unknown_metadata),
                    "destination": "/lib/modules/modules.unrecognized",
                    "mode": "0444",
                }
            )
            unknown_path = root / "unknown-module-root-input.json"
            unknown_path.write_text(json.dumps(unknown_manifest), encoding="utf-8")
            with self.assertRaisesRegex(
                TOOL.ContractError, r"unknown=.*modules\.unrecognized"
            ):
                TOOL.validate_manifest(unknown_path)
            output = root / "output"

            def fake_builder(validated, output_dir, initramfs_root):
                files: dict[str, tuple[int, bytes]] = {}
                directories: dict[str, int] = {}
                for path in initramfs_root.rglob("*"):
                    if path.is_file():
                        relative = path.relative_to(initramfs_root).as_posix()
                        files[relative] = (stat.S_IMODE(path.stat().st_mode), path.read_bytes())
                    elif path.is_dir():
                        relative = path.relative_to(initramfs_root).as_posix()
                        directories[relative] = stat.S_IMODE(path.stat().st_mode)
                builder_dir = output_dir / ".kernel-build"
                builder_dir.mkdir()
                image = builder_dir / "boot.img"
                image.write_bytes(
                    make_boot(
                        files,
                        list(validated.cmdline()),
                        directories=directories,
                    )
                )
                return image

            with mock.patch.object(TOOL, "run_builder", side_effect=fake_builder):
                image_path = TOOL.assemble(manifest_path, output)

            self.assertTrue(image_path.name.endswith(".noncredit-diagnostic.boot.img"))
            self.assertFalse((output / ".kernel-build" / "boot.img").exists())
            inspection = TOOL.inspect_boot_image(image_path)
            marker = TOOL.entry_map(inspection)[TOOL.MARKER_PATH]
            inspected_entries = TOOL.entry_map(inspection)
            for path in TOOL.REQUIRED_MOUNT_DIRECTORIES:
                self.assertEqual(
                    inspected_entries[path],
                    {
                        "gid": 0,
                        "kind": "directory",
                        "mode": "0755",
                        "nlink": 2,
                        "path": path,
                        "size": 0,
                        "uid": 0,
                    },
                )
            for name in TOOL.MODULE_ROOT_METADATA_ALLOWLIST:
                self.assertIn(f"/lib/modules/{name}", inspected_entries)
            marker_bytes = (output / "noncredit-image-marker.json").read_bytes()
            self.assertEqual(marker["sha256"], hashlib.sha256(marker_bytes).hexdigest())
            self.assertEqual(
                (output / "declared-inputs.manifest.json").read_bytes(),
                manifest_path.read_bytes(),
            )
            evidence = json.loads((output / "noncredit-diagnostic-evidence.json").read_text())
            self.assertFalse(evidence["contract"]["qualification_builder_invoked"])
            self.assertEqual(
                evidence["build_identities"]["relation"], "mismatch-acknowledged"
            )
            self.assertEqual(evidence["contract"]["module_load_ordered_count"], 1)
            self.assertEqual(
                evidence["claims"]["module_load_manifest_sha256"],
                hashlib.sha256(module_list.read_bytes()).hexdigest(),
            )

            gateless_manifest = json.loads(json.dumps(manifest))
            gateless_manifest["artifact"] = {
                "name": "fixture-rung-gateless-noncredit-init-diagnostic-only-noncredit-diagnostic",
                "probe_tag": "fixture-rung-gateless-noncredit",
            }
            gateless_manifest["boot"]["cmdline"] = [
                "rdinit=/expose-init",
                "init=/expose-init",
                "expose.probe=fixture-rung-gateless-noncredit",
                "panic=30",
            ]
            gateless_manifest["initramfs"]["entries"] = [
                entry
                for entry in gateless_manifest["initramfs"]["entries"]
                if entry["destination"] != "/expose-init-runtime"
            ]
            gateless_init = next(
                entry
                for entry in gateless_manifest["initramfs"]["entries"]
                if entry["destination"] == "/expose-init"
            )
            gateless_init["source"] = pinned(expose_init_runtime)
            gateless_manifest_path = root / "gateless-manifest.json"
            gateless_manifest_path.write_text(
                json.dumps(gateless_manifest), encoding="utf-8"
            )
            with self.assertRaisesRegex(
                TOOL.ContractError, "omits required runtime path /expose-init-runtime"
            ):
                TOOL.validate_manifest(gateless_manifest_path)
            validated_gateless = TOOL.validate_manifest(
                gateless_manifest_path,
                gateless_noncredit_init_diagnostic=True,
            )
            self.assertEqual(
                validated_gateless.marker()["image_class"],
                TOOL.IMAGE_CLASS,
            )
            self.assertIn(
                "gateless-noncredit-init-diagnostic-only",
                validated_gateless.marker()["artifact_name"],
            )
            self.assertFalse(validated_gateless.marker()["llp_0137_item_12_qualified"])
            self.assertFalse(validated_gateless.marker()["llp_0151_credit"])
            gateless_output = root / "gateless-output"
            with mock.patch.object(TOOL, "run_builder", side_effect=fake_builder):
                gateless_image = TOOL.assemble(
                    gateless_manifest_path,
                    gateless_output,
                    gateless_noncredit_init_diagnostic=True,
                )
            self.assertTrue(
                gateless_image.name.endswith(
                    ".GATELESS-NONCREDIT-INIT-DIAGNOSTIC-ONLY.boot.img"
                )
            )
            gateless_inspection = TOOL.inspect_boot_image(gateless_image)
            gateless_entries = TOOL.entry_map(gateless_inspection)
            self.assertNotIn("/expose-init-runtime", gateless_entries)
            self.assertEqual(
                gateless_entries["/expose-init"]["sha256"],
                hashlib.sha256(expose_init_runtime.read_bytes()).hexdigest(),
            )
            gateless_marker = json.loads(
                (gateless_output / "noncredit-image-marker.json").read_text()
            )
            self.assertEqual(
                gateless_marker["image_class"], TOOL.IMAGE_CLASS
            )
            self.assertTrue(
                (
                    gateless_output
                    / "GATELESS-NONCREDIT-INIT-DIAGNOSTIC-ONLY-evidence.json"
                ).is_file()
            )
            gateless_evidence = json.loads(
                (
                    gateless_output
                    / "GATELESS-NONCREDIT-INIT-DIAGNOSTIC-ONLY-evidence.json"
                ).read_text()
            )
            self.assertFalse(gateless_evidence["contract"]["noncredit_init_interposed"])
            self.assertEqual(
                gateless_evidence["contract"]["runtime_init_path"], "/expose-init"
            )

            builtin_only_manifest = json.loads(json.dumps(manifest))
            builtin_only_manifest["artifact"] = {
                "name": (
                    "fixture-rung-builtin-only-no-installed-initboot-overlay-"
                    "diagnostic-only-noncredit-diagnostic"
                ),
                "probe_tag": "fixture-rung-builtin-only-noncredit",
            }
            builtin_only_manifest["boot"]["cmdline"] = [
                "rdinit=/expose-init",
                "init=/expose-init",
                "expose.probe=fixture-rung-builtin-only-noncredit",
                "panic=30",
            ]
            builtin_only_manifest_path = root / "builtin-only-manifest.json"
            builtin_only_manifest_path.write_text(
                json.dumps(builtin_only_manifest), encoding="utf-8"
            )
            with self.assertRaisesRegex(
                TOOL.ContractError, "requires its dedicated diagnostic command"
            ):
                TOOL.validate_manifest(builtin_only_manifest_path)
            validated_builtin_only = TOOL.validate_manifest(
                builtin_only_manifest_path,
                builtin_only_no_installed_initboot_overlay_diagnostic=True,
            )
            self.assertTrue(
                validated_builtin_only.builtin_only_no_installed_initboot_overlay_diagnostic
            )
            builder_env_output = root / "builtin-only-builder-env-output"
            builder_env_output.mkdir()

            def fake_subprocess_run(command, *, env, check):
                self.assertFalse(check)
                self.assertEqual(
                    env[
                        "BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY"
                    ],
                    "1",
                )
                builder_dir = builder_env_output / ".kernel-build"
                builder_dir.mkdir()
                (builder_dir / "boot.img").write_bytes(b"fixture")
                return subprocess.CompletedProcess(command, 0)

            with mock.patch.object(
                TOOL.subprocess, "run", side_effect=fake_subprocess_run
            ):
                builder_image = TOOL.run_builder(
                    validated_builtin_only,
                    builder_env_output,
                    output / ".initramfs-root",
                )
            self.assertEqual(builder_image.read_bytes(), b"fixture")
            with self.assertRaisesRegex(TOOL.ContractError, "mutually exclusive"):
                TOOL.validate_manifest(
                    builtin_only_manifest_path,
                    gateless_noncredit_init_diagnostic=True,
                    builtin_only_no_installed_initboot_overlay_diagnostic=True,
                )

            builtin_only_output = root / "builtin-only-output"
            with mock.patch.object(TOOL, "run_builder", side_effect=fake_builder):
                builtin_only_image = TOOL.assemble(
                    builtin_only_manifest_path,
                    builtin_only_output,
                    builtin_only_no_installed_initboot_overlay_diagnostic=True,
                )
            self.assertTrue(
                builtin_only_image.name.endswith(
                    ".BUILTIN-ONLY-NO-INSTALLED-INITBOOT-OVERLAY-"
                    "DIAGNOSTIC-ONLY.boot.img"
                )
            )
            builtin_only_evidence = json.loads(
                (
                    builtin_only_output
                    / "BUILTIN-ONLY-NO-INSTALLED-INITBOOT-OVERLAY-"
                    "DIAGNOSTIC-ONLY-evidence.json"
                ).read_text()
            )
            self.assertTrue(
                builtin_only_evidence["contract"]["builtin_initramfs_force"]
            )
            self.assertFalse(
                builtin_only_evidence["contract"]["bootloader_initrd_overlay"]
            )
            self.assertTrue(
                builtin_only_evidence["contract"]["noncredit_init_interposed"]
            )
            self.assertEqual(
                builtin_only_evidence["contract"]["runtime_init_path"],
                "/expose-init-runtime",
            )
            missing_directory_inspection = json.loads(json.dumps(inspection))
            missing_directory_inspection["initramfs"]["entries"] = [
                entry
                for entry in missing_directory_inspection["initramfs"]["entries"]
                if entry["path"] != "/dev"
            ]
            with self.assertRaisesRegex(
                TOOL.ContractError, "assembled initramfs entry mismatch: /dev"
            ):
                TOOL.verify_assembled_structure(
                    TOOL.validate_manifest(manifest_path), missing_directory_inspection
                )

            rejected_output = root / "rejected-output"

            def rejecting_builder(validated, output_dir, initramfs_root):
                files: dict[str, tuple[int, bytes]] = {}
                for path in initramfs_root.rglob("*"):
                    if path.is_file() and path.name != TOOL.MARKER_PATH.lstrip("/"):
                        relative = path.relative_to(initramfs_root).as_posix()
                        files[relative] = (
                            stat.S_IMODE(path.stat().st_mode),
                            path.read_bytes(),
                        )
                builder_dir = output_dir / ".kernel-build"
                builder_dir.mkdir()
                image = builder_dir / "boot.img"
                image.write_bytes(make_boot(files, list(validated.cmdline())))
                return image

            with mock.patch.object(TOOL, "run_builder", side_effect=rejecting_builder):
                with self.assertRaisesRegex(
                    TOOL.ContractError, '"actual_entry":"<absent>"'
                ):
                    TOOL.assemble(manifest_path, rejected_output)

            rejected_image = (
                rejected_output
                / ".kernel-build"
                / "boot.img.FAILED-NONCREDIT-PARTIAL"
            )
            self.assertTrue(rejected_image.is_file())
            rejected_inspection = json.loads(
                (rejected_output / "rejected-structural-inspection.json").read_text(
                    encoding="ascii"
                )
            )
            self.assertEqual(rejected_inspection["path"], str(rejected_image))

    def test_duplicate_json_key_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary).resolve() / "duplicate.json"
            path.write_text('{"schema_version":1,"schema_version":1}', encoding="utf-8")
            with self.assertRaisesRegex(TOOL.ContractError, "duplicate JSON key"):
                TOOL.load_json(path)


class NoncreditInitSourceContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = (
            TOOL_PATH.with_name("noncredit_init.c").read_text(encoding="utf-8")
        )

    def test_loader_retries_only_missing_supplier_refusals(self) -> None:
        source = self.source
        self.assertIn("#define EXPOSE_NONCREDIT_MODULE_LOAD_PASSES 4", source)
        self.assertIn("saved_errno == ENOENT", source)
        self.assertIn("failure_class=missing-supplier", source)
        self.assertIn("retryable=1", source)
        self.assertIn("reason=no-progress", source)
        self.assertIn("failure_class = \"identity-refusal\"", source)
        self.assertIn("failure_class = \"identity-or-parameter-refusal\"", source)
        self.assertIn("retryable=0", source)
        build_runner = (
            REPOSITORY_ROOT / "tools/run-nothing-rung1-unattended-build.sh"
        ).read_text(encoding="utf-8")
        self.assertIn("-DEXPOSE_NONCREDIT_MODULE_LOAD_PASSES=4", build_runner)

    def test_marker_reader_accepts_short_reads(self) -> None:
        source = TOOL_PATH.with_name("test_noncredit_io.c")
        with tempfile.TemporaryDirectory() as temporary:
            executable = Path(temporary) / "test-noncredit-io"
            try:
                subprocess.run(
                    [
                        "cc",
                        "-std=c11",
                        "-Wall",
                        "-Wextra",
                        "-Werror",
                        "-I",
                        str(source.parent),
                        str(source),
                        "-o",
                        str(executable),
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
            except FileNotFoundError:
                self.skipTest("cc is unavailable")
            subprocess.run([str(executable)], check=True)

    def test_loader_never_force_loads(self) -> None:
        calls = [
            line.strip()
            for line in self.source.splitlines()
            if "SYS_finit_module" in line
        ]
        self.assertEqual(len(calls), 1)
        self.assertRegex(calls[0], r"SYS_finit_module, module_fd, arguments, 0\);")
        self.assertNotIn("MODULE_INIT_IGNORE_", self.source)

    def test_gadget_follows_its_module_prerequisite_and_precedes_runtime(self) -> None:
        source = self.source
        main = source[source.index("int main(void)") :]
        marker = main.index("validate_and_announce_marker()")
        modules = main.index("load_modules()")
        prepare = main.index("wait_for_acm_evidence()")
        runtime = main.index("execve(RUNTIME_PATH")
        self.assertLess(marker, modules)
        self.assertLess(modules, prepare)
        self.assertLess(prepare, runtime)
        self.assertIn("if (acm_fd >= 0)", source)
        self.assertIn("evidence=cdc-acm", source)
        self.assertIn("fallback=android-pmsg", source)
        self.assertIn("ACM_TERMINAL_REPEATS 40", source)
        self.assertIn("event=acm_setup result=failed step=", source)
        self.assertIn("event=acm_setup result=pending step=", source)
        self.assertIn('#define ACM_GADGET_ROOT "/config/usb_gadget/expose"', source)
        self.assertNotIn("release_acm_evidence()", main)

        runtime = (
            REPOSITORY_ROOT
            / "src/phase0/nothing-builtin-init/expose-init.c"
        ).read_text(encoding="utf-8")
        for shared_setup in (
            "/configs/c.1/strings/0x409",
            "/configs/c.1/strings/0x409/configuration",
            "Expose CDC ACM\\n",
            "/functions/acm.usb0",
            "/configs/c.1/acm.usb0",
        ):
            self.assertIn(shared_setup, source)
            self.assertIn(shared_setup, runtime)
        self.assertIn("stage0_adopt_prebound_acm_gadget", runtime)
        self.assertIn("result=adopted_prebound", runtime)

    def test_pre_module_refusals_use_android_pmsg_framing(self) -> None:
        source = self.source
        self.assertIn("struct android_pmsg_log_header", source)
        self.assertIn("ANDROID_LOGGER_MAGIC", source)
        self.assertIn('PMSG_TAG "EXPOSE-NONCREDIT"', source)
        self.assertIn("noncredit_writev_all(pmsg_fd, vectors, 5)", source)
        self.assertIn("write_pmsg_record(body)", source)
        self.assertIn('open("/sys/class/pmsg/pmsg0/dev"', source)
        self.assertIn('mknod("/dev/pmsg0", S_IFCHR | 0222', source)
        self.assertNotIn("(void)write(pmsg_fd, record", source)

        main = source[source.index("int main(void)") :]
        self.assertLess(
            main.index("mount_runtime_filesystems()"),
            main.index("validate_and_announce_marker()"),
        )
        terminal = source[source.index("static void fail_to_bootloader") :]
        self.assertLess(
            terminal.index("evidence=android-pmsg,kmsg channel=pre-handoff"),
            terminal.index("prepare_acm_evidence()"),
        )

    def test_acm_failure_degrades_to_runtime_handoff(self) -> None:
        main = self.source[self.source.index("int main(void)") :]
        failure = main.index("result=degraded")
        handoff = main.index("execve(RUNTIME_PATH")
        self.assertLess(failure, handoff)
        self.assertNotIn('fail_to_bootloader("acm-bind-failed")', main)
        self.assertIn("runtime_handoff=proceeding", main)


if __name__ == "__main__":
    unittest.main()
