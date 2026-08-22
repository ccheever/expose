import io
import unittest

from tools.rung17b.reduce_nclear_imss_enable import ContractError, reduce_stream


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
        f"{key}=0" for key in CELL_FIELDS) + "\n").encode()


def stream(arm: str, ready: bool) -> bytes:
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
    return b"".join(lines)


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
    return b"".join(lines)


class ReducerTests(unittest.TestCase):
    def test_send_ready(self):
        output = reduce_stream(io.BytesIO(stream("send", True)), "send")
        self.assertIn("set_requests=1\n", output)
        self.assertIn("outcome=registered-voice-ready\n", output)

    def test_reserve_clean_timeout(self):
        output = reduce_stream(io.BytesIO(stream("reserve", False)), "reserve")
        self.assertIn("set_requests=0\n", output)
        self.assertIn("outcome=clean-state0-timeout\n", output)

    def test_disabled_requires_terminal(self):
        output = reduce_stream(io.BytesIO(disabled_stream("reserve")),
            "reserve")
        self.assertIn("outcome=baseline-disabled\n", output)
        self.assertIn("imsa_pre_attempts=0\n", output)
        self.assertEqual(len(output.splitlines()), 12)
        with self.assertRaises(ContractError):
            reduce_stream(io.BytesIO(disabled_stream("reserve", False)),
                "reserve")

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
        with self.assertRaises(ContractError):
            reduce_stream(io.BytesIO(stream("send", True)[:-1]), "send")


if __name__ == "__main__":
    unittest.main()
