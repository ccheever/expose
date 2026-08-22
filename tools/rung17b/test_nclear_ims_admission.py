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
        ims_wds_second_start_strategy: str = (
            "reserve-second-same-owner-ims-wds-start"
        ),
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
                        for key, value in admission._identity_safety_values(
                            ims_wds_second_start_strategy
                        ).items()
                    ),
                    f"nas_tail_strategy={admission.NAS_TAIL_STRATEGY}",
                    "ims_link_liveness_strategy="
                    + admission.IMS_LINK_LIVENESS_STRATEGY,
                    "nas_owner_lifetime_strategy="
                    + admission.NAS_OWNER_LIFETIME_STRATEGY,
                    "ims_wds_second_start_strategy="
                    + ims_wds_second_start_strategy,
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
                    f"base_kernel_commit={admission.BASE_KERNEL_COMMIT}",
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
                    f"kernel_source_commit={admission.BASE_KERNEL_COMMIT}",
                    f"kernel_source_archive_sha256={generic_sha}",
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
            ims_wds_second_start_strategy=ims_wds_second_start_strategy,
            output=str(root / "admission.json"),
            input=str(root / "admission.json"),
            expected_sha256="",
        )
        for role, path in paths.items():
            setattr(arguments, role, str(path))
        return arguments

    def test_create_and_verify_v37_reserve_arm_binds_every_role(self) -> None:
        for ims_wds_second_start_strategy in (
            admission.IMS_WDS_SECOND_START_RESERVE_STRATEGY,
        ):
            expected_arm = admission.IMS_WDS_SECOND_START_STRATEGIES[
                ims_wds_second_start_strategy
            ]
            with self.subTest(
                ims_wds_second_start_strategy=ims_wds_second_start_strategy
            ):
                with tempfile.TemporaryDirectory() as temporary:
                    arguments = self.fixture(
                        Path(temporary),
                        ims_wds_second_start_strategy=(
                            ims_wds_second_start_strategy
                        ),
                    )
                    admission.create(arguments)
                    raw = Path(arguments.output).read_bytes()
                    document = json.loads(raw)
                    self.assertEqual(
                        os.stat(arguments.output).st_mode & 0o777, 0o600
                    )
                    self.assertEqual(document["schema"], admission.SCHEMA)
                    self.assertEqual(
                        document["schema"],
                        "nclear-rung17b-ims-diagnostic-admission-v37",
                    )
                    self.assertEqual(document["experiment"], admission.EXPERIMENT)
                    self.assertEqual(
                        document["nas_tail_strategy"], admission.NAS_TAIL_STRATEGY
                    )
                    self.assertEqual(
                        document["ims_link_liveness_strategy"],
                        admission.IMS_LINK_LIVENESS_STRATEGY,
                    )
                    self.assertEqual(
                        document["nas_owner_lifetime_strategy"],
                        admission.NAS_OWNER_LIFETIME_STRATEGY,
                    )
                    self.assertEqual(
                        document["ims_wds_second_start_strategy"],
                        ims_wds_second_start_strategy,
                    )
                    self.assertEqual(document["host_reduction"], admission.HOST_REDUCTION)
                    self.assertEqual(
                        document["host_reduction"][
                            "bootstrap_nas_primary_projection"
                        ],
                        "first-required-substep-qmi-error-class-detail-closed-v8",
                    )
                    self.assertEqual(
                        document["host_reduction"][
                            "acm_capture_completion_projection"
                        ],
                        "returned-transport-after-acm-closed-v9",
                    )
                    self.assertEqual(
                        document["host_reduction"][
                            "cellular_done_invalid_projection"
                        ],
                        "producer-marker-joined-closed-first-gate-pre-entry-"
                        "blocker-ims-link-liveness-nas-owner-lifetime-"
                        "ims-wds-second-start-no-raw-v5",
                    )
                    self.assertEqual(
                        document["host_reduction"][
                            "ims_link_liveness_projection"
                        ],
                        "producer-c0-plus110-slot4-single-rs-no-raw-closed-v1",
                    )
                    self.assertEqual(
                        document["host_reduction"][
                            "nas_auto_register_order_projection"
                        ],
                        "closed-checkpoint-subordinate-error-code-no-raw-v1",
                    )
                    self.assertEqual(
                        document["host_reduction"][
                            "stage0_payload_completion_projection"
                        ],
                        "pid1-exit-snapshot-control-done-consecutive-ticks-"
                        "through10-eof-no-raw-v1",
                    )
                    self.assertEqual(
                        document["host_reduction"][
                            "nas_owner_lifetime_projection"
                        ],
                        admission.NAS_OWNER_LIFETIME_PROJECTION,
                    )
                    self.assertEqual(
                        document["host_reduction"][
                            "ims_wds_second_start_projection"
                        ],
                        admission.IMS_WDS_SECOND_START_PROJECTION,
                    )
                    self.assertEqual(
                        document["host_reduction"][
                            "ims_wds_second_start_order_projection"
                        ],
                        admission.IMS_WDS_SECOND_START_ORDER_PROJECTION,
                    )
                    self.assertEqual(
                        document["host_reduction"][
                            "post_qmi_wlan0_optional_stat_projection"
                        ],
                        admission.POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
                    )
                    self.assertEqual(
                        document["host_reduction"][
                            "nas_auto_register_continuity_order_projection"
                        ],
                        admission.NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION,
                    )
                    self.assertEqual(
                        document["host_reduction"][
                            "nas_auto_register_voice_gate_state_projection"
                        ],
                        admission.NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION,
                    )
                    self.assertEqual(
                        document["host_reduction"][
                            "post_qmi_cellular_failed_wait_tail_projection"
                        ],
                        admission.POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION,
                    )
                    self.assertEqual(
                        document["host_reduction"][
                            "wms_transport_registration_projection"
                        ],
                        admission.WMS_TRANSPORT_REGISTRATION_PROJECTION,
                    )
                    self.assertIs(
                        type(document["host_reduction"][
                            "cellular_done_invalid_projection"
                        ]),
                        str,
                    )
                    self.assertEqual(
                        document["host_reduction"]["producer_total_wire_delta"],
                        "one-wms-transport-registration-query-request-response-v1",
                    )
                    self.assertEqual(set(document["files"]), set(admission.ROLES))
                    for key, value in expected_arm.items():
                        self.assertEqual(document["safety"][key], value)
                    arguments.expected_sha256 = hashlib.sha256(raw).hexdigest()
                    admission.verify(arguments)

                    Path(arguments.reducer).write_bytes(b"changed\n")
                    with self.assertRaises(admission.AdmissionError):
                        admission.verify(arguments)

    def test_second_start_axis_and_common_schedule_are_exact_and_typed(self) -> None:
        close = admission._safety_values(
            admission.IMS_WDS_SECOND_START_RESERVE_STRATEGY
        )
        historical_send = {
            **admission.COMMON_SAFETY,
            **admission.NAS_TAIL_SAFETY,
            **admission.IMS_LINK_LIVENESS_SAFETY,
            **admission.NAS_OWNER_LIFETIME_SAFETY,
            **admission.IMS_WDS_SECOND_START_STRATEGIES[
                admission.IMS_WDS_SECOND_START_SEND_STRATEGY
            ],
        }
        differing = {
            key for key in close if close[key] != historical_send[key]
        }
        self.assertEqual(
            differing,
            {
                "ims_wds_second_start_reserve_strategy",
                "ims_wds_second_start_send_strategy",
                "ims_wds_second_start_transactions_reserved",
                "ims_wds_second_start_requests_sent",
                "ims_wds_second_start_response_successes",
                "ims_wds_second_start_accepted",
            },
        )
        self.assertEqual(
            {
                key: close[key]
                for key in admission.IMS_WDS_SECOND_START_STRATEGY_KEYS
            },
            admission.IMS_WDS_SECOND_START_STRATEGIES[
                admission.IMS_WDS_SECOND_START_RESERVE_STRATEGY
            ],
        )
        self.assertEqual(
            {
                key: historical_send[key]
                for key in admission.IMS_WDS_SECOND_START_STRATEGY_KEYS
            },
            admission.IMS_WDS_SECOND_START_STRATEGIES[
                admission.IMS_WDS_SECOND_START_SEND_STRATEGY
            ],
        )
        for values in (close, historical_send):
            self.assertEqual(values["nas_total_requests_sent"], 5)
            self.assertEqual(values["nas_total_responses"], 5)
            self.assertEqual(values["nas_tail_transactions_reserved"], 25)
            self.assertEqual(values["nas_tail_requests"], 0)
            self.assertEqual(values["nas_tail_responses"], 0)
            self.assertEqual(values["ims_link_liveness_packets_reserved"], 1)
            self.assertEqual(values["ims_link_liveness_packets_sent"], 0)
            self.assertEqual(values["ims_link_liveness_send_successes"], 0)
            self.assertNotIn("cellular_done_invalid_projection", values)
        self.assertEqual(
            admission.HOST_REDUCTION["cellular_done_invalid_projection"],
            "producer-marker-joined-closed-first-gate-pre-entry-blocker-"
            "ims-link-liveness-nas-owner-lifetime-ims-wds-second-start-"
            "no-raw-v5",
        )
        self.assertIs(
            type(admission.HOST_REDUCTION["cellular_done_invalid_projection"]),
            str,
        )
        self.assertEqual(
            admission.HOST_REDUCTION["nas_auto_register_order_projection"],
            admission.NAS_AUTO_REGISTER_ORDER_PROJECTION,
        )
        self.assertEqual(
            admission.NAS_AUTO_REGISTER_ORDER_PROJECTION,
            "closed-checkpoint-subordinate-error-code-no-raw-v1",
        )
        self.assertEqual(
            admission.HOST_REDUCTION[
                "stage0_payload_completion_projection"
            ],
            admission.STAGE0_PAYLOAD_COMPLETION_PROJECTION,
        )
        self.assertEqual(
            admission.STAGE0_PAYLOAD_COMPLETION_PROJECTION,
            "pid1-exit-snapshot-control-done-consecutive-ticks-through10-"
            "eof-no-raw-v1",
        )
        self.assertEqual(
            admission.HOST_REDUCTION["nas_owner_lifetime_projection"],
            admission.NAS_OWNER_LIFETIME_PROJECTION,
        )
        self.assertEqual(
            admission.HOST_REDUCTION["ims_wds_second_start_projection"],
            admission.IMS_WDS_SECOND_START_PROJECTION,
        )
        self.assertEqual(
            admission.HOST_REDUCTION[
                "ims_wds_second_start_order_projection"
            ],
            admission.IMS_WDS_SECOND_START_ORDER_PROJECTION,
        )
        self.assertEqual(
            admission.IMS_WDS_SECOND_START_ORDER_PROJECTION,
            "closed-checkpoint-subordinate-error-code-no-raw-v1",
        )
        self.assertEqual(
            admission.HOST_REDUCTION[
                "post_qmi_wlan0_optional_stat_projection"
            ],
            admission.POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
        )
        self.assertEqual(
            admission.POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION,
            "fixed-label-path-optional-missing-marker-or-stat-success-values-"
            "validated-dropped-no-raw-v1",
        )
        causal_facts = {
            "pdc_target_selector_contract":
                "compile-time-minus1-call-admission-blocked-v1",
            "nas_tail_common_role":
                "fixed-reserve-no-send-supporting-schedule-v1",
            "nas_tail_projection":
                "fixed-reserve-transaction-6-through-30-no-send-v1",
            "nas_tail_fixed_transaction_6_reserved": 1,
            "nas_tail_fixed_transactions_7_30_reserved": 24,
            "nas_tail_reserved_transaction_count": 25,
            "nas_tail_fixed_request_wire_delta": 0,
            "nas_tail_fixed_response_wire_delta": 0,
            "nas_tail_cursor_delta": 0,
            "nas_tail_schedule_delta": 0,
            "nas_tail_receive_pump_delta": 0,
            "nas_tail_final_qmi_wire_delta": 0,
            "nas_tail_raw_retention": "none",
            "nas_owner_lifetime_second_start_role":
                "fixed-close-at-cutoff-after-second-start-treatment-v1",
            "nas_owner_lifetime_action_offset_ms": 63000,
            "nas_owner_lifetime_action_deadline_ms": 100,
            "nas_owner_lifetime_entry_wds_drains": 1,
            "nas_owner_lifetime_entry_wds_required_clean": 1,
            "nas_owner_lifetime_explicit_nas_request_delta": 0,
            "nas_owner_lifetime_explicit_nas_response_delta": 0,
            "nas_owner_lifetime_nas_receive_pump_delta": 0,
            "nas_owner_lifetime_nas_transaction_delta": 0,
            "nas_owner_lifetime_ims_link_liveness_packet_delta": 0,
            "nas_owner_lifetime_final_observer_role":
                "fixed-common-primary-endpoint-observer-v1",
            "nas_owner_lifetime_readiness_role":
                "post-primary-conditional-after-common-owner-release-v1",
            "nas_owner_lifetime_total_close_call_delta": 0,
            "nas_owner_lifetime_close_boundary_delta": 0,
            "nas_owner_lifetime_status_contract":
                "complete0-infrastructure-invalid1-pretreatment-semantic-"
                "loss2-not-attempted3-v1",
            "nas_owner_lifetime_status_field_position":
                "after-ims-link-liveness-status-v1",
            "nas_owner_lifetime_second_start_queue_role":
                "fixed-unread-unpumped-private-until-common-cutoff-v1",
            "nas_owner_lifetime_raw_retention": "none",
            "ims_link_liveness_causal_target":
                "fixed-reserve-no-send-supporting-second-start-schedule-v1",
            "ims_link_liveness_treatment":
                "packet-reservation-no-send-common-v1",
            "ims_link_liveness_packet_contract":
                "icmpv6-type133-code0-reserved0-no-options-kernel-checksum-v1",
            "ims_link_liveness_transport_contract":
                "raw-icmpv6-rmnet-data1-link-local-scoped-ff02-hoplimit255-v1",
            "ims_link_liveness_prior_rs_contract":
                "ordinary-kernel-link-up-rs-common-not-first-traffic-v1",
            "ims_link_liveness_source_contract":
                "one-usable-nontentative-link-local-transient-no-retention-v1",
            "ims_link_liveness_socket_contract":
                "common-raw-icmpv6-preparation-no-send-v1",
            "ims_link_liveness_checksum_contract":
                "built-kernel-icmpv6-pseudoheader-offset2-v1",
            "ims_link_liveness_route_contract":
                "scoped-ff02-no-route-mutation-v1",
            "ims_link_liveness_response_contract":
                "no-application-receive-no-ra-credit-v1",
            "ims_link_liveness_first_connected_age_ms": 110000,
            "ims_link_liveness_action_origin_offset_min_ms": 37000,
            "ims_link_liveness_action_origin_offset_max_ms": 44900,
            "ims_link_liveness_action_deadline_ms": 100,
            "ims_link_liveness_nas_slot": 4,
            "ims_link_liveness_terminal": 1,
            "ims_link_liveness_deadline_met": 1,
            "ims_link_liveness_entry_wds_drains": 1,
            "ims_link_liveness_packet_submission_delta": 0,
            "ims_link_liveness_qmi_wire_delta": 0,
            "ims_link_liveness_nas_wire_delta": 0,
            "ims_link_liveness_schedule_delta": 0,
            "ims_link_liveness_nas_receive_pump_delta": 0,
            "ims_link_liveness_second_start_role":
                "fixed-common-before-second-start-treatment-v1",
            "ims_link_liveness_final_observer_role":
                "fixed-common-primary-endpoint-observer-after-second-start-v1",
            "ims_link_liveness_entry_wds_drain_delta": 0,
            "ims_link_liveness_application_receive_delta": 0,
            "ims_link_liveness_raw_retention": "none",
            "ims_wds_second_start_causal_target":
                "strict-persistent-ims-wds-disconnect-after-action-terminal-"
                "through-fixed-final-continuity-v1",
            "ims_wds_second_start_treatment":
                "accepted-second-same-owner-ims-wds-start-once-v1",
            "ims_wds_second_start_action_offset_ms": 46000,
            "ims_wds_second_start_send_deadline_ms": 100,
            "ims_wds_second_start_response_window_ms": 900,
            "ims_wds_second_start_action_deadline_ms": 1000,
            "ims_wds_second_start_nas_slot": 5,
            "ims_wds_second_start_entry_wds_drains": 1,
            "ims_wds_second_start_exit_wds_drains": 1,
            "ims_wds_second_start_wds_drains": 2,
            "ims_wds_second_start_drains_required_clean": 1,
            "ims_wds_second_start_mux_id": 2,
            "ims_wds_second_start_subscription_id": 2,
            "ims_wds_second_start_ip_family": 6,
            "ims_wds_second_start_message_id": "0x0020",
            "ims_wds_second_start_transaction": 8,
            "ims_wds_second_start_next_transaction": 9,
            "ims_wds_second_start_request_tlv_order":
                "0x19-family6-0x31-profile3gpp1-0x32-profile3gpp2-ff-"
                "0x35-call-type1-v1",
            "ims_wds_second_start_accepted_response_contract":
                "qmi-result0-exact-sole-nonzero-handle-value-discarded-v1",
            "ims_wds_second_start_no_effect_contract":
                "invalid-not-accepted-v1",
            "ims_wds_second_start_transition_contract":
                "clean-pre-window-post-wds-no-continuity-transition-v1",
            "ims_wds_second_start_owner_delta": 0,
            "ims_wds_second_start_new_client_delta": 0,
            "ims_wds_second_start_stop_request_delta": 0,
            "ims_wds_second_start_link_configuration_delta": 0,
            "ims_wds_second_start_nas_request_delta": 0,
            "ims_wds_second_start_imsa_request_delta": 0,
            "ims_wds_second_start_router_solicitation_delta": 0,
            "ims_wds_second_start_explicit_request_delta": 1,
            "ims_wds_second_start_explicit_response_delta": 1,
            "ims_wds_second_start_reservation_delta": -1,
            "ims_wds_second_start_transaction_delta": 0,
            "ims_wds_second_start_status_contract":
                "complete0-infrastructure-invalid1-semantic-continuity-"
                "loss-invalid2-not-attempted3-v1",
            "ims_wds_second_start_status_field_position":
                "after-nas-owner-lifetime-status-v1",
            "ims_wds_second_start_raw_retention": "none",
        }
        for values in (close, historical_send):
            for key, value in causal_facts.items():
                with self.subTest(causal_fact=key):
                    self.assertEqual(values[key], value)
                    self.assertIs(type(values[key]), type(value))
            self.assertEqual(values["nas_action_requests_sent"], 0)
            self.assertEqual(values["nas_action_response_successes"], 0)
            self.assertEqual(values["nas_action_transactions_reserved"], 1)
            self.assertEqual(values["nas_tail_reserved_groups"], 6)
            for stale_key in (
                "nas_tail_pair_request_wire_delta",
                "nas_tail_pair_response_wire_delta",
                "nas_owner_lifetime_final_observer_delta",
                "nas_owner_lifetime_readiness_delta",
                "ims_link_liveness_owner_lifetime_delta",
                "ims_link_liveness_final_observer_delta",
            ):
                self.assertNotIn(stale_key, values)
        marker_facts = {
            "nas_action_terminal_failure_projection":
                "closed-first-gate-pre-entry-blocker-ims-link-liveness-"
                "nas-owner-lifetime-ims-wds-second-start-no-raw-v5",
            "nas_action_terminal_failure_causal_behavior_delta": 0,
            "nas_action_terminal_failure_report_line_delta": 1,
            "nas_action_terminal_failure_success_report_line_delta": 0,
            "nas_action_terminal_failure_qmi_wire_delta": 0,
            "nas_action_terminal_failure_marker_family":
                "nas-auto-register-cellular-done-invalid-v1",
            "nas_action_terminal_failure_field_order":
                "cellular-done-invalid-21-field-order-v5",
            "nas_action_terminal_failure_field_count": 21,
            "nas_action_terminal_failure_emission_cardinality":
                "exactly-one-on-projected-failure-otherwise-zero",
            "pre_window_entry_blocker_projection":
                "first-blocking-prefix-closed-enum-v1",
            "pre_window_entry_blocker_field": "pre_window_entry_blocker",
            "pre_window_entry_blocker_field_position": "after-failed-gate-v1",
            "pre_window_entry_blocker_values":
                "not-reached|ims-wds-prefix|dfs-policy-prefix|post-dfs-settings|none",
            "pre_window_entry_blocker_priority":
                "ims-wds-prefix-then-dfs-policy-prefix-then-post-dfs-settings-v1",
            "pre_window_entry_blocker_report_field_delta": 1,
            "pre_window_entry_blocker_qmi_wire_delta": 0,
            "pre_window_entry_blocker_schedule_delta": 0,
            "pre_window_entry_blocker_owner_lifetime_delta": 0,
            "pre_window_entry_blocker_raw_retention": "none",
        }
        for values in (close, historical_send):
            for key, value in marker_facts.items():
                with self.subTest(marker_fact=key):
                    self.assertEqual(values[key], value)
                    self.assertIs(type(values[key]), type(value))
        self.assertNotIn("qmi_tx_wire_delta_from_v18", close)
        self.assertNotIn("nas_tail_causal_target", close)
        self.assertNotIn("nas_tail_poll_legacy_registration_one", close)
        self.assertNotIn("nas_tail_query_count", close)
        self.assertEqual(
            close["imsa_pre_window_strategy"], "quiet-imsa-rx-60x1s"
        )
        self.assertEqual(
            close["continuity_primary_endpoint"],
            "persistent-strict-disconnected-after-second-start-terminal-"
            "through-final-v1",
        )
        self.assertEqual(close["nas_action_slots"], 7)
        self.assertEqual(close["nas_action_slot_ms"], 9000)
        self.assertEqual(close["nas_action_request_window_ms"], 900)
        self.assertEqual(close["nas_action_rx_cutoff_ms"], 1000)
        self.assertEqual(close["nas_action_tail_cutoff_ms"], 63000)
        self.assertEqual(close["nas_action_total_continuity_horizon_ms"], 111000)
        self.assertEqual(close["nas_action_initial_transaction"], 1)
        self.assertEqual(close["nas_action_axis_transaction"], 6)
        self.assertEqual(close["nas_tail_initial_transaction"], 7)
        self.assertEqual(close["nas_tail_final_transaction"], 30)
        self.assertEqual(close["nas_action_final_transaction"], 31)
        self.assertNotIn("nas_tail_serving_requests", close)
        self.assertNotIn("nas_tail_aux_requests", close)
        self.assertNotIn("nas_action_continue_after_registration_one", close)
        self.assertEqual(close["nas_tail_reserved_tuple_count"], 24)
        self.assertEqual(close["post_outcome_readiness_slots"], 2)
        self.assertEqual(close["ims_final_observation_survival_imsa_status"], 4)
        self.assertEqual(
            close["ims_final_observation_survival_final_window_status"], 0
        )
        self.assertEqual(
            close["ims_final_observation_target_disconnected_imsa_status"], 5
        )
        self.assertEqual(
            close[
                "ims_final_observation_target_disconnected_final_window_status"
            ],
            2,
        )
        self.assertEqual(close["ims_final_observation_non_target_imsa_status"], 6)
        self.assertEqual(
            close["ims_final_observation_non_target_final_window_status"], 2
        )
        self.assertNotIn("ims_final_observation_expected_imsa_status", close)
        self.assertNotIn("ims_final_observation_expected_status", close)
        self.assertEqual(close["post_outcome_readiness_initial_imsa_transaction"], 3)
        self.assertEqual(close["post_outcome_readiness_final_imsa_transaction"], 5)
        self.assertEqual(close["payload_done_public_physical_lines"], 81)
        self.assertIs(type(close["payload_done_public_physical_lines"]), int)
        self.assertEqual(close["payload_done_private_v18_physical_lines"], 80)
        self.assertIs(
            type(close["payload_done_private_v18_physical_lines"]), int
        )
        self.assertEqual(
            close["payload_done_normalization"],
            "public-v19-to-private-v18-v1",
        )
        self.assertIs(type(close["payload_done_normalization"]), str)
        for values in (close, historical_send):
            for key, value in values.items():
                with self.subTest(key=key):
                    self.assertIn(type(value), (int, str))
                    self.assertNotIsInstance(value, bool)

        with self.assertRaises(admission.AdmissionError):
            admission._safety_values("reserve-nas-tail-24")
        with self.assertRaises(admission.AdmissionError):
            admission._safety_values("poll-nas-tail-24")
        with self.assertRaises(admission.AdmissionError):
            admission._safety_values("reserve-late-ims-rs-once")
        with self.assertRaises(admission.AdmissionError):
            admission._safety_values("close-nas-owner-at-cutoff")
        with self.assertRaises(admission.AdmissionError):
            admission._safety_values(
                admission.IMS_WDS_SECOND_START_SEND_STRATEGY
            )
        with self.assertRaises(admission.AdmissionError):
            admission._identity_safety_values(
                admission.IMS_WDS_SECOND_START_SEND_STRATEGY
            )

    def test_v35_host_only_projections_are_exact_and_typed(self) -> None:
        expected: dict[str, object] = {
            "acm_capture_completion_projection":
                "returned-transport-after-acm-closed-v9",
            "acm_capture_completion_transport_contract":
                "pinned-fastboot-or-full-exact-stock-after-acm-v1",
            "acm_capture_completion_requires_acm_observed": 1,
            "acm_capture_completion_descriptor_contract":
                "full-stage0-descriptor-single-tty-v1",
            "acm_capture_completion_eof_policy":
                "reader-0-or1-reenumerate-124-child-done-v1",
            "acm_capture_completion_default_deadline_seconds": 600,
            "acm_capture_completion_deadline_range_seconds": "240-600",
            "acm_capture_completion_modem_qmi_wire_delta": 0,
            "acm_capture_completion_treatment_schedule_delta": 0,
            "acm_capture_completion_raw_retention": "none",
            "stage0_payload_completion_projection":
                "pid1-exit-snapshot-control-done-consecutive-ticks-"
                "through10-eof-no-raw-v1",
            "nas_owner_lifetime_projection":
                "producer-a0-plus63000-clean-wds-close-vs-retain-through-"
                "continuity-no-raw-closed-v1",
            "ims_wds_second_start_projection":
                "same-owner-tx8-reserve-vs-accepted-start-a0-plus46000-"
                "two-drains-no-raw-closed-v1",
            "ims_wds_second_start_order_projection":
                "closed-checkpoint-subordinate-error-code-no-raw-v1",
            "post_qmi_wlan0_optional_stat_projection":
                "fixed-label-path-optional-missing-marker-or-stat-success-"
                "values-validated-dropped-no-raw-v1",
            "nas_auto_register_continuity_order_projection":
                "closed-checkpoint-subordinate-error-code-no-raw-v1",
            "nas_auto_register_voice_gate_state_projection":
                "closed-checkpoint-subordinate-error-code-source-ordered-"
                "first-failed-check-no-raw-v1",
            "post_qmi_cellular_failed_wait_tail_projection":
                "fixed-status1-buffered-wait-command-failed-line79-"
                "payload-done-failures1-stage0-exit-status1-values-"
                "validated-dropped-no-raw-v1",
            "producer_explicit_qmi_request_delta": 1,
            "producer_explicit_qmi_response_delta": 1,
            "producer_application_packet_delta": 0,
            "producer_owner_close_boundary_delta": 0,
            "wms_transport_registration_projection":
                "exact-service5-message004a-empty-request-success-after-"
                "post-dfs-link-before-imsa-pre-registration-value-dropped-"
                "no-raw-v1",
            "producer_total_wire_delta":
                "one-wms-transport-registration-query-request-response-v1",
        }
        self.assertEqual(
            {
                key: admission.HOST_REDUCTION[key]
                for key in expected
            },
            expected,
        )
        for key, value in expected.items():
            with self.subTest(key=key):
                self.assertIs(type(admission.HOST_REDUCTION[key]), type(value))
                self.assertNotIn(key, admission.COMMON_SAFETY)

        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            admission.create(arguments)
            path = Path(arguments.output)
            original = path.read_bytes()
            for key, value in expected.items():
                replacements = [
                    (
                        "wrong-value",
                        value + 1 if type(value) is int else value + "-changed",
                    ),
                    (
                        "wrong-type",
                        str(value) if type(value) is int else 0,
                    ),
                ]
                if type(value) is int:
                    replacements.append(("bool-type", bool(value)))
                for label, replacement in replacements:
                    with self.subTest(key=key, mutation=label):
                        changed = json.loads(original)
                        changed["host_reduction"][key] = replacement
                        path.write_bytes(admission._canonical(changed))
                        arguments.expected_sha256 = hashlib.sha256(
                            path.read_bytes()
                        ).hexdigest()
                        with self.assertRaises(admission.AdmissionError):
                            admission.verify(arguments)
                with self.subTest(key=key, mutation="missing"):
                    changed = json.loads(original)
                    del changed["host_reduction"][key]
                    path.write_bytes(admission._canonical(changed))
                    arguments.expected_sha256 = hashlib.sha256(
                        path.read_bytes()
                    ).hexdigest()
                    with self.assertRaises(admission.AdmissionError):
                        admission.verify(arguments)

            for key, value in admission.HOST_REDUCTION.items():
                if type(value) is not int or key in expected:
                    continue
                with self.subTest(key=key, mutation="bool-type"):
                    changed = json.loads(original)
                    changed["host_reduction"][key] = bool(value)
                    path.write_bytes(admission._canonical(changed))
                    arguments.expected_sha256 = hashlib.sha256(
                        path.read_bytes()
                    ).hexdigest()
                    with self.assertRaises(admission.AdmissionError):
                        admission.verify(arguments)
                with self.subTest(key=key, mutation="missing"):
                    changed = json.loads(original)
                    del changed["host_reduction"][key]
                    path.write_bytes(admission._canonical(changed))
                    arguments.expected_sha256 = hashlib.sha256(
                        path.read_bytes()
                    ).hexdigest()
                    with self.assertRaises(admission.AdmissionError):
                        admission.verify(arguments)

    def test_v37_fresh_identity_and_host_projection_split_are_exact(
        self,
    ) -> None:
        strategy = admission.IMS_WDS_SECOND_START_RESERVE_STRATEGY
        admitted = admission._safety_values(strategy)
        identity = admission._identity_safety_values(strategy)
        receipt_keys = {
            "runner_launch_receipt_schema",
            "runner_failure_receipt_schema",
            "runner_result_receipt_schema",
        }
        self.assertEqual(set(admitted), set(identity))
        self.assertEqual(admitted, identity)
        self.assertEqual(
            {key: admitted[key] for key in receipt_keys},
            {
                "runner_launch_receipt_schema":
                    "nclear-rung17b-ims-diagnostic-launch-v16",
                "runner_failure_receipt_schema":
                    "nclear-rung17b-ims-diagnostic-failure-v16",
                "runner_result_receipt_schema":
                    "nclear-rung17b-ims-diagnostic-result-v19",
            },
        )
        self.assertEqual(
            {key: identity[key] for key in receipt_keys},
            {key: admitted[key] for key in receipt_keys},
        )
        product_keys = {
            "ims_wds_second_start_rejection_class_projection",
            "ims_wds_second_start_rejection_class_field_position",
            "ims_wds_second_start_rejection_class_raw_retention",
        }
        self.assertTrue(product_keys <= admission.IDENTITY_KEYS)
        self.assertTrue(product_keys <= admitted.keys())
        self.assertTrue(product_keys <= identity.keys())
        self.assertTrue(product_keys.isdisjoint(admission.V30_IDENTITY_COMMON_SAFETY))
        self.assertEqual(
            {
                key: admitted[key]
                for key in admission.WMS_TRANSPORT_QUERY_SAFETY
            },
            admission.WMS_TRANSPORT_QUERY_SAFETY,
        )
        self.assertTrue(
            set(admission.WMS_TRANSPORT_QUERY_SAFETY)
            <= admission.IDENTITY_KEYS
        )
        self.assertTrue(
            set(admission.WMS_TRANSPORT_QUERY_SAFETY).isdisjoint(
                admission.V36_IDENTITY_COMMON_SAFETY
            )
        )
        self.assertEqual(admitted["runner_success_summary_field_count"], 133)
        self.assertEqual(
            admission.V36_IDENTITY_COMMON_SAFETY[
                "runner_success_summary_field_count"
            ],
            132,
        )
        self.assertEqual(
            admission.HOST_REDUCTION[
                "ims_wds_second_start_rejection_class_projection"
            ],
            admitted["ims_wds_second_start_rejection_class_projection"],
        )
        self.assertEqual(
            admitted["ims_wds_second_start_rejection_class_projection"],
            "result1-error26-no-effect-result1-other-nonzero-error-"
            "noncanonical-rejected-pair-values-validated-dropped-no-raw-v1",
        )
        self.assertEqual(
            admitted["ims_wds_second_start_rejection_class_field_position"],
            "after-failed-check-universal-v1",
        )
        self.assertEqual(
            admitted["ims_wds_second_start_rejection_class_raw_retention"],
            "none",
        )
        self.assertNotIn(
            "ims_wds_second_start_rejection_class_field_position",
            admission.HOST_REDUCTION,
        )
        self.assertNotIn(
            "ims_wds_second_start_rejection_class_raw_retention",
            admission.HOST_REDUCTION,
        )
        self.assertNotIn(
            "ims_wds_second_start_order_projection",
            admission.IDENTITY_KEYS,
        )
        self.assertNotIn(
            "post_qmi_wlan0_optional_stat_projection",
            admission.IDENTITY_KEYS,
        )
        self.assertNotIn(
            "nas_auto_register_continuity_order_projection",
            admission.IDENTITY_KEYS,
        )
        self.assertNotIn(
            "nas_auto_register_voice_gate_state_projection",
            admission.IDENTITY_KEYS,
        )
        self.assertNotIn(
            "post_qmi_cellular_failed_wait_tail_projection",
            admission.IDENTITY_KEYS,
        )
        self.assertIn(
            "nas_auto_register_voice_gate_state_projection",
            admission.HOST_REDUCTION,
        )
        self.assertIn(
            "post_qmi_cellular_failed_wait_tail_projection",
            admission.HOST_REDUCTION,
        )
        self.assertEqual(
            admission.HOST_REDUCTION[
                "wms_transport_registration_projection"
            ],
            admission.WMS_TRANSPORT_REGISTRATION_PROJECTION,
        )
        self.assertNotIn(
            "wms_transport_registration_projection",
            admission.IDENTITY_KEYS,
        )
        self.assertEqual(admission.VERIFIER_OUTPUT_LINE_COUNT, 18)
        self.assertEqual(
            admission.VERIFIER_OUTPUT_FILE_ROLES,
            ("boot_image", "build_identity", "reducer", "runner"),
        )
        self.assertEqual(
            admission.VERIFIER_OUTPUT_HOST_REDUCTION_KEYS[-1],
            "wms_transport_registration_projection",
        )
        self.assertEqual(
            len(set(admission.VERIFIER_OUTPUT_HOST_REDUCTION_KEYS)),
            14,
        )

    def test_every_safety_token_and_type_is_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            admission.create(arguments)
            path = Path(arguments.output)
            original = path.read_bytes()
            expected = admission._safety_values(
                arguments.ims_wds_second_start_strategy
            )
            for key, value in expected.items():
                replacements = [
                    (
                        "wrong-value",
                        value + 1 if type(value) is int else value + "-changed",
                    ),
                    (
                        "wrong-type",
                        str(value) if type(value) is int else 0,
                    ),
                ]
                if type(value) is int:
                    replacements.append(("bool-type", bool(value)))
                for label, replacement in replacements:
                    with self.subTest(key=key, mutation=label):
                        changed = json.loads(original)
                        changed["safety"][key] = replacement
                        path.write_bytes(admission._canonical(changed))
                        arguments.expected_sha256 = hashlib.sha256(
                            path.read_bytes()
                        ).hexdigest()
                        with self.assertRaises(admission.AdmissionError):
                            admission.verify(arguments)
                with self.subTest(key=key, mutation="missing"):
                    changed = json.loads(original)
                    del changed["safety"][key]
                    path.write_bytes(admission._canonical(changed))
                    arguments.expected_sha256 = hashlib.sha256(
                        path.read_bytes()
                    ).hexdigest()
                    with self.assertRaises(admission.AdmissionError):
                        admission.verify(arguments)

    def test_strategy_mismatch_and_old_or_mixed_schemas_fail(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            admission.create(arguments)
            path = Path(arguments.output)
            original = path.read_bytes()
            arguments.expected_sha256 = hashlib.sha256(original).hexdigest()
            arguments.ims_wds_second_start_strategy = (
                "send-second-same-owner-ims-wds-start-once"
            )
            with self.assertRaises(admission.AdmissionError):
                admission.verify(arguments)
            arguments.ims_wds_second_start_strategy = (
                "reserve-second-same-owner-ims-wds-start"
            )

            mutations = []
            for schema in (
                "nclear-rung17b-ims-diagnostic-admission-v36",
                "nclear-rung17b-ims-diagnostic-admission-v35",
                "nclear-rung17b-ims-diagnostic-admission-v34",
                "nclear-rung17b-ims-diagnostic-admission-v33",
                "nclear-rung17b-ims-diagnostic-admission-v32",
                "nclear-rung17b-ims-diagnostic-admission-v31",
                "nclear-rung17b-ims-diagnostic-admission-v30",
                "nclear-rung17b-ims-diagnostic-admission-v29",
                "nclear-rung17b-ims-diagnostic-admission-v28",
                "nclear-rung17b-ims-diagnostic-admission-v27",
                "nclear-rung17b-ims-diagnostic-admission-v26",
                "nclear-rung17b-ims-diagnostic-admission-v25",
                "nclear-rung17b-ims-diagnostic-admission-v24",
                "nclear-rung17b-ims-diagnostic-admission-v23",
                "nclear-rung17b-ims-diagnostic-admission-v22",
                "nclear-rung17b-ims-diagnostic-admission-v21",
                "nclear-rung17b-ims-diagnostic-admission-v20",
                "nclear-rung17b-ims-diagnostic-admission-v19",
                "nclear-rung17b-ims-diagnostic-admission-v18",
                "nclear-rung17b-ims-diagnostic-admission-v17",
                "nclear-rung17b-ims-diagnostic-admission-v16",
            ):
                mutations.append(
                    (schema, lambda document, value=schema: document.__setitem__(
                        "schema", value
                    ))
                )
            mutations.extend(
                (
                    (
                        "v36-experiment",
                        lambda document: document.__setitem__(
                            "experiment",
                            "ims-owner-quiet-pre-nas-reserve-tail-reserve-"
                            "late-ims-rs-110s-close-nas-owner-at-cutoff-"
                            "second-same-owner-ims-wds-start-quiet-final-"
                            "read-only",
                        ),
                    ),
                    (
                        "old-pre-key",
                        lambda document: document.__setitem__(
                            "pre_strategy", "quiet-imsa-rx-60x1s"
                        ),
                    ),
                    (
                        "renamed-second-start-strategy",
                        lambda document: document.__setitem__(
                            "strategy",
                            document.pop("ims_wds_second_start_strategy"),
                        ),
                    ),
                    (
                        "stale-selectable-liveness",
                        lambda document: document.__setitem__(
                            "ims_link_liveness_strategy",
                            "send-late-ims-rs-once",
                        ),
                    ),
                    (
                        "stale-selectable-owner-strategy",
                        lambda document: document.__setitem__(
                            "nas_owner_lifetime_strategy",
                            "retain-nas-owner-through-continuity",
                        ),
                    ),
                    (
                        "stale-selectable-nas-tail",
                        lambda document: document.__setitem__(
                            "nas_tail_strategy", "poll-nas-tail-24"
                        ),
                    ),
                    (
                        "extra-host-field",
                        lambda document: document["host_reduction"].__setitem__(
                            "unexpected", 0
                        ),
                    ),
                    (
                        "missing-cellular-done-invalid-projection",
                        lambda document: document["host_reduction"].pop(
                            "cellular_done_invalid_projection"
                        ),
                    ),
                    (
                        "missing-liveness-projection",
                        lambda document: document["host_reduction"].pop(
                            "ims_link_liveness_projection"
                        ),
                    ),
                    (
                        "missing-nas-order-projection",
                        lambda document: document["host_reduction"].pop(
                            "nas_auto_register_order_projection"
                        ),
                    ),
                    (
                        "old-code-only-nas-order-projection",
                        lambda document: document["host_reduction"].__setitem__(
                            "nas_auto_register_order_projection",
                            "code-only-no-raw-v0",
                        ),
                    ),
                    (
                        "missing-stage0-payload-completion-projection",
                        lambda document: document["host_reduction"].pop(
                            "stage0_payload_completion_projection"
                        ),
                    ),
                    (
                        "missing-owner-lifetime-projection",
                        lambda document: document["host_reduction"].pop(
                            "nas_owner_lifetime_projection"
                        ),
                    ),
                    (
                        "old-owner-lifetime-projection",
                        lambda document: document["host_reduction"].__setitem__(
                            "nas_owner_lifetime_projection",
                            "code-only-no-raw-v0",
                        ),
                    ),
                    (
                        "missing-second-start-projection",
                        lambda document: document["host_reduction"].pop(
                            "ims_wds_second_start_projection"
                        ),
                    ),
                    (
                        "old-second-start-projection",
                        lambda document: document["host_reduction"].__setitem__(
                            "ims_wds_second_start_projection",
                            "code-only-no-raw-v0",
                        ),
                    ),
                    (
                        "old-stage0-payload-completion-projection",
                        lambda document: document["host_reduction"].__setitem__(
                            "stage0_payload_completion_projection",
                            "payload-done-is-terminal-no-raw-v0",
                        ),
                    ),
                    (
                        "old-liveness-projection",
                        lambda document: document["host_reduction"].__setitem__(
                            "ims_link_liveness_projection",
                            "producer-final-origin-single-late-ipv6-rs-no-raw-closed-v1",
                        ),
                    ),
                    (
                        "v21-cellular-done-invalid-projection",
                        lambda document: document["host_reduction"].__setitem__(
                            "cellular_done_invalid_projection",
                            "closed-first-failed-gate-no-raw-v1",
                        ),
                    ),
                    (
                        "mutated-cellular-done-invalid-projection",
                        lambda document: document["host_reduction"].__setitem__(
                            "cellular_done_invalid_projection",
                            "producer-marker-joined-closed-first-gate-no-raw-v1",
                        ),
                    ),
                    (
                        "closed-v6-host-contract",
                        lambda document: document["host_reduction"].__setitem__(
                            "bootstrap_nas_primary_projection",
                            "first-required-substep-qmi-error-class-detail-closed-v6",
                        ),
                    ),
                    (
                        "closed-v5-host-contract",
                        lambda document: document["host_reduction"].__setitem__(
                            "bootstrap_nas_primary_projection",
                            "first-required-substep-qmi-error-class-detail-closed-v5",
                        ),
                    ),
                    (
                        "closed-v4-host-contract",
                        lambda document: document["host_reduction"].__setitem__(
                            "bootstrap_nas_primary_projection",
                            "first-required-substep-qmi-error-class-detail-closed-v4",
                        ),
                    ),
                    (
                        "closed-v3-host-contract",
                        lambda document: document["host_reduction"].__setitem__(
                            "bootstrap_nas_primary_projection",
                            "first-required-substep-qmi-error-class-detail-closed-v3",
                        ),
                    ),
                )
            )
            for stale_key in (
                "nas_tail_pair_request_wire_delta",
                "nas_tail_pair_response_wire_delta",
                "nas_owner_lifetime_final_observer_delta",
                "nas_owner_lifetime_readiness_delta",
                "ims_link_liveness_owner_lifetime_delta",
                "ims_link_liveness_owner_lifetime_role",
                "ims_link_liveness_final_observer_delta",
                "nas_owner_lifetime_causal_target",
                "nas_owner_lifetime_treatment",
                "nas_owner_lifetime_private_queue_contract",
            ):
                mutations.append(
                    (
                        "stale-safety-" + stale_key,
                        lambda document, key=stale_key: document[
                            "safety"
                        ].__setitem__(key, 0),
                    )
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

    def test_v37_rejects_old_experiment_and_send_arm_at_creation(self) -> None:
        old_experiment = (
            "ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-110s-"
            "close-nas-owner-at-cutoff-second-same-owner-ims-wds-start-"
            "quiet-final-read-only"
        )
        self.assertEqual(tuple(admission.EXPERIMENTS), (admission.EXPERIMENT,))
        self.assertEqual(
            admission.EXPERIMENT,
            "post-dfs-wms-transport-registration-query-quiet-pre-no-dial-"
            "read-only",
        )
        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(
                Path(temporary),
                experiment=old_experiment,
            )
            with self.assertRaises(admission.AdmissionError):
                admission.create(arguments)

        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            arguments.ims_wds_second_start_strategy = (
                admission.IMS_WDS_SECOND_START_SEND_STRATEGY
            )
            with self.assertRaises(admission.AdmissionError):
                admission.create(arguments)

    def test_v37_build_identity_wms_fields_and_summary_count_are_exact(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            identity = Path(arguments.build_identity)
            original = identity.read_text(encoding="ascii")
            expected = {
                **admission.WMS_TRANSPORT_QUERY_SAFETY,
                "runner_success_summary_field_count": 133,
            }
            for key, value in expected.items():
                line = f"{key}={value}\n"
                self.assertEqual(original.count(line), 1)
                for label, replacement in (
                    ("missing", ""),
                    ("changed", f"{key}={value}-changed\n"),
                ):
                    with self.subTest(key=key, mutation=label):
                        identity.write_text(
                            original.replace(line, replacement),
                            encoding="ascii",
                        )
                        with self.assertRaises(admission.AdmissionError):
                            admission.create(arguments)
            identity.write_text(original, encoding="ascii")
            admission.create(arguments)

    def test_noncanonical_extra_identity_and_digest_fail(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            admission.create(arguments)
            path = Path(arguments.output)
            arguments.expected_sha256 = "0" * 64
            with self.assertRaises(admission.AdmissionError):
                admission.verify(arguments)

            document = json.loads(path.read_bytes())
            document["unexpected"] = True
            path.write_text(json.dumps(document) + "\n", encoding="ascii")
            path.chmod(0o600)
            arguments.expected_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
            with self.assertRaises(admission.AdmissionError):
                admission.verify(arguments)

        with tempfile.TemporaryDirectory() as temporary:
            arguments = self.fixture(Path(temporary))
            identity = Path(arguments.build_identity)
            identity.write_text(
                identity.read_text(encoding="ascii") + "pre_strategy=legacy\n",
                encoding="ascii",
            )
            with self.assertRaises(admission.AdmissionError):
                admission.create(arguments)

    def test_manifest_and_boot_relations_remain_mandatory(self) -> None:
        mutations = (
            (
                "integration-role",
                "integration_inputs",
                "/build/expose-qmi-cellular\n",
                "/build/unrelated-qmi-binary\n",
            ),
            (
                "kernel-signing",
                "kernel_manifest",
                "system_trusted_keys_sha256=" + "1" * 64,
                "system_trusted_keys_sha256=" + "2" * 64,
            ),
            (
                "kernel-source-commit",
                "kernel_manifest",
                "kernel_source_commit=" + admission.BASE_KERNEL_COMMIT,
                "kernel_source_commit=" + "2" * 40,
            ),
            (
                "kernel-source-archive",
                "kernel_manifest",
                "kernel_source_archive_sha256=" + "1" * 64,
                "kernel_source_archive_sha256=" + "0" * 64,
            ),
            (
                "identity-base-kernel-commit",
                "build_identity",
                "base_kernel_commit=" + admission.BASE_KERNEL_COMMIT,
                "base_kernel_commit=" + "2" * 40,
            ),
            (
                "identity-binary",
                "build_identity",
                "pd_mapper_binary_sha256=" + "1" * 64,
                "pd_mapper_binary_sha256=" + "2" * 64,
            ),
        )
        for label, role, old, new in mutations:
            with self.subTest(label=label):
                with tempfile.TemporaryDirectory() as temporary:
                    arguments = self.fixture(Path(temporary))
                    path = Path(getattr(arguments, role))
                    changed = path.read_text(encoding="ascii").replace(old, new)
                    path.write_text(changed, encoding="ascii")
                    with self.assertRaises(admission.AdmissionError):
                        admission.create(arguments)

    def test_builder_uses_one_v36_contract_for_identity_and_noncredit(self) -> None:
        text = BUILDER.read_text(encoding="utf-8")
        start = text.index("emit_v36_diagnostic_contract() {")
        end = text.index("\n}", start)
        block = text[start:end]
        pairs = {}
        for line in block.splitlines():
            stripped = line.strip()
            if not stripped.startswith('echo "') or not stripped.endswith('"'):
                continue
            key, value = stripped[6:-1].split("=", 1)
            if key.startswith("wms_transport_query_"):
                continue
            self.assertNotIn(key, pairs)
            pairs[key] = value

        for key, value in admission.V36_IDENTITY_COMMON_SAFETY.items():
            with self.subTest(key=key):
                if key == "ims_wds_second_start_rejection_class_projection":
                    self.assertEqual(
                        pairs[key],
                        "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_"
                        "REJECTION_CLASS_PROJECTION",
                    )
                    self.assertIn(
                        'IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION="'
                        + str(value) + '"',
                        text,
                    )
                elif key == "runner_success_summary_field_count":
                    self.assertEqual(
                        pairs[key],
                        "$diagnostic_runner_success_summary_field_count",
                    )
                else:
                    self.assertEqual(pairs[key], str(value))
        for key, value in admission.WMS_TRANSPORT_QUERY_SAFETY.items():
            with self.subTest(v37_wms_identity=key):
                self.assertIn(f'echo "{key}={value}"', block)
        self.assertIn("diagnostic_runner_success_summary_field_count=132", text)
        self.assertIn("diagnostic_runner_success_summary_field_count=133", text)
        self.assertEqual(
            pairs["nas_tail_strategy"],
            "$RUNG17B_DIAGNOSTIC_NAS_TAIL_STRATEGY",
        )
        self.assertEqual(
            pairs["ims_link_liveness_strategy"],
            "$RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_STRATEGY",
        )
        self.assertEqual(
            pairs["nas_owner_lifetime_strategy"],
            "$RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_STRATEGY",
        )
        self.assertEqual(
            pairs["ims_wds_second_start_strategy"],
            "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY",
        )
        self.assertEqual(
            pairs["nas_action_strategy"],
            "$RUNG17B_DIAGNOSTIC_NAS_TAIL_STRATEGY",
        )
        self.assertEqual(
            pairs["nas_action_requests_sent"],
            "0",
        )
        self.assertEqual(
            pairs["nas_action_response_successes"],
            "0",
        )
        self.assertEqual(
            pairs["nas_action_transactions_reserved"],
            "1",
        )
        self.assertEqual(
            pairs["nas_tail_transactions_reserved"], "25"
        )
        self.assertEqual(pairs["nas_tail_requests"], "0")
        self.assertEqual(pairs["nas_tail_responses"], "0")
        self.assertEqual(pairs["nas_total_requests_sent"], "5")
        self.assertEqual(pairs["nas_total_responses"], "5")
        self.assertEqual(
            pairs["ims_link_liveness_packets_reserved"],
            "$diagnostic_ims_link_liveness_packets_reserved",
        )
        self.assertEqual(
            pairs["ims_link_liveness_packets_sent"],
            "$diagnostic_ims_link_liveness_packets_sent",
        )
        self.assertEqual(
            pairs["ims_link_liveness_send_successes"],
            "$diagnostic_ims_link_liveness_send_successes",
        )
        for key, value in (
            (
                "nas_owner_lifetime_close_at_cutoff_strategy",
                "$diagnostic_nas_owner_lifetime_close_at_cutoff_strategy",
            ),
            (
                "nas_owner_lifetime_retain_through_continuity_strategy",
                "$diagnostic_nas_owner_lifetime_retain_through_continuity_strategy",
            ),
            (
                "nas_owner_lifetime_owner_closed_at_cutoff",
                "$diagnostic_nas_owner_lifetime_owner_closed_at_cutoff",
            ),
            (
                "nas_owner_lifetime_owner_retained_at_cutoff",
                "$diagnostic_nas_owner_lifetime_owner_retained_at_cutoff",
            ),
            (
                "nas_owner_lifetime_owner_released_after_continuity",
                "$diagnostic_nas_owner_lifetime_owner_released_after_continuity",
            ),
        ):
            self.assertEqual(pairs[key], value)
        for key, value in (
            (
                "ims_wds_second_start_reserve_strategy",
                "$diagnostic_ims_wds_second_start_reserve_strategy",
            ),
            (
                "ims_wds_second_start_send_strategy",
                "$diagnostic_ims_wds_second_start_send_strategy",
            ),
            (
                "ims_wds_second_start_transactions_reserved",
                "$diagnostic_ims_wds_second_start_transactions_reserved",
            ),
            (
                "ims_wds_second_start_requests_sent",
                "$diagnostic_ims_wds_second_start_requests_sent",
            ),
            (
                "ims_wds_second_start_response_successes",
                "$diagnostic_ims_wds_second_start_response_successes",
            ),
            (
                "ims_wds_second_start_accepted",
                "$diagnostic_ims_wds_second_start_accepted",
            ),
        ):
            self.assertEqual(pairs[key], value)
        self.assertEqual(
            pairs["diagnostic_experiment"], "$diagnostic_experiment"
        )
        self.assertEqual(pairs["payload_done_public_physical_lines"], "81")
        self.assertEqual(
            pairs["payload_done_private_v18_physical_lines"], "80"
        )
        self.assertEqual(
            pairs["payload_done_normalization"],
            "public-v19-to-private-v18-v1",
        )
        self.assertEqual(text.count("emit_v36_diagnostic_contract"), 2)
        self.assertIn("emit_diagnostic_contract() {", text)
        self.assertIn("emit_imss_registration_enable_contract", text)
        self.assertIn("jq -Rn 'reduce inputs as $line", text)
        self.assertIn("then ($field.value | tonumber)", text)
        self.assertNotIn("qmi_tx_wire_delta_from_v18", text)
        self.assertNotIn("legacy_nas_health_contract", text)
        for path, digest in (
            (
                "net/ipv6/raw.c",
                "f792d79c359210913f36838a84bb36b8067830096d37a8e2bbb29c454e7699ce",
            ),
            (
                "net/ipv6/addrconf.c",
                "07873f2cab9081e0ffe8368367354432d9162e378cbcb5be2037a252f868bb16",
            ),
            (
                "include/net/ipv6.h",
                "669cb9519f49760b7f90b27dd18b2e0de00996badeb4f25c0336b83ee96c1737",
            ),
        ):
            with self.subTest(kernel_blob=path):
                self.assertIn(
                    f'require_git_blob_sha256 "$KERNEL_BASE" '
                    f'"$BASE_KERNEL_COMMIT" \\\n    "{path}" \\\n    "$',
                    text,
                )
                self.assertIn(digest, text)

    def test_builder_selector_surface_is_closed_v36(self) -> None:
        text = BUILDER.read_text(encoding="utf-8")
        for token in (
            "RUNG17B_DIAGNOSTIC_NAS_TAIL_STRATEGY",
            "reserve-nas-tail-24",
            "RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_STRATEGY",
            "--ims-link-liveness-strategy",
            "reserve-late-ims-rs-once",
            "RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_STRATEGY",
            "--nas-owner-lifetime-strategy",
            "close-nas-owner-at-cutoff",
            "RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY",
            "--ims-wds-second-start-strategy",
            "reserve-second-same-owner-ims-wds-start",
            "send-second-same-owner-ims-wds-start-once",
            "--ims-wds-second-start-rejection-class-projection",
            admission.HOST_REDUCTION[
                "ims_wds_second_start_rejection_class_projection"
            ],
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_"
            "REJECTION_CLASS_PROJECTION=1",
            "expected_diagnostic_image_number=169",
            "expected_diagnostic_image_number=170",
            "expected_diagnostic_image_number=171",
            "bootimg-nclear-rung17b-ims-bootstrap-no-dial-diagnostic-"
            "from-acm163-169",
            "bootimg-nclear-rung17b-ims-bootstrap-no-dial-diagnostic-"
            "from-acm163-170",
            "bootimg-nclear-rung17b-ims-bootstrap-wms-transport-query-"
            "no-dial-from-acm163-171",
            "EXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_RESERVE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_SEND_ONCE=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUIET=1",
            "nas_tail_fixed_request_wire_delta=0",
            "nas_tail_fixed_response_wire_delta=0",
            "ims_link_liveness_first_connected_age_ms=110000",
            "ims_link_liveness_action_origin_offset_min_ms=37000",
            "ims_link_liveness_action_origin_offset_max_ms=44900",
            "pdc_target_selector_contract=compile-time-minus1-call-admission-blocked-v1",
            'AARCH64_NM="${AARCH64_NM:-aarch64-linux-gnu-nm}"',
            'source.count(b"send_ims_link_liveness_router_solicitation")',
            'source.count(b"expose_qmi_ims_link_liveness_send_exact_packet_once")',
            'source_input.count(b"return (int)sendmsg(") != 1',
            '"reserve-late-ims-rs-once": (0, 0, 0)',
            '"$AARCH64_NM" -u "$qmi_cellular_object"',
            "reserve-late-ims-rs-once:0",
        ):
            with self.subTest(token=token):
                self.assertIn(token, text)
        self.assertNotIn(
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY=1", text
        )
        self.assertNotIn(
            "-DEXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_POLL24=1", text
        )
        self.assertNotIn(
            "-DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_SEND_LATE_RS_ONCE=1",
            text,
        )
        self.assertNotIn(
            "-DEXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_RETAIN_THROUGH_CONTINUITY=1",
            text,
        )
        self.assertEqual(
            text.count(
                "-DEXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER=1"
            ),
            2,
        )
        self.assertIn(
            "the v36 IMS diagnostic fixes the quiet PRE internally", text
        )


if __name__ == "__main__":
    unittest.main()
