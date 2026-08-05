#!/usr/bin/env python3

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import expose_module_load_list as module_load_list


ASSEMBLER_PATH = Path(__file__).parent / "noncredit-boot-assembler" / "noncredit_boot_assembler.py"
ASSEMBLER_SPEC = importlib.util.spec_from_file_location(
    "module_list_contract_assembler", ASSEMBLER_PATH
)
assert ASSEMBLER_SPEC is not None and ASSEMBLER_SPEC.loader is not None
ASSEMBLER = importlib.util.module_from_spec(ASSEMBLER_SPEC)
sys.modules[ASSEMBLER_SPEC.name] = ASSEMBLER
ASSEMBLER_SPEC.loader.exec_module(ASSEMBLER)


class ModuleLoadListTest(unittest.TestCase):
    def parse(self, contents: bytes):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "expose-modules.load"
            path.write_bytes(contents)
            return module_load_list.parse_module_load_list(path)

    def test_accepts_canonical_three_field_tsv(self):
        entries = self.parse(
            b"qcom-amoled-regulator.ko\tqcom_amoled_regulator\t\n"
            b"msm_drm.ko\tmsm_drm\tdsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:\n"
        )
        self.assertEqual(
            [
                (entry.filename, entry.module_name, entry.arguments)
                for entry in entries
            ],
            [
                ("qcom-amoled-regulator.ko", "qcom_amoled_regulator", ""),
                (
                    "msm_drm.ko",
                    "msm_drm",
                    "dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:",
                ),
            ],
        )

    def test_fixture_passes_every_pipeline_module_list_validator(self):
        fixture = Path(__file__).parent / "fixtures" / "expose-modules.load"
        leaf_entries = module_load_list.parse_module_load_list(fixture)
        assembly_entries = ASSEMBLER.parse_module_load_list(
            fixture.read_bytes(), "/expose-modules.load"
        )
        self.assertEqual(
            [
                (entry.filename, entry.module_name, entry.arguments)
                for entry in leaf_entries
            ],
            [
                (row.filename, row.module_name, row.arguments)
                for row in assembly_entries
            ],
        )

    def test_rejects_plain_lines(self):
        with self.assertRaisesRegex(ValueError, "exactly filename"):
            self.parse(b"msm_drm.ko dsi_display0=panel\n")

    def test_rejects_lines_the_device_would_reinterpret(self):
        invalid = (
            b"\n",
            b"msm_drm.ko",
            b" msm_drm.ko\tmsm_drm\t\n",
            b"msm_drm.ko\tmsm_drm\toption=value\tother=value\n",
            b"../msm_drm.ko\tmsm_drm\t\n",
            b"msm_drm.ko\t-msm_drm\t\n",
            b"msm_drm.ko\tmsm_drm\tbad\rargument\n",
        )
        for contents in invalid:
            with self.subTest(contents=contents):
                with self.assertRaises(ValueError):
                    self.parse(contents)


if __name__ == "__main__":
    unittest.main()
