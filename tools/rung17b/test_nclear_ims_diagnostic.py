#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools.rung17b import nclear_ims_admission as admission


REPO = Path(__file__).resolve().parents[2]
QMI = REPO / "src/phase0/nothing-builtin-init/payload/expose-qmi-cellular.c"
RC = REPO / "src/phase0/nothing-builtin-init/payload/expose-rung17b-n-clear-ims-diagnostic-target.rc"
BUILDER = REPO / "scripts/build-nothing-phone-nclear-rung17-cellular-probe-from-acm163.sh"
KERNEL_BUILDER = REPO / "scripts/build-nothing-phone-source-kernel-boot-probe.sh"
RUNNER = REPO / "scripts/run-n-clear-rung17b-ims-diagnostic.sh"
REDUCER = REPO / "tools/rung17b/reduce_nclear_native_ims.py"


class NclearImsDiagnosticTest(unittest.TestCase):
    def test_source_has_structural_no_dial_barriers(self) -> None:
        source = QMI.read_text(encoding="utf-8")
        start = source.index("static int run_public_test_call(")
        end = source.index("\nstatic int run_incoming_test_call(", start)
        function = source[start:end]
        diagnostic_return = function.index(
            'voice_dial result=compile-time-disabled diagnostic_bootstrap_only=1'
        )
        target_validation = function.index("voice_public_target_valid(")
        dial_request = function.index(
            "qmi_request_observed(voice_client, 0x0020, request"
        )
        self.assertLess(diagnostic_return, target_validation)
        self.assertLess(diagnostic_return, dial_request)
        self.assertIn(
            "call_action=compile-time-disabled target_credit=none", source
        )
        self.assertIn(
            "defined(EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY)", source
        )
        self.assertIn(
            "defined(EXPOSE_RUNG17B_CALL_ENABLED))\n"
            '#error "the bootstrap-only diagnostic',
            source,
        )
        diagnostic_result = source.index(
            "#ifdef EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY",
            source.index('printf("qmi_call_done '),
        )
        generic_result = source.index(
            "dial_authorization_status != 0", diagnostic_result
        )
        self.assertLess(diagnostic_result, generic_result)
        self.assertIn("dial_authorization_status != 1", source[diagnostic_result:generic_result])
        self.assertIn("voice_call != 1", source[diagnostic_result:generic_result])

    def test_candidate_settings_read_follows_dormancy(self) -> None:
        source = QMI.read_text(encoding="utf-8")
        start = source.index("static int prepare_wds_policy(")
        end = source.index("\nstatic int run_wds_admin(", start)
        function = source[start:end]
        dormancy = function.index("qmi_request(client, 0x0030")
        diagnostic_guard = function.index(
            "#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS"
        )
        settings = function.index("qmi_request(client, 0x002d")
        self.assertLess(dormancy, diagnostic_guard)
        self.assertLess(diagnostic_guard, settings)
        self.assertIn("settings-diagnostic", function)

    def test_recipe_is_valid_and_preserves_remoteproc_order(self) -> None:
        sys.path.insert(0, str(REPO / "tools/stage0-check"))
        import cdispatch  # type: ignore
        import validate  # type: ignore

        dispatch = cdispatch.parse_dispatch(
            str(REPO / "src/phase0/nothing-builtin-init/payload/expose-tool.c")
        )
        registry = json.loads(
            (REPO / "tools/stage0-check/commands.json").read_text(
                encoding="utf-8"
            )
        )
        result = validate.validate_recipe(str(RC), registry, dispatch)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["max_risk_class"], "runtime_mutation")
        text = RC.read_text(encoding="utf-8")
        ordered = (
            "start-cdsp-remoteproc cdsp",
            "start-adsp-remoteproc adsp",
            "start-wpss-remoteproc wpss",
            "start-qmi-cellular ims_diagnostic",
            "start-mss-remoteproc mss",
            "wait-qmi-cellular ims_diagnostic",
        )
        offsets = [text.index(item) for item in ordered]
        self.assertEqual(offsets, sorted(offsets))
        self.assertNotIn("run-exact", text)
        self.assertNotIn("start-agm", text)

    def test_data_builder_rejects_call_inputs_before_build_root(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            forbidden = Path(temporary) / "must-not-exist"
            environment = os.environ.copy()
            environment.update(
                {
                    "AARCH64_CC": "true",
                    "EXPOSE_BUILD_ROOT": str(forbidden),
                    "RUNG17B_PUBLIC_TEST_DIAL": "+15555550123",
                    "RUNG17B_TARGET_MANIFEST": str(
                        REPO / "tools/rung17b/targets/n-clear-2601281407-a-v1.json"
                    ),
                }
            )
            result = subprocess.run(
                ["bash", str(BUILDER)],
                cwd=REPO,
                env=environment,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("forbids call-enabled inputs", result.stderr)
            self.assertFalse(forbidden.exists())

    def test_runner_is_pinned_private_and_explicit(self) -> None:
        subprocess.run(["bash", "-n", str(BUILDER)], check=True, cwd=REPO)
        subprocess.run(["bash", "-n", str(RUNNER)], check=True, cwd=REPO)
        text = RUNNER.read_text(encoding="utf-8")
        self.assertIn('SERIAL="00339362A001843"', text)
        self.assertIn('USB_PORT="3-1"', text)
        self.assertIn("--execute-unattended-no-dial", text)
        self.assertIn("reduce_nclear_native_ims.py", text)
        self.assertNotIn("| tee", text)
        self.assertNotIn("acm.log", text)
        self.assertIn("summary_value voice_dial_records", text)
        self.assertIn("call_action=compile-time-disabled", text)
        self.assertIn("EXPECTED_ADMISSION_SHA256", text)
        self.assertIn("EXPECTED_STOCK_KERNEL_SHA256", text)
        self.assertIn('TEMP_BOOT=1\nadb_host -s "$SERIAL" reboot bootloader', text)
        self.assertIn('REDUCER="$RUN_ROOT/reduce_nclear_native_ims.py"', text)
        self.assertNotIn("N_CLEAR_IMS_REDUCER", text)
        self.assertNotIn("N_CLEAR_LOCK_PATH", text)
        self.assertIn('LOCK_PATH="/home/ccheever/n-clear-phone.lock"', text)
        self.assertIn("ulimit -c 0", text)
        self.assertIn('PYTHON_BIN="/usr/bin/python3"', text)
        self.assertIn('"$PYTHON_BIN" -I -S', text)
        self.assertIn('ADMITTED_REDUCER_SHA256', text)
        self.assertIn('CAPTURE_SECONDS="${CAPTURE_SECONDS:-600}"', text)
        self.assertIn("nclear-rung17b-ims-diagnostic-admission-v2", text)
        self.assertNotIn('python3 "$ADMISSION_TOOL" verify', text)
        self.assertIn("validate_summary", text)
        self.assertIn('trap \'exit 143\' TERM HUP', text)
        self.assertLess(text.index("if ! restore_stock"), text.index('rm -f -- "$FIFO_PATH"'))

        with tempfile.TemporaryDirectory() as temporary:
            environment = os.environ.copy()
            environment["RUN_ROOT"] = str(Path(temporary) / "must-not-exist")
            result = subprocess.run(
                ["bash", str(RUNNER)],
                cwd=REPO,
                env=environment,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("--execute-unattended-no-dial", result.stderr)
            self.assertFalse(Path(environment["RUN_ROOT"]).exists())

    def test_builder_diagnostic_flags_are_closed(self) -> None:
        text = BUILDER.read_text(encoding="utf-8")
        for required in (
            "EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS=1",
            'EXPOSE_RUNG17B_PUBLIC_TEST_DIAL="DIAGNOSTIC-NO-DIAL"',
            "variant=nclear-rung17b-ims-bootstrap-no-dial-diagnostic",
            "call_action=compile-time-disabled",
            "target_credit=none",
            "EXPOSE_RUNG17B_IMSA_PRE_SOCKET_ATTEMPTS=60",
            "EXPOSE_RUNG17B_IMSA_PRE_SOCKET_INTERVAL_US=1000000",
            "imsa_pre_reverse_filter_attempts=60",
            "imsa_pre_reverse_filter_interval_us=1000000",
        ):
            self.assertIn(required, text)
        manifest_start = text.index('sha256sum \\\n    "$BASE_ARTIFACT/boot.img"')
        manifest_end = text.index("integration_manifest_sha256=", manifest_start)
        manifest_block = text[manifest_start:manifest_end]
        for direct_input in (
            '"$SND_SPEAKER_CONTROLS"',
            '"$SND_AGMPLAY"',
            '"$SND_AGM_DEVNODES"',
            '"$FETCH_SOURCE"',
            '"$RUNG17B_TARGET_GENERATOR"',
        ):
            self.assertIn(direct_input, manifest_block)
        self.assertTrue(REDUCER.is_file())

    def test_kernel_manifest_retains_diagnostic_policy_switches(self) -> None:
        text = KERNEL_BUILDER.read_text(encoding="utf-8")
        manifest_start = text.index('echo "probe_label=$LABEL"')
        manifest_end = text.index('} >"$MANIFEST"', manifest_start)
        manifest_block = text[manifest_start:manifest_end]
        self.assertIn(
            'echo "disable_module_sig_protect=$DISABLE_MODULE_SIG_PROTECT"',
            manifest_block,
        )
        self.assertIn(
            'echo "require_stock_kmi_hardening=$REQUIRE_STOCK_KMI_HARDENING"',
            manifest_block,
        )

    def test_runner_roots_admission_before_any_admitted_tool(self) -> None:
        from tools.rung17b.test_nclear_ims_admission import NclearImsAdmissionTest

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixture_root = root / "fixture"
            fixture_root.mkdir()
            fixture = NclearImsAdmissionTest().fixture(fixture_root)
            Path(fixture.admission_tool).write_text(
                "raise SystemExit(0)\n", encoding="ascii"
            )
            Path(fixture.admission_tool).chmod(0o600)
            fixture.runner = str(RUNNER)
            admission.create(fixture)
            admission_path = Path(fixture.output)
            admission_digest = hashlib.sha256(admission_path.read_bytes()).hexdigest()

            stage = root / "stage"
            stage.mkdir(mode=0o700)
            names = {
                "boot_image": "boot.img",
                "build_identity": "rung17-build-identity.txt",
                "integration_inputs": "integration-inputs.sha256",
                "qmi_binary": "expose-qmi-cellular",
                "qmi_source": "expose-qmi-cellular.c",
                "payload": "expose-rung17b-n-clear-ims-diagnostic-target.rc",
                "builder": "build-nothing-phone-nclear-rung17-cellular-probe-from-acm163.sh",
                "reducer": "reduce_nclear_native_ims.py",
                "admission_tool": "nclear_ims_admission.py",
                "kernel_manifest": "kernel-manifest.txt",
                "builtin_initramfs_manifest": "builtin-initramfs.manifest",
            }
            for role, name in names.items():
                shutil.copyfile(getattr(fixture, role), stage / name)
                (stage / name).chmod(0o600)
            shutil.copyfile(admission_path, stage / "diagnostic-admission.json")
            (stage / "diagnostic-admission.json").chmod(0o600)

            environment = os.environ.copy()
            environment.update(
                {
                    "RUN_ROOT": str(stage),
                    "EXPECTED_ADMISSION_SHA256": admission_digest,
                    "EXPECTED_EXPERIMENT": "disabled-baseline",
                }
            )
            poison = root / "poison"
            poison.mkdir()
            sentinel = root / "sitecustomize-ran"
            (poison / "sitecustomize.py").write_text(
                "from pathlib import Path\n"
                f"Path({str(sentinel)!r}).write_text('unsafe')\n",
                encoding="ascii",
            )
            environment["PYTHONPATH"] = str(poison)
            command = ["bash", str(RUNNER), "--verify-artifacts-only"]
            accepted = subprocess.run(
                command,
                cwd=REPO,
                env=environment,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(accepted.returncode, 0, accepted.stderr)
            self.assertFalse(sentinel.exists())

            (stage / "boot.img").write_bytes(b"self-approved replacement\n")
            rejected = subprocess.run(
                command,
                cwd=REPO,
                env=environment,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("diagnostic artifact admission failed", rejected.stderr)

    def test_exact_boundary_wait_and_dsd_expected_error_are_structural(self) -> None:
        source = QMI.read_text(encoding="utf-8")
        self.assertIn(
            "attempt < EXPOSE_RUNG17B_IMSA_PRE_SOCKET_ATTEMPTS", source
        )
        self.assertIn(
            "usleep(EXPOSE_RUNG17B_IMSA_PRE_SOCKET_INTERVAL_US)", source
        )
        self.assertIn(
            'bootstrap_expected_qmi_error(client, "dsd-query-47", 0x0047,',
            source,
        )
        wait = source.index("imsa_pre_sockets = dfs_policy == 0")
        socket = source.index("dfs_socket_prepare = imsa_pre_sockets == 0", wait)
        self.assertLess(wait, socket)

    def test_reducer_payload_completion_matches_exact_c_emitter(self) -> None:
        tool = (REPO / "src/phase0/nothing-builtin-init/payload/expose-tool.c").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            'payload_acm_markerf("event=payload_done script=%s lines=%d failures=%d",',
            tool,
        )
        self.assertEqual(len(RC.read_text(encoding="utf-8").splitlines()), 80)
        reducer = REDUCER.read_text(encoding="utf-8")
        self.assertIn(
            'b"EXPOSE payload event=payload_done script=/expose-rc lines=80 failures=0"',
            reducer,
        )


if __name__ == "__main__":
    unittest.main()
