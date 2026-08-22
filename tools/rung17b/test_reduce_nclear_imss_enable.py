from contextlib import redirect_stderr, redirect_stdout
import io
import re
import unittest
from unittest import mock

import tools.rung17b.reduce_nclear_imss_enable as reducer
from tools.rung17b.reduce_nclear_imss_enable import (
    CONTRACT_CODES,
    ContractError,
    reduce_stream,
)


PREFIX = [
    b"noise\n",
    b"imss_registration_enable arm={arm} phase=pre message=0x0090 status=0 qmi_error=0 present=1 enabled=1 bytes=148\n",
    b"{set_line}\n",
    b"imss_registration_enable arm={arm} phase=wait result=complete interval_ms=250\n",
    b"imss_registration_enable arm={arm} phase=post message=0x0090 status=0 qmi_error=0 present=1 enabled=1 bytes=148\n",
    b"imss_registration_enable arm={arm} result=complete pre_enabled=1 post_enabled=1 set_requests={set_requests} transactions_reserved={transactions_reserved} value_delta=0\n",
]

CELL_FIELDS = (
    "pdc_primary", "pdc_secondary", "pdc_qms", "time_sync",
    "voice_global", "voice_primary", "voice_secondary", "nas_primary",
    "nas_secondary", "wds_primary", "wds_secondary", "dsd_primary",
    "dsd_secondary", "uim_primary", "uim", "provisioning", "dpm",
    "wda", "ipa", "ipa_filter", "syshealth", "dms",
    "nas_serving_observation", "nas_legacy_registration_one", "wds",
    "ui_config", "ui_proof",
)


def cellular_done() -> bytes:
    return ("qmi_cellular_done " + " ".join(
        f"{key}={'1' if key == 'nas_legacy_registration_one' else '0'}"
        for key in CELL_FIELDS) + "\n").encode()


def wrapper_tail(status: int, first_tick: int = 1) -> list[bytes]:
    if status not in {0, 1}:
        raise ValueError("status")
    if first_tick not in {1, 2, 3}:
        raise ValueError("first_tick")
    lines = [
        ("EXPOSE payload event=payload_qmi_cellular_buffered_result "
         f"status={status} signal=0 timed_out=0 group_quiescent=yes "
         "replay=exact retired_at_start=yes\n").encode(),
    ]
    if status == 1:
        lines.append(
            b"EXPOSE payload event=payload_command_failed line=79 optional=1 "
            b"text=wait-qmi-cellular-buffered ims_diagnostic "
            b"/tmp/expose-control/qmi-cellular.txt\n")
    lines.extend((
        b"EXPOSE payload event=payload_stat_optional_missing "
        b"label=wlan0_absent_after_qmi path=/sys/class/net/wlan0\n",
        ("EXPOSE payload event=payload_done script=/expose-rc lines=81 "
         f"failures={status}\n").encode(),
        ("EXPOSE stage0 event=stage0_payload_exit pid=42 timed_out=0 "
         f"status={status} elapsed=180\n").encode(),
        b"EXPOSE stage0 event=stage0_control_payload_snapshot by_name=1 "
        b"metadata_entries=-1 tmp_entries=1\n",
        b"EXPOSE stage0 event=stage0_control_done seconds=420 metadata=0\n",
    ))
    lines.extend(
        f"EXPOSE stage0 tick={tick} command=status|reboot|panic\n".encode()
        for tick in range(first_tick, 11))
    return lines


def stream(arm: str, ready: bool, wrapper_status: int = 0,
        first_tick: int = 1) -> bytes:
    set_line = (
        b"imss_registration_enable arm=send phase=set message=0x008f requested=1 status=0 qmi_error=0 bytes=14 set_requests=1 transactions_reserved=0"
        if arm == "send" else
        b"imss_registration_enable arm=reserve phase=set message=0x008f requested=1 result=reserved set_requests=0 transactions_reserved=1"
    )
    lines = [line.replace(b"{arm}", arm.encode()).replace(
        b"{set_line}", set_line).replace(
        b"{set_requests}", b"1" if arm == "send" else b"0").replace(
        b"{transactions_reserved}", b"0" if arm == "send" else b"1")
        for line in PREFIX]
    if ready:
        lines.append(b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 registration=1 technology=1 registration_present=1\n")
        lines.extend((
            b"imsa_registration attempt=0 status=0 qmi_error=0 registration=2 technology=1\n",
            b"imsa_voice attempt=0 status=0 qmi_error=0 service=2 technology=1\n",
            b"imsa_ready registration=registered service=available technology=wwan\n",
        ))
        pre, dfs, prereq, imsa = 0, 0, 0, 0
    else:
        for attempt in range(60):
            lines.append(
                f"imsa_pre_sockets attempt={attempt} status=0 qmi_error=0 registration=0 technology=1 registration_present=1\n".encode())
        lines.append(b"imsa_pre_sockets result=timeout registration_required=1-or-2\n")
        for attempt in range(16):
            lines.extend((
                f"imsa_registration attempt={attempt} status=0 qmi_error=0 registration=0 technology=1\n".encode(),
                f"imsa_voice attempt={attempt} status=0 qmi_error=0 service=0 technology=1\n".encode(),
            ))
        lines.append(b"imsa_ready result=timeout registration_required=2 service_required=2 technology_required=1\n")
        pre, dfs, prereq, imsa = 1, 1, 0, 1
    fields = {
        "imss_primary": 0, "imss_secondary": 0, "imss_rebind": 0,
        "imsa_init": 0, "dfs_watch": 0, "dsd_secondary_rebind": 0,
        "admin_wds": 0, "dsd_primary_rebind": 0, "dsd_ims": 0,
        "ims_control": 0, "ims_qos": 0, "ims_wds": 0,
        "ims_link_observer": 0, "wds_policy": 0, "dfs_policy": 0,
        "imss_registration_enable_status": 0, "imsa_pre_sockets": pre,
        "dfs_socket_prepare": dfs, "dfs_sockets": dfs,
        "prerequisites_ok": prereq, "imsa_status": imsa,
        "dial_authorization": 1, "outgoing_call": 1, "incoming_call": 1,
        "android_stack": "false", "target": "diagnostic-none",
    }
    lines.append(cellular_done())
    lines.append(("qmi_call_done " + " ".join(
        f"{key}={value}" for key, value in fields.items()) + "\n").encode())
    lines.extend(wrapper_tail(wrapper_status, first_tick))
    return b"".join(lines)


def target_disconnect_stream(arm: str, attempt: int = 6,
        boundary: str = "before-registration") -> bytes:
    lines = [line for line in stream(
        arm, False, wrapper_status=1).splitlines(keepends=True)
        if not line.startswith((b"imsa_registration ", b"imsa_voice ")) and
        line != (b"imsa_ready result=timeout registration_required=2 "
            b"service_required=2 technology_required=1\n")]
    completed = attempt + int(boundary == "after-voice")
    pairs: list[bytes] = []
    for index in range(completed):
        pairs.extend((
            f"imsa_registration attempt={index} status=0 qmi_error=0 registration=0 technology=1\n".encode(),
            f"imsa_voice attempt={index} status=0 qmi_error=0 service=0 technology=1\n".encode(),
        ))
    marker = (
        "ims_wds result=connection-continuity-invalid phase=final "
        f"attempt={attempt} boundary={boundary} status=disconnected "
        "reconfiguration=0 wrong_family=0 recovered=0 current_connected=0 "
        "malformed=0 drain=0 cause_shape=both basic_end=other "
        "verbose_type=cm verbose_end=other bearer_age_5s_bucket=24plus\n"
    ).encode()
    terminal = next(index for index, line in enumerate(lines)
        if line.startswith(b"qmi_cellular_done "))
    lines[terminal:terminal] = [*pairs, marker]
    return b"".join(lines).replace(b"imsa_status=1", b"imsa_status=2")


def disabled_stream(arm: str, terminal: bool = True) -> bytes:
    lines = [
        f"imss_registration_enable arm={arm} phase=pre message=0x0090 status=0 qmi_error=0 present=1 enabled=0 bytes=148\n".encode(),
        f"imss_registration_enable arm={arm} result=refused-baseline-disabled pre_enabled=0 set_requests=0\n".encode(),
    ]
    if not terminal:
        return b"".join(lines)
    fields = {
        "imss_primary": 0, "imss_secondary": 0, "imss_rebind": 0,
        "imsa_init": 0, "dfs_watch": 0, "dsd_secondary_rebind": 0,
        "admin_wds": 0, "dsd_primary_rebind": 0, "dsd_ims": 0,
        "ims_control": 0, "ims_qos": 0, "ims_wds": 0,
        "ims_link_observer": 0, "wds_policy": 0, "dfs_policy": 1,
        "imss_registration_enable_status": 2, "imsa_pre_sockets": 1,
        "dfs_socket_prepare": 1, "dfs_sockets": 1,
        "prerequisites_ok": 0, "imsa_status": 2,
        "dial_authorization": 1, "outgoing_call": 1, "incoming_call": 1,
        "android_stack": "false", "target": "diagnostic-none",
    }
    lines.extend((cellular_done(), ("qmi_call_done " + " ".join(
        f"{key}={value}" for key, value in fields.items()) + "\n").encode()))
    lines.extend(wrapper_tail(1))
    return b"".join(lines)


def with_pre_call_ticks(data: bytes, ticks: tuple[int, ...]) -> bytes:
    prefix = b"".join(
        f"EXPOSE stage0 tick={tick} command=status|reboot|panic\n".encode()
        for tick in ticks)
    return prefix + data


class ReducerTests(unittest.TestCase):
    def assert_contract_code(self, data: bytes, arm: str, code: str) -> None:
        with self.assertRaises(ContractError) as raised:
            reduce_stream(io.BytesIO(data), arm)
        self.assertEqual(raised.exception.code, code)

    def test_send_ready(self):
        output = reduce_stream(io.BytesIO(stream("send", True)), "send")
        self.assertIn("set_requests=1\n", output)
        self.assertIn("outcome=registered-voice-ready\n", output)

    def test_reserve_clean_timeout(self):
        output = reduce_stream(io.BytesIO(stream("reserve", False)), "reserve")
        self.assertIn("set_requests=0\n", output)
        self.assertIn("outcome=clean-state0-timeout\n", output)

    def test_reserve_target_disconnect(self):
        for boundary in ("before-registration", "after-voice"):
            with self.subTest(boundary=boundary):
                output = reduce_stream(io.BytesIO(target_disconnect_stream(
                    "reserve", boundary=boundary)), "reserve")
                self.assertIn("schema=nclear-imss-enable-edge-v3\n", output)
                self.assertIn("imsa_pre_attempts=60\n", output)
                self.assertIn("imsa_registration_max=0\n", output)
                self.assertIn("outcome=target-disconnected\n", output)

    def test_target_disconnect_attempt6_with_voice_uint32_sentinels(self):
        data = target_disconnect_stream(
            "reserve", attempt=6, boundary="before-registration").replace(
                b" service=0 technology=1\n",
                b" service=4294967295 technology=4294967295\n",
            )
        self.assertEqual(data.count(
            b" service=4294967295 technology=4294967295\n"), 6)
        output = reduce_stream(io.BytesIO(data), "reserve")
        self.assertIn("imsa_registration_max=0\n", output)
        self.assertIn("imsa_state1_seen=0\n", output)
        self.assertIn("imsa_state2_seen=0\n", output)
        self.assertIn("imsa_voice_ready_wwan=0\n", output)
        self.assertIn("outcome=target-disconnected\n", output)

    def test_target_disconnect_can_retain_registration_progress(self):
        data = target_disconnect_stream("send")
        data = data.replace(
            b"imsa_pre_sockets attempt=59 status=0 qmi_error=0 "
            b"registration=0 technology=1 registration_present=1\n",
            b"imsa_pre_sockets attempt=59 status=0 qmi_error=0 "
            b"registration=1 technology=1 registration_present=1\n",
        ).replace(
            b"imsa_pre_sockets result=timeout registration_required=1-or-2\n",
            b"",
        ).replace(
            b"imsa_pre_sockets=1 dfs_socket_prepare=1 dfs_sockets=1",
            b"imsa_pre_sockets=0 dfs_socket_prepare=0 dfs_sockets=0",
        )
        output = reduce_stream(io.BytesIO(data), "send")
        self.assertIn("imsa_registration_max=1\n", output)
        self.assertIn("imsa_state1_seen=1\n", output)
        self.assertIn("outcome=target-disconnected\n", output)

    def test_survived_window_can_retain_registration_progress(self):
        data = stream("send", False).replace(
            b"imsa_registration attempt=5 status=0 qmi_error=0 "
            b"registration=0 technology=1\n",
            b"imsa_registration attempt=5 status=0 qmi_error=0 "
            b"registration=1 technology=1\n",
            1,
        )
        output = reduce_stream(io.BytesIO(data), "send")
        self.assertIn("imsa_registration_max=1\n", output)
        self.assertIn("imsa_state1_seen=1\n", output)
        self.assertIn("outcome=registration-started-not-voice-ready\n",
            output)

    def test_ready_can_follow_a_complete_state0_pre_window(self):
        lines = stream("send", False).splitlines(keepends=True)
        first_final = next(index for index, line in enumerate(lines)
            if line.startswith(b"imsa_registration "))
        old_terminal = next(index for index, line in enumerate(lines)
            if line.startswith(b"imsa_ready result=timeout "))
        lines[first_final:old_terminal + 1] = [
            b"imsa_registration attempt=0 status=0 qmi_error=0 "
            b"registration=2 technology=1\n",
            b"imsa_voice attempt=0 status=0 qmi_error=0 service=2 "
            b"technology=1\n",
            b"imsa_ready registration=registered service=available "
            b"technology=wwan\n",
        ]
        data = b"".join(lines).replace(b"imsa_status=1", b"imsa_status=0", 1)
        output = reduce_stream(io.BytesIO(data), "send")
        self.assertIn("imsa_pre_attempts=60\n", output)
        self.assertIn("imsa_state2_seen=1\n", output)
        self.assertIn("outcome=registered-voice-ready\n", output)

    def test_target_disconnect_is_exact_and_ordered(self):
        data = target_disconnect_stream("reserve")
        for old, new in (
            (b"status=disconnected", b"status=suspended"),
            (b"reconfiguration=0", b"reconfiguration=1"),
            (b"wrong_family=0", b"wrong_family=1"),
            (b"recovered=0", b"recovered=1"),
            (b"current_connected=0", b"current_connected=1"),
            (b"malformed=0", b"malformed=1"),
            (b"drain=0", b"drain=1"),
            (b"bearer_age_5s_bucket=24plus",
                b"bearer_age_5s_bucket=absent"),
        ):
            with self.subTest(field=old):
                with self.assertRaises(ContractError):
                    reduce_stream(io.BytesIO(data.replace(old, new, 1)),
                        "reserve")
        with self.assertRaises(ContractError):
            reduce_stream(io.BytesIO(data.replace(b"attempt=6", b"attempt=7",
                1)), "reserve")
        with self.assertRaises(ContractError):
            reduce_stream(io.BytesIO(target_disconnect_stream(
                "reserve", attempt=0).replace(
                    b"attempt=0 boundary=before-registration",
                    b"attempt=-1 boundary=after-voice", 1)), "reserve")
        with self.assertRaises(ContractError):
            reduce_stream(io.BytesIO(data.replace(
                b"verbose_type=cm verbose_end=other",
                b"verbose_type=cm verbose_end=auth-profile", 1)), "reserve")

    def test_disabled_requires_terminal(self):
        output = reduce_stream(io.BytesIO(disabled_stream("reserve")),
            "reserve")
        self.assertIn("outcome=baseline-disabled\n", output)
        self.assertIn("imsa_pre_attempts=0\n", output)
        self.assertEqual(len(output.splitlines()), 12)
        with self.assertRaises(ContractError):
            reduce_stream(io.BytesIO(disabled_stream("reserve", False)),
                "reserve")

    def test_wrapper_tail_is_exact_through_eof(self):
        normal = stream("reserve", False)
        target = target_disconnect_stream("reserve")
        mutations = (
            normal.replace(wrapper_tail(0)[0], b"", 1),
            normal.replace(b"status=0 signal=0 timed_out=0",
                b"status=1 signal=0 timed_out=0", 1),
            normal.replace(b"EXPOSE stage0 tick=5 ",
                b"EXPOSE stage0 tick=6 ", 1),
            normal + b"noise-after-terminal\n",
            target.replace(wrapper_tail(1)[1], b"", 1),
            target.replace(
                b"payload_done script=/expose-rc lines=81 failures=1",
                b"payload_done script=/expose-rc lines=81 failures=0", 1),
            target.replace(
                b"stage0_payload_exit pid=42 timed_out=0 status=1",
                b"stage0_payload_exit pid=42 timed_out=0 status=0", 1),
            target.replace(b"metadata_entries=-1", b"metadata_entries=0", 1),
        )
        for index, data in enumerate(mutations):
            with self.subTest(index=index), self.assertRaises(ContractError):
                reduce_stream(io.BytesIO(data), "reserve")

    def test_wrapper_stat_success_branch_is_closed(self):
        data = stream("reserve", False).replace(
            b"EXPOSE payload event=payload_stat_optional_missing "
            b"label=wlan0_absent_after_qmi path=/sys/class/net/wlan0\n",
            b"EXPOSE payload event=payload_stat "
            b"label=wlan0_absent_after_qmi mode=40755 dir=1 reg=0 blk=0 "
            b"size=0 path=/sys/class/net/wlan0\n",
            1,
        )
        self.assertIn("outcome=clean-state0-timeout", reduce_stream(
            io.BytesIO(data), "reserve"))
        with self.assertRaises(ContractError):
            reduce_stream(io.BytesIO(data.replace(
                b"mode=40755 dir=1", b"mode=40755 dir=0", 1)), "reserve")

    def test_unrelated_earlier_payload_records_are_not_tail_records(self):
        data = stream("reserve", False).replace(
            b"noise\n",
            b"EXPOSE payload event=payload_stat label=other mode=40755 "
            b"dir=1 reg=0 blk=0 size=0 path=/other\n"
            b"EXPOSE payload event=payload_command_failed line=7 optional=1 "
            b"text=unrelated\n",
            1,
        )
        self.assertIn("outcome=clean-state0-timeout", reduce_stream(
            io.BytesIO(data), "reserve"))

    def test_prerequisite_and_order_mutations(self):
        data = stream("send", True)
        with self.assertRaises(ContractError):
            reduce_stream(io.BytesIO(data.replace(
                b"prerequisites_ok=0", b"prerequisites_ok=9")), "send")
        ready = b"imsa_ready registration=registered service=available technology=wwan\n"
        with self.assertRaises(ContractError):
            reduce_stream(io.BytesIO(data.replace(ready, b"").replace(
                b"imsa_registration attempt=0", ready +
                b"imsa_registration attempt=0")), "send")

    def test_nas_legacy_registration_indicator_is_typed_observation(self):
        data = stream("reserve", False)
        self.assertIn("outcome=clean-state0-timeout", reduce_stream(
            io.BytesIO(data.replace(b"nas_legacy_registration_one=1",
                b"nas_legacy_registration_one=0")), "reserve"))
        with self.assertRaises(ContractError):
            reduce_stream(io.BytesIO(data.replace(
                b"nas_legacy_registration_one=1",
                b"nas_legacy_registration_one=2")), "reserve")
        with self.assertRaises(ContractError):
            reduce_stream(io.BytesIO(data.replace(
                b"pdc_primary=0", b"pdc_primary=1")), "reserve")

    def test_timeout_rows_must_follow_pre_terminal(self):
        data = stream("reserve", False)
        row = (b"imsa_registration attempt=0 status=0 qmi_error=0 "
            b"registration=0 technology=1\n")
        data = data.replace(row, b"").replace(
            b"imsa_pre_sockets result=timeout registration_required=1-or-2\n",
            row + b"imsa_pre_sockets result=timeout registration_required=1-or-2\n")
        with self.assertRaises(ContractError):
            reduce_stream(io.BytesIO(data), "reserve")

    def test_wrong_arm(self):
        with self.assertRaises(ContractError):
            reduce_stream(io.BytesIO(stream("send", True)), "reserve")

    def test_duplicate_set(self):
        data = stream("send", True)
        needle = b"imss_registration_enable arm=send phase=set"
        line = next(line for line in data.splitlines(keepends=True)
                    if line.startswith(needle))
        with self.assertRaises(ContractError):
            reduce_stream(io.BytesIO(data.replace(line, line + line)), "send")

    def test_malformed_recognized_line(self):
        data = stream("reserve", False).replace(
            b"value_delta=0\n", b"value_delta=9\n", 1)
        with self.assertRaises(ContractError):
            reduce_stream(io.BytesIO(data), "reserve")

    def test_unterminated_input(self):
        self.assert_contract_code(stream("send", True)[:-1], "send",
            "unterminated-line")

    def test_v3_all_five_endpoints(self):
        progress = stream("send", False).replace(
            b"imsa_registration attempt=5 status=0 qmi_error=0 "
            b"registration=0 technology=1\n",
            b"imsa_registration attempt=5 status=0 qmi_error=0 "
            b"registration=1 technology=1\n",
            1,
        )
        fixtures = (
            (stream("send", True), "send", "registered-voice-ready"),
            (stream("reserve", False), "reserve", "clean-state0-timeout"),
            (target_disconnect_stream("reserve"), "reserve",
                "target-disconnected"),
            (progress, "send", "registration-started-not-voice-ready"),
            (disabled_stream("reserve"), "reserve", "baseline-disabled"),
        )
        for data, arm, endpoint in fixtures:
            with self.subTest(endpoint=endpoint):
                output = reduce_stream(io.BytesIO(data), arm)
                self.assertTrue(output.startswith(
                    "schema=nclear-imss-enable-edge-v3\n"))
                self.assertIn(f"outcome={endpoint}\n", output)
                self.assertEqual(len(output.splitlines()), 12)

    def test_final_imsa_uint32_sentinels_are_observations(self):
        data = stream("reserve", False).replace(
            b"imsa_registration attempt=6 status=0 qmi_error=0 "
            b"registration=0 technology=1\n",
            b"imsa_registration attempt=6 status=0 qmi_error=0 "
            b"registration=4294967295 technology=3\n",
            1,
        ).replace(
            b"imsa_voice attempt=6 status=0 qmi_error=0 service=0 "
            b"technology=1\n",
            b"imsa_voice attempt=6 status=0 qmi_error=0 "
            b"service=4294967295 technology=4294967295\n",
            1,
        )
        output = reduce_stream(io.BytesIO(data), "reserve")
        self.assertIn("imsa_registration_max=0\n", output)
        self.assertIn("imsa_state1_seen=0\n", output)
        self.assertIn("imsa_state2_seen=0\n", output)
        self.assertIn("imsa_voice_ready_wwan=0\n", output)
        self.assertIn("outcome=clean-state0-timeout\n", output)

    def test_final_imsa_technology_domain_is_zero_through_three(self):
        source = stream("reserve", False)
        for technology in range(4):
            with self.subTest(technology=technology):
                data = source.replace(
                    b"imsa_registration attempt=4 status=0 qmi_error=0 "
                    b"registration=0 technology=1\n",
                    ("imsa_registration attempt=4 status=0 qmi_error=0 "
                     f"registration=0 technology={technology}\n").encode(),
                    1,
                ).replace(
                    b"imsa_voice attempt=4 status=0 qmi_error=0 service=0 "
                    b"technology=1\n",
                    ("imsa_voice attempt=4 status=0 qmi_error=0 service=0 "
                     f"technology={technology}\n").encode(),
                    1,
                )
                output = reduce_stream(io.BytesIO(data), "reserve")
                self.assertIn("outcome=clean-state0-timeout\n", output)
        self.assert_contract_code(source.replace(
            b"imsa_voice attempt=4 status=0 qmi_error=0 service=0 "
            b"technology=1\n",
            b"imsa_voice attempt=4 status=0 qmi_error=0 service=0 "
            b"technology=4\n",
            1,
        ), "reserve", "final-row")

    def test_pre_imsa_technology_domain_matches_producer(self):
        source = stream("send", True)
        original = (
            b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
            b"registration=1 technology=1 registration_present=1\n"
        )
        for registration, technology in ((1, 2), (2, 3)):
            with self.subTest(registration=registration,
                    technology=technology):
                replacement = (
                    "imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
                    f"registration={registration} technology={technology} "
                    "registration_present=1\n"
                ).encode()
                output = reduce_stream(io.BytesIO(
                    source.replace(original, replacement, 1)), "send")
                self.assertIn("outcome=registered-voice-ready\n", output)
        self.assert_contract_code(source.replace(
            original,
            b"imsa_pre_sockets attempt=0 status=0 qmi_error=0 "
            b"registration=1 technology=4 registration_present=1\n",
            1,
        ), "send", "imsa-pre-row")

    def test_final_imsa_qmi_failures_remain_closed(self):
        source = stream("reserve", False)
        for old, new in (
            (b"imsa_registration attempt=4 status=0 qmi_error=0",
                b"imsa_registration attempt=4 status=1 qmi_error=0"),
            (b"imsa_voice attempt=4 status=0 qmi_error=0",
                b"imsa_voice attempt=4 status=0 qmi_error=1"),
        ):
            with self.subTest(new=new):
                self.assert_contract_code(source.replace(old, new, 1),
                    "reserve", "final-row")

    def test_source_derived_pre_call_tick_subsequences(self):
        fixtures = (
            ((), 1), ((), 2), ((), 3),
            ((0,), 1), ((1,), 2), ((2,), 3),
            ((0, 1), 2), ((0, 2), 3), ((1, 2), 3),
            ((0, 1, 2), 3),
        )
        for ticks, first_tick in fixtures:
            with self.subTest(ticks=ticks, first_tick=first_tick):
                data = with_pre_call_ticks(
                    stream("reserve", False, first_tick=first_tick), ticks)
                output = reduce_stream(io.BytesIO(data), "reserve")
                self.assertIn("outcome=clean-state0-timeout\n", output)

    def test_pre_call_ticks_reject_duplicates_order_domain_and_boundary(self):
        fixtures = (
            ((0, 0), 1),
            ((2, 1), 3),
            ((-1,), 1),
            ((3,), 3),
            ((1,), 1),
            ((2,), 2),
        )
        for ticks, first_tick in fixtures:
            with self.subTest(ticks=ticks, first_tick=first_tick):
                data = with_pre_call_ticks(
                    stream("reserve", False, first_tick=first_tick), ticks)
                self.assert_contract_code(data, "reserve",
                    "wrapper-pre-ticks")

    def test_one_line_ending_parser_accepts_lf_or_crlf(self):
        source = stream("reserve", False)
        lf = reduce_stream(io.BytesIO(source), "reserve")
        crlf = reduce_stream(io.BytesIO(source.replace(b"\n", b"\r\n")),
            "reserve")
        self.assertEqual(lf, crlf)

    def test_one_line_ending_parser_rejects_mixed_or_internal_endings(self):
        source = stream("reserve", False)
        crlf = source.replace(b"\n", b"\r\n")
        fixtures = (
            source.replace(b"noise\n", b"no\rise\n", 1),
            source.replace(b"noise\n", b"noise\r\n", 1),
            crlf.replace(
                b"imss_registration_enable arm=reserve phase=wait "
                b"result=complete interval_ms=250\r\n",
                b"imss_registration_enable arm=reserve phase=wait "
                b"result=complete interval_ms=250\n",
                1,
            ),
        )
        for index, data in enumerate(fixtures):
            with self.subTest(index=index):
                self.assert_contract_code(data, "reserve", "line-ending")

    def test_restored_stream_and_line_bounds(self):
        self.assertEqual(reducer.MAX_INPUT_BYTES, 64 * 1024 * 1024)
        self.assertEqual(reducer.MAX_LINE_BYTES, 64 * 1024)
        source = stream("reserve", False)
        at_limit = source.replace(b"noise\n",
            b"x" * (reducer.MAX_LINE_BYTES - 1) + b"\n", 1)
        self.assertIn("outcome=clean-state0-timeout", reduce_stream(
            io.BytesIO(at_limit), "reserve"))
        over_limit = source.replace(b"noise\n",
            b"x" * reducer.MAX_LINE_BYTES + b"\n", 1)
        self.assert_contract_code(over_limit, "reserve", "line-shape")

    def test_stderr_codes_are_closed_and_never_echo_exceptions(self):
        code_shape = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
        self.assertTrue(CONTRACT_CODES)
        self.assertTrue(all(code_shape.fullmatch(code)
            for code in CONTRACT_CODES))

        class BinaryStdin:
            def __init__(self, data: bytes):
                self.buffer = io.BytesIO(data)

        cases = (
            (None, stream("reserve", False)[:-1],
                "unterminated-line", 1),
            (OSError("private errno and raw"), b"", "io-error", 1),
            (ValueError("private value and raw"), b"", "value-error", 1),
        )
        for side_effect, data, code, expected_status in cases:
            with self.subTest(code=code):
                stdout = io.StringIO()
                stderr = io.StringIO()
                patcher = (mock.patch.object(reducer, "reduce_stream",
                    side_effect=side_effect) if side_effect is not None else
                    mock.patch.object(reducer, "reduce_stream",
                        wraps=reduce_stream))
                with patcher, mock.patch.object(reducer.sys, "stdin",
                        BinaryStdin(data)), redirect_stdout(stdout), \
                        redirect_stderr(stderr):
                    status = reducer.main(["reduce", "reserve"])
                self.assertEqual(status, expected_status)
                self.assertEqual(stdout.getvalue(), "")
                self.assertEqual(stderr.getvalue(),
                    f"imss_enable_contract code={code}\n")
                self.assertNotIn("private", stderr.getvalue())

        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            status = reducer.main(["reduce"])
        self.assertEqual(status, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertEqual(stderr.getvalue(),
            "imss_enable_contract code=invocation\n")


if __name__ == "__main__":
    unittest.main()
