#!/usr/bin/env python3

import tempfile
import unittest
from pathlib import Path

import expose_module_load_list as module_load_list


class ModuleLoadListTest(unittest.TestCase):
    def parse(self, contents: bytes):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "expose-modules.load"
            path.write_bytes(contents)
            return module_load_list.parse_module_load_list(path)

    def test_accepts_exact_device_format(self):
        entries = self.parse(
            b"qcom-amoled-regulator.ko\n"
            b"msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:\n"
        )
        self.assertEqual(
            [(entry.filename, entry.arguments) for entry in entries],
            [
                ("qcom-amoled-regulator.ko", ""),
                (
                    "msm_drm.ko",
                    "dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:",
                ),
            ],
        )

    def test_rejects_three_field_tsv(self):
        with self.assertRaisesRegex(ValueError, "non-space whitespace"):
            self.parse(b"msm_drm.ko\tmsm_drm\tdsi_display0=panel\n")

    def test_rejects_lines_the_device_would_reinterpret(self):
        invalid = (
            b"\n",
            b"msm_drm.ko",
            b" msm_drm.ko\n",
            b"msm_drm.ko  option=value\n",
            b"msm_drm.ko # ignored by expose-init\n",
            b"../msm_drm.ko\n",
        )
        for contents in invalid:
            with self.subTest(contents=contents):
                with self.assertRaises(ValueError):
                    self.parse(contents)


if __name__ == "__main__":
    unittest.main()
