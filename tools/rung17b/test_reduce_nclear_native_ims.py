#!/usr/bin/env python3

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import subprocess
import sys
import unittest

from tools.rung17b.reduce_nclear_native_ims import ContinuityError
from tools.rung17b.reduce_nclear_native_ims import ErrorCode, MAX_INPUT_BYTES
from tools.rung17b.reduce_nclear_native_ims import ReduceError
from tools.rung17b.reduce_nclear_native_ims import reduce_stream


REDUCER = Path(__file__).with_name("reduce_nclear_native_ims.py")


def reduced(text: bytes) -> dict[str, int]:
    return {
        key: int(value)
        for key, value in (
            line.split("=", 1)
            for line in reduce_stream(BytesIO(text)).decode("ascii").splitlines()
        )
    }


class NativeImsReducerTest(unittest.TestCase):
    def test_projects_only_fixed_safe_facts(self) -> None:
        source = b"\n".join(
            (
                b"untrusted imsi=15555550123",
                b"qmi_cellular_begin transport=qrtr android_stack=false",
                b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
                b"ims_wds phase=status attempt=0 status=2",
                b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
                b"wds_policy phase=settings-diagnostic status=0 qmi_error=0 bytes=76",
                b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
                b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
                b"ims_wds phase=settings-post-dfs-diagnostic owner=ims-ipv6 transaction=9 status=0 qmi_error=0",
                b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 registration=1 technology=1",
                b"dfs_socket_query index=0 modem_items=32 native_matches=0 result=replied",
                b"imsa_registration attempt=0 status=0 qmi_error=0 registration=2 technology=1",
                b"imsa_voice attempt=0 status=0 qmi_error=0 service=2 technology=1",
                b"imsa_ready registration=registered service=available technology=wwan",
                b"voice_dial result=compile-time-disabled diagnostic_bootstrap_only=1",
                b"qmi_cellular_done pdc_primary=0 pdc_secondary=0 pdc_qms=0 time_sync=0 voice_global=0 voice_primary=0 voice_secondary=0 nas_primary=0 nas_secondary=0 wds_primary=0 wds_secondary=0 dsd_primary=0 dsd_secondary=0 uim_primary=0 uim=0 provisioning=0 dpm=0 wda=0 ipa=0 ipa_filter=0 syshealth=0 dms=0 nas=0 wds=0 ui_config=0 ui_proof=0",
                b"qmi_call_done imss_primary=0 imss_secondary=0 imss_rebind=0 imsa_init=0 dfs_watch=0 dsd_secondary_rebind=0 admin_wds=0 dsd_primary_rebind=0 dsd_ims=0 ims_control=0 ims_qos=0 ims_wds=0 ims_link_observer=0 wds_policy=0 dfs_policy=0 imsa_pre_sockets=0 dfs_socket_prepare=0 dfs_sockets=0 prerequisites_ok=1 imsa_status=0 dial_authorization=1 outgoing_call=1 incoming_call=1 android_stack=false target=attended-peer",
                b"EXPOSE payload event=payload_done script=/expose-rc lines=80 failures=0",
            )
        )
        result = reduced(source)
        self.assertEqual(result["qmi_begin"], 1)
        self.assertEqual(result["diagnostic_mode"], 1)
        self.assertEqual(result["ims_owner_connection_status_request_success"], 1)
        self.assertEqual(result["ims_owner_connected_indication_success"], 0)
        self.assertEqual(result["ims_owner_immediate_settings_transaction"], 8)
        self.assertEqual(result["wds_policy_settings_success"], 1)
        self.assertEqual(result["dfs_policy_success_steps"], 5)
        self.assertEqual(result["ims_owner_post_dfs_settings_success"], 1)
        self.assertEqual(result["ims_owner_post_dfs_settings_transaction"], 9)
        self.assertEqual(result["imsa_pre_registration_max"], 1)
        self.assertEqual(result["imsa_registration_max"], 2)
        self.assertEqual(result["imsa_voice_samples"], 1)
        self.assertEqual(result["imsa_voice_available_wwan_samples"], 1)
        self.assertEqual(result["imsa_ready"], 1)
        self.assertEqual(result["voice_dial_records"], 0)
        self.assertEqual(result["voice_dial_disabled_records"], 1)
        self.assertEqual(result["dsd_initial_success"], 1)
        self.assertEqual(result["ims_upstream_chain_success"], 1)
        self.assertEqual(result["imsa_pre_gate_success"], 1)
        self.assertEqual(result["dfs_socket_path_success"], 1)
        self.assertEqual(result["imsa_final_status_success"], 1)
        self.assertEqual(result["diagnostic_call_path_disabled"], 1)
        self.assertEqual(result["qmi_call_done"], 1)
        self.assertEqual(result["qmi_cellular_done"], 1)
        output = reduce_stream(BytesIO(source))
        self.assertNotIn(b"15555550123", output)
        self.assertNotIn(b"imsi", output)

    def test_unknown_malformed_and_secret_shaped_lines_are_not_echoed(self) -> None:
        secret = b"2025550123"
        source = (
            b"imsa_registration attempt=0 status=0 qmi_error=0 "
            b"registration=" + secret + b" technology=1\n"
        )
        with self.assertRaises(ReduceError):
            reduce_stream(BytesIO(source))
        safe_output = reduce_stream(
            BytesIO(
                b"voice_dial target=automated-test-peer digits=9 status=0\n"
                b"raw=" + secret + b"\n"
            )
        )
        self.assertNotIn(secret, safe_output)
        result = {
            key: int(value)
            for key, value in (
                line.split("=", 1)
                for line in safe_output.decode("ascii").splitlines()
            )
        }
        self.assertEqual(result["voice_dial_records"], 1)

    def test_prefixed_and_failed_imsa_records_cannot_earn_samples(self) -> None:
        prefixed = (
            b"noise imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
            b"registration=2 technology=1\n"
        )
        self.assertEqual(reduced(prefixed)["imsa_pre_samples"], 0)
        prefix = b"\n".join(
            (
                b"qmi_cellular_begin transport=qrtr android_stack=false",
                b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
                b"ims_wds phase=status attempt=0 status=2",
                b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
                b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
                b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
            )
        ) + b"\n"
        failed = prefix + (
            b"imsa_pre_sockets attempt=0 status=1 qmi_error=42 "
            b"registration=4294967295 technology=4294967295\n"
        )
        result = reduced(failed)
        self.assertEqual(result["imsa_pre_samples"], 0)
        self.assertEqual(result["imsa_query_failures"], 1)

    def test_overlong_unterminated_line_fails_at_the_line_bound(self) -> None:
        with self.assertRaises(ReduceError):
            reduce_stream(BytesIO(b"x" * (64 * 1024 + 1)))

    def test_duplicate_dfs_phase_fails_closed(self) -> None:
        source = (
            b"qmi_cellular_begin transport=qrtr android_stack=false\n"
            b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none\n"
            b"ims_wds phase=status attempt=0 status=2\n"
            b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0\n"
            b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33\n"
            b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14\n"
            b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14\n"
        )
        with self.assertRaises(ReduceError):
            reduce_stream(BytesIO(source))

    def test_post_dfs_settings_marker_is_exact_ordered_and_unique(self) -> None:
        prefix = b"\n".join(
            (
                b"qmi_cellular_begin transport=qrtr android_stack=false",
                b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
                b"ims_wds phase=status attempt=0 status=2",
                b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
                b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
                b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
            )
        ) + b"\n"
        marker = (
            b"ims_wds phase=settings-post-dfs-diagnostic owner=ims-ipv6 "
            b"transaction=9 status=0 qmi_error=0\n"
        )
        self.assertEqual(
            reduced(prefix + marker)["ims_owner_post_dfs_settings_success"], 1
        )
        for invalid in (
            marker + marker,
            marker.replace(b"qmi_error=0", b"qmi_error=1"),
            marker.replace(b"transaction=9", b"transaction=8"),
        ):
            with self.assertRaises(ReduceError) as raised:
                reduce_stream(BytesIO(prefix + invalid))
            self.assertEqual(
                raised.exception.code,
                ErrorCode.IMS_OWNER_POST_DFS_SETTINGS_CONTRACT,
            )
        with self.assertRaises(ReduceError):
            reduce_stream(BytesIO(marker + prefix))
        replayed = prefix + b"EXPOSE payload " + marker
        self.assertEqual(
            reduced(replayed)["ims_owner_post_dfs_settings_success"], 0
        )

    def test_active_query_and_passive_indication_schedules_are_exclusive(self) -> None:
        prefix = (
            b"qmi_cellular_begin transport=qrtr android_stack=false\n"
            b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none\n"
        )
        active = (
            b"ims_wds phase=status attempt=0 status=2\n"
            b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0\n"
        )
        passive = (
            b"ims_wds phase=status-indication owner=ims-ipv6 status=2 "
            b"reconfiguration=0 family=ipv6-or-unspecified next_transaction=7\n"
            b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=7 status=0 qmi_error=0\n"
        )
        active_result = reduced(prefix + active)
        self.assertEqual(
            active_result["ims_owner_connection_status_request_success"], 1
        )
        self.assertEqual(
            active_result["ims_owner_connected_indication_success"], 0
        )
        self.assertEqual(
            active_result["ims_owner_immediate_settings_transaction"], 8
        )
        passive_result = reduced(prefix + passive)
        self.assertEqual(
            passive_result["ims_owner_connection_status_request_success"], 0
        )
        self.assertEqual(
            passive_result["ims_owner_connected_indication_success"], 1
        )
        self.assertEqual(
            passive_result["ims_owner_immediate_settings_transaction"], 7
        )

        invalid = (
            active + passive,
            passive.replace(b"next_transaction=7", b"next_transaction=8"),
            passive.replace(b"transaction=7", b"transaction=8"),
            active.replace(b"attempt=0", b"attempt=1"),
        )
        for records in invalid:
            with self.subTest(records=records):
                with self.assertRaises(ReduceError):
                    reduce_stream(BytesIO(prefix + records))

        replayed = prefix + (
            b"EXPOSE payload ims_wds phase=status-indication owner=ims-ipv6 "
            b"status=2 reconfiguration=0 family=ipv6-or-unspecified "
            b"next_transaction=7\n"
        )
        result = reduced(replayed)
        self.assertEqual(result["ims_owner_connected_indication_success"], 0)
        self.assertEqual(result["ims_owner_immediate_settings_transaction"], 0)

    def test_partial_or_reordered_completion_records_earn_no_chain_credit(self) -> None:
        source = (
            b"qmi_call_done imss_primary=0 imss_secondary=0\n"
            b"qmi_cellular_done dsd_primary=0 dsd_secondary=0\n"
        )
        with self.assertRaises(ReduceError):
            reduce_stream(BytesIO(source))

    def test_complete_timeout_accepts_run112_absent_voice_fields(self) -> None:
        lines = [
            b"qmi_cellular_begin transport=qrtr android_stack=false",
            b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
            b"ims_wds phase=status attempt=0 status=2",
            b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
            b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
            b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
            b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
            b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
            b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
            b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
        ]
        lines.extend(
            f"imsa_pre_sockets attempt={attempt} status=0 qmi_error=0 registration=0 technology=1".encode()
            for attempt in range(60)
        )
        for attempt in range(16):
            lines.append(
                f"imsa_registration attempt={attempt} status=0 qmi_error=0 registration=0 technology=1".encode()
            )
            lines.append(
                f"imsa_voice attempt={attempt} status=0 qmi_error=0 service={2**32 - 1} technology={2**32 - 1}".encode()
            )
        lines.extend(
            (
                b"imsa_ready result=timeout registration_required=2 service_required=2 technology_required=1",
                b"qmi_cellular_done pdc_primary=0 pdc_secondary=0 pdc_qms=0 time_sync=0 voice_global=0 voice_primary=0 voice_secondary=0 nas_primary=0 nas_secondary=0 wds_primary=0 wds_secondary=0 dsd_primary=0 dsd_secondary=0 uim_primary=0 uim=0 provisioning=0 dpm=0 wda=0 ipa=0 ipa_filter=0 syshealth=0 dms=0 nas=0 wds=0 ui_config=0 ui_proof=0",
                b"qmi_call_done imss_primary=0 imss_secondary=0 imss_rebind=0 imsa_init=0 dfs_watch=0 dsd_secondary_rebind=0 admin_wds=0 dsd_primary_rebind=0 dsd_ims=0 ims_control=0 ims_qos=0 ims_wds=0 ims_link_observer=0 wds_policy=0 dfs_policy=0 imsa_pre_sockets=1 dfs_socket_prepare=1 dfs_sockets=1 prerequisites_ok=0 imsa_status=1 dial_authorization=1 outgoing_call=1 incoming_call=1 android_stack=false target=attended-peer",
                b"EXPOSE payload event=payload_done script=/expose-rc lines=80 failures=0",
            )
        )
        result = reduced(b"\n".join(lines) + b"\n")
        self.assertEqual(result["imsa_pre_samples"], 60)
        self.assertEqual(result["imsa_registration_samples"], 16)
        self.assertEqual(result["imsa_voice_samples"], 16)
        self.assertEqual(result["imsa_voice_available_wwan_samples"], 0)
        self.assertEqual(result["imsa_timeout"], 1)
        self.assertEqual(result["imsa_final_status_success"], 0)
        self.assertEqual(result["dfs_socket_query_batches"], 0)

    def test_missing_technology_keeps_present_registration_credit(self) -> None:
        missing = 2**32 - 1
        source = b"\n".join(
            (
                b"qmi_cellular_begin transport=qrtr android_stack=false",
                b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
                b"ims_wds phase=status attempt=0 status=2",
                b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
                b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
                b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
                f"imsa_pre_sockets attempt=0 status=0 qmi_error=0 registration=1 technology={missing}".encode(),
                b"dfs_socket_query index=0 modem_items=32 native_matches=0 result=replied",
                f"imsa_registration attempt=0 status=0 qmi_error=0 registration=2 technology={missing}".encode(),
                f"imsa_voice attempt=0 status=0 qmi_error=0 service=2 technology={missing}".encode(),
                b"imsa_ready result=timeout registration_required=2 service_required=2 technology_required=1",
            )
        ) + b"\n"
        result = reduced(source)
        self.assertEqual(result["imsa_pre_samples"], 1)
        self.assertEqual(result["imsa_pre_registration_max"], 1)
        self.assertEqual(result["imsa_registration_samples"], 1)
        self.assertEqual(result["imsa_registration_max"], 2)
        self.assertEqual(result["imsa_voice_samples"], 1)
        self.assertEqual(result["imsa_voice_available_wwan_samples"], 0)

    def test_failed_imsa_tuple_is_closed_and_cannot_carry_fields(self) -> None:
        missing = 2**32 - 1
        prefix = b"\n".join(
            (
                b"qmi_cellular_begin transport=qrtr android_stack=false",
                b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
                b"ims_wds phase=status attempt=0 status=2",
                b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
                b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
                b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
            )
        ) + b"\n"
        transport_failure = prefix + (
            f"imsa_pre_sockets attempt=0 status=-1 qmi_error=65535 registration={missing} technology={missing}\n".encode()
        )
        self.assertEqual(reduced(transport_failure)["imsa_query_failures"], 1)
        modem_failure = prefix + (
            f"imsa_pre_sockets attempt=0 status=1 qmi_error=42 registration={missing} technology={missing}\n".encode()
        )
        self.assertEqual(reduced(modem_failure)["imsa_query_failures"], 1)
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(
                BytesIO(
                    prefix
                    + b"imsa_pre_sockets attempt=0 status=1 qmi_error=42 registration=0 technology=1\n"
                )
            )
        self.assertEqual(raised.exception.code, ErrorCode.IMSA_PRE_TUPLE)

    def test_registration_order_failures_have_closed_distinct_codes(self) -> None:
        dfs = b"\n".join(
            (
                b"qmi_cellular_begin transport=qrtr android_stack=false",
                b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
                b"ims_wds phase=status attempt=0 status=2",
                b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
                b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
                b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
            )
        ) + b"\n"
        pre = (
            b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
            b"registration=0 technology=1\n"
        )
        registration_0 = (
            b"imsa_registration attempt=0 status=0 qmi_error=0 "
            b"registration=0 technology=1\n"
        )
        voice_0 = (
            b"imsa_voice attempt=0 status=0 qmi_error=0 "
            b"service=0 technology=1\n"
        )
        timeout = (
            b"imsa_ready result=timeout registration_required=2 "
            b"service_required=2 technology_required=1\n"
        )
        registration_1 = registration_0.replace(b"attempt=0", b"attempt=1")
        cases = (
            (
                registration_0,
                ErrorCode.IMSA_REGISTRATION_BEFORE_DFS,
            ),
            (
                dfs + registration_0,
                ErrorCode.IMSA_REGISTRATION_WITHOUT_PRE,
            ),
            (
                dfs + pre + registration_0 + voice_0 + timeout + registration_1,
                ErrorCode.IMSA_REGISTRATION_AFTER_TERMINAL,
            ),
            (
                dfs + pre + registration_1,
                ErrorCode.IMSA_REGISTRATION_ATTEMPT_SEQUENCE,
            ),
            (
                dfs + pre + registration_0 + registration_1,
                ErrorCode.IMSA_REGISTRATION_PREVIOUS_VOICE,
            ),
        )
        for source, expected in cases:
            with self.subTest(expected=expected):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(BytesIO(source))
                self.assertEqual(raised.exception.code, expected)

    def test_continuity_and_payload_failures_have_closed_distinct_codes(self) -> None:
        zero_progress = (
            " dfs_policy_success_steps=0 imsa_pre_samples=0 "
            "imsa_pre_registration_max=0 imsa_registration_samples=0 "
            "imsa_registration_max=0 imsa_voice_samples=0 "
            "imsa_voice_available_wwan_samples=0 imsa_query_failures=0 "
            "dfs_socket_query_batches=0"
        )
        continuity_cases = (
            (
                b"ims_wds result=connection-continuity-invalid "
                b"phase=pre-socket attempt=-1 boundary=after-pre-loop "
                b"status=disconnected reconfiguration=0 wrong_family=0 "
                b"recovered=0 current_connected=0 malformed=0 drain=0\n",
                "phase=pre-socket attempt=-1 boundary=after-pre-loop "
                "status=disconnected reconfiguration=0 wrong_family=0 "
                "recovered=0 current_connected=0 malformed=0 drain=0",
            ),
            (
                b"ims_wds result=connection-continuity-invalid "
                b"phase=final attempt=15 boundary=after-voice status=none "
                b"reconfiguration=0 wrong_family=0 recovered=0 "
                b"current_connected=1 malformed=1 drain=0\n",
                "phase=final attempt=15 boundary=after-voice status=none "
                "reconfiguration=0 wrong_family=0 recovered=0 "
                "current_connected=1 malformed=1 drain=0",
            ),
            (
                b"ims_wds result=connection-continuity-invalid "
                b"phase=settings-post-dfs attempt=-1 "
                b"boundary=response-observer status=suspended "
                b"reconfiguration=0 wrong_family=0 recovered=0 "
                b"current_connected=0 malformed=0 drain=0\n",
                "phase=settings-post-dfs attempt=-1 "
                "boundary=response-observer status=suspended "
                "reconfiguration=0 wrong_family=0 recovered=0 "
                "current_connected=0 malformed=0 drain=0",
            ),
        )
        for source, detail in continuity_cases:
            with self.subTest(detail=detail):
                with self.assertRaises(ContinuityError) as raised:
                    reduce_stream(BytesIO(source))
                self.assertEqual(
                    raised.exception.code,
                    ErrorCode.IMS_WDS_CONTINUITY_INVALID,
                )
                self.assertEqual(raised.exception.detail, detail + zero_progress)

        generic_cases = (
            (
                b"EXPOSE payload event=payload_done script=/expose-rc "
                b"lines=80 failures=1\n",
                ErrorCode.PAYLOAD_DONE_FAILURES,
            ),
            (
                b"EXPOSE payload event=payload_done script=/expose-rc "
                b"lines=81 failures=0\n",
                ErrorCode.PAYLOAD_DONE_SHAPE,
            ),
            (
                b"EXPOSE payload event=payload_done script=/expose-rc "
                b"lines=80 failures=0\n",
                ErrorCode.PAYLOAD_DONE_ORDER,
            ),
        )
        for source, expected in generic_cases:
            with self.subTest(expected=expected):
                with self.assertRaises(ReduceError) as raised:
                    reduce_stream(BytesIO(source))
                self.assertEqual(raised.exception.code, expected)

        invalid_boundary = (
            b"ims_wds result=connection-continuity-invalid "
            b"phase=pre-socket attempt=0 boundary=before-registration "
            b"status=suspended reconfiguration=0 wrong_family=0 "
            b"recovered=0 current_connected=0 malformed=0 drain=0\n"
        )
        with self.assertRaises(ReduceError) as raised:
            reduce_stream(BytesIO(invalid_boundary))
        self.assertEqual(
            raised.exception.code, ErrorCode.IMS_WDS_CONTINUITY_INVALID_SHAPE
        )

    def test_continuity_failure_retains_only_closed_partial_progress(self) -> None:
        source = b"\n".join(
            (
                b"qmi_cellular_begin transport=qrtr android_stack=false",
                b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none",
                b"ims_wds phase=status attempt=0 status=2",
                b"ims_wds phase=settings-immediate-diagnostic owner=ims-ipv6 transaction=8 status=0 qmi_error=0",
                b"wds_policy result=ready mux=2 family=ipv6 dormancy_bytes=18 fd=33",
                b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-ipv6 message=0x0021 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-enable message=0x002b status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-indications message=0x0003 status=0 qmi_error=0 bytes=14",
                b"bootstrap domain=dfs-policy-query message=0x002a status=0 qmi_error=0 bytes=18",
                b"ims_wds phase=settings-post-dfs-diagnostic owner=ims-ipv6 transaction=9 status=0 qmi_error=0",
                b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 registration=1 technology=1",
                b"dfs_socket_query index=0 modem_items=32 native_matches=0 result=replied",
                b"imsa_registration attempt=0 status=0 qmi_error=0 registration=1 technology=1",
                b"imsa_voice attempt=0 status=0 qmi_error=0 service=0 technology=1",
                b"ims_wds result=connection-continuity-invalid phase=final attempt=1 boundary=before-registration status=disconnected reconfiguration=0 wrong_family=0 recovered=1 current_connected=1 malformed=0 drain=0",
            )
        ) + b"\n"
        with self.assertRaises(ContinuityError) as raised:
            reduce_stream(BytesIO(source))
        self.assertEqual(
            raised.exception.detail,
            "phase=final attempt=1 boundary=before-registration "
            "status=disconnected reconfiguration=0 wrong_family=0 "
            "recovered=1 current_connected=1 malformed=0 drain=0 "
            "dfs_policy_success_steps=5 imsa_pre_samples=1 "
            "imsa_pre_registration_max=1 imsa_registration_samples=1 "
            "imsa_registration_max=1 imsa_voice_samples=1 "
            "imsa_voice_available_wwan_samples=0 imsa_query_failures=0 "
            "dfs_socket_query_batches=1",
        )

    def test_cli_failure_code_is_closed_and_does_not_echo_input(self) -> None:
        secret = b"2025550123"
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(REDUCER)],
            input=(
                b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
                b"registration=" + secret + b" technology=1\n"
            ),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertEqual(
            result.stderr,
            b"native IMS diagnostic reduction failed code=imsa_pre_order\n",
        )
        self.assertNotIn(secret, result.stderr)

        continuity = subprocess.run(
            [sys.executable, "-I", "-S", str(REDUCER)],
            input=(
                b"untrusted imsi=" + secret + b"\n"
                b"ims_wds result=connection-continuity-invalid "
                b"phase=final attempt=4 boundary=before-registration "
                b"status=authenticating reconfiguration=1 wrong_family=0 "
                b"recovered=0 current_connected=0 malformed=0 drain=0\n"
            ),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(continuity.returncode, 1)
        self.assertEqual(continuity.stdout, b"")
        self.assertEqual(
            continuity.stderr,
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_continuity_invalid phase=final attempt=4 "
            b"boundary=before-registration status=authenticating "
            b"reconfiguration=1 wrong_family=0 recovered=0 "
            b"current_connected=0 malformed=0 drain=0 "
            b"dfs_policy_success_steps=0 imsa_pre_samples=0 "
            b"imsa_pre_registration_max=0 imsa_registration_samples=0 "
            b"imsa_registration_max=0 imsa_voice_samples=0 "
            b"imsa_voice_available_wwan_samples=0 imsa_query_failures=0 "
            b"dfs_socket_query_batches=0\n",
        )
        self.assertNotIn(secret, continuity.stderr)

    def test_marker_suffix_and_phase_reorder_fail_closed(self) -> None:
        with self.assertRaises(ReduceError):
            reduce_stream(
                BytesIO(
                    b"qmi_cellular_begin transport=qrtr android_stack=false extra=1\n"
                )
            )
        with self.assertRaises(ReduceError):
            reduce_stream(
                BytesIO(
                    b"qmi_cellular_begin transport=qrtr android_stack=false\n"
                    b"qmi_cellular_mode ims_bootstrap_diagnostic=1 call_action=compile-time-disabled target_credit=none\n"
                    b"bootstrap domain=dfs-policy-endpoint message=0x0021 status=0 qmi_error=0 bytes=14\n"
                )
            )

    def test_input_limit_fails_without_echoing_input(self) -> None:
        with self.assertRaises(ReduceError):
            reduce_stream(BytesIO(b"x" * (MAX_INPUT_BYTES + 1)))


if __name__ == "__main__":
    unittest.main()
