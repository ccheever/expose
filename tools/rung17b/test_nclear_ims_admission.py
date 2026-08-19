#!/usr/bin/env python3

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from tools.rung17b import nclear_ims_admission as admission


BUILDER = (
    Path(__file__).resolve().parents[2]
    / "scripts/build-nothing-phone-nclear-rung17-cellular-probe-from-acm163.sh"
)


class NclearImsAdmissionTest(unittest.TestCase):
    FIXTURE_TOPOLOGY_SHA256 = (
        "b8c337f48ba373ca4afacbfe60586850c705608e7f2c7a63e24b892c717aec3a"
    )

    def setUp(self) -> None:
        self.production_topology_sha256 = (
            admission.BUILTIN_INITRAMFS_TOPOLOGY_SHA256
        )
        admission.BUILTIN_INITRAMFS_TOPOLOGY_SHA256 = (
            self.FIXTURE_TOPOLOGY_SHA256
        )

    def tearDown(self) -> None:
        admission.BUILTIN_INITRAMFS_TOPOLOGY_SHA256 = (
            self.production_topology_sha256
        )

    @staticmethod
    def refresh_builtin_manifest_relation(arguments: argparse.Namespace) -> None:
        manifest_sha = hashlib.sha256(
            Path(arguments.builtin_initramfs_manifest).read_bytes()
        ).hexdigest()
        kernel_path = Path(arguments.kernel_manifest)
        lines = kernel_path.read_text(encoding="ascii").splitlines()
        replaced = 0
        for index, line in enumerate(lines):
            if line.startswith("builtin_initramfs_manifest_sha256="):
                lines[index] = "builtin_initramfs_manifest_sha256=" + manifest_sha
                replaced += 1
        if replaced != 1:
            raise AssertionError("fixture kernel manifest relation is not unique")
        kernel_path.write_text("\n".join(lines) + "\n", encoding="ascii")

    def fixture(
        self,
        root: Path,
        experiment: str = admission.EXPERIMENT,
        strategy: str = "paired-imsa-16x3s",
    ) -> argparse.Namespace:
        paths = {role: root / role for role in admission.ROLES}
        contents = {
            role: ("artifact:" + role + "\n").encode("ascii")
            for role in admission.ROLES
        }
        for role, path in paths.items():
            path.write_bytes(contents[role])
            path.chmod(0o600)
        qmi_sha = hashlib.sha256(contents["qmi_binary"]).hexdigest()
        builder_sha = hashlib.sha256(contents["builder"]).hexdigest()
        source_sha = hashlib.sha256(contents["qmi_source"]).hexdigest()
        payload_sha = hashlib.sha256(contents["payload"]).hexdigest()
        generic_sha = "1" * 64
        generic_commit = "1" * 40
        paths["build_identity"].write_text(
            "\n".join(
                (
                    "variant=nclear-rung17b-ims-bootstrap-no-dial-diagnostic",
                    *(
                        f"{key}={value}"
                        for key, value in admission._safety_values(strategy).items()
                    ),
                    "imsa_pre_reverse_filter_owner=forbidden-until-state-1-or-2",
                    "builtin_initramfs_mtime_epoch=1755302689",
                    "builtin_initramfs_entry_count=207",
                    "builtin_initramfs_regular_file_count=197",
                    "builtin_initramfs_topology_sha256="
                    + self.FIXTURE_TOPOLOGY_SHA256,
                    f"diagnostic_experiment={experiment}",
                    f"repo_commit={generic_commit}",
                    f"builder_sha256={builder_sha}",
                    f"qmi_cellular_source_sha256={source_sha}",
                    f"payload_sha256={payload_sha}",
                    f"base_kernel_commit={generic_commit}",
                    f"qrtr_source_commit={generic_commit}",
                    f"qrtr_binary_sha256={generic_sha}",
                    f"qmi_cellular_binary_sha256={qmi_sha}",
                    "rung17b_public_test_dial=compile-time-disabled",
                    "rung17b_call_ready_target=absent-by-design",
                    "diagnostic_purpose=ims-bootstrap-runtime-mutation-no-dial",
                    f"cellular_fetch_binary_sha256={generic_sha}",
                    f"exact_host_sha256={generic_sha}",
                    f"rmtfs_source_commit={generic_commit}",
                    f"rmtfs_patch_sha256={generic_sha}",
                    f"rmtfs_binary_sha256={generic_sha}",
                    f"pd_mapper_source_commit={generic_commit}",
                    f"pd_mapper_patch_sha256={generic_sha}",
                    f"pd_mapper_binary_sha256={generic_sha}",
                    f"tqftpserv_source_commit={generic_commit}",
                    f"tqftpserv_binary_sha256={generic_sha}",
                    "module_delta_from_base=qrtr-smd.ko+smp2p.ko+smp2p_sleepstate.ko",
                    "runtime_installed_module=msm_sharedmem.ko",
                    "runtime_vendor_dlkm_offset=7610564608",
                    "runtime_vendor_dlkm_size=57991168",
                    f"smp2p_sha256={generic_sha}",
                    f"smp2p_sleepstate_sha256={generic_sha}",
                    f"qrtr_smd_sha256={generic_sha}",
                    "module_delta_provenance=byte-identical-to-2601281407-manifest",
                )
            )
            + "\n",
            encoding="ascii",
        )
        paths["build_identity"].chmod(0o600)
        manifest_roles = {
            "qmi_binary": "expose-qmi-cellular",
            "qmi_source": "expose-qmi-cellular.c",
            "payload": "expose-rung17b-n-clear-ims-diagnostic-target.rc",
            "builder": "build-nothing-phone-nclear-rung17-cellular-probe-from-acm163.sh",
        }
        generic_manifest_entries = {
            "expose-rung17-cellular-fetch-input": generic_sha,
            "expose-exact-native-host-gate": generic_sha,
            "expose-pd-mapper": generic_sha,
            "pd-mapper-uncompressed-jsn.patch": generic_sha,
            "expose-qrtr-lookup": generic_sha,
            "qrtr-smd.ko": generic_sha,
            "expose-rmtfs": generic_sha,
            "rmtfs-n-clear-direct-uio.patch": generic_sha,
            "smp2p.ko": generic_sha,
            "smp2p_sleepstate.ko": generic_sha,
            "expose-tqftpserv": generic_sha,
            ".signing_key.pem.cmd": generic_sha,
            ".signing_key.x509.cmd": generic_sha,
            "signing_key.pem": generic_sha,
            "signing_key.x509": generic_sha,
            "x509.genkey": generic_sha,
            "cert-00-020a9b00.pem": generic_sha,
        }
        paths["integration_inputs"].write_text(
            "".join(
                f"{hashlib.sha256(paths[role].read_bytes()).hexdigest()}  /build/{basename}\n"
                for role, basename in manifest_roles.items()
            )
            + "".join(
                f"{digest}  /build/{basename}\n"
                for basename, digest in generic_manifest_entries.items()
            ),
            encoding="ascii",
        )
        paths["integration_inputs"].chmod(0o600)
        required_builtin = {
            "expose-qmi-cellular": (qmi_sha, "-rwxrwxr-x", len(contents["qmi_binary"])),
            "expose-rc": (payload_sha, "-rw-r--r--", len(contents["payload"])),
            "expose-exact-native-host-gate": (generic_sha, "-rw-------", 1),
            "expose-pd-mapper": (generic_sha, "-rw-------", 1),
            "expose-qrtr-lookup": (generic_sha, "-rw-------", 1),
            "expose-rmtfs": (generic_sha, "-rw-------", 1),
            "expose-rung17-cellular-fetch-input": (generic_sha, "-rw-------", 1),
            "expose-tqftpserv": (generic_sha, "-rw-------", 1),
            "lib/modules/qrtr-smd.ko": (generic_sha, "-rw-------", 1),
            "lib/modules/smp2p.ko": (generic_sha, "-rw-------", 1),
            "lib/modules/smp2p_sleepstate.ko": (generic_sha, "-rw-------", 1),
        }
        filler_files = {
            f"fixture/file-{index:03d}": (generic_sha, "-rw-------", 1)
            for index in range(186)
        }
        builtin_files = {**required_builtin, **filler_files}
        builtin_dirs = (
            "",
            "lib",
            "lib/modules",
            "fixture",
            *(f"fixture/dir-{index}" for index in range(6)),
        )
        metadata_rows = "".join(
            f"1755302689.0000000000\tdrwx------\t4096\t{path} -> \n"
            for path in builtin_dirs
        ) + "".join(
            f"1755302689.0000000000\t{mode}\t{size}\t{path} -> \n"
            for path, (_digest, mode, size) in builtin_files.items()
        )
        digest_rows = "".join(
            f"{digest}  {path}\n"
            for path, (digest, _mode, _size) in builtin_files.items()
        )
        paths["builtin_initramfs_manifest"].write_text(
            "builtin_initramfs_manifest_version=3\n"
            "builtin_initramfs_dir=<normalized>\n"
            "builtin_initramfs_mtime_epoch=1755302689\n"
            "builtin_initramfs_entry_count=207\n"
            "builtin_initramfs_regular_file_count=197\n"
            "builtin_initramfs_topology_sha256="
            + self.FIXTURE_TOPOLOGY_SHA256
            + "\n"
            + metadata_rows
            + digest_rows,
            encoding="ascii",
        )
        paths["builtin_initramfs_manifest"].chmod(0o600)
        builtin_sha = hashlib.sha256(
            paths["builtin_initramfs_manifest"].read_bytes()
        ).hexdigest()
        boot_sha = hashlib.sha256(paths["boot_image"].read_bytes()).hexdigest()
        paths["kernel_manifest"].write_text(
            "\n".join(
                (
                    f"repo_commit={generic_commit}",
                    "repo_dirty=no",
                    f"builtin_initramfs_manifest_sha256={builtin_sha}",
                    "builtin_initramfs_mtime_epoch=1755302689",
                    "builtin_initramfs_entry_count=207",
                    "builtin_initramfs_regular_file_count=197",
                    "builtin_initramfs_topology_sha256="
                    + self.FIXTURE_TOPOLOGY_SHA256,
                    "builtin_initramfs_archive_entry_count=206",
                    "builtin_initramfs_archive_regular_file_count=197",
                    f"builtin_initramfs_archive_sha256={generic_sha}",
                    "builtin_initramfs_archive_verified=yes",
                    "disable_module_sig_protect=1",
                    "require_stock_kmi_hardening=0",
                    "diagnostic_config_delta=CONFIG_MODULE_SIG_PROTECT=n",
                    "module_signing_key_pinned=yes",
                    f"module_signing_key_sha256={generic_sha}",
                    f"module_signing_cert_sha256={generic_sha}",
                    f"system_trusted_keys_sha256={generic_sha}",
                    "replacement_kernel_marker=KBUILD_BUILD_HOST=expose-rung17-builder1000",
                    f"output_boot_image_sha256={boot_sha}",
                    f"output_boot_image_size_bytes={paths['boot_image'].stat().st_size}",
                )
            )
            + "\n",
            encoding="ascii",
        )
        paths["kernel_manifest"].chmod(0o600)
        arguments = argparse.Namespace(
            command="create",
            experiment=experiment,
            strategy=strategy,
            output=str(root / "admission.json"),
            input=str(root / "admission.json"),
            expected_sha256="",
        )
        for role, path in paths.items():
            setattr(arguments, role, str(path))
        return arguments

    def test_create_and_verify_bind_every_role(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            admission.create(arguments)
            raw = Path(arguments.output).read_bytes()
            self.assertEqual(os.stat(arguments.output).st_mode & 0o777, 0o600)
            document = json.loads(raw)
            self.assertEqual(document["schema"], admission.SCHEMA)
            self.assertEqual(
                document["host_reduction"],
                {
                    "bootstrap_nas_primary_projection":
                        "first-required-substep-qmi-error-class-detail-closed-v3",
                    "producer_wire_delta": 1,
                    "raw_retention": "forbidden",
                },
            )
            self.assertIs(
                type(document["host_reduction"]["producer_wire_delta"]), int
            )
            self.assertEqual(set(document["files"]), set(admission.ROLES))
            arguments.expected_sha256 = hashlib.sha256(raw).hexdigest()
            admission.verify(arguments)

            Path(arguments.reducer).write_bytes(b"changed\n")
            with self.assertRaises(admission.AdmissionError):
                admission.verify(arguments)

    def test_wrong_strategy_and_digest_fail(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary), strategy="paired-imsa-16x3s")
            admission.create(arguments)
            raw = Path(arguments.output).read_bytes()
            arguments.expected_sha256 = "0" * 64
            with self.assertRaises(admission.AdmissionError):
                admission.verify(arguments)

    def test_each_strategy_has_exact_derived_contract(self) -> None:
        for strategy, expected in admission.STRATEGIES.items():
            with self.subTest(strategy=strategy):
                with tempfile.TemporaryDirectory() as temporary:
                    arguments = self.fixture(
                        Path(temporary), strategy=strategy
                    )
                    admission.create(arguments)
                    path = Path(arguments.output)
                    raw = path.read_bytes()
                    document = json.loads(raw)
                    self.assertEqual(document["strategy"], strategy)
                    self.assertEqual(
                        document["safety"]["ims_final_observation_strategy"],
                        strategy,
                    )
                    for key, value in expected.items():
                        self.assertEqual(document["safety"][key], value)
                    arguments.expected_sha256 = hashlib.sha256(raw).hexdigest()
                    admission.verify(arguments)
            arguments.expected_sha256 = hashlib.sha256(raw).hexdigest()
            arguments.strategy = "quiet-wds-rx-16x3s"
            with self.assertRaises(admission.AdmissionError):
                admission.verify(arguments)

    def test_strategy_and_common_schedule_are_closed(self) -> None:
        experiment = admission.EXPERIMENT
        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary), experiment)
            admission.create(arguments)
            path = Path(arguments.output)
            document = json.loads(path.read_bytes())
            expected = {
                "cellular_ui_publication": "disabled-diagnostic",
                "imsa_pre_window_contract": "60-valid-present-max0-v1",
                "ims_owner_connected_indication_required": 1,
                "ims_owner_connection_status_request_count": 0,
                "ims_owner_immediate_settings_transaction": 0,
                "ims_owner_link_configuration_phase": "post-dfs",
                "ims_owner_post_dfs_settings_request_count": 1,
                "ims_owner_post_dfs_settings_transaction": 7,
                "ims_owner_total_settings_request_count": 1,
                "ims_wds_bearer_age_bucket_cap": "24plus",
                "ims_wds_bearer_age_bucket_ms": 5000,
                "ims_wds_disconnect_cause_projection": "closed-v2-cm",
                "ims_wds_final_age_bucket_cap": "16plus",
                "ims_wds_final_age_bucket_ms": 3000,
                "ims_final_observation_strategy": "paired-imsa-16x3s",
                "ims_final_observation_imsa_registration_request_count": 16,
                "ims_final_observation_imsa_voice_request_count": 16,
                "ims_final_observation_expected_imsa_status": 3,
                "ims_final_observation_readiness": "performed",
                "ims_final_observation_prerequisite_classifier":
                    "first-failing-v1",
                "ims_final_observation_window_ms": 48000,
                "ims_final_observation_wds_drain_count": 33,
                "legacy_nas_auto_register_max_requests": 1,
                "legacy_nas_aux_queries_per_attempt": 3,
                "legacy_nas_health_contract":
                    "terminal-serving-qmi-success-single-known-state-v1",
                "legacy_nas_interval_ms": 8000,
                "legacy_nas_max_attempts": 7,
                "legacy_nas_registration_role":
                    "informational-closed-boolean-v1",
                "legacy_nas_split_qmi_wire_delta": 0,
                "legacy_nas_terminal_contract": "closed-v1",
                "pdc_qms_contract": "bootstrap-vs-call-admission-v1",
                "runner_child_status_contract": "closed-reducer-primary-v2",
                "wds_policy_settings_request_count": 0,
            }
            for key, value in expected.items():
                self.assertEqual(document["safety"][key], value)

            for key, invalid in (
                ("cellular_ui_publication", "enabled"),
                ("imsa_pre_window_contract", "legacy-scalar"),
                ("ims_owner_total_settings_request_count", 2),
                ("ims_owner_link_configuration_phase", "immediate"),
                ("ims_wds_disconnect_cause_projection", "open"),
                ("ims_wds_bearer_age_bucket_ms", 1000),
                ("ims_wds_bearer_age_bucket_cap", "unbounded"),
                ("ims_wds_final_age_bucket_ms", 1000),
                ("ims_final_observation_wds_drain_count", 32),
                ("ims_final_observation_prerequisite_classifier", "generic"),
                ("legacy_nas_health_contract", "any-query-success"),
                ("legacy_nas_registration_role", "health-gating"),
                ("legacy_nas_terminal_contract", "open"),
                ("legacy_nas_max_attempts", 6),
                ("legacy_nas_interval_ms", 7999),
                ("legacy_nas_aux_queries_per_attempt", 2),
                ("legacy_nas_auto_register_max_requests", 0),
                ("legacy_nas_split_qmi_wire_delta", 1),
                ("pdc_qms_contract", "call-admission-required-for-bootstrap"),
                ("runner_child_status_contract", "acm-first"),
                ("ims_final_observation_strategy", "quiet-wds-rx-16x3s"),
            ):
                with self.subTest(key=key):
                    changed = json.loads(path.read_bytes())
                    changed["safety"][key] = invalid
                    path.write_bytes(admission._canonical(changed))
                    arguments.expected_sha256 = hashlib.sha256(
                        path.read_bytes()
                    ).hexdigest()
                    with self.assertRaises(admission.AdmissionError):
                        admission.verify(arguments)
                    path.unlink()
                    admission.create(arguments)

        for key, wrong in (
            ("cellular_ui_publication", "enabled"),
            ("imsa_pre_window_contract", "legacy-scalar"),
            ("ims_owner_total_settings_request_count", "2"),
            ("ims_owner_link_configuration_phase", "immediate"),
            ("ims_wds_disconnect_cause_projection", "open"),
            ("ims_wds_bearer_age_bucket_ms", "1000"),
            ("ims_wds_bearer_age_bucket_cap", "unbounded"),
            ("ims_wds_final_age_bucket_ms", "1000"),
            ("ims_final_observation_wds_drain_count", "32"),
            ("ims_final_observation_prerequisite_classifier", "generic"),
            ("legacy_nas_health_contract", "any-query-success"),
            ("legacy_nas_registration_role", "health-gating"),
            ("legacy_nas_terminal_contract", "open"),
            ("legacy_nas_max_attempts", "6"),
            ("legacy_nas_interval_ms", "7999"),
            ("legacy_nas_aux_queries_per_attempt", "2"),
            ("legacy_nas_auto_register_max_requests", "0"),
            ("legacy_nas_split_qmi_wire_delta", "1"),
            ("pdc_qms_contract", "call-admission-required-for-bootstrap"),
            ("runner_child_status_contract", "acm-first"),
            ("ims_final_observation_strategy", "quiet-wds-rx-16x3s"),
        ):
            with self.subTest(identity_key=key):
                with tempfile.TemporaryDirectory() as temporary:
                    arguments = self.fixture(Path(temporary), experiment)
                    identity = Path(arguments.build_identity)
                    original = identity.read_text(encoding="ascii")
                    current = next(
                        line.split("=", 1)[1]
                        for line in original.splitlines()
                        if line.startswith(key + "=")
                    )
                    identity.write_text(
                        original.replace(
                            f"{key}={current}\n", f"{key}={wrong}\n", 1
                        ),
                        encoding="ascii",
                    )
                    with self.assertRaises(admission.AdmissionError):
                        admission.create(arguments)

    def test_v16_legacy_nas_contract_is_exact_and_typed(self) -> None:
        expected = {
            "legacy_nas_health_contract":
                "terminal-serving-qmi-success-single-known-state-v1",
            "legacy_nas_registration_role":
                "informational-closed-boolean-v1",
            "legacy_nas_terminal_contract": "closed-v1",
            "legacy_nas_max_attempts": 7,
            "legacy_nas_interval_ms": 8000,
            "legacy_nas_aux_queries_per_attempt": 3,
            "legacy_nas_auto_register_max_requests": 1,
            "legacy_nas_split_qmi_wire_delta": 0,
        }
        numeric_keys = {
            "legacy_nas_max_attempts",
            "legacy_nas_interval_ms",
            "legacy_nas_aux_queries_per_attempt",
            "legacy_nas_auto_register_max_requests",
            "legacy_nas_split_qmi_wire_delta",
        }
        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            admission.create(arguments)
            path = Path(arguments.output)
            original = path.read_bytes()
            document = json.loads(original)
            self.assertEqual(
                {key: document["safety"][key] for key in expected}, expected
            )
            for key in numeric_keys:
                self.assertIs(type(document["safety"][key]), int)

            mutations: list[tuple[str, str, object]] = []
            for key, value in expected.items():
                mutations.append(("missing", key, None))
                if key in numeric_keys:
                    mutations.extend(
                        (
                            ("string", key, str(value)),
                            ("boolean", key, bool(value)),
                            ("wrong-value", key, int(value) + 1),
                        )
                    )
                else:
                    mutations.extend(
                        (
                            ("non-string", key, 0),
                            ("wrong-value", key, str(value) + "-changed"),
                        )
                    )

            for mutation, key, value in mutations:
                with self.subTest(mutation=mutation, key=key):
                    changed = json.loads(original)
                    if mutation == "missing":
                        del changed["safety"][key]
                    else:
                        changed["safety"][key] = value
                    path.write_bytes(admission._canonical(changed))
                    arguments.expected_sha256 = hashlib.sha256(
                        path.read_bytes()
                    ).hexdigest()
                    with self.assertRaises(admission.AdmissionError):
                        admission.verify(arguments)

    def test_builder_binds_v16_legacy_nas_contract_twice(self) -> None:
        text = BUILDER.read_text(encoding="utf-8")
        expected: dict[str, int | str] = {
            "legacy_nas_health_contract":
                "terminal-serving-qmi-success-single-known-state-v1",
            "legacy_nas_registration_role":
                "informational-closed-boolean-v1",
            "legacy_nas_terminal_contract": "closed-v1",
            "legacy_nas_max_attempts": 7,
            "legacy_nas_interval_ms": 8000,
            "legacy_nas_aux_queries_per_attempt": 3,
            "legacy_nas_auto_register_max_requests": 1,
            "legacy_nas_split_qmi_wire_delta": 0,
        }
        for key, value in expected.items():
            with self.subTest(key=key):
                self.assertEqual(text.count(key), 2)
                self.assertIn(f'echo "{key}={value}"', text)
                self.assertIn(f"{key}: {json.dumps(value)},", text)

    def test_host_reduction_is_exact_and_v16_rejects_old_schemas(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            admission.create(arguments)
            path = Path(arguments.output)
            original = path.read_bytes()

            def remove_host_reduction(document: dict[str, object]) -> None:
                del document["host_reduction"]

            def add_host_field(document: dict[str, object]) -> None:
                document["host_reduction"]["unexpected"] = 0  # type: ignore[index]

            mutations = (
                ("missing-host-reduction", remove_host_reduction),
                ("non-object", lambda document: document.__setitem__(
                    "host_reduction", None
                )),
                ("extra-field", add_host_field),
                ("missing-projection", lambda document: document[
                    "host_reduction"
                ].pop("bootstrap_nas_primary_projection")),
                ("wrong-projection", lambda document: document[
                    "host_reduction"
                ].__setitem__(
                    "bootstrap_nas_primary_projection", "first-failure-open"
                )),
                ("missing-wire-delta", lambda document: document[
                    "host_reduction"
                ].pop("producer_wire_delta")),
                ("zero-wire-delta", lambda document: document[
                    "host_reduction"
                ].__setitem__("producer_wire_delta", 0)),
                ("string-wire-delta", lambda document: document[
                    "host_reduction"
                ].__setitem__("producer_wire_delta", "1")),
                ("boolean-wire-delta", lambda document: document[
                    "host_reduction"
                ].__setitem__("producer_wire_delta", False)),
                ("wrong-positive-wire-delta", lambda document: document[
                    "host_reduction"
                ].__setitem__("producer_wire_delta", 2)),
                ("missing-raw-retention", lambda document: document[
                    "host_reduction"
                ].pop("raw_retention")),
                ("raw-retention-enabled", lambda document: document[
                    "host_reduction"
                ].__setitem__("raw_retention", "allowed")),
                ("v15", lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v15"
                )),
                ("v14", lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v14"
                )),
                ("v13", lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v13"
                )),
                ("v12", lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v12"
                )),
                ("v11", lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v11"
                )),
                ("v10", lambda document: document.__setitem__(
                    "schema", "nclear-rung17b-ims-diagnostic-admission-v10"
                )),
            )
            for label, mutate in mutations:
                with self.subTest(label=label):
                    document = json.loads(original)
                    mutate(document)
                    path.write_bytes(admission._canonical(document))
                    arguments.expected_sha256 = hashlib.sha256(
                        path.read_bytes()
                    ).hexdigest()
                    with self.assertRaises(admission.AdmissionError):
                        admission.verify(arguments)

    def test_noncanonical_or_extra_admission_field_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            admission.create(arguments)
            path = Path(arguments.output)
            document = json.loads(path.read_bytes())
            document["unexpected"] = True
            path.write_text(json.dumps(document) + "\n", encoding="ascii")
            path.chmod(0o600)
            arguments.expected_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
            with self.assertRaises(admission.AdmissionError):
                admission.verify(arguments)

    def test_contradictory_or_extra_build_identity_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            path = Path(arguments.build_identity)
            path.write_text(
                path.read_text(encoding="ascii")
                + "rung17b_public_test_target=present\n",
                encoding="ascii",
            )
            with self.assertRaises(admission.AdmissionError):
                admission.create(arguments)

    def test_manifest_role_mapping_and_boot_relation_are_mandatory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            path = Path(arguments.integration_inputs)
            path.write_text(
                path.read_text(encoding="ascii").replace(
                    "/build/expose-qmi-cellular\n",
                    "/build/unrelated-qmi-binary\n",
                ),
                encoding="ascii",
            )
            with self.assertRaises(admission.AdmissionError):
                admission.create(arguments)

        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            path = Path(arguments.kernel_manifest)
            path.write_text(
                path.read_text(encoding="ascii").replace(
                    "system_trusted_keys_sha256=" + "1" * 64,
                    "system_trusted_keys_sha256=" + "2" * 64,
                ),
                encoding="ascii",
            )
            with self.assertRaises(admission.AdmissionError):
                admission.create(arguments)

        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            path = Path(arguments.builtin_initramfs_manifest)
            path.write_text(
                path.read_text(encoding="ascii").replace(
                    "1" * 64 + "  expose-pd-mapper\n",
                    "2" * 64 + "  expose-pd-mapper\n",
                ),
                encoding="ascii",
            )
            self.refresh_builtin_manifest_relation(arguments)
            with self.assertRaises(admission.AdmissionError):
                admission.create(arguments)

        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            path = Path(arguments.builtin_initramfs_manifest)
            path.write_text(
                path.read_text(encoding="ascii").replace(
                    "1755302689.0000000000\t-rwxrwxr-x\t"
                    f"{Path(arguments.qmi_binary).stat().st_size}"
                    "\texpose-qmi-cellular",
                    "1755302690.0000000000\t-rwxrwxr-x\t"
                    f"{Path(arguments.qmi_binary).stat().st_size}"
                    "\texpose-qmi-cellular",
                ),
                encoding="ascii",
            )
            self.refresh_builtin_manifest_relation(arguments)
            with self.assertRaises(admission.AdmissionError):
                admission.create(arguments)

    def test_builtin_manifest_metadata_topology_and_sizes_are_closed(self) -> None:
        mutations = (
            lambda text, arguments: text.replace(
                f"\t{Path(arguments.qmi_binary).stat().st_size}"
                "\texpose-qmi-cellular -> ",
                f"\t{Path(arguments.qmi_binary).stat().st_size + 1}"
                "\texpose-qmi-cellular -> ",
            ),
            lambda text, _arguments: text.replace(
                "\t-rwxrwxr-x\t", "\t-rw-rw-r--\t", 1
            ),
            lambda text, _arguments: text.replace(
                "1" * 64 + "  fixture/file-000\n", "", 1
            ),
            lambda text, _arguments: text
            + "1" * 64
            + "  fixture/dir-0\n",
            lambda text, _arguments: text
            + "1755302689.0000000000\tdrwx------\t4096\textra-dir -> \n",
            lambda text, _arguments: text.replace(
                "1755302689.0000000000\t-rw-------\t1\tfixture/file-000 -> ",
                "1755302689.0000000000\t-rrrrrrrrr\t1\tfixture/file-000 -> ",
                1,
            ),
            lambda text, _arguments: text.replace(
                "1755302689.0000000000\tdrwx------\t4096\tfixture/dir-0 -> ",
                "1755302689.0000000000\tlrwxrwxrwx\t7\tfixture/dir-0 -> fixture",
                1,
            ),
            lambda text, _arguments: text.replace(
                "fixture/file-000", "fixture/file-renamed"
            ),
        )
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                with tempfile.TemporaryDirectory() as temporary:
                    arguments = self.fixture(Path(temporary))
                    path = Path(arguments.builtin_initramfs_manifest)
                    original = path.read_text(encoding="ascii")
                    changed = mutation(original, arguments)
                    self.assertNotEqual(changed, original)
                    path.write_text(changed, encoding="ascii")
                    self.refresh_builtin_manifest_relation(arguments)
                    with self.assertRaises(admission.AdmissionError):
                        admission.create(arguments)

        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            path = Path(arguments.kernel_manifest)
            path.write_text(
                path.read_text(encoding="ascii").replace(
                    "module_signing_key_pinned=yes",
                    "module_signing_key_pinned=no",
                ),
                encoding="ascii",
            )
            with self.assertRaises(admission.AdmissionError):
                admission.create(arguments)

        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            path = Path(arguments.build_identity)
            path.write_text(
                path.read_text(encoding="ascii").replace(
                    "pd_mapper_binary_sha256=" + "1" * 64,
                    "pd_mapper_binary_sha256=" + "2" * 64,
                ),
                encoding="ascii",
            )
            with self.assertRaises(admission.AdmissionError):
                admission.create(arguments)

        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            path = Path(arguments.integration_inputs)
            path.write_text(
                path.read_text(encoding="ascii").replace(
                    "1" * 64 + "  /build/signing_key.x509\n",
                    "2" * 64 + "  /build/signing_key.x509\n",
                ),
                encoding="ascii",
            )
            with self.assertRaises(admission.AdmissionError):
                admission.create(arguments)

        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            path = Path(arguments.kernel_manifest)
            path.write_text(
                path.read_text(encoding="ascii").replace(
                    "output_boot_image_sha256=",
                    "output_boot_image_sha256=" + "0" * 64 + "#",
                ),
                encoding="ascii",
            )
            with self.assertRaises(admission.AdmissionError):
                admission.create(arguments)


if __name__ == "__main__":
    unittest.main()
