#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

from tools.rung17b import nclear_ims_admission as admission
from tools.rung17b import reduce_nclear_native_ims as reducer


REPO = Path(__file__).resolve().parents[2]
QMI = REPO / "src/phase0/nothing-builtin-init/payload/expose-qmi-cellular.c"
QMI_WDS_WIRE = (
    REPO / "src/phase0/nothing-builtin-init/payload/expose-qmi-wds-wire.h"
)
RC = REPO / "src/phase0/nothing-builtin-init/payload/expose-rung17b-n-clear-ims-diagnostic-target.rc"
BUILDER = REPO / "scripts/build-nothing-phone-nclear-rung17-cellular-probe-from-acm163.sh"
KERNEL_BUILDER = REPO / "scripts/build-nothing-phone-source-kernel-boot-probe.sh"
RUNNER = REPO / "scripts/run-n-clear-rung17b-ims-diagnostic.sh"
REDUCER = REPO / "tools/rung17b/reduce_nclear_native_ims.py"
QMI_PDC_WIRE_TEST = REPO / "tools/rung17b/test_qmi_pdc_wire.c"
QMI_WDS_WIRE_TEST = REPO / "tools/rung17b/test_qmi_wds_wire.c"


def v17_downstream_failure(
    body: bytes,
    *,
    pre_strategy: str = "query-imsa-registration-60x1s",
    pre_status: int = 0,
    legacy_nas_attempts: int = 0,
    final_transaction: int | None = None,
) -> bytes:
    """Append the exact privacy-safe v17 downstream-failure join."""
    if body.endswith(b"\n"):
        body = body[:-1]
    if pre_status == 0:
        query = pre_strategy == "query-imsa-registration-60x1s"
        post_delay, slots, checkpoints, wds_drains = 1, 60, 61, 2
        requests = successes = present = 60 if query else 0
        transaction_delta = 60 if query else 0
        expected_final = 63 if query else 3
    elif pre_status == 3:
        post_delay = slots = checkpoints = wds_drains = 0
        requests = successes = present = transaction_delta = 0
        expected_final = 0 if final_transaction is None else final_transaction
    else:
        raise ValueError("only downstream-reachable PRE statuses are valid")
    if final_transaction is None:
        final_transaction = expected_final
    return body + (
        " pre_strategy=" + pre_strategy
        + f" imsa_pre_window_status={pre_status}"
        + f" imsa_pre_post_delay={post_delay}"
        + f" imsa_pre_slots_completed={slots}"
        + f" imsa_pre_drain_checkpoints={checkpoints}"
        + f" ims_wds_pre_window_drains={wds_drains}"
        + f" imsa_pre_registration_requests={requests}"
        + f" imsa_pre_response_successes={successes}"
        + f" imsa_pre_registration_present={present}"
        + " imsa_pre_registration_nonzero=0"
        + f" imsa_pre_transaction_delta={transaction_delta}"
        + " ims_wds_pre_window_transaction_delta=0"
        + f" imsa_pre_final_transaction={final_transaction}"
        + f" legacy_nas_attempts={legacy_nas_attempts}\n"
    ).encode("ascii")


class NclearImsDiagnosticTest(unittest.TestCase):
    def test_builder_gates_and_hashes_pdc_wire_harness(self) -> None:
        builder = BUILDER.read_text(encoding="utf-8")
        self.assertIn(
            'QMI_PDC_WIRE_TEST="$REPO_ROOT/tools/rung17b/test_qmi_pdc_wire.c"',
            builder,
        )
        self.assertIn('require_file "$QMI_PDC_WIRE_TEST"', builder)
        gate_start = builder.index(
            '"$HOST_CC" -std=c11 -O2 -Wall -Wextra -Werror -pedantic \\\n'
            '    -o "$tmp_lifecycle_dir/test-qmi-pdc-wire"'
        )
        gate_end = builder.index(
            '\n\n[ ! -e "$NEW_ROOT" ]', gate_start
        )
        gate = builder[gate_start:gate_end]
        self.assertIn('"$QMI_PDC_WIRE_TEST"', gate)
        self.assertIn(
            'grep -Fqx \'qmi_pdc_wire_tests=PASS\'', gate
        )
        manifest_start = builder.index(
            'sha256sum \\\n', builder.index('rung17-build-identity.txt')
        )
        manifest_end = builder.index(
            '\nif [ -n "$RUNG17B_PUBLIC_TEST_DIAL" ]', manifest_start
        )
        self.assertIn(
            '    "$QMI_PDC_WIRE_TEST" \\\n',
            builder[manifest_start:manifest_end],
        )

        compiler = shutil.which("cc")
        self.assertIsNotNone(compiler)
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / "test-qmi-pdc-wire"
            compile_result = subprocess.run(
                [
                    compiler,
                    "-std=c11",
                    "-O2",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    "-pedantic",
                    str(QMI_PDC_WIRE_TEST),
                    "-o",
                    str(executable),
                ],
                cwd=REPO,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(compile_result.returncode, 0, compile_result.stderr)
            run_result = subprocess.run(
                [str(executable)],
                cwd=REPO,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(run_result.returncode, 0, run_result.stderr)
            self.assertEqual(run_result.stdout, "qmi_pdc_wire_tests=PASS\n")

    def test_nas_limit_system_info_request_has_complete_u64_tlv(self) -> None:
        source = QMI.read_text(encoding="utf-8")
        start = source.index("static int bootstrap_nas(")
        end = source.index("\n}\n\nstatic int bootstrap_wds(", start) + 2
        function = source[start:end]

        self.assertEqual(function.count('"nas-system-info"'), 1)
        self.assertIn(
            'bootstrap_checked_request(client, "nas-system-info", 0x0070,\n'
            "            system_info, sizeof(system_info)) != 0",
            function,
        )
        event = function.index('"nas-event"')
        system_info = function.index('"nas-system-info"')
        indications = function.index('"nas-indications"')
        self.assertLess(event, system_info)
        self.assertLess(system_info, indications)

        compiler = shutil.which("cc")
        self.assertIsNotNone(compiler)
        harness = "\n\n".join(
            (
                r"""
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define ARRAY_SIZE(array) (sizeof(array) / sizeof((array)[0]))

struct qmi_client {
    int fd;
};

static const char *const expected_domains[] = {
    "nas-bind", "nas-serving", "nas-signal", "nas-event",
    "nas-system-info", "nas-indications", "nas-dual-standby",
    "nas-query-cc", "nas-query-4d", "nas-query-ac", "nas-query-31",
    "nas-query-43a", "nas-query-43b", "nas-query-150",
    "nas-query-7e", "nas-query-7c",
};
static const uint16_t expected_messages[] = {
    0x0045, 0x0034, 0x006c, 0x0002, 0x0070, 0x0003, 0x0075,
    0x00cc, 0x004d, 0x00ac, 0x0031, 0x0043, 0x0043, 0x0150,
    0x007e, 0x007c,
};
static const size_t expected_lengths[] = {
    4, 0, 106, 4, 11, 72, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0,
};
static const uint8_t expected_system_info[] = {
    0x01, 0x08, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00,
};

_Static_assert(ARRAY_SIZE(expected_domains) == 16u,
    "NAS request schedule changed");
_Static_assert(ARRAY_SIZE(expected_messages) == ARRAY_SIZE(expected_domains),
    "NAS request IDs and domains diverged");
_Static_assert(ARRAY_SIZE(expected_lengths) == ARRAY_SIZE(expected_domains),
    "NAS request lengths and domains diverged");
_Static_assert(sizeof(expected_system_info) == 11u,
    "NAS 0x0070 TLV must occupy eleven bytes");

static size_t calls;
static int fixture_failed;

static int client_open(struct qmi_client *client, int service) {
    if (client->fd != -1 || service != 3) fixture_failed = 1;
    client->fd = 17;
    return 0;
}

static int bootstrap_checked_request(struct qmi_client *client,
        const char *domain, uint16_t message, const uint8_t *request,
        size_t request_length) {
    size_t index = calls++;

    if (client->fd != 17 || index >= ARRAY_SIZE(expected_domains)) {
        fixture_failed = 1;
        return 0;
    }
    if (strcmp(domain, expected_domains[index]) != 0 ||
            message != expected_messages[index] ||
            request_length != expected_lengths[index] ||
            ((request == NULL) != (request_length == 0u))) {
        fixture_failed = 1;
    }
    if (index == 4u &&
            (request_length != sizeof(expected_system_info) ||
             memcmp(request, expected_system_info,
                 sizeof(expected_system_info)) != 0)) {
        fixture_failed = 1;
    }
    return 0;
}
""".strip(),
                function,
                r"""
int main(void) {
    struct qmi_client client = { .fd = -1 };

    if (expected_system_info[0] != 0x01u ||
            ((size_t)expected_system_info[1] |
             ((size_t)expected_system_info[2] << 8)) !=
                sizeof(expected_system_info) - 3u) return 1;
    if (bootstrap_nas(&client, 0u, 1) != 0) return 2;
    if (fixture_failed) return 3;
    if (calls != ARRAY_SIZE(expected_domains)) return 4;
    puts("nas-system-info-wire-ok");
    return 0;
}
""".strip(),
            )
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            harness_path = root / "test-nas-system-info-wire.c"
            executable = root / "test-nas-system-info-wire"
            harness_path.write_text(harness + "\n", encoding="utf-8")
            compile_result = subprocess.run(
                [
                    compiler,
                    "-std=c11",
                    "-O2",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    "-pedantic",
                    str(harness_path),
                    "-o",
                    str(executable),
                ],
                cwd=REPO,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(compile_result.returncode, 0, compile_result.stderr)
            run_result = subprocess.run(
                [str(executable)],
                cwd=REPO,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(run_result.returncode, 0, run_result.stderr)
            self.assertEqual(
                run_result.stdout,
                "bootstrap_nas subscription=0 full=1\n"
                "nas-system-info-wire-ok\n",
            )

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

    def test_targetless_pdc_qms_diagnostic_split_blocks_only_call_credit(
        self,
    ) -> None:
        source = QMI.read_text(encoding="utf-8")
        wire = QMI_WDS_WIRE.read_text(encoding="utf-8")
        builder = BUILDER.read_text(encoding="utf-8")

        self.assertIn(
            "struct expose_qmi_wds_pdc_qms_contract {\n"
            "    int bootstrap_result;\n"
            "    int call_target_admission_result;\n"
            "};",
            wire,
        )
        self.assertIn(
            "expose_qmi_wds_pdc_qms_contract_result(int bootstrap_result,",
            wire,
        )
        self.assertIn("expose_qmi_wds_pdc_qms_bootstrap_ok(", wire)
        self.assertIn("expose_qmi_wds_pdc_qms_call_admitted(", wire)

        bootstrap_start = source.index(
            "static struct expose_qmi_wds_pdc_qms_contract "
            "bootstrap_pdc_qms("
        )
        bootstrap_end = source.index(
            "\n}\n\n#ifndef EXPOSE_RUNG17B_CALL_ENABLED", bootstrap_start
        )
        bootstrap = source[bootstrap_start:bootstrap_end]
        targetless_start = bootstrap.index(
            "#ifdef EXPOSE_RUNG17B_PUBLIC_TEST_DIAL"
        )
        targetless_end = bootstrap.index("#endif", targetless_start)
        targetless = bootstrap[targetless_start:targetless_end]
        self.assertIn(
            'puts("pdc_qms result=target_selector_unset '
            'call_admission=blocked");',
            targetless,
        )
        self.assertNotIn("bootstrap_result =", targetless)
        self.assertNotIn("target_selector_result =", targetless)
        self.assertIn(
            "return expose_qmi_wds_pdc_qms_contract_result(bootstrap_result,",
            bootstrap,
        )

        main = source[source.index("int main(void)") :]
        assignment = main.index(
            "pdc_qms_contract = bootstrap_pdc_qms(&pdc_qms_control);"
        )
        bootstrap_projection = main.index(
            "pdc_qms_init = pdc_qms_contract.bootstrap_result;", assignment
        )
        call_projection = main.index(
            "pdc_qms_call_admission =\n"
            "        expose_qmi_wds_pdc_qms_call_admitted(&pdc_qms_contract) "
            "? 0 : 1;",
            bootstrap_projection,
        )
        self.assertLess(assignment, bootstrap_projection)
        self.assertLess(bootstrap_projection, call_projection)
        gate_start = main.index("voice_prerequisites_ok =", call_projection)
        gate_end = main.index('printf("voice_dial_gate ', gate_start)
        gate = main[gate_start:gate_end]
        self.assertIn(
            "pdc_qms_init == 0 && pdc_qms_call_admission == 0", gate
        )
        fixed_start = main.index("final_observation_contract =", gate_end)
        fixed_end = main.index(
            "imsa_status = run_imsa_fixed_final_observation", fixed_start
        )
        fixed = main[fixed_start:fixed_end]
        self.assertIn(
            ".bootstrap_pdc_qms_ok =\n"
            "            expose_qmi_wds_pdc_qms_bootstrap_ok("
            "&pdc_qms_contract)",
            fixed,
        )
        self.assertNotIn("pdc_qms_call_admission", fixed)

        diagnostic_start = builder.index(
            'elif [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then'
        )
        diagnostic_end = builder.index(
            '\nfi\n"$AARCH64_CC"', diagnostic_start
        )
        diagnostic_flags = builder[diagnostic_start:diagnostic_end]
        self.assertIn(
            '-DEXPOSE_RUNG17B_PUBLIC_TEST_DIAL="DIAGNOSTIC-NO-DIAL"',
            diagnostic_flags,
        )
        self.assertIn(
            "-DEXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY=1",
            diagnostic_flags,
        )
        self.assertNotIn("EXPOSE_RUNG17B_CALL_ENABLED", diagnostic_flags)
        self.assertNotIn("EXPOSE_RUNG17B_PDC_TARGET_SELECTOR", diagnostic_flags)
        self.assertIn(
            "#define EXPOSE_RUNG17B_PDC_TARGET_SELECTOR (-1)", source
        )

        compiler = shutil.which("cc")
        self.assertIsNotNone(compiler)
        harness = r"""
#include <stdio.h>
#include "expose-qmi-wds-wire.h"

int main(void) {
    struct expose_qmi_wds_pdc_qms_contract targetless =
        expose_qmi_wds_pdc_qms_contract_result(0, -1, 0);
    struct expose_qmi_wds_pdc_qms_contract admitted =
        expose_qmi_wds_pdc_qms_contract_result(0, 2, 0);
    struct expose_qmi_wds_pdc_qms_contract target_failed =
        expose_qmi_wds_pdc_qms_contract_result(0, 2, 1);
    struct expose_qmi_wds_pdc_qms_contract bootstrap_failed =
        expose_qmi_wds_pdc_qms_contract_result(1, 2, 0);

    if (!expose_qmi_wds_pdc_qms_bootstrap_ok(&targetless)) return 1;
    if (expose_qmi_wds_pdc_qms_call_admitted(&targetless)) return 2;
    if (!expose_qmi_wds_pdc_qms_bootstrap_ok(&admitted)) return 3;
    if (!expose_qmi_wds_pdc_qms_call_admitted(&admitted)) return 4;
    if (!expose_qmi_wds_pdc_qms_bootstrap_ok(&target_failed)) return 5;
    if (expose_qmi_wds_pdc_qms_call_admitted(&target_failed)) return 6;
    if (expose_qmi_wds_pdc_qms_bootstrap_ok(&bootstrap_failed)) return 7;
    if (expose_qmi_wds_pdc_qms_call_admitted(&bootstrap_failed)) return 8;
    puts("pdc-qms-split-ok");
    return 0;
}
""".strip()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            harness_path = root / "test-pdc-qms-split.c"
            executable = root / "test-pdc-qms-split"
            harness_path.write_text(harness + "\n", encoding="utf-8")
            compile_result = subprocess.run(
                [
                    compiler,
                    "-std=c11",
                    "-O2",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    "-pedantic",
                    "-I",
                    str(QMI.parent),
                    str(harness_path),
                    "-o",
                    str(executable),
                ],
                cwd=REPO,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(compile_result.returncode, 0, compile_result.stderr)
            run_result = subprocess.run(
                [str(executable)],
                cwd=REPO,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(run_result.returncode, 0, run_result.stderr)
            self.assertEqual(run_result.stdout, "pdc-qms-split-ok\n")

    def test_qmi_joins_syshealth_writer_before_terminal_record(self) -> None:
        source = QMI.read_text(encoding="utf-8")
        self.assertIn("static int start_syshealth_server(pid_t *pid_out)", source)
        self.assertIn("static int stop_syshealth_server(pid_t pid)", source)
        self.assertIn("sigaction(SIGTERM, &action, NULL)", source)
        stop_function = source[
            source.index("static int stop_syshealth_server(pid_t pid)") :
            source.index("\nstatic int set_timeout(")
        ]
        self.assertGreaterEqual(stop_function.count("kill(pid, SIGTERM)"), 2)
        main = source[source.index("int main(") :]
        start = main.index("syshealth = start_syshealth_server(&syshealth_pid);")
        stop = main.index("syshealth = stop_syshealth_server(syshealth_pid);")
        terminal = main.index('printf("qmi_cellular_done ')
        self.assertLess(start, stop)
        self.assertLess(stop, terminal)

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

    def test_post_dfs_settings_uses_the_retained_ims_owner(self) -> None:
        source = QMI.read_text(encoding="utf-8")
        main = source[source.index("int main(void)") :]
        start = main.index(
            "run_wds_ims(&ims_wds_client, &ims_qos_client, &ims_qos,"
        )
        dfs = main.index("bootstrap_dfs_policy(&dfs_policy_client)", start)
        late = main.index("read_ims_owner_settings_post_dfs(", dfs)
        late_call = main[late : main.index(");", late) + 2]
        self.assertRegex(
            late_call,
            r"\Aread_ims_owner_settings_post_dfs\(\s*"
            r"&ims_wds_client,\s*&ims_wds_connected\);\Z",
        )
        sample = main.index("wait_imsa_registration_started(", late)
        sample_call = main[sample : main.index(": 1;", sample) + 4]
        self.assertRegex(
            sample_call,
            r"\Await_imsa_registration_started\(\s*"
            r"&imsa_secondary,\s*&imsa_pre_stats\)\s*:\s*1;\Z",
        )
        self.assertLess(start, dfs)
        self.assertLess(dfs, late)
        self.assertLess(late, sample)
        helper_start = source.index(
            "static int read_ims_owner_settings_post_dfs("
        )
        helper_end = source.index("\n}\n#endif", helper_start)
        helper = source[helper_start:helper_end]
        self.assertIn("qmi_request_observed(client, 0x002d", helper)
        self.assertIn("observe_ims_wds_connected_indication", helper)
        self.assertIn("connected_observation->failed", helper)
        self.assertIn(
            'printf("ims_wds phase=settings-post-dfs-diagnostic '
            'owner=ims-ipv6 transaction=%u status=0 qmi_error=0\\n"',
            helper,
        )
        self.assertNotIn("print_hex", helper)

    def test_pre_window_registration_presence_does_not_alias_uint32_max(
        self,
    ) -> None:
        source = QMI.read_text(encoding="utf-8")
        wait_start = source.index("static int wait_imsa_registration_started(")
        wait_end = source.index("\n}\n", wait_start) + 3
        wait = source[wait_start:wait_end]
        self.assertIn(
            "registration_present = parse_imsa_u32_tlv(response,\n"
            "                response_length, 0x12, &registration) == 0;",
            wait,
        )
        self.assertIn(
            "record_imsa_pre_window_registration(stats,\n"
            "                registration_present, registration);",
            wait,
        )
        self.assertIn(
            'printf("imsa_pre_sockets attempt=%d status=%d qmi_error=%u '
            'registration=%u technology=%u registration_present=%d\\n",\n'
            "            attempt, result, error, registration, technology,\n"
            "            registration_present);",
            wait,
        )
        self.assertIn(
            "if (result == 0 && registration_present &&\n"
            "                (registration == 1 || registration == 2)) {",
            wait,
        )

        def c_function(signature: str) -> str:
            start = source.index(signature)
            end = source.index("\n}\n", start) + 2
            return source[start:end]

        header_start = source.index("struct qmi_header {")
        header_end = source.index("\n};", header_start) + 3
        stats_start = source.index("struct imsa_pre_window_stats {")
        helper_end = source.index(
            "\n}\n", source.index(
                "static void record_imsa_pre_window_registration(", stats_start
            )
        ) + 2
        harness = "\n\n".join(
            (
                "#include <stdint.h>\n#include <stddef.h>\n#include <stdio.h>",
                source[header_start:header_end],
                c_function("static uint16_t get_le16("),
                c_function("static uint32_t get_le32("),
                c_function("static int parse_imsa_u32_tlv("),
                source[stats_start:helper_end],
                r"""
int main(void) {
    static const uint8_t missing_registration[] = {
        0x02, 0x01, 0x00, 0x20, 0x00, 0x07, 0x00,
        0x14, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00,
    };
    static const uint8_t present_uint32_max[] = {
        0x02, 0x01, 0x00, 0x20, 0x00, 0x07, 0x00,
        0x12, 0x04, 0x00, 0xff, 0xff, 0xff, 0xff,
    };
    struct imsa_pre_window_stats stats = { 0 };
    uint32_t missing_value = UINT32_MAX;
    uint32_t present_value = UINT32_MAX;
    int missing_present = parse_imsa_u32_tlv(missing_registration,
        sizeof(missing_registration), 0x12, &missing_value) == 0;
    int max_present = parse_imsa_u32_tlv(present_uint32_max,
        sizeof(present_uint32_max), 0x12, &present_value) == 0;

    if (missing_present != 0 || missing_value != UINT32_MAX) return 1;
    record_imsa_pre_window_registration(&stats, missing_present,
        missing_value);
    if (stats.registration_present != 0u ||
            stats.registration_nonzero != 0u) return 2;
    if (max_present != 1 || present_value != UINT32_MAX) return 3;
    record_imsa_pre_window_registration(&stats, max_present, present_value);
    if (stats.registration_present != 1u ||
            stats.registration_nonzero != 1u) return 4;
    puts("presence-sentinel-ok");
    return 0;
}
""".strip(),
            )
        )
        compiler = shutil.which("cc")
        self.assertIsNotNone(compiler)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            harness_path = root / "test-imsa-pre-window-presence.c"
            executable = root / "test-imsa-pre-window-presence"
            harness_path.write_text(harness + "\n", encoding="utf-8")
            compile_result = subprocess.run(
                [
                    compiler,
                    "-std=c11",
                    "-O2",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    "-pedantic",
                    str(harness_path),
                    "-o",
                    str(executable),
                ],
                cwd=REPO,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(compile_result.returncode, 0, compile_result.stderr)
            run_result = subprocess.run(
                [str(executable)],
                cwd=REPO,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(run_result.returncode, 0, run_result.stderr)
            self.assertEqual(run_result.stdout, "presence-sentinel-ok\n")

    def test_sole_post_dfs_settings_defers_the_only_read_and_link(self) -> None:
        source = QMI.read_text(encoding="utf-8")
        function_start = source.index("static int run_wds_ims(")
        function_end = source.index("\nfailed:", function_start)
        function = source[function_start:function_end]
        deferred = function.index(
            'ims_wds phase=settings-deferred-diagnostic owner=ims-ipv6 '
            'next_transaction=7 status=deferred-until-post-dfs'
        )
        immediate_request = function.index(
            "qmi_request_observed(client, 0x002d", deferred
        )
        self.assertIn(
            "#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS",
            function,
        )
        self.assertIn(
            'ims_wds result=owner-connected ipv4_fd=%d ipv6_fd=%d '
            'mux=2 family=ipv6 subscription=secondary interface=%s '
            'link=deferred',
            function,
        )
        self.assertLess(deferred, immediate_request)
        self.assertIn("if (settings_transaction != 7u) goto failed;", function)

        helper_start = source.index(
            "static int read_ims_owner_settings_post_dfs("
        )
        helper_end = source.index("\n}\n#endif", helper_start)
        helper = source[helper_start:helper_end]
        txn7 = helper.index("if (settings_transaction != 7u) return 1;")
        request = helper.index("qmi_request_observed(client, 0x002d")
        parse = helper.index("parse_wds_ipv6_settings(response, response_length)")
        configure = helper.index("configure_ims_link()")
        settings_marker = helper.index("settings-post-dfs-diagnostic")
        link_marker = helper.index("link-configured-post-dfs-diagnostic")
        self.assertLess(txn7, request)
        self.assertLess(request, parse)
        self.assertLess(parse, configure)
        self.assertLess(configure, settings_marker)
        self.assertLess(settings_marker, link_marker)

        main = source[source.index("int main(void)") :]
        late_call = main.index("read_ims_owner_settings_post_dfs(")
        late_failure = main.index("if (post_dfs_settings_result != 0)", late_call)
        late_end = main.index("\n        }", late_failure)
        self.assertIn("ims_wds = 1;", main[late_failure:late_end])

        top = source[: source.index("#ifndef AF_QIPCRTR")]
        self.assertIn(
            "defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS)",
            top,
        )
        self.assertIn(
            '!defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED)',
            top,
        )

    def test_passive_connection_variant_observes_both_indication_timings(self) -> None:
        source = QMI.read_text(encoding="utf-8")
        wire = QMI_WDS_WIRE.read_text(encoding="utf-8")
        function_start = source.index("static int run_wds_ims(")
        function_end = source.index("\nfailed:", function_start)
        function = source[function_start:function_end]
        self.assertIn(
            "qmi_request_observed(client, 0x0020, request, request_length",
            function,
        )
        self.assertIn("observe_ims_wds_connected_indication", function)
        self.assertIn(
            "wait_ims_wds_connected_indication(client,\n"
            "        connected_observation, &passive_connect_boundary)",
            function,
        )
        self.assertGreaterEqual(
            function.count("observe_ims_wds_connected_indication"), 2
        )
        main = source[source.index("int main(void)") :]
        self.assertEqual(main.count("validate_ims_wds_continuity_nowait("), 1)
        first_drain = main.index("validate_ims_wds_continuity_nowait(")
        final_query = main.index(
            "query_imsa_voice_ready(&imsa_secondary, &ims_wds_client,"
        )
        self.assertLess(first_drain, final_query)
        first_drain_guard = main.rfind(
            "if (ims_wds == 0 && dfs_policy == 0)", 0, first_drain
        )
        self.assertGreaterEqual(first_drain_guard, 0)
        self.assertIn("if (ims_wds == 0 && dfs_policy == 0)", main)
        self.assertIn(
            "imsa_status = imsa_init == 0 && ims_wds == 0 && dfs_policy == 0 &&",
            main,
        )
        self.assertIn("ims_wds_client.fd >= 0", main)
        self.assertIn("ims_wds_connected.seen == 1u", main)
        self.assertIn("ims_wds_connected.current_connected == 1u", main)
        self.assertIn("!ims_wds_connected.failed ?", main)
        self.assertIn("&ims_wds_connected) : 2;", main)
        query_start = source.index("static int query_imsa_voice_ready(")
        query_end = source.index(
            "\n#ifndef EXPOSE_RUNG17B_IMSA_PRE_SOCKET_ATTEMPTS", query_start
        )
        query = source[query_start:query_end]
        self.assertEqual(query.count("validate_ims_wds_continuity_nowait("), 2)
        self.assertLess(
            query.index('"before-registration"'),
            query.index("qmi_request(client, 0x0020"),
        )
        self.assertGreater(
            query.index('"after-voice"'), query.index('printf("imsa_voice')
        )
        self.assertEqual(query.count("return 2;"), 2)
        self.assertIn("if (attempt + 1 < 16) sleep(3);", query)
        self.assertIn(
            "(imsa_status != 0 && imsa_status != 1)",
            source,
        )
        validator_start = source.index(
            "static int validate_ims_wds_continuity_nowait(",
            source.index("static int observe_ims_wds_connected_indication("),
        )
        validator_end = source.index("\n}\n#endif", validator_start)
        validator = source[validator_start:validator_end]
        self.assertIn("qmi_drain_observed_indications_nowait", validator)
        self.assertIn("observe_ims_wds_recovery_window", validator)
        self.assertIn("report_ims_wds_continuity_invalid", validator)
        recovery_start = source.index(
            "static int observe_ims_wds_recovery_window("
        )
        recovery_end = source.index("\n}\n\nstatic int validate_", recovery_start)
        recovery = source[recovery_start:recovery_end]
        self.assertIn(
            "sleep(EXPOSE_RUNG17B_IMS_WDS_RECOVERY_WINDOW_SECONDS)",
            recovery,
        )
        self.assertIn(
            "#define EXPOSE_RUNG17B_IMS_WDS_RECOVERY_WINDOW_SECONDS 3u",
            source,
        )
        self.assertEqual(
            recovery.count("qmi_drain_observed_indications_nowait"), 1
        )
        self.assertNotIn("qmi_request", recovery)
        reporter_start = source.index(
            "static int report_ims_wds_continuity_invalid("
        )
        reporter_end = source.index("\n}\n", reporter_start)
        reporter = source[reporter_start:reporter_end]
        self.assertIn("reconfiguration=%u wrong_family=%u recovered=%u", reporter)
        self.assertIn(
            "malformed=%u drain=%u cause_shape=%s basic_end=%s "
            "verbose_type=%s verbose_end=%s bearer_age_5s_bucket=%s",
            reporter,
        )
        for helper in (
            "expose_qmi_wds_cause_shape_name",
            "expose_qmi_wds_basic_end_name",
            "expose_qmi_wds_verbose_type_name",
            "expose_qmi_wds_verbose_end_name",
            "expose_qmi_wds_first_nonconnected_age_bucket_name",
        ):
            self.assertIn(helper, reporter)
        self.assertIn("if (settings_transaction != 7u) goto failed;", function)
        self.assertIn('"settings-immediate", -1, "response-observer"', function)
        self.assertIn("report_ims_wds_passive_connect_invalid", source)
        self.assertNotIn("connected-indication-invalid", function)
        for reason in (
            "ok",
            "owner-setup",
            "start-transport",
            "start-result",
            "timeout",
            "wire",
            "transport",
            "malformed",
            "not-connected",
            "reconfiguration",
            "wrong-family",
            "transaction-invariant",
            "observer-invariant",
        ):
            self.assertIn(f'return "{reason}";', wire)
        self.assertIn("wait_error == ETIMEDOUT", wire)
        self.assertIn("wait_error == EPROTO || wait_error == EMSGSIZE", wire)
        late_start = source.index("static int read_ims_owner_settings_post_dfs(")
        late_end = source.index("\n}\n#endif", late_start)
        late_helper = source[late_start:late_end]
        self.assertIn('"settings-post-dfs", -1, "response-observer"', late_helper)
        self.assertIn("return 2;", late_helper)
        observer_start = source.index(
            "static int observe_ims_wds_connected_indication("
        )
        observer_end = source.index(
            "\nstatic const char *ims_wds_continuity_status", observer_start
        )
        observer = source[observer_start:observer_end]
        self.assertIn("expose_qmi_wds_connected_observe", observer)
        self.assertIn("packet_length, 6u", observer)
        self.assertIn("observed_ms = monotonic_milliseconds()", observer)
        self.assertNotIn("print_hex", observer)

        self.assertIn("expose_qmi_wds_connected_credit(", function)

        wait_start = source.index(
            "wait_ims_wds_connected_indication(struct qmi_client *client,"
        )
        wait_end = source.index("\n}\n#endif", wait_start)
        wait = source[wait_start:wait_end]
        boundary_tokens = (
            "EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_START_RESPONSE_OBSERVER",
            "EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_START_WAIT",
            "EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_OBSERVATION",
        )
        for token in boundary_tokens:
            self.assertEqual(wait.count(token), 1)
        ordered = tuple(wait.index(token) for token in boundary_tokens)
        self.assertEqual(ordered, tuple(sorted(ordered)))
        self.assertEqual(wait.count("qmi_wait_indication("), 1)
        self.assertLess(
            wait.index("qmi_wait_indication("),
            wait.index("expose_qmi_wds_passive_wait_result(wait_error)"),
        )
        self.assertLess(
            wait.index("EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_OBSERVATION"),
            wait.index("observe_ims_wds_connected_indication("),
        )
        self.assertLess(
            wait.index("observe_ims_wds_connected_indication("),
            wait.rindex("expose_qmi_wds_passive_state_result(observation"),
        )
        self.assertEqual(wait.count("client->transaction"), 2)
        self.assertNotIn("client->transaction =", wait)
        self.assertNotIn("client->transaction++", wait)
        self.assertNotIn("qmi_request", wait)
        self.assertNotIn("sendto", wait)
        self.assertIn(
            "expose_qmi_wds_passive_connect_wait_started(boundary)", source
        )

    def test_v18_pre_window_is_absolute_two_drain_and_receive_matched(
        self,
    ) -> None:
        source = QMI.read_text(encoding="utf-8")
        wire = QMI_WDS_WIRE.read_text(encoding="utf-8")
        native_test = QMI_WDS_WIRE_TEST.read_text(encoding="utf-8")
        top = source[: source.index("#ifndef AF_QIPCRTR")]
        function_start = source.index("static int run_imsa_pre_window(")
        function_end = source.index(
            "\nstatic int observe_imsa_final_indication(", function_start
        )
        function = source[function_start:function_end]

        for constant in (
            "EXPOSE_QMI_IMSA_PRE_WINDOW_SLOTS 60u",
            "EXPOSE_QMI_IMSA_PRE_WINDOW_SLOT_MS 1000u",
            "EXPOSE_QMI_IMSA_PRE_WINDOW_REQUEST_DEADLINE_MS 900u",
            "EXPOSE_QMI_IMSA_PRE_WINDOW_MAX_LATE_MS 100u",
            "EXPOSE_QMI_IMSA_PRE_WINDOW_WINDOW_MS 60000u",
            "EXPOSE_QMI_IMSA_PRE_WINDOW_POST_DELAY_MS 8000u",
            "EXPOSE_QMI_IMSA_PRE_WINDOW_POST_DELAY_OFFSET_MS 68000u",
            "EXPOSE_QMI_IMSA_PRE_WINDOW_DRAIN_CHECKPOINTS 61u",
            "EXPOSE_QMI_IMSA_PRE_WINDOW_WDS_DRAINS 2u",
            "EXPOSE_QMI_IMSA_PRE_WINDOW_IMSA_INDICATION_CAP 64u",
            "EXPOSE_QMI_IMSA_PRE_WINDOW_INITIAL_TRANSACTION 3u",
            "EXPOSE_QMI_IMSA_PRE_WINDOW_IMS_WDS_TRANSACTION 8u",
            "EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE 0",
            "EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_INFRASTRUCTURE_INVALID 1",
            "EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_SEMANTIC_CONTINUITY_INVALID 2",
            "EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED 3",
        ):
            self.assertIn(constant, wire)
        for constant in (
            "EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE 0x0020u",
            "EXPOSE_QMI_IMSA_VOICE_REQUEST_MESSAGE 0x0021u",
            "EXPOSE_QMI_IMSA_BOOTSTRAP_INDICATIONS_REQUEST_MESSAGE 0x0022u",
            "EXPOSE_QMI_IMSA_REGISTRATION_INDICATION_MESSAGE 0x0023u",
            "EXPOSE_QMI_IMSA_SERVICES_INDICATION_MESSAGE 0x0024u",
            "EXPOSE_QMI_IMSA_BOOTSTRAP_BIND_REQUEST_MESSAGE 0x0033u",
        ):
            self.assertIn(constant, wire)
        entry_failure_classes = (
            ("RECEIVE_STOPPED", "receive-stopped"),
            ("RECEIVE_TRANSPORT", "receive-transport"),
            ("PEER_MISMATCH", "peer-mismatch"),
            ("PACKET_OVERSIZE", "packet-oversize"),
            ("WIRE_INVALID", "wire-invalid"),
            ("UNEXPECTED_INDICATION", "unexpected-indication"),
            ("INDICATION_CAP", "indication-cap"),
            (
                "UNEXPECTED_BOOTSTRAP_BIND_RESPONSE",
                "unexpected-bootstrap-bind-response",
            ),
            (
                "UNEXPECTED_BOOTSTRAP_INDICATIONS_RESPONSE",
                "unexpected-bootstrap-indications-response",
            ),
            ("UNEXPECTED_OTHER_RESPONSE", "unexpected-other-response"),
            ("UNEXPECTED_PACKET_TYPE", "unexpected-packet-type"),
        )
        self.assertEqual(
            reducer.ENTRY_IMSA_DRAIN_FAILURE_CLASSES,
            tuple(literal for _symbol, literal in entry_failure_classes),
        )
        for symbol, literal in entry_failure_classes:
            enum_name = "EXPOSE_QMI_IMSA_ENTRY_DRAIN_" + symbol
            self.assertIn(enum_name, wire)
            self.assertIn(enum_name, source)
            self.assertIn(f'return "{literal}";', wire)
        indication_helper_start = wire.index(
            "static inline int expose_qmi_imsa_indication_message_is_expected("
        )
        indication_helper_end = wire.index("\n}\n", indication_helper_start) + 2
        indication_helper = wire[indication_helper_start:indication_helper_end]
        self.assertIn("EXPOSE_QMI_IMSA_REGISTRATION_INDICATION_MESSAGE", indication_helper)
        self.assertIn("EXPOSE_QMI_IMSA_SERVICES_INDICATION_MESSAGE", indication_helper)
        self.assertNotIn("EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE", indication_helper)
        self.assertNotIn("EXPOSE_QMI_IMSA_VOICE_REQUEST_MESSAGE", indication_helper)

        self.assertIn(
            "defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY)", top
        )
        self.assertIn(
            "defined(EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUIET)", top
        )
        self.assertIn(
            '"the pre-window query and quiet strategies are mutually exclusive"',
            top,
        )
        self.assertIn(
            '"v18 requires exactly one pre-window strategy and the quiet final window"',
            top,
        )

        entry_imsa = function.index(
            "receive_result = drain_imsa_pre_nowait(imsa_client,\n"
            "        EXPOSE_QMI_IMSA_PRE_WINDOW_QUIET_RX"
        )
        wds_calls = []
        cursor = 0
        while True:
            position = function.find("drain_imsa_pre_window_wds(", cursor)
            if position < 0:
                break
            wds_calls.append(position)
            cursor = position + 1
        self.assertEqual(len(wds_calls), 2)
        origin = function.index("origin_ms = monotonic_milliseconds();")
        entry_marker = function.index(
            'printf("imsa_pre_window phase=entry strategy=%s'
        )
        self.assertLess(entry_imsa, wds_calls[0])
        self.assertLess(wds_calls[0], origin)
        self.assertLess(origin, entry_marker)

        loop_start = function.index(
            "for (slot = 0u; slot < EXPOSE_QMI_IMSA_PRE_WINDOW_SLOTS; slot++)"
        )
        pre_cutoff_validation = function.rindex(
            "if (!expose_qmi_imsa_pre_window_progress_is_exact(strategy, 0u,",
            loop_start,
            wds_calls[1],
        )
        loop = function[loop_start:pre_cutoff_validation]
        self.assertNotIn("drain_imsa_pre_window_wds(", loop)
        self.assertEqual(loop.count("pump_imsa_pre_until("), 2)
        self.assertEqual(loop.count("qmi_send_request_hardened_nowait("), 1)
        self.assertIn(
            "EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE,\n"
            "                NULL, 0u, &request_transaction",
            loop,
        )
        send = loop.index("qmi_send_request_hardened_nowait(")
        query_guard = loop.rfind(
            "#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY", 0, send
        )
        self.assertGreaterEqual(query_guard, 0)
        self.assertLess(send, loop.index("#endif", send))
        sender_start = source.index(
            "static int qmi_send_request_hardened_nowait("
        )
        sender_end = source.index("\n}\n#endif", sender_start) + 2
        sender = source[sender_start:sender_end]
        sender_guard = source.rfind(
            "#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY",
            0,
            sender_start,
        )
        self.assertGreaterEqual(sender_guard, 0)
        self.assertLess(sender_start, source.index("#endif", sender_start))
        datagram_send = sender.index(
            "sendto(client->fd, request, request_length, MSG_DONTWAIT,"
        )
        full_datagram_check = sender.index(
            "if (!expose_qmi_imsa_pre_window_datagram_complete(request_length,\n"
            "            (ptrdiff_t)sent))"
        )
        transaction_credit = sender.index("client->transaction++;")
        self.assertLess(datagram_send, full_datagram_check)
        self.assertLess(full_datagram_check, transaction_credit)
        self.assertNotIn(
            "sendto(client->fd, request, request_length, 0,", sender
        )
        self.assertIn(
            "slot_start_ms = imsa_pre_deadline(origin_ms,", loop
        )
        self.assertIn(
            "request_deadline_ms = imsa_pre_deadline(origin_ms,", loop
        )
        self.assertIn("slot_end_ms = imsa_pre_deadline(origin_ms,", loop)

        endpoint_drain = loop.index(
            "receive_result = drain_imsa_pre_nowait(imsa_client, strategy,"
        )
        slot_end_check = "if (wait_until_imsa_pre_deadline(slot_end_ms) != 0)"
        self.assertEqual(loop.count(slot_end_check), 2)
        second_lateness_check = loop.index(slot_end_check, endpoint_drain)
        slot_credit = loop.index("progress.slots_completed++;", endpoint_drain)
        slot_marker = loop.index(
            'printf("imsa_pre_window phase=slot strategy=%s', slot_credit
        )
        self.assertLess(endpoint_drain, second_lateness_check)
        self.assertLess(second_lateness_check, slot_credit)
        self.assertLess(slot_credit, slot_marker)

        self.assertLess(pre_cutoff_validation, wds_calls[1])
        terminal_marker = function.index(
            'printf("imsa_pre_window phase=terminal strategy=%s'
        )
        self.assertLess(wds_calls[1], terminal_marker)
        post_cutoff = function[wds_calls[1]:terminal_marker]
        self.assertNotIn("report_imsa_pre_window_invalid(", post_cutoff)
        self.assertNotIn(
            "EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_INFRASTRUCTURE_INVALID",
            post_cutoff,
        )
        self.assertIn(
            "pre_window_status=0 slots_completed=60 "
            "imsa_drain_checkpoints=61 ims_wds_drains=2",
            function,
        )
        self.assertIn(
            "imsa_pre_window phase=post-delay strategy=%s delay_ms=8000 "
            "result=complete",
            function,
        )
        self.assertNotIn("sleep(", function)
        self.assertNotIn("EXPOSE_RUNG17B_IMSA_PRE_SOCKET_ATTEMPTS", function)
        self.assertNotIn("EXPOSE_RUNG17B_IMSA_PRE_SOCKET_INTERVAL_US", function)

        consume_start = source.index(
            "static enum imsa_pre_receive_result "
            "consume_imsa_pre_packet_nowait("
        )
        consume_end = source.index(
            "\nstatic enum imsa_pre_receive_result pump_imsa_pre_until(",
            consume_start,
        )
        consume = source[consume_start:consume_end]
        self.assertIn("if (header->type == 4u)", consume)
        indication_start = consume.index("if (header->type == 4u)")
        indication_end = consume.index("if (header->type != 2u)", indication_start)
        indication_branch = consume[indication_start:indication_end]
        self.assertIn(
            "if (!expose_qmi_imsa_indication_message_is_expected(message_id))",
            indication_branch,
        )
        self.assertNotIn(
            "EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE", indication_branch
        )
        self.assertNotIn(
            "EXPOSE_QMI_IMSA_VOICE_REQUEST_MESSAGE", indication_branch
        )
        self.assertIn(
            "get_le16(&header->message) !=\n"
            "                EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE",
            consume,
        )
        self.assertIn(
            "expose_qmi_imsa_pre_window_credit_indication(\n"
            "                &slot->indications)",
            consume,
        )
        self.assertIn("header->type != 2u", consume)
        self.assertIn(
            "strategy != EXPOSE_QMI_IMSA_PRE_WINDOW_QUERY_REGISTRATION",
            consume,
        )
        self.assertIn("slot->response_seen != 0u", consume)
        self.assertIn(
            "expose_qmi_imsa_pre_window_registration_response(", consume
        )
        self.assertIn(
            " entry_imsa_drain_failure_class=%s "
            "entry_imsa_indications_consumed=%u\\n\"",
            source,
        )
        self.assertIn(
            "if (receive_result == IMSA_PRE_RECEIVE_INVALID_ARGUMENT ||",
            source,
        )
        self.assertIn(
            "return expose_qmi_imsa_indication_message_is_expected(message_id) ?\n"
            "        0 : -1;",
            source,
        )
        self.assertEqual(
            native_test.count(
                "CHECK(expose_qmi_imsa_pre_window_credit_indication("
                "&indications) != 0);"
            ),
            2,
        )
        self.assertGreaterEqual(native_test.count("CHECK(indications == 64u);"), 4)
        self.assertIn("for (index = 0u; index < 32u; index++)", native_test)
        self.assertIn(
            "index < EXPOSE_QMI_IMSA_PRE_WINDOW_IMSA_INDICATION_CAP; index++",
            native_test,
        )

        main = source[source.index("int main(void)") :]
        self.assertIn(
            "int imsa_pre_window_status =\n"
            "        EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED;",
            main,
        )
        pre_call = main.index("imsa_pre_window_status = run_imsa_pre_window(")
        pre_region_end = main.index("dfs_socket_prepare = 1;", pre_call)
        self.assertNotIn(
            "report_imsa_pre_window_invalid(", main[pre_call:pre_region_end]
        )
        self.assertIn(
            "EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE ||\n"
            "                imsa_pre_window_status ==\n"
            "                    EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED",
            main,
        )
        self.assertIn(
            ".pre_window_complete = imsa_pre_window_status ==\n"
            "            EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE",
            main,
        )
        self.assertIn(".entry_imsa_transaction_exact =", main)
        self.assertIn("? 63u : 3u", main)
        self.assertIn("pre-window-incomplete", wire)
        self.assertIn("entry-imsa-transaction-mismatch", wire)
        for obsolete in (
            "pre_samples=",
            "imsa_pre_registration_max=",
            "pre_no_registration_observed",
            "pre_query_success",
            "pre_registration_zero",
            "entry_imsa_transaction_63",
            "pre-window-registration-observed",
            "pre-window-query-failure",
            "pre-window-registration-missing",
            "pre-window-registration-nonzero",
            "entry-imsa-transaction-not-63",
        ):
            self.assertNotIn(obsolete, wire)

    def test_fixed_final_window_is_cadence_matched_and_no_dial(self) -> None:
        source = QMI.read_text(encoding="utf-8")
        wire = QMI_WDS_WIRE.read_text(encoding="utf-8")
        function_start = source.index(
            "static int run_imsa_fixed_final_observation("
        )
        function_end = source.index(
            "\n}\n#endif\n#endif\n\n"
            "#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED",
            function_start,
        ) + 2
        function = source[function_start:function_end]

        for constant in (
            "EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS 16u",
            "EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOT_MS 3000u",
            "EXPOSE_QMI_WDS_FINAL_OBSERVATION_SUBSLOT_MS 1000u",
            "EXPOSE_QMI_WDS_FINAL_OBSERVATION_REQUEST_DEADLINE_MS 900u",
            "EXPOSE_QMI_WDS_FINAL_OBSERVATION_MAX_LATE_MS 100u",
            "EXPOSE_QMI_WDS_FINAL_OBSERVATION_WINDOW_MS 48000u",
            "EXPOSE_QMI_WDS_FINAL_OBSERVATION_WDS_DRAINS 33u",
            "EXPOSE_QMI_WDS_FINAL_OBSERVATION_POLL_COMPLETE 3",
            "EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE 4",
        ):
            self.assertIn(constant, wire)

        entry_drain = function.index(
            "drain_final_observation_wds(ims_wds_client, observation, strategy,\n"
            "            -1, EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_ENTRY"
        )
        origin = function.index("origin_ms = monotonic_milliseconds();")
        entry_marker = function.index(
            'printf("ims_final_observation phase=entry strategy=%s'
        )
        self.assertLess(entry_drain, origin)
        self.assertLess(origin, entry_marker)
        self.assertIn(
            "for (slot = 0u; slot < "
            "EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS; slot++)",
            function,
        )
        self.assertIn("if (slot != 0u)", function)
        self.assertIn(
            "wds_drains != EXPOSE_QMI_WDS_FINAL_OBSERVATION_WDS_DRAINS",
            function,
        )
        self.assertIn(
            "slots_completed != EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS",
            function,
        )
        self.assertIn(
            "ims_wds_client->transaction != initial_wds_transaction",
            function,
        )
        self.assertIn("expected_imsa_delta = 32u", function)
        self.assertIn("expected_imsa_delta = 0u", function)
        self.assertEqual(function.count("qmi_request_observed_until("), 2)
        self.assertNotIn("sendto(", function)
        self.assertNotIn("transaction++", function)

        for request in (
            "qmi_request_observed_until(imsa_client,\n"
            "            EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE",
            "qmi_request_observed_until(imsa_client,\n"
            "            EXPOSE_QMI_IMSA_VOICE_REQUEST_MESSAGE",
        ):
            request_position = function.index(request)
            quiet_guard = function.rfind(
                "#ifndef EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW_QUIET",
                0,
                request_position,
            )
            quiet_guard_end = function.index("#endif", request_position)
            self.assertGreaterEqual(quiet_guard, 0)
            self.assertGreater(quiet_guard_end, request_position)

        self.assertEqual(
            function.count(
                'printf("ims_final_observation phase=slot strategy=%s'
            ),
            2,
        )
        self.assertIn("boundary=slot-start", function)
        self.assertIn("boundary=slot-post-subslots", function)
        self.assertIn(
            'printf("ims_final_observation phase=terminal strategy=%s '
            'pre_strategy=%s '
            'slot=16 boundary=window-end result=complete '
            'final_window_status=0 completion_code=%d slots_completed=16 '
            'wds_drains=33',
            function,
        )

        main = source[source.index("int main(void)") :]
        wds = main.index("run_wds()")
        nas = main.index(
            "query_nas(&nas_serving_observation,\n"
            "        &nas_legacy_registration_one)",
            wds,
        )
        fixed_window = main.index("run_imsa_fixed_final_observation(", nas)
        call = main.index("run_public_test_call(", fixed_window)
        self.assertLess(wds, nas)
        self.assertLess(nas, fixed_window)
        self.assertLess(fixed_window, call)
        self.assertIn(
            "imsa_status != EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE",
            main[fixed_window:],
        )
        self.assertNotIn(
            "imsa_status != EXPOSE_QMI_WDS_FINAL_OBSERVATION_POLL_COMPLETE",
            main[fixed_window:],
        )
        self.assertIn(
            "voice_prerequisites_ok && imsa_status == 0 ?",
            main[fixed_window:call],
        )

    def test_passive_connection_observer_c_contract_executes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            binary = Path(temporary) / "test-qmi-wds-wire"
            subprocess.run(
                [
                    "cc",
                    "-std=c11",
                    "-O2",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    "-o",
                    str(binary),
                    str(QMI_WDS_WIRE_TEST),
                ],
                check=True,
                cwd=REPO,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            result = subprocess.run(
                [str(binary)],
                check=True,
                cwd=REPO,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(result.stdout, "qmi_wds_wire_tests=PASS\n")
            self.assertEqual(result.stderr, "")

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
            "start-qmi-cellular-buffered ims_diagnostic",
            "start-mss-remoteproc mss",
            "wait-qmi-cellular-buffered ims_diagnostic",
        )
        offsets = [text.index(item) for item in ordered]
        self.assertEqual(offsets, sorted(offsets))
        self.assertNotIn("run-exact", text)
        self.assertNotIn("start-agm", text)
        self.assertNotIn("optional:start-qmi-cellular ims_diagnostic", text)
        self.assertNotIn("optional:wait-qmi-cellular ims_diagnostic", text)
        self.assertIn("exact sixty-slot absolute pre-window arm", text)
        self.assertIn("Both arms forbid the reverse-filter owner", text)
        self.assertNotIn("up to sixty one-second", text)
        self.assertNotIn("A separately identified variant", text)

        tool = (
            REPO / "src/phase0/nothing-builtin-init/payload/expose-tool.c"
        ).read_text(encoding="utf-8")
        buffered_start = tool[
            tool.index("static int cmd_start_qmi_cellular_buffered(") :
            tool.index("\nstatic int cmd_start_agm_call_audio(")
        ]
        buffered_wait = tool[
            tool.index("static int cmd_wait_qmi_cellular_buffered(") :
            tool.index("\nstatic int find_named_remoteproc(")
        ]
        self.assertIn("start_bounded_stage0_child_retaining_output", buffered_start)
        self.assertIn("child_argv, out_path, 0,", buffered_start)
        self.assertIn("EXPOSE_QMI_BUFFERED_OUTPUT_MAX_BYTES,\n        1,", buffered_start)
        self.assertIn("&qmi_cellular_buffered_output_fd", buffered_start)
        self.assertNotIn("unlink(out_path)", buffered_start)
        launcher = tool[
            tool.index("static pid_t start_bounded_stage0_child_retaining_output(") :
            tool.index("\nstatic pid_t start_bounded_stage0_child_with_output_limit(")
        ]
        self.assertIn("retire_output_path ? O_EXCL : 0", launcher)
        self.assertIn("if (retire_output_path && unlink(output_path) != 0)", launcher)
        snapshot = tool[
            tool.index("static int emit_regular_fd_to_acm_lossless(") :
            tool.index("\nstatic int stage0_prepare_acm_lease(")
        ]
        self.assertIn("before.st_nlink != 0", snapshot)
        self.assertIn("require_stage0_process_group_quiescent", buffered_wait)
        self.assertIn("emit_regular_fd_to_acm_lossless", buffered_wait)
        self.assertNotIn("emit_tool_output_to_acm", buffered_wait)

    def test_builder_gates_output_on_native_buffered_lifecycle_harness(self) -> None:
        text = BUILDER.read_text(encoding="utf-8")
        self.assertIn('HOST_CC="${HOST_CC:-cc}"', text)
        self.assertIn(
            'STAGE0_LIFECYCLE_TEST="$REPO_ROOT/tools/rung17b/'
            'test_stage0_child_lifecycle.c"',
            text,
        )
        self.assertIn(
            'QMI_WDS_WIRE_TEST="$REPO_ROOT/tools/rung17b/'
            'test_qmi_wds_wire.c"',
            text,
        )
        compile_gate = text.index(
            '"$HOST_CC" -O2 -Wall -Wextra -Werror'
        )
        output_mutation = text.index(
            'mkdir -p "$(dirname "$NEW_ROOT")" "$OUTPUT_DIR/integration-evidence"'
        )
        self.assertLess(compile_gate, output_mutation)
        self.assertIn(
            "grep -Fqx 'stage0_child_lifecycle_tests=PASS'", text
        )
        self.assertIn("grep -Fqx 'qmi_wds_wire_tests=PASS'", text)
        lines = text.splitlines()
        self.assertGreaterEqual(
            sum(
                line.strip().startswith('"$STAGE0_LIFECYCLE_TEST"')
                for line in lines
            ),
            2,
        )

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

    def test_v18_builder_rejects_old_and_mixed_arm_selectors_early(self) -> None:
        cases = (
            {
                "RUNG17B_DIAGNOSTIC_FINAL_OBSERVATION_STRATEGY":
                    "quiet-wds-rx-16x3s",
            },
            {
                "RUNG17B_IMS_DIAGNOSTIC": "1",
                "RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS": "1",
                "RUNG17B_DIAGNOSTIC_PRE_STRATEGY":
                    "query-imsa-registration-60x1s",
                "RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS": "1",
            },
            {
                "RUNG17B_IMS_DIAGNOSTIC": "1",
                "RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS": "1",
                "RUNG17B_DIAGNOSTIC_PRE_STRATEGY": "paired-imsa-16x3s",
            },
        )
        for selectors in cases:
            with self.subTest(selectors=selectors):
                with tempfile.TemporaryDirectory() as temporary:
                    forbidden = Path(temporary) / "must-not-exist"
                    environment = os.environ.copy()
                    environment.update(
                        {
                            "AARCH64_CC": "true",
                            "HOST_CC": "true",
                            "EXPOSE_BUILD_ROOT": str(forbidden),
                            **selectors,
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
        self.assertIn(
            'EXPECTED_PRE_STRATEGY="${EXPECTED_PRE_STRATEGY:-}"', text
        )
        self.assertIn('echo "pre_strategy=$EXPECTED_PRE_STRATEGY"', text)
        self.assertNotIn("EXPECTED_STRATEGY", text)
        self.assertIn(
            'TEMP_BOOT=1\nTEMP_BOOT_WAS_ARMED=1\n'
            'adb_host -s "$SERIAL" reboot bootloader',
            text,
        )
        self.assertIn('REDUCER="$RUN_ROOT/reduce_nclear_native_ims.py"', text)
        self.assertIn(
            '"${PYTHON_LAUNCH[@]}" "$REDUCER_SNAPSHOT" "$EXPECTED_EXPERIMENT" '
            '\\\n    "$EXPECTED_PRE_STRATEGY" '
            '"$ADMITTED_HOST_REDUCTION_CONTRACT" \\',
            text,
        )
        self.assertIn(
            'HOST_REDUCTION_CONTRACT="'
            'first-required-substep-qmi-error-class-detail-closed-v3"',
            text,
        )
        self.assertIn(
            'ADMITTED_HOST_REDUCTION_CONTRACT="${admission_lines[4]#*=}"',
            text,
        )
        self.assertNotIn("N_CLEAR_IMS_REDUCER", text)
        self.assertNotIn("N_CLEAR_LOCK_PATH", text)
        self.assertIn('LOCK_PATH="/home/ccheever/n-clear-phone.lock"', text)
        self.assertIn(
            "RUN_ROOT is outside the closed N-CLEAR diagnostic namespace", text
        )
        self.assertNotIn('mkdir -p "$RUN_ROOT/runs"', text)
        self.assertIn("prepare_run_directories() {", text)
        self.assertIn("ulimit -c 0", text)
        self.assertIn('PYTHON_BIN="/usr/bin/python3"', text)
        self.assertIn('"$PYTHON_BIN" -I -S', text)
        self.assertIn('ADMITTED_REDUCER_SHA256', text)
        self.assertIn('CAPTURE_SECONDS="${CAPTURE_SECONDS:-600}"', text)
        self.assertIn('RESTORE_SECONDS=600', text)
        self.assertIn('deadline=$((SECONDS + RESTORE_SECONDS))', text)
        self.assertIn('transport_deadline=$((SECONDS + 600))', text)
        self.assertIn("awk sed tr cmp rmdir; do", text)
        self.assertIn("nclear-rung17b-ims-diagnostic-admission-v18", text)
        self.assertNotIn("nclear-rung17b-ims-diagnostic-admission-v17", text)
        self.assertNotIn("nclear-rung17b-ims-diagnostic-admission-v16", text)
        self.assertNotIn("nclear-rung17b-ims-diagnostic-admission-v15", text)
        self.assertNotIn("nclear-rung17b-ims-diagnostic-admission-v14", text)
        self.assertNotIn("nclear-rung17b-ims-diagnostic-admission-v13", text)
        self.assertNotIn("nclear-rung17b-ims-diagnostic-admission-v12", text)
        self.assertNotIn("nclear-rung17b-ims-diagnostic-admission-v11", text)
        self.assertIn('"producer_wire_delta": 1', text)
        self.assertIn('"raw_retention": "forbidden"', text)
        self.assertIn(
            '"bootstrap_nas_primary_projection":\n                '
            '"first-required-substep-qmi-error-class-detail-closed-v3"',
            text,
        )
        self.assertIn('[ "${#admission_lines[@]}" -eq 5 ]', text)
        for contract in (
            '"cellular_ui_publication": "disabled-diagnostic"',
            '"target": "diagnostic-none"',
            '"producer_behavior_delta_from_v17": 1',
            '"qmi_tx_wire_delta_from_v17": 0',
            '"qmi_tx_schedule_delta_from_v17": 0',
            '"imsa_rx_indication_contract":\n            '
            '"registration-0x0023-service-0x0024-v1"',
            '"imsa_rx_allowlist_delta_from_v17":\n            '
            '"query-ids-0x0020-0x0021-to-indication-ids-0x0023-0x0024-v1"',
            '"imsa_rx_payload_retention": "none"',
            '"imsa_rx_unknown_invalid": 1',
            '"imsa_rx_entry_failure_projection": "closed-class-count-v1"',
            '"imsa_pre_window_slots": 60',
            '"imsa_pre_window_imsa_drain_checkpoints": 61',
            '"imsa_pre_window_imsa_entry_drain_indication_cap": 64',
            '"imsa_pre_window_imsa_indication_cap_per_slot": 64',
            '"ims_wds_pre_window_drain_count": 2',
            '"ims_wds_pre_window_entry_required_clean": 1',
            '"ims_wds_pre_window_observation":\n            '
            '"clean-entry-and-cutoff-rx-only-v1"',
            '"imsa_pre_window_status_contract":\n            '
            '"complete0-infrastructure-invalid1-semantic-continuity-invalid2-not-attempted3-v1"',
            '"imsa_pre_window_failure_reachability":\n            '
            '"upstream-no-pre-status3-attempted-invalid-terminal-v1"',
            '"ims_final_observation_strategy": "quiet-wds-rx-16x3s"',
            '"ims_final_observation_prerequisite_classifier": "first-failing-v1"',
            '"legacy_nas_health_contract":\n            '
            '"terminal-serving-qmi-success-single-known-state-v1"',
            '"legacy_nas_registration_role":\n            '
            '"informational-closed-boolean-v1"',
            '"legacy_nas_terminal_contract": "closed-v1"',
            '"legacy_nas_max_attempts": 7',
            '"legacy_nas_interval_ms": 8000',
            '"legacy_nas_aux_queries_per_attempt": 3',
            '"legacy_nas_auto_register_max_requests": 1',
            '"legacy_nas_split_qmi_wire_delta": 0',
            '"legacy_nas_attempts_output_contract":\n            '
            '"terminal-attempt-count-1-through-7-v1"',
            '"pdc_qms_contract": "bootstrap-vs-call-admission-v1"',
            '"runner_child_status_contract": "closed-reducer-primary-v2"',
            '"cellular_ui_publication=disabled-diagnostic"',
            '"target=diagnostic-none"',
            '"producer_behavior_delta_from_v17=1"',
            '"qmi_tx_wire_delta_from_v17=0"',
            '"qmi_tx_schedule_delta_from_v17=0"',
            '"imsa_rx_indication_contract=registration-0x0023-service-0x0024-v1"',
            '"imsa_rx_allowlist_delta_from_v17=query-ids-0x0020-0x0021-to-indication-ids-0x0023-0x0024-v1"',
            '"imsa_rx_payload_retention=none"',
            '"imsa_rx_unknown_invalid=1"',
            '"imsa_rx_entry_failure_projection=closed-class-count-v1"',
            '"imsa_pre_window_imsa_drain_checkpoints=61"',
            '"imsa_pre_window_imsa_entry_drain_indication_cap=64"',
            '"imsa_pre_window_imsa_indication_cap_per_slot=64"',
            '"ims_wds_pre_window_drain_count=2"',
            '"ims_wds_pre_window_entry_required_clean=1"',
            '"ims_wds_pre_window_observation=clean-entry-and-cutoff-rx-only-v1"',
            '"imsa_pre_window_status_contract=complete0-infrastructure-invalid1-semantic-continuity-invalid2-not-attempted3-v1"',
            '"imsa_pre_window_failure_reachability=upstream-no-pre-status3-attempted-invalid-terminal-v1"',
            '"ims_final_observation_strategy=quiet-wds-rx-16x3s"',
            '"ims_final_observation_prerequisite_classifier=first-failing-v1"',
            '"legacy_nas_health_contract='
            'terminal-serving-qmi-success-single-known-state-v1"',
            '"legacy_nas_registration_role='
            'informational-closed-boolean-v1"',
            '"legacy_nas_terminal_contract=closed-v1"',
            '"legacy_nas_max_attempts=7"',
            '"legacy_nas_interval_ms=8000"',
            '"legacy_nas_aux_queries_per_attempt=3"',
            '"legacy_nas_auto_register_max_requests=1"',
            '"legacy_nas_split_qmi_wire_delta=0"',
            '"legacy_nas_attempts_output_contract=terminal-attempt-count-1-through-7-v1"',
            '"pdc_qms_contract=bootstrap-vs-call-admission-v1"',
            '"runner_child_status_contract=closed-reducer-primary-v2"',
        ):
            self.assertIn(contract, text)
        self.assertNotIn('python3 "$ADMISSION_TOOL" verify', text)
        self.assertIn("validate_summary", text)
        self.assertIn(
            '"legacy_nas_terminal", "nas_serving_observation_success",\n'
            '    "legacy_nas_attempts", "nas_legacy_registration_one",\n'
            '    "qmi_cellular_done"',
            text,
        )
        self.assertNotIn('"imsa_pre_gate_success"', text)
        self.assertNotIn('"dfs_socket_path_success"', text)
        self.assertIn(
            '[ "$legacy_nas_terminal:$nas_serving_observation_success" = '
            '"1:1" ]',
            text,
        )
        self.assertIn(
            '0) nas_legacy_registration_boolean=false', text
        )
        self.assertIn(
            '1) nas_legacy_registration_boolean=true', text
        )
        self.assertIn(
            'echo "nas_legacy_registration_one='
            '$nas_legacy_registration_boolean"',
            text,
        )
        self.assertIn("schema=nclear-rung17b-ims-diagnostic-result-v8", text)
        self.assertIn('2>"$EVIDENCE_ROOT/reducer-status.txt"', text)
        self.assertIn(
            "schema=nclear-rung17b-ims-diagnostic-failure-v5", text
        )
        self.assertIn('f"primary_exit_status={primary_status}"', text)
        self.assertIn('f"final_exit_status={final_status}"', text)
        self.assertIn('f"acm_exit_status={acm_exit_status}"', text)
        self.assertIn('f"reducer_exit_status={reducer_exit_status}"', text)
        self.assertIn(
            'f"reducer_status_validation={reducer_status_validation}"', text
        )
        self.assertIn('f"child_outcome={child_outcome}"', text)
        self.assertIn(
            'f"expected_stock_kernel_sha256={stock_kernel_sha}"', text
        )
        self.assertIn('f"restore_required={restore_required}"', text)
        self.assertIn('f"stock_state={stock_state}"', text)
        self.assertIn("stock_state=restored-and-proved", text)
        self.assertIn("stock_state=unchanged-and-proved", text)
        self.assertIn('TEMP_BOOT_WAS_ARMED=0', text)
        self.assertIn('ACM_EXIT_STATUS=absent', text)
        self.assertIn('REDUCER_EXIT_STATUS=absent', text)
        self.assertIn('REDUCER_STATUS_VALIDATION=not-checked', text)
        self.assertIn('CHILD_OUTCOME=not-started', text)
        self.assertIn('DEFERRED_CHILD_SIGNAL=0', text)
        self.assertIn('[ "$TEMP_BOOT_WAS_ARMED" -eq 1 ]', text)
        self.assertIn(
            '[ "$EVIDENCE_CANDIDATE" = "$EVIDENCE_ROOT" ]', text
        )
        persistence_start = text.index("persist_failure_receipt() {")
        persistence_end = text.index("\n}\n\ncleanup()", persistence_start)
        persistence = text[persistence_start:persistence_end]
        self.assertIn('getattr(os, "O_NOFOLLOW", 0)', persistence)
        self.assertIn('getattr(os, "O_NONBLOCK", 0)', persistence)
        self.assertIn('os.O_CREAT | os.O_EXCL', persistence)
        self.assertIn('snapshot_output(evidence_fd, name, limit)', persistence)
        self.assertIn('verify_published_receipt(', persistence)
        self.assertIn('os.link(temporary, "failure-result.txt"', persistence)
        self.assertIn('os.replace(latest_temporary, "LATEST_FAILURE"', persistence)
        self.assertLess(
            persistence.index("identities = {"),
            persistence.index('os.link(temporary, "failure-result.txt"'),
        )
        self.assertLess(
            persistence.index('verify_published_receipt('),
            persistence.index('os.replace(latest_temporary, "LATEST_FAILURE"'),
        )
        self.assertIn('trap \'exit 143\' TERM HUP', text)
        cleanup_start = text.index("cleanup() {")
        cleanup_end = text.index("\n}\ntrap cleanup EXIT", cleanup_start)
        cleanup = text[cleanup_start:cleanup_end]
        self.assertLess(cleanup.index("if restore_stock"), cleanup.index("for ephemeral in"))
        self.assertLess(
            cleanup.index("for ephemeral in"),
            cleanup.index("persist_failure_receipt"),
        )
        self.assertNotIn('echo "ERROR:', cleanup)
        self.assertGreaterEqual(cleanup.count(">&2 || true"), 4)
        final_proof = text.index(
            'stock_identity_matches || die "final exact-stock identity was not proved"'
        )
        ignore_signals = text.index("trap '' INT TERM HUP", final_proof)
        result_write = text.index(
            'schema=nclear-rung17b-ims-diagnostic-result-v8', final_proof
        )
        final_fsync = text.index(
            'fsync_paths "$RUN_ROOT/runs" "$RUN_ROOT"', result_write
        )
        disable_exit = text.index("trap - EXIT", final_fsync)
        self.assertLess(final_proof, ignore_signals)
        self.assertLess(ignore_signals, result_write)
        self.assertLess(final_fsync, disable_exit)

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

    def test_run_directories_are_absolute_direct_and_private(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        start = text.index("prepare_run_directories() {")
        end = text.index(
            '\n}\n\n[ "$#" -eq 1 ]', start
        ) + 2
        function = text[start:end]

        def prepare(path: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                [
                    "bash",
                    "-c",
                    "set -euo pipefail\n"
                    'PYTHON_LAUNCH=("$TEST_PYTHON" -I -S)\n'
                    'RUN_ROOT="$TEST_ROOT"\n'
                    f"{function}\n"
                    "prepare_run_directories\n",
                ],
                cwd=REPO,
                env={
                    **os.environ,
                    "TEST_PYTHON": sys.executable,
                    "TEST_ROOT": path,
                },
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        with tempfile.TemporaryDirectory() as temporary:
            parent = Path(temporary)
            direct = parent / "direct"
            direct.mkdir(mode=0o700)
            os.chmod(direct, 0o700)
            first = prepare(str(direct))
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertRegex(
                first.stdout,
                r"\Arun_root_id=[0-9]+:[0-9]+\n"
                r"runs_root_id=[0-9]+:[0-9]+\n\Z",
            )
            self.assertEqual(stat.S_IMODE((direct / "runs").stat().st_mode), 0o700)
            second = prepare(str(direct))
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertEqual(second.stdout, first.stdout)

            root_link = parent / "root-link"
            root_link.symlink_to(direct, target_is_directory=True)
            self.assertNotEqual(prepare(str(root_link)).returncode, 0)

            bad_runs_root = parent / "bad-runs-root"
            bad_runs_root.mkdir(mode=0o700)
            os.chmod(bad_runs_root, 0o700)
            (bad_runs_root / "runs").symlink_to(
                direct / "runs", target_is_directory=True
            )
            self.assertNotEqual(prepare(str(bad_runs_root)).returncode, 0)

            wrong_mode = parent / "wrong-mode"
            wrong_mode.mkdir(mode=0o755)
            os.chmod(wrong_mode, 0o755)
            self.assertNotEqual(prepare(str(wrong_mode)).returncode, 0)

            self.assertNotEqual(prepare("relative-run-root").returncode, 0)

    def test_failure_receipt_publisher_is_closed_and_race_safe(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        start = text.index("persist_failure_receipt() {")
        end = text.index("\n}\n\ncleanup()", start) + 2
        function = text[start:end]
        hashes = {
            "EXPECTED_ADMISSION_SHA256": "a" * 64,
            "EXPECTED_STOCK_KERNEL_SHA256": "b" * 64,
            "image_sha_before": "c" * 64,
            "build_identity_sha": "d" * 64,
            "runner_sha": "e" * 64,
            "reducer_sha": "f" * 64,
        }

        def invoke(
            kind: str, *, present: bool = True, partial_success: bool = False,
            prior_success: bool = False,
            acm_exit_status: str = "absent",
            reducer_exit_status: str = "absent",
            reducer_status_validation: str = "not-checked",
            child_outcome: str = "not-started",
            reducer_status_payload: bytes | None = None,
            summary_payload: bytes | None = None,
        ) -> tuple[subprocess.CompletedProcess[bytes], Path]:
            temporary = tempfile.TemporaryDirectory()
            self.addCleanup(temporary.cleanup)
            run_root = Path(temporary.name) / "run"
            evidence = run_root / "runs" / "20260819T120000Z.nclear-ims.test"
            evidence.mkdir(parents=True, mode=0o700)
            os.chmod(run_root, 0o700)
            os.chmod(run_root / "runs", 0o700)
            os.chmod(evidence, 0o700)
            run_value = run_root.stat()
            runs_value = (run_root / "runs").stat()
            evidence_value = evidence.stat()
            if partial_success:
                (evidence / "result.txt").write_bytes(b"partial-success\n")
                os.chmod(evidence / "result.txt", 0o600)
                (run_root / "LATEST").write_text(
                    str(evidence) + "\n", encoding="ascii"
                )
                os.chmod(run_root / "LATEST", 0o600)
            elif prior_success:
                (run_root / "LATEST").write_text(
                    "/previous/accepted/run\n", encoding="ascii"
                )
                os.chmod(run_root / "LATEST", 0o600)
            if present:
                for name in (
                    "fastboot-boot.txt",
                    "ims-summary.txt",
                    "launch-receipt.txt",
                    "reducer-status.txt",
                ):
                    path = evidence / name
                    if name == "reducer-status.txt" and reducer_status_payload is not None:
                        payload = reducer_status_payload
                    elif name == "reducer-status.txt":
                        payload = b""
                    elif name == "ims-summary.txt" and summary_payload is not None:
                        payload = summary_payload
                    else:
                        payload = ("PRIVATE-SENTINEL-" + name).encode("ascii")
                    path.write_bytes(payload)
                    os.chmod(path, 0o600)
            if kind == "replaced-directory":
                original = evidence.with_name(evidence.name + ".original")
                evidence.rename(original)
                evidence.mkdir(mode=0o700)
            elif kind == "missing-directory":
                shutil.rmtree(evidence)
            target = evidence / "ims-summary.txt"
            if kind not in {
                "regular", "replaced-directory", "missing-directory"
            }:
                if target.exists() or target.is_symlink():
                    target.unlink()
                if kind == "symlink":
                    target.symlink_to(evidence / "fastboot-boot.txt")
                elif kind == "dangling-symlink":
                    target.symlink_to(evidence / "missing")
                elif kind == "directory":
                    target.mkdir(mode=0o700)
                elif kind == "fifo":
                    os.mkfifo(target, 0o600)
                elif kind == "hardlink":
                    os.link(evidence / "fastboot-boot.txt", target)
                elif kind == "wrong-mode":
                    target.write_bytes(b"mode")
                    os.chmod(target, 0o644)
                else:
                    self.fail(f"unknown case: {kind}")
            assignments = "\n".join(
                f'{key}="{value}"' for key, value in hashes.items()
            )
            script = (
                "set -euo pipefail\n"
                'PYTHON_LAUNCH=("$TEST_PYTHON" -I -S)\n'
                'RUN_ROOT="$TEST_RUN_ROOT"\n'
                'EVIDENCE_ROOT="$TEST_EVIDENCE"\n'
                f'RUN_ROOT_ID="{run_value.st_dev}:{run_value.st_ino}"\n'
                f'RUNS_ROOT_ID="{runs_value.st_dev}:{runs_value.st_ino}"\n'
                f'EVIDENCE_ROOT_ID="{evidence_value.st_dev}:{evidence_value.st_ino}"\n'
                'STAMP="20260819T120000Z"\n'
                'EXPECTED_EXPERIMENT="ims-owner-passive-connected-sole-post-dfs-pre-imsa-60x1s-read-only"\n'
                'EXPECTED_PRE_STRATEGY="query-imsa-registration-60x1s"\n'
                f'ACM_EXIT_STATUS="{acm_exit_status}"\n'
                f'REDUCER_EXIT_STATUS="{reducer_exit_status}"\n'
                f'REDUCER_STATUS_VALIDATION="{reducer_status_validation}"\n'
                f'CHILD_OUTCOME="{child_outcome}"\n'
                f"{assignments}\n"
                f"{function}\n"
                "persist_failure_receipt 7 7 true restored-and-proved\n"
            )
            result = subprocess.run(
                ["bash", "-c", script],
                cwd=REPO,
                env={
                    **os.environ,
                    "TEST_PYTHON": sys.executable,
                    "TEST_RUN_ROOT": str(run_root),
                    "TEST_EVIDENCE": str(evidence),
                },
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            return result, evidence

        for present in (True, False):
            with self.subTest(present=present):
                result, evidence = invoke("regular", present=present)
                self.assertEqual(result.returncode, 0, result.stderr)
                receipt = (evidence / "failure-result.txt").read_text(
                    encoding="ascii"
                )
                self.assertIn(
                    "schema=nclear-rung17b-ims-diagnostic-failure-v5\n",
                    receipt,
                )
                self.assertIn("primary_exit_status=7\n", receipt)
                self.assertIn("final_exit_status=7\n", receipt)
                self.assertIn("acm_exit_status=absent\n", receipt)
                self.assertIn("reducer_exit_status=absent\n", receipt)
                self.assertIn("reducer_status_validation=not-checked\n", receipt)
                self.assertIn("child_outcome=not-started\n", receipt)
                self.assertIn("restore_required=true\n", receipt)
                self.assertIn("stock_state=restored-and-proved\n", receipt)
                self.assertIn(
                    "pre_strategy=query-imsa-registration-60x1s\n", receipt
                )
                self.assertIn("target=diagnostic-none\n", receipt)
                self.assertIn(
                    "expected_stock_kernel_sha256=" + "b" * 64 + "\n",
                    receipt,
                )
                self.assertNotIn("PRIVATE-SENTINEL", receipt)
                expected_pointer = str(evidence) + "\n"
                self.assertEqual(
                    (evidence.parents[1] / "LATEST_FAILURE").read_text(
                        encoding="ascii"
                    ),
                    expected_pointer,
                )
                self.assertEqual(
                    stat.S_IMODE((evidence / "failure-result.txt").stat().st_mode),
                    0o600,
                )
                self.assertEqual(
                    list(evidence.glob(".failure-result.*")), []
                )
                self.assertEqual(
                    list(evidence.parents[1].glob(".LATEST_FAILURE.*")), []
                )

        closed_status = v17_downstream_failure((
            b"native IMS diagnostic reduction failed "
            b"code=imsa_final_observation_invalid strategy=quiet-wds-rx-16x3s "
            b"slot=-1 boundary=entry reason=prerequisite "
            b"failed_check=bootstrap-init-nas-primary "
            b"final_window_status=1 slots_completed=0 wds_drains=0 "
            b"imsa_registration_requests=0 imsa_voice_requests=0 "
            b"ims_wds_next_transaction=8 final_age_3s_bucket=absent "
            b"nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=lookup-failed"
        ), pre_status=3, final_transaction=3)
        legacy_nas_primary_status = closed_status.replace(
            b" nas_primary_failure_phase=bind-open"
            b" nas_primary_failure_outcome=lookup-failed",
            b"",
        )
        for acm_status, outcome in (
            ("0", "reducer-closed"),
            ("13", "reducer-closed-acm-auxiliary-failure"),
            ("141", "reducer-closed-acm-auxiliary-failure"),
            ("255", "reducer-closed-acm-auxiliary-failure"),
        ):
            with self.subTest(outcome=outcome):
                result, evidence = invoke(
                    "regular",
                    acm_exit_status=acm_status,
                    reducer_exit_status="1",
                    reducer_status_validation="closed",
                    child_outcome=outcome,
                    reducer_status_payload=closed_status,
                    summary_payload=b"",
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                receipt = (evidence / "failure-result.txt").read_text(
                    encoding="ascii"
                )
                self.assertIn(f"acm_exit_status={acm_status}\n", receipt)
                self.assertIn("reducer_exit_status=1\n", receipt)
                self.assertIn("reducer_status_validation=closed\n", receipt)
                self.assertIn(f"child_outcome={outcome}\n", receipt)
                self.assertNotIn("reason=prerequisite", receipt)

        overlong_closed_status = (
            b"native IMS diagnostic reduction failed code=io"
            + b" field=other" * 400
            + b"\n"
        )
        self.assertGreater(len(overlong_closed_status), 4096)
        valid_child_states = (
            ("0", "0", "empty", "joined-clean", b"", b"summary\n"),
            ("1", "0", "empty", "acm-failed", b"", b""),
            ("0", "1", "invalid", "reducer-unclosed", b"unexpected\n", b""),
            (
                "0", "1", "invalid", "reducer-unclosed",
                overlong_closed_status, b"",
            ),
            ("1", "2", "closed", "dual-failed", closed_status, b""),
            ("143", "1", "closed", "cleanup-terminated", closed_status, b""),
        )
        for (
            acm_status,
            reducer_status,
            validation,
            outcome,
            status_payload,
            summary_payload,
        ) in valid_child_states:
            with self.subTest(valid_outcome=outcome):
                result, evidence = invoke(
                    "regular",
                    acm_exit_status=acm_status,
                    reducer_exit_status=reducer_status,
                    reducer_status_validation=validation,
                    child_outcome=outcome,
                    reducer_status_payload=status_payload,
                    summary_payload=summary_payload,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                receipt = (evidence / "failure-result.txt").read_text(
                    encoding="ascii"
                )
                self.assertIn(f"child_outcome={outcome}\n", receipt)

        result, evidence = invoke(
            "regular",
            present=False,
            acm_exit_status="0",
            reducer_exit_status="1",
            reducer_status_validation="invalid",
            child_outcome="reducer-unclosed",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        missing_receipt = (evidence / "failure-result.txt").read_text(
            encoding="ascii"
        )
        self.assertIn("reducer_status_bytes=absent\n", missing_receipt)
        self.assertIn("reducer_status_sha256=absent\n", missing_receipt)

        invalid_child_states = (
            ("141", "1", "closed", "reducer-closed", closed_status, b""),
            (
                "0", "1", "closed",
                "reducer-closed-acm-auxiliary-failure", closed_status, b"",
            ),
            ("13", "1", "closed", "dual-failed", closed_status, b""),
            (
                "141", "1", "closed",
                "reducer-closed-acm-auxiliary-failure",
                closed_status, b"partial",
            ),
            (
                "141", "1", "closed",
                "reducer-closed-acm-auxiliary-failure", b"raw/path\n", b"",
            ),
            (
                "0", "1", "closed", "reducer-closed",
                legacy_nas_primary_status, b"",
            ),
            ("1", "1", "invalid", "dual-failed", closed_status, b""),
            ("1", "1", "empty", "dual-failed", closed_status, b""),
            ("256", "1", "closed", "dual-failed", closed_status, b""),
            ("-1", "1", "closed", "dual-failed", closed_status, b""),
            ("1\n2", "1", "closed", "dual-failed", closed_status, b""),
            ("1", "1", "raw", "dual-failed", closed_status, b""),
            ("1", "1", "closed", "raw", closed_status, b""),
            ("1", "1", "not-checked", "dual-failed", b"", b""),
            ("143", "absent", "closed", "cleanup-terminated", closed_status, b""),
            ("143", "1", "not-checked", "cleanup-terminated", closed_status, b""),
        )
        for (
            acm_status,
            reducer_status,
            validation,
            outcome,
            status_payload,
            summary_payload,
        ) in invalid_child_states:
            with self.subTest(
                acm_status=acm_status,
                reducer_status=reducer_status,
                validation=validation,
                outcome=outcome,
            ):
                result, evidence = invoke(
                    "regular",
                    acm_exit_status=acm_status,
                    reducer_exit_status=reducer_status,
                    reducer_status_validation=validation,
                    child_outcome=outcome,
                    reducer_status_payload=status_payload,
                    summary_payload=summary_payload,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse((evidence / "failure-result.txt").exists())

        result, evidence = invoke("regular", partial_success=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((evidence / "result.txt").exists())
        self.assertFalse((evidence.parents[1] / "LATEST").exists())
        self.assertTrue((evidence / "failure-result.txt").exists())

        result, evidence = invoke("regular", prior_success=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            (evidence.parents[1] / "LATEST").read_text(encoding="ascii"),
            "/previous/accepted/run\n",
        )

        for kind in (
            "symlink",
            "dangling-symlink",
            "directory",
            "fifo",
            "hardlink",
            "wrong-mode",
            "replaced-directory",
            "missing-directory",
        ):
            with self.subTest(kind=kind):
                result, evidence = invoke(kind)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse((evidence / "failure-result.txt").exists())
                self.assertFalse((evidence.parents[1] / "LATEST_FAILURE").exists())
                self.assertEqual(list(evidence.glob(".failure-result.*")), [])
                self.assertEqual(
                    list(evidence.parents[1].glob(".LATEST_FAILURE.*")), []
                )

    def test_cleanup_preserves_restore_history_and_both_exit_statuses(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        start = text.index("cleanup() {")
        end = text.index("\n}\ntrap cleanup EXIT", start) + 2
        function = text[start:end]

        def run_case(
            primary: int,
            *,
            evidence: bool,
            current: int,
            armed: int,
            stock_ok: int,
            restore_ok: int,
            publish_ok: int = 1,
        ) -> tuple[subprocess.CompletedProcess[str], list[str]]:
            with tempfile.TemporaryDirectory() as temporary:
                log = Path(temporary) / "events"
                script = f"""
set +e
TEMP_BOOT={current}
TEMP_BOOT_WAS_ARMED={armed}
EVIDENCE_ROOT={'/evidence' if evidence else ''}
ACM_PID=
REDUCER_PID=
ACM_EXIT_STATUS=absent
REDUCER_EXIT_STATUS=absent
REDUCER_STATUS_VALIDATION=not-checked
CHILD_OUTCOME=not-started
FIFO_PATH=
BOOT_SNAPSHOT=
REDUCER_SNAPSHOT=
terminate_pid() {{ :; }}
terminate_child_status() {{ :; }}
classify_reducer_status() {{ printf 'invalid\n'; }}
stock_identity_matches() {{ echo stock >>"$TEST_LOG"; [ {stock_ok} -eq 1 ]; }}
restore_stock() {{
    echo restore >>"$TEST_LOG"
    if [ {restore_ok} -eq 1 ]; then TEMP_BOOT=0; return 0; fi
    return 1
}}
persist_failure_receipt() {{
    printf 'persist %s\\n' "$*" >>"$TEST_LOG"
    [ {publish_ok} -eq 1 ]
}}
{function}
(exit {primary})
cleanup
"""
                result = subprocess.run(
                    ["bash", "-c", script],
                    cwd=REPO,
                    env={**os.environ, "TEST_LOG": str(log)},
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                events = log.read_text(encoding="ascii").splitlines() if log.exists() else []
                return result, events

        result, events = run_case(
            7, evidence=False, current=0, armed=0, stock_ok=0, restore_ok=0
        )
        self.assertEqual(result.returncode, 7)
        self.assertEqual(events, [])

        result, events = run_case(
            7, evidence=True, current=0, armed=0, stock_ok=1, restore_ok=0
        )
        self.assertEqual(result.returncode, 7)
        self.assertEqual(events, ["stock", "persist 7 7 false unchanged-and-proved"])

        result, events = run_case(
            7, evidence=True, current=0, armed=0, stock_ok=0, restore_ok=0
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(events, ["stock", "persist 7 1 false unverified"])

        result, events = run_case(
            7, evidence=True, current=1, armed=1, stock_ok=0, restore_ok=1
        )
        self.assertEqual(result.returncode, 7)
        self.assertEqual(events, ["restore", "persist 7 7 true restored-and-proved"])

        result, events = run_case(
            0, evidence=True, current=1, armed=1, stock_ok=0, restore_ok=0
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(events, ["restore", "persist 0 1 true unverified"])

        result, events = run_case(
            7, evidence=True, current=0, armed=1, stock_ok=1, restore_ok=1
        )
        self.assertEqual(result.returncode, 7)
        self.assertEqual(
            events, ["stock", "restore", "persist 7 7 true restored-and-proved"]
        )

        result, events = run_case(
            130,
            evidence=True,
            current=0,
            armed=0,
            stock_ok=1,
            restore_ok=0,
            publish_ok=0,
        )
        self.assertEqual(result.returncode, 130)
        self.assertEqual(
            events, ["stock", "persist 130 130 false unchanged-and-proved"]
        )

        with tempfile.TemporaryDirectory() as temporary:
            evidence = Path(temporary) / "ready-evidence"
            evidence.mkdir(mode=0o700)
            log = Path(temporary) / "events"
            script = f"""
set +e
TEMP_BOOT=0
TEMP_BOOT_WAS_ARMED=0
EVIDENCE_ROOT="$TEST_EVIDENCE"
EVIDENCE_CANDIDATE="$TEST_EVIDENCE"
EVIDENCE_ROOT_ID="1:2"
ACM_PID=
REDUCER_PID=
ACM_EXIT_STATUS=absent
REDUCER_EXIT_STATUS=absent
REDUCER_STATUS_VALIDATION=not-checked
CHILD_OUTCOME=not-started
FIFO_PATH=
BOOT_SNAPSHOT=
REDUCER_SNAPSHOT=
SUCCESS_LATEST_TEMP=
terminate_pid() {{ :; }}
terminate_child_status() {{ :; }}
classify_reducer_status() {{ printf 'invalid\n'; }}
stock_identity_matches() {{ return 0; }}
restore_stock() {{ return 1; }}
persist_failure_receipt() {{ echo persist >>"$TEST_LOG"; return 0; }}
{function}
(exit 7)
cleanup
"""
            result = subprocess.run(
                ["bash", "-c", script],
                cwd=REPO,
                env={
                    **os.environ,
                    "TEST_EVIDENCE": str(evidence),
                    "TEST_LOG": str(log),
                },
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(result.returncode, 7)
            self.assertTrue(evidence.is_dir())
            self.assertEqual(log.read_text(encoding="ascii"), "persist\n")

    def test_cleanup_collects_both_children_before_restore_and_publication(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        start = text.index("cleanup() {")
        end = text.index("\n}\ntrap cleanup EXIT", start) + 2
        function = text[start:end]
        with tempfile.TemporaryDirectory() as temporary:
            log = Path(temporary) / "events"
            script = f"""
set +e
TEMP_BOOT=1
TEMP_BOOT_WAS_ARMED=1
EVIDENCE_ROOT=/evidence
EVIDENCE_CANDIDATE=
ACM_PID=101
REDUCER_PID=102
ACM_EXIT_STATUS=absent
REDUCER_EXIT_STATUS=absent
REDUCER_STATUS_VALIDATION=not-checked
CHILD_OUTCOME=not-started
FIFO_PATH=
BOOT_SNAPSHOT=
REDUCER_SNAPSHOT=
SUCCESS_LATEST_TEMP=
terminate_child_status() {{
    echo "join $1" >>"$TEST_LOG"
    if [ "$1" = ACM_PID ]; then
        printf -v "$2" '%s' 141
    else
        printf -v "$2" '%s' 1
    fi
    printf -v "$1" '%s' ''
}}
classify_reducer_status() {{
    echo classify >>"$TEST_LOG"
    [ "${{TEST_CLASSIFY_FAIL:-0}}" != 1 ] || return 1
    printf 'closed\n'
}}
stock_identity_matches() {{ return 1; }}
restore_stock() {{ echo restore >>"$TEST_LOG"; TEMP_BOOT=0; return 0; }}
persist_failure_receipt() {{
    printf 'persist %s:%s:%s:%s %s\n' "$ACM_EXIT_STATUS" \
        "$REDUCER_EXIT_STATUS" "$REDUCER_STATUS_VALIDATION" \
        "$CHILD_OUTCOME" "$*" >>"$TEST_LOG"
}}
{function}
(exit 143)
cleanup
"""
            result = subprocess.run(
                ["bash", "-c", script],
                cwd=REPO,
                env={**os.environ, "TEST_LOG": str(log)},
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(result.returncode, 143, result.stderr)
            self.assertEqual(
                log.read_text(encoding="ascii").splitlines(),
                [
                    "join ACM_PID",
                    "join REDUCER_PID",
                    "classify",
                    "restore",
                    "persist 141:1:closed:cleanup-terminated "
                    "143 143 true restored-and-proved",
                ],
            )
            log.unlink()
            failed_classifier = subprocess.run(
                ["bash", "-c", script],
                cwd=REPO,
                env={
                    **os.environ,
                    "TEST_LOG": str(log),
                    "TEST_CLASSIFY_FAIL": "1",
                },
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(failed_classifier.returncode, 143)
            self.assertEqual(
                log.read_text(encoding="ascii").splitlines(),
                [
                    "join ACM_PID",
                    "join REDUCER_PID",
                    "classify",
                    "restore",
                    "persist 141:1:invalid:cleanup-terminated "
                    "143 143 true restored-and-proved",
                ],
            )

    def test_runner_summary_order_is_exactly_the_reducer_v17_order(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        validator_start = text.index("validate_summary() {")
        tuple_start = text.index("expected = (", validator_start)
        tuple_end = text.index("\n)\ntry:", tuple_start) + 2
        namespace: dict[str, object] = {}
        exec(text[tuple_start:tuple_end], {}, namespace)
        expected = namespace["expected"]
        self.assertIsInstance(expected, tuple)
        self.assertEqual(len(expected), 55)
        self.assertEqual(expected, reducer.V17_OUTPUT_ORDER)
        self.assertNotIn("imsa_pre_gate_success", expected)
        self.assertNotIn("dfs_socket_path_success", expected)

    def test_runner_accepts_only_exact_fastboot_serial_and_usb_layout(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        start = text.index("fastboot_listing_matches() {")
        end = text.index("\n}\n\nfastboot_usb_matches()", start) + 2
        function = text[start:end]

        def accepted(listing: str) -> bool:
            environment = os.environ.copy()
            environment["LISTING"] = listing
            result = subprocess.run(
                [
                    "bash",
                    "-c",
                    "set -eu\n"
                    'SERIAL="00339362A001843"\n'
                    'USB_PORT="3-1"\n'
                    f"{function}\n"
                    "printf '%s' \"$LISTING\" | fastboot_listing_matches\n",
                ],
                cwd=REPO,
                env=environment,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            return result.returncode == 0

        self.assertTrue(
            accepted("00339362A001843        fastboot usb:3-1\n")
        )
        self.assertTrue(
            accepted("00339362A001843        fastboot\n usb:3-1\n")
        )
        self.assertFalse(
            accepted("00339362A001843        fastboot\n usb:3-10\n")
        )
        self.assertFalse(
            accepted(
                "00339362A001843        fastboot\n"
                " usb:3-1\n"
                "00339362A001843        fastboot\n"
                " usb:3-1\n"
            )
        )
        self.assertFalse(
            accepted("003163628001520        fastboot\n usb:3-1\n")
        )
        self.assertFalse(
            accepted(
                "00339362A001843 fastboot usb:3-1 usb:9-9\n"
            )
        )
        self.assertFalse(
            accepted(
                "00339362A001843 fastboot usb:3-1\n"
                " usb:9-9\n"
            )
        )
        self.assertFalse(
            accepted(
                "00339362A001843 fastboot\n"
                " usb:3-1\n"
                " usb:3-1\n"
            )
        )
        self.assertFalse(
            accepted("00339362A001843 fastboot\n\n usb:3-1\n")
        )

    def test_runner_accepts_only_exact_stage0_usb_descriptor(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        start = text.index("usb_attribute_matches() {")
        end = text.index("\n}\n\nadb_usb_matches()", start) + 2
        functions = text[start:end]
        constants = {
            "STAGE0_USB_VENDOR": "1d6b",
            "STAGE0_USB_PRODUCT_ID": "0104",
            "STAGE0_USB_BCD_DEVICE": "0001",
            "STAGE0_USB_MANUFACTURER": "Expose OS",
            "STAGE0_USB_PRODUCT": "Expose Stage0 Console",
            "STAGE0_USB_SERIAL": "expose-stage0-clear",
        }
        attributes = {
            "idVendor": constants["STAGE0_USB_VENDOR"],
            "idProduct": constants["STAGE0_USB_PRODUCT_ID"],
            "bcdDevice": constants["STAGE0_USB_BCD_DEVICE"],
            "manufacturer": constants["STAGE0_USB_MANUFACTURER"],
            "product": constants["STAGE0_USB_PRODUCT"],
            "serial": constants["STAGE0_USB_SERIAL"],
        }
        for key, value in constants.items():
            self.assertIn(f'{key}="{value}"', text)

        def accepted(root: Path) -> bool:
            assignments = "\n".join(
                f'{key}="{value}"' for key, value in constants.items()
            )
            result = subprocess.run(
                [
                    "bash",
                    "-c",
                    f"set -eu\n{assignments}\n{functions}\n"
                    'stage0_usb_descriptor_matches "$ROOT"\n',
                ],
                cwd=REPO,
                env={**os.environ, "ROOT": str(root)},
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            return result.returncode == 0

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name, value in attributes.items():
                (root / name).write_text(value + "\n", encoding="ascii")
            self.assertTrue(accepted(root))
            for name, value in attributes.items():
                with self.subTest(name=name):
                    path = root / name
                    path.write_text(value + "-wrong\n", encoding="ascii")
                    self.assertFalse(accepted(root))
                    path.write_text(value + "\n", encoding="ascii")
            for malformed in (
                "expose-stage0-clear",
                "expose-stage0-clear\r\n",
                "expose-stage0-\nclear\n",
                "expose-stage0-clear\n\n",
            ):
                with self.subTest(serial_framing=repr(malformed)):
                    (root / "serial").write_text(malformed, encoding="ascii")
                    self.assertFalse(accepted(root))
            (root / "serial").write_text(
                attributes["serial"] + "\n", encoding="ascii"
            )
            (root / "serial").unlink()
            self.assertFalse(accepted(root))

        capture_start = text.index("capture_acm() {")
        capture_end = text.index("\n}\n\nsummary_value()", capture_start)
        capture = text[capture_start:capture_end]
        self.assertEqual(capture.count("stage0_usb_matches"), 2)
        self.assertNotIn("usb_sysfs_matches", capture)

    def test_runner_rejects_zero_capture_timeout_boundary(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        start = text.index("positive_remaining_seconds() {")
        end = text.index("\n}\n\ncapture_acm()", start) + 2
        function = text[start:end]

        accepted = subprocess.run(
            ["bash", "-c", f"set -eu\n{function}\npositive_remaining_seconds 10 9\n"],
            cwd=REPO,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(accepted.returncode, 0)
        self.assertEqual(accepted.stdout, "1\n")
        for now in (10, 11):
            rejected = subprocess.run(
                [
                    "bash",
                    "-c",
                    f"set -eu\n{function}\npositive_remaining_seconds 10 {now}\n",
                ],
                cwd=REPO,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertNotEqual(rejected.returncode, 0)

    def test_runner_retries_bounded_acm_reenumeration(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        start = text.index("capture_reader_action() {")
        end = text.index("\n}\n\ncapture_acm()", start) + 2
        function = text[start:end]

        for input_status, expected_status, expected_output in (
            (0, 0, "retry\n"),
            (1, 0, "retry\n"),
            (124, 0, "done\n"),
            (2, 1, ""),
            (141, 1, ""),
            (143, 1, ""),
        ):
            result = subprocess.run(
                [
                    "bash",
                    "-c",
                    f"{function}\ncapture_reader_action {input_status}\n",
                ],
                cwd=REPO,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(result.returncode, expected_status)
            self.assertEqual(result.stdout, expected_output)

        for reader_status in (2, 127, 141, 143):
            with self.subTest(propagated_status=reader_status):
                result = subprocess.run(
                    [
                        "bash",
                        "-c",
                        f"{function}\n"
                        "propagate_reader_status() {\n"
                        "    local reader_action reader_status=\"$1\"\n"
                        "    reader_action=\"$(capture_reader_action "
                        "\"$reader_status\")\" || return \"$reader_status\"\n"
                        "}\n"
                        f"propagate_reader_status {reader_status}\n",
                    ],
                    cwd=REPO,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                self.assertEqual(result.returncode, reader_status)
                self.assertEqual(result.stdout, "")

        capture_start = text.index("capture_acm() {")
        capture_end = text.index("\n}\n\nsummary_value()", capture_start)
        capture = text[capture_start:capture_end]
        self.assertIn('saw_acm=1', capture)
        self.assertIn('[ "$saw_acm" = 1 ] && fastboot_usb_matches', capture)
        self.assertIn('retry) sleep 1; continue', capture)
        self.assertIn('done) return 0', capture)
        self.assertIn('return "$reader_status"', capture)
        self.assertLess(
            text.index('transport_returned=0'),
            text.index('wait_child_status ACM_PID ACM_EXIT_STATUS'),
        )
        self.assertLess(
            text.index('wait_child_status ACM_PID ACM_EXIT_STATUS'),
            text.index('wait_child_status REDUCER_PID REDUCER_EXIT_STATUS'),
        )
        self.assertLess(
            text.index('wait_child_status REDUCER_PID REDUCER_EXIT_STATUS'),
            text.index('CHILD_OUTCOME="$(arbitrate_child_statuses'),
        )
        deferred = text.index("trap 'defer_child_signal 130' INT")
        reducer_launch = text.index('REDUCER_PID=$!', deferred)
        acm_launch = text.index('ACM_PID=$!', reducer_launch)
        restored_trap = text.index("trap 'exit 130' INT", acm_launch)
        deferred_exit = text.index(
            '[ "$DEFERRED_CHILD_SIGNAL" -eq 0 ] || exit', restored_trap
        )
        self.assertLess(deferred, reducer_launch)
        self.assertLess(reducer_launch, acm_launch)
        self.assertLess(acm_launch, restored_trap)
        self.assertLess(restored_trap, deferred_exit)
        join_start = text.index(
            "DEFERRED_CHILD_SIGNAL=0", text.index("transport_returned=0")
        )
        join_deferred = text.index("trap 'defer_child_signal 130' INT", join_start)
        join_acm = text.index(
            "wait_child_status ACM_PID ACM_EXIT_STATUS", join_deferred
        )
        join_reducer = text.index(
            "wait_child_status REDUCER_PID REDUCER_EXIT_STATUS", join_acm
        )
        join_restored = text.index("trap 'exit 130' INT", join_reducer)
        self.assertLess(join_deferred, join_acm)
        self.assertLess(join_acm, join_reducer)
        self.assertLess(join_reducer, join_restored)

    def test_runner_collects_exact_child_statuses(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        start = text.index("child_job_is_registered() {")
        end = text.index("\n}\n\nterminate_child_status()", start) + 2
        function = text[start:end]

        for expected in (0, 1, 2, 124, 127, 141, 143, 255):
            with self.subTest(expected=expected):
                result = subprocess.run(
                    [
                        "bash",
                        "-c",
                        "set -euo pipefail\n"
                        "ACM_PID=\nACM_EXIT_STATUS=absent\n"
                        "DEFERRED_CHILD_SIGNAL=0\n"
                        f"(exit {expected}) &\n"
                        "ACM_PID=$!\n"
                        f"{function}\n"
                        "wait_child_status ACM_PID ACM_EXIT_STATUS\n"
                        "printf '%s:%s\\n' \"$ACM_EXIT_STATUS\" \"$ACM_PID\"\n",
                    ],
                    cwd=REPO,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, f"{expected}:\n")

    def test_runner_cleanup_collects_exact_terminated_child_status(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        start = text.index("child_job_is_registered() {")
        end = text.index("\n}\n\ndefer_child_signal()", start) + 2
        function = text[start:end]

        result = subprocess.run(
            [
                "bash",
                "-c",
                "set -euo pipefail\n"
                "ACM_PID=\nACM_EXIT_STATUS=absent\n"
                "timeout() { sleep 0.05; return 0; }\n"
                "sleep 30 &\nACM_PID=$!\n"
                f"{function}\n"
                "terminate_child_status ACM_PID ACM_EXIT_STATUS\n"
                "printf '%s:%s\\n' \"$ACM_EXIT_STATUS\" \"$ACM_PID\"\n",
            ],
            cwd=REPO,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "143:\n")

    def test_runner_join_signal_race_never_uses_a_stale_pid(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        start = text.index("child_job_is_registered() {")
        end = text.index("\n}\n\npersist_failure_receipt()", start) + 2
        functions = text[start:end]
        script = (
            "set -euo pipefail\n"
            "sleep() { /bin/sleep 0.005; }\n"
            "timeout() { /bin/sleep 0.01; return 0; }\n"
            f"{functions}\n"
            "for target_delay in 0.001 30; do\n"
            "  for ((iteration = 0; iteration < 50; iteration++)); do\n"
            "    ACM_PID=\n"
            "    ACM_EXIT_STATUS=absent\n"
            "    DEFERRED_CHILD_SIGNAL=0\n"
            "    trap 'defer_child_signal 143' TERM\n"
            "    if [ \"$target_delay\" = 30 ]; then\n"
            "      /bin/sleep 30 &\n"
            "    else\n"
            "      (/bin/sleep \"$target_delay\"; exit 7) &\n"
            "    fi\n"
            "    ACM_PID=$!\n"
            "    (/bin/sleep 0.001; kill -TERM $$) &\n"
            "    signal_pid=$!\n"
            "    if ! wait_child_status ACM_PID ACM_EXIT_STATUS; then\n"
            "      trap '' TERM\n"
            "      terminate_child_status ACM_PID ACM_EXIT_STATUS\n"
            "    else\n"
            "      trap '' TERM\n"
            "    fi\n"
            "    wait \"$signal_pid\" || true\n"
            "    case \"$ACM_EXIT_STATUS:$ACM_PID\" in\n"
            "      7:|143:) ;;\n"
            "      *) printf 'bad=%s:%s\\n' \"$ACM_EXIT_STATUS\" "
            "\"$ACM_PID\"; exit 1 ;;\n"
            "    esac\n"
            "    trap - TERM\n"
            "  done\n"
            "done\n"
            "printf 'ok\\n'\n"
        )
        result = subprocess.run(
            ["bash", "-c", script],
            cwd=REPO,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "ok\n")

    def test_runner_defers_the_first_signal_across_child_launch(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        start = text.index("defer_child_signal() {")
        end = text.index("\n}\n\npersist_failure_receipt()", start) + 2
        function = text[start:end]
        result = subprocess.run(
            [
                "bash",
                "-c",
                "set -euo pipefail\nDEFERRED_CHILD_SIGNAL=0\n"
                f"{function}\n"
                "defer_child_signal 143\n"
                "defer_child_signal 130\n"
                "printf '%s\\n' \"$DEFERRED_CHILD_SIGNAL\"\n",
            ],
            cwd=REPO,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "143\n")

    def test_runner_child_status_arbitration_is_closed(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        start = text.index("arbitrate_child_statuses() {")
        end = text.index("\n}\n\nsummary_value()", start) + 2
        function = text[start:end]

        matrix = (
            (0, 0, "empty", "joined-clean"),
            (0, 1, "closed", "reducer-closed"),
            (13, 1, "closed", "reducer-closed-acm-auxiliary-failure"),
            (141, 1, "closed", "reducer-closed-acm-auxiliary-failure"),
            (255, 1, "closed", "reducer-closed-acm-auxiliary-failure"),
            (0, 1, "empty", "reducer-unclosed"),
            (0, 2, "closed", "reducer-unclosed"),
            (13, 0, "empty", "acm-failed"),
            (1, 0, "empty", "acm-failed"),
            (141, 0, "empty", "acm-failed"),
            (255, 0, "empty", "acm-failed"),
            (1, 2, "closed", "dual-failed"),
            (141, 1, "invalid", "dual-failed"),
            (141, 2, "closed", "dual-failed"),
            (1, 0, "closed", "dual-failed"),
            (0, 0, "closed", "reducer-unclosed"),
        )
        for acm, reducer, validation, expected in matrix:
            with self.subTest(
                acm=acm, reducer=reducer, validation=validation
            ):
                result = subprocess.run(
                    [
                        "bash",
                        "-c",
                        f"{function}\n"
                        f"arbitrate_child_statuses {acm} {reducer} {validation}\n",
                    ],
                    cwd=REPO,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, expected + "\n")

        self.assertNotIn("sigpipe", text.lower())

        for arguments in (
            (-1, 1, "closed"),
            (256, 1, "closed"),
            ("00", 1, "closed"),
            (0, "01", "closed"),
            (0, 1, "raw"),
        ):
            with self.subTest(arguments=arguments):
                result = subprocess.run(
                    [
                        "bash",
                        "-c",
                        f"{function}\n"
                        "arbitrate_child_statuses "
                        + " ".join(str(value) for value in arguments)
                        + "\n",
                    ],
                    cwd=REPO,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                self.assertNotEqual(result.returncode, 0)

    def test_runner_and_failure_receipt_child_classifiers_match(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        shell_start = text.index("arbitrate_child_statuses() {")
        shell_end = text.index("\n}\n\nsummary_value()", shell_start) + 2
        shell_classifier = text[shell_start:shell_end]
        publisher_start = text.index("persist_failure_receipt() {")
        python_start = text.index(
            "def classify_child_outcome(", publisher_start
        )
        python_end = text.index("\ndef fields(", python_start)
        namespace: dict[str, object] = {}
        exec(text[python_start:python_end], namespace)
        publisher_classifier = namespace["classify_child_outcome"]
        self.assertTrue(callable(publisher_classifier))

        result = subprocess.run(
            [
                "bash",
                "-c",
                f"{shell_classifier}\n"
                "for acm_status in {0..255}; do\n"
                "  for reducer_status in 0 1 2; do\n"
                "    for validation in empty closed invalid; do\n"
                "      printf '%s:%s:%s=' \"$acm_status\" "
                "\"$reducer_status\" \"$validation\"\n"
                "      arbitrate_child_statuses \"$acm_status\" "
                "\"$reducer_status\" \"$validation\"\n"
                "    done\n"
                "  done\n"
                "done\n",
            ],
            cwd=REPO,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        joined_clean = []
        for line in result.stdout.splitlines():
            inputs, shell_outcome = line.split("=", 1)
            acm_text, reducer_text, validation = inputs.split(":")
            acm_status = int(acm_text)
            reducer_status = int(reducer_text)
            expected = publisher_classifier(
                acm_status, reducer_status, validation
            )
            self.assertEqual(shell_outcome, expected, inputs)
            if shell_outcome == "joined-clean":
                joined_clean.append((acm_status, reducer_status, validation))
        self.assertEqual(joined_clean, [(0, 0, "empty")])

    def test_runner_validates_only_stable_closed_reducer_status(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        start = text.index("classify_reducer_status() {")
        end = text.index("\n}\n\n# @ref LLP 0157", start) + 2
        function = text[start:end]
        closed = v17_downstream_failure((
            b"native IMS diagnostic reduction failed "
            b"code=imsa_final_observation_invalid strategy=quiet-wds-rx-16x3s "
            b"slot=-1 boundary=entry reason=prerequisite "
            b"failed_check=bootstrap-init-nas-primary "
            b"final_window_status=1 slots_completed=0 wds_drains=0 "
            b"imsa_registration_requests=0 imsa_voice_requests=0 "
            b"ims_wds_next_transaction=8 final_age_3s_bucket=absent "
            b"nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=lookup-failed"
        ), pre_status=3, final_transaction=3)
        legacy_nas_primary = closed.replace(
            b" nas_primary_failure_phase=bind-open"
            b" nas_primary_failure_outcome=lookup-failed",
            b"",
        )

        def classify(
            status_bytes: bytes | None,
            *,
            summary: bytes = b"",
            kind: str = "regular",
        ) -> subprocess.CompletedProcess[str]:
            temporary = tempfile.TemporaryDirectory()
            self.addCleanup(temporary.cleanup)
            evidence = Path(temporary.name) / "evidence"
            evidence.mkdir(mode=0o700)
            os.chmod(evidence, 0o700)
            summary_path = evidence / "ims-summary.txt"
            summary_path.write_bytes(summary)
            os.chmod(summary_path, 0o600)
            status_path = evidence / "reducer-status.txt"
            if kind == "regular" and status_bytes is not None:
                status_path.write_bytes(status_bytes)
                os.chmod(status_path, 0o600)
            elif kind == "wrong-mode":
                status_path.write_bytes(status_bytes or b"")
                os.chmod(status_path, 0o644)
            elif kind == "symlink":
                status_path.symlink_to(summary_path)
            elif kind == "fifo":
                os.mkfifo(status_path, 0o600)
            elif kind == "hardlink":
                source = evidence / "source"
                source.write_bytes(status_bytes or b"")
                os.chmod(source, 0o600)
                os.link(source, status_path)
            elif kind == "directory":
                status_path.mkdir(mode=0o700)
            elif kind != "missing":
                self.fail(f"unknown kind: {kind}")
            value = evidence.stat()
            script = (
                "set -euo pipefail\n"
                f'PYTHON_LAUNCH=("{sys.executable}" -I -S)\n'
                f'EVIDENCE_ROOT="{evidence}"\n'
                f'EVIDENCE_ROOT_ID="{value.st_dev}:{value.st_ino}"\n'
                f"{function}\n"
                "classify_reducer_status\n"
            )
            return subprocess.run(
                ["bash", "-c", script],
                cwd=REPO,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        for payload, summary, expected in (
            (b"", b"summary-is-allowed-on-success\n", "empty\n"),
            (closed, b"", "closed\n"),
            (
                b"native IMS diagnostic reduction failed code=io\n",
                b"",
                "closed\n",
            ),
            (closed, b"partial-summary\n", "invalid\n"),
            (legacy_nas_primary, b"", "invalid\n"),
            (closed.rstrip(b"\n"), b"", "invalid\n"),
            (closed + b"second-line\n", b"", "invalid\n"),
            (
                b"native IMS diagnostic reduction failed code=io path=/private\n",
                b"",
                "invalid\n",
            ),
            (b"x" * 4097, b"", "invalid\n"),
            (b"native IMS diagnostic reduction failed code=io\xff\n", b"", "invalid\n"),
        ):
            with self.subTest(payload=payload[:40], summary=summary):
                result = classify(payload, summary=summary)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, expected)

        for kind in ("missing", "wrong-mode", "symlink", "fifo", "hardlink", "directory"):
            with self.subTest(kind=kind):
                result = classify(closed, kind=kind)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "invalid\n")

    def test_runner_status_classifiers_share_exact_pre_window_projection(
        self,
    ) -> None:
        text = RUNNER.read_text(encoding="utf-8")

        def embedded_classifier(anchor: str, closed_name: str):
            anchor_start = text.index(anchor)
            constants_start = text.index(
                f"{closed_name} = re.compile(", anchor_start
            )
            helper_start = text.index(
                "def closed_reducer_status(value):", constants_start
            )
            helper_end = text.index("\ndef ", helper_start + 4)
            namespace = {"re": __import__("re")}
            exec(
                text[constants_start:helper_start]
                + text[helper_start:helper_end],
                namespace,
            )
            return namespace["closed_reducer_status"]

        publisher = embedded_classifier(
            "persist_failure_receipt() {", "CLOSED_REDUCER_STATUS"
        )
        runtime = embedded_classifier("classify_reducer_status() {", "CLOSED")
        wds_entry_drain = (
            b" status=connected reconfiguration=0 wrong_family=0 recovered=0 "
            b"current_connected=1 malformed=0 drain=1 cause_shape=none "
            b"basic_end=absent verbose_type=absent verbose_end=absent "
            b"bearer_age_5s_bucket=absent"
        )
        wds_cutoff_continuity = (
            b" status=disconnected reconfiguration=0 wrong_family=0 "
            b"recovered=0 current_connected=0 malformed=0 drain=0 "
            b"cause_shape=both basic_end=other verbose_type=cm "
            b"verbose_end=other bearer_age_5s_bucket=12"
        )
        entry_imsa_suffix = (
            b" entry_imsa_drain_failure_class=receive-transport "
            b"entry_imsa_indications_consumed=0"
        )
        entry_imsa_classes = (
            b"receive-stopped",
            b"receive-transport",
            b"peer-mismatch",
            b"packet-oversize",
            b"wire-invalid",
            b"unexpected-indication",
            b"indication-cap",
            b"unexpected-bootstrap-bind-response",
            b"unexpected-bootstrap-indications-response",
            b"unexpected-other-response",
            b"unexpected-packet-type",
        )
        valid = (
            b"native IMS diagnostic reduction failed "
            b"code=imsa_pre_window_invalid "
            b"strategy=query-imsa-registration-60x1s slot=-1 "
            b"boundary=entry reason=imsa-drain failed_check=entry-imsa-drain "
            b"pre_window_status=1 slots_completed=0 imsa_drain_checkpoints=0 "
            b"ims_wds_drains=0 imsa_registration_requests=0 "
            b"imsa_response_successes=0 imsa_registration_present=0 "
            b"imsa_registration_nonzero=0 imsa_next_transaction=3 "
            b"ims_wds_next_transaction=8"
            + entry_imsa_suffix
            + b"\n",
            b"native IMS diagnostic reduction failed "
            b"code=imsa_pre_window_invalid "
            b"strategy=query-imsa-registration-60x1s slot=-1 "
            b"boundary=entry reason=wds-drain failed_check=entry-wds-drain "
            b"pre_window_status=1 slots_completed=0 imsa_drain_checkpoints=1 "
            b"ims_wds_drains=0 imsa_registration_requests=0 "
            b"imsa_response_successes=0 imsa_registration_present=0 "
            b"imsa_registration_nonzero=0 imsa_next_transaction=3 "
            b"ims_wds_next_transaction=8"
            + wds_entry_drain
            + b"\n",
            b"native IMS diagnostic reduction failed "
            b"code=imsa_pre_window_invalid "
            b"strategy=query-imsa-registration-60x1s slot=5 "
            b"boundary=request-window reason=registration-response "
            b"failed_check=registration-response pre_window_status=1 "
            b"slots_completed=5 imsa_drain_checkpoints=6 ims_wds_drains=1 "
            b"imsa_registration_requests=6 imsa_response_successes=5 "
            b"imsa_registration_present=5 imsa_registration_nonzero=0 "
            b"imsa_next_transaction=9 ims_wds_next_transaction=8\n",
            b"native IMS diagnostic reduction failed "
            b"code=imsa_pre_window_invalid strategy=quiet-imsa-rx-60x1s "
            b"slot=60 boundary=window-end reason=wds-continuity "
            b"failed_check=cutoff-wds-continuity pre_window_status=2 "
            b"slots_completed=60 imsa_drain_checkpoints=61 ims_wds_drains=1 "
            b"imsa_registration_requests=0 imsa_response_successes=0 "
            b"imsa_registration_present=0 imsa_registration_nonzero=0 "
            b"imsa_next_transaction=3 ims_wds_next_transaction=8"
            + wds_cutoff_continuity
            + b"\n",
            b"native IMS diagnostic reduction failed "
            b"code=imsa_pre_window_shape\n",
            b"native IMS diagnostic reduction failed "
            b"code=imsa_pre_window_order\n",
        )
        valid_with_age_cap = valid[3].replace(
            b"bearer_age_5s_bucket=12", b"bearer_age_5s_bucket=24plus"
        )
        for payload in (*valid, valid_with_age_cap):
            with self.subTest(valid=payload[:80]):
                self.assertTrue(publisher(payload))
                self.assertTrue(runtime(payload))

        for failure_class in entry_imsa_classes:
            counts = (64,) if failure_class == b"indication-cap" else (0, 63)
            for indications_consumed in counts:
                payload = valid[0].replace(
                    b"receive-transport",
                    failure_class,
                ).replace(
                    b"entry_imsa_indications_consumed=0",
                    (
                        b"entry_imsa_indications_consumed="
                        + str(indications_consumed).encode("ascii")
                    ),
                )
                with self.subTest(
                    entry_imsa_failure_class=failure_class,
                    indications_consumed=indications_consumed,
                ):
                    self.assertTrue(publisher(payload))
                    self.assertTrue(runtime(payload))

        cutoff_by_strategy = {
            "quiet": valid[3],
            "query": valid[3].replace(
                b"strategy=quiet-imsa-rx-60x1s",
                b"strategy=query-imsa-registration-60x1s",
            ).replace(
                b"imsa_registration_requests=0 imsa_response_successes=0 "
                b"imsa_registration_present=0",
                b"imsa_registration_requests=60 imsa_response_successes=60 "
                b"imsa_registration_present=60",
            ).replace(
                b"imsa_next_transaction=3", b"imsa_next_transaction=63"
            ),
        }
        entry_by_strategy = {
            name: payload.replace(
                b"slot=60 boundary=window-end",
                b"slot=-1 boundary=entry",
            ).replace(
                b"failed_check=cutoff-wds-continuity",
                b"failed_check=entry-wds-continuity",
            ).replace(
                b"slots_completed=60 imsa_drain_checkpoints=61 "
                b"ims_wds_drains=1 imsa_registration_requests=60 "
                b"imsa_response_successes=60 imsa_registration_present=60 "
                b"imsa_registration_nonzero=0 imsa_next_transaction=63",
                b"slots_completed=0 imsa_drain_checkpoints=1 "
                b"ims_wds_drains=0 imsa_registration_requests=0 "
                b"imsa_response_successes=0 imsa_registration_present=0 "
                b"imsa_registration_nonzero=0 imsa_next_transaction=3",
            ).replace(
                b"slots_completed=60 imsa_drain_checkpoints=61 "
                b"ims_wds_drains=1",
                b"slots_completed=0 imsa_drain_checkpoints=1 "
                b"ims_wds_drains=0",
            )
            for name, payload in cutoff_by_strategy.items()
        }
        bearer_ages = (
            (b"absent",)
            + tuple(str(age).encode("ascii") for age in range(24))
            + (b"24plus",)
        )
        for name, template in cutoff_by_strategy.items():
            for bearer_age in bearer_ages:
                payload = template.replace(
                    b"bearer_age_5s_bucket=12",
                    b"bearer_age_5s_bucket=" + bearer_age,
                )
                expected = (
                    bearer_age == b"24plus"
                    or bearer_age != b"absent" and int(bearer_age) >= 12
                )
                with self.subTest(
                    pre_boundary="cutoff",
                    strategy=name,
                    bearer_age=bearer_age,
                ):
                    self.assertEqual(publisher(payload), expected)
                    self.assertEqual(runtime(payload), expected)
        for name, template in entry_by_strategy.items():
            for bearer_age in bearer_ages:
                payload = template.replace(
                    b"bearer_age_5s_bucket=12",
                    b"bearer_age_5s_bucket=" + bearer_age,
                )
                expected = bearer_age != b"absent"
                with self.subTest(
                    pre_boundary="entry",
                    strategy=name,
                    bearer_age=bearer_age,
                ):
                    self.assertEqual(publisher(payload), expected)
                    self.assertEqual(runtime(payload), expected)

        for boundary_name, templates in (
            ("entry", entry_by_strategy),
            ("cutoff", cutoff_by_strategy),
        ):
            for strategy_name, template in templates.items():
                for failure_kind in ("drain", "continuity"):
                    failure = template
                    if failure_kind == "drain":
                        failure = failure.replace(
                            b"reason=wds-continuity", b"reason=wds-drain"
                        ).replace(
                            b"-wds-continuity", b"-wds-drain"
                        ).replace(
                            b"pre_window_status=2", b"pre_window_status=1"
                        )
                    for bits in range(64):
                        (
                            reconfiguration,
                            wrong_family,
                            recovered,
                            current_connected,
                            malformed,
                            drain,
                        ) = tuple((bits >> shift) & 1 for shift in range(6))
                        connected_projection = (
                            " status=connected "
                            f"reconfiguration={reconfiguration} "
                            f"wrong_family={wrong_family} "
                            f"recovered={recovered} "
                            f"current_connected={current_connected} "
                            f"malformed={malformed} drain={drain} "
                            "cause_shape=none basic_end=absent "
                            "verbose_type=absent verbose_end=absent "
                            "bearer_age_5s_bucket=absent"
                        ).encode("ascii")
                        payload = failure.replace(
                            wds_cutoff_continuity, connected_projection
                        )
                        semantic = bool(
                            reconfiguration or wrong_family or malformed
                        )
                        expected = (
                            current_connected == 1
                            and recovered == 0
                            and (
                                semantic
                                if failure_kind == "continuity"
                                else not semantic and drain == 1
                            )
                        )
                        with self.subTest(
                            pre_connected_boundary=boundary_name,
                            strategy=strategy_name,
                            failure_kind=failure_kind,
                            flags=bits,
                        ):
                            self.assertEqual(publisher(payload), expected)
                            self.assertEqual(runtime(payload), expected)

        for transaction in range(4):
            payload = (
                b"native IMS diagnostic reduction failed "
                b"code=imsa_pre_window_invalid "
                b"strategy=query-imsa-registration-60x1s slot=-1 "
                b"boundary=entry reason=internal-contract "
                b"failed_check=internal-contract pre_window_status=1 "
                b"slots_completed=0 imsa_drain_checkpoints=0 "
                b"ims_wds_drains=0 imsa_registration_requests=0 "
                b"imsa_response_successes=0 imsa_registration_present=0 "
                b"imsa_registration_nonzero=0 "
                + f"imsa_next_transaction={transaction} ".encode("ascii")
                + b"ims_wds_next_transaction=8\n"
            )
            with self.subTest(internal_entry_transaction=transaction):
                self.assertTrue(publisher(payload))
                self.assertTrue(runtime(payload))

        base = valid[2]
        invalid = (
            base.replace(b"reason=registration-response", b"reason=observer"),
            base.replace(b"pre_window_status=1", b"pre_window_status=2"),
            base.replace(b"slots_completed=5", b"slots_completed=4"),
            base.replace(b"imsa_drain_checkpoints=6", b"imsa_drain_checkpoints=7"),
            base.replace(b"imsa_registration_requests=6", b"imsa_registration_requests=5"),
            base.replace(b"imsa_response_successes=5", b"imsa_response_successes=6"),
            base.replace(b"imsa_next_transaction=9", b"imsa_next_transaction=8"),
            valid[0].replace(
                b"imsa_next_transaction=3", b"imsa_next_transaction=0"
            ),
            valid[0].replace(entry_imsa_suffix, b""),
            valid[0].replace(b"receive-transport", b"invalid-argument"),
            valid[0].replace(b"receive-transport", b"unknown"),
            valid[0].replace(
                b"entry_imsa_indications_consumed=0",
                b"entry_imsa_indications_consumed=64",
            ),
            valid[0].replace(
                b"receive-transport", b"indication-cap"
            ).replace(
                b"entry_imsa_indications_consumed=0",
                b"entry_imsa_indications_consumed=63",
            ),
            valid[0].replace(
                b"entry_imsa_indications_consumed=0",
                b"entry_imsa_indications_consumed=00",
            ),
            valid[0].replace(
                b"entry_imsa_indications_consumed=0",
                b"entry_imsa_indications_consumed=01",
            ),
            valid[0].replace(
                b"entry_imsa_indications_consumed=0",
                b"entry_imsa_indications_consumed=65",
            ),
            valid[0].replace(
                entry_imsa_suffix,
                b" entry_imsa_indications_consumed=0 "
                b"entry_imsa_drain_failure_class=receive-transport",
            ),
            valid[0].replace(
                b" entry_imsa_indications_consumed=0", b""
            ),
            valid[0].replace(
                b" entry_imsa_drain_failure_class=receive-transport", b""
            ),
            valid[0].replace(
                entry_imsa_suffix,
                entry_imsa_suffix + entry_imsa_suffix,
            ),
            base.rstrip(b"\n") + entry_imsa_suffix + b"\n",
            (
                b"native IMS diagnostic reduction failed "
                b"code=imsa_pre_window_invalid\n"
            ),
            valid[1].replace(wds_entry_drain, b""),
            valid[3].replace(wds_cutoff_continuity, b""),
            valid[0].replace(
                b"ims_wds_next_transaction=8",
                b"ims_wds_next_transaction=8" + wds_entry_drain,
            ),
            valid[1].replace(b"drain=1", b"drain=0"),
            valid[1].replace(b"status=connected", b"status=disconnected"),
            valid[3].replace(
                b"bearer_age_5s_bucket=12",
                b"bearer_age_5s_bucket=absent",
            ),
            valid[3].replace(
                b"bearer_age_5s_bucket=12", b"bearer_age_5s_bucket=24"
            ),
            valid[3].replace(
                b"bearer_age_5s_bucket=12", b"bearer_age_5s_bucket=25"
            ),
            valid[3].replace(b"verbose_type=cm", b"verbose_type=absent"),
            valid[3].replace(b"status=disconnected", b"status=connected"),
            valid[3].replace(
                b"status=disconnected reconfiguration=0",
                b"reconfiguration=0 status=disconnected",
            ),
            valid[3].replace(
                b" cause_shape=both", b" stray=1 cause_shape=both"
            ),
            (
                b"native IMS diagnostic reduction failed "
                b"code=imsa_pre_window_invalid "
                b"strategy=query-imsa-registration-60x1s slot=-1 "
                b"boundary=entry reason=internal-contract "
                b"failed_check=internal-contract pre_window_status=1 "
                b"slots_completed=0 imsa_drain_checkpoints=0 "
                b"ims_wds_drains=0 imsa_registration_requests=0 "
                b"imsa_response_successes=0 imsa_registration_present=0 "
                b"imsa_registration_nonzero=0 imsa_next_transaction=4 "
                b"ims_wds_next_transaction=8\n"
            ),
            base.replace(b"failed_check=registration-response ", b""),
            base.rstrip(b"\n"),
            base.rstrip(b"\n") + b"\r\n",
            base.rstrip(b"\n") + b"\r\r\n",
            valid[-1].replace(b"\n", b" unexpected=1\n"),
        )
        for payload in invalid:
            with self.subTest(invalid=payload[:80]):
                self.assertFalse(publisher(payload))
                self.assertFalse(runtime(payload))

        final_base = (
            b"native IMS diagnostic reduction failed "
            b"code=imsa_final_observation_invalid "
            b"strategy=quiet-wds-rx-16x3s slot=-1 boundary=entry "
            b"reason=prerequisite failed_check=post-general-wds "
            b"final_window_status=1 slots_completed=0 wds_drains=0 "
            b"imsa_registration_requests=0 imsa_voice_requests=0 "
            b"ims_wds_next_transaction=8 final_age_3s_bucket=absent"
        )
        runtime_base = (
            b"native IMS diagnostic reduction failed "
            b"code=imsa_final_observation_invalid "
            b"strategy=quiet-wds-rx-16x3s slot=-1 boundary=entry "
            b"reason=clock failed_check=none final_window_status=1 "
            b"slots_completed=0 wds_drains=1 "
            b"imsa_registration_requests=0 imsa_voice_requests=0 "
            b"ims_wds_next_transaction=8 final_age_3s_bucket=absent"
        )
        continuity_base = (
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_continuity_invalid phase=final-observation "
            b"attempt=6 boundary=slot-post-subslots status=disconnected "
            b"reconfiguration=0 wrong_family=0 recovered=0 "
            b"current_connected=0 malformed=0 drain=0 cause_shape=none "
            b"basic_end=absent verbose_type=absent verbose_end=absent "
            b"bearer_age_5s_bucket=17 dfs_policy_success_steps=5 "
            b"imsa_registration_samples=0 imsa_registration_max=0 "
            b"imsa_voice_samples=0 imsa_voice_available_wwan_samples=0 "
            b"imsa_query_failures=0 dfs_socket_query_batches=0 "
            b"final_age_3s_bucket=6 strategy=quiet-wds-rx-16x3s "
            b"slots_completed=6 wds_drains=13 "
            b"imsa_registration_requests=0 imsa_voice_requests=0 "
            b"final_window_status=2"
        )
        query_complete = v17_downstream_failure(
            final_base, legacy_nas_attempts=3
        )
        quiet_complete = v17_downstream_failure(
            final_base,
            pre_strategy="quiet-imsa-rx-60x1s",
            legacy_nas_attempts=3,
        )
        continuity_complete = v17_downstream_failure(
            continuity_base, legacy_nas_attempts=3
        )
        early_complete = v17_downstream_failure(
            final_base.replace(
                b"failed_check=post-general-wds",
                b"failed_check=bootstrap-init-syshealth",
            ),
            legacy_nas_attempts=3,
        )
        runtime_complete = v17_downstream_failure(
            runtime_base, legacy_nas_attempts=1
        )
        post_general_without_nas_attempt = v17_downstream_failure(
            final_base, legacy_nas_attempts=0
        )
        not_attempted = tuple(
            v17_downstream_failure(
                final_base.replace(
                    b"failed_check=post-general-wds",
                    b"failed_check=bootstrap-init-syshealth",
                ),
                pre_status=3,
                final_transaction=transaction,
            )
            for transaction in range(4)
        )
        pre_completion_impossible = (
            b"internal-contract",
            b"bootstrap-init-dsd-secondary",
            b"bootstrap-init-dsd-primary",
            b"uim-data-plane-dpm",
            b"uim-data-plane-wda",
            b"uim-data-plane-ipa",
            b"uim-data-plane-dms",
            b"ims-owner-dfs-dsd-secondary-rebind",
            b"ims-owner-dfs-admin-wds",
            b"ims-owner-dfs-dsd-primary-rebind",
            b"ims-owner-dfs-dsd-ims",
            b"ims-owner-dfs-control",
            b"ims-owner-dfs-wds",
            b"ims-owner-dfs-qos-invariant",
            b"ims-owner-dfs-link-observer",
            b"ims-owner-dfs-wds-policy",
            b"ims-owner-dfs-ipa-filter",
            b"ims-owner-dfs-policy",
            b"post-dfs-settings-link",
            b"pre-window-incomplete",
            b"pre-window-dfs-socket-prepare",
            b"pre-window-dfs-socket-query",
            b"entry-imsa-fd",
            b"entry-ims-wds-fd",
            b"entry-imsa-transaction-mismatch",
            b"entry-ims-wds-transaction-not-8",
            b"entry-observer-unseen",
            b"entry-observer-transition",
            b"entry-observer-malformed",
            b"entry-observer-reconfiguration",
            b"entry-observer-wrong-family",
            b"entry-observer-failed",
            b"entry-observer-not-current",
        )
        for payload in (
            query_complete,
            quiet_complete,
            continuity_complete,
            early_complete,
            runtime_complete,
            post_general_without_nas_attempt,
            *not_attempted,
        ):
            with self.subTest(valid_downstream_join=payload[-120:]):
                self.assertTrue(publisher(payload))
                self.assertTrue(runtime(payload))

        invalid_downstream = (
            b"native IMS diagnostic reduction failed "
            b"code=imsa_final_observation_invalid\n",
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_continuity_invalid\n",
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_continuity_invalid phase=wrong\n",
            b"native IMS diagnostic reduction failed "
            b"code=imsa_final_observation_invalid slot=-1\n",
            final_base + b"\n",
            continuity_base + b"\n",
            query_complete.replace(
                b"pre_strategy=query-imsa-registration-60x1s",
                b"pre_strategy=quiet-imsa-rx-60x1s",
            ),
            quiet_complete.replace(
                b"pre_strategy=quiet-imsa-rx-60x1s",
                b"pre_strategy=query-imsa-registration-60x1s",
            ),
            query_complete.replace(
                b"imsa_pre_post_delay=1 imsa_pre_slots_completed=60",
                b"imsa_pre_slots_completed=60 imsa_pre_post_delay=1",
            ),
            query_complete.replace(
                b" legacy_nas_attempts=3",
                b" stray=1 legacy_nas_attempts=3",
            ),
            query_complete.replace(
                b"imsa_pre_window_status=0",
                b"imsa_pre_window_status=3",
            ),
            query_complete.replace(
                b"imsa_pre_final_transaction=63",
                b"imsa_pre_final_transaction=3",
            ),
            v17_downstream_failure(
                final_base,
                pre_status=3,
                final_transaction=4,
            ),
            v17_downstream_failure(
                final_base,
                pre_status=3,
                final_transaction=3,
            ),
            v17_downstream_failure(
                continuity_base,
                pre_status=3,
                final_transaction=3,
            ),
            v17_downstream_failure(
                final_base.replace(
                    b"failed_check=post-general-wds",
                    b"failed_check=pre-window-incomplete",
                ),
            ),
            v17_downstream_failure(
                final_base.replace(
                    b"failed_check=post-general-wds",
                    b"failed_check=pre-window-incomplete",
                ),
                pre_status=3,
                final_transaction=3,
            ),
            not_attempted[0].replace(
                b"imsa_pre_slots_completed=0",
                b"imsa_pre_slots_completed=60",
            ),
            query_complete.replace(
                b"failed_check=post-general-wds",
                b"failed_check=pre-window-registration-observed",
            ),
            query_complete.replace(
                b" final_window_status=1",
                b" imsa_pre_samples=60 final_window_status=1",
            ),
            continuity_complete.replace(
                b" final_window_status=2",
                b" imsa_pre_registration_max=0 final_window_status=2",
            ),
            v17_downstream_failure(
                final_base.replace(
                    b"failed_check=post-general-wds",
                    b"failed_check=uim-data-plane-dms",
                ),
                pre_status=3,
                final_transaction=2,
                legacy_nas_attempts=1,
            ),
            v17_downstream_failure(
                final_base.replace(
                    b"failed_check=post-general-wds",
                    b"failed_check=ims-owner-dfs-qos-invariant",
                ),
                pre_status=3,
                final_transaction=3,
            ),
            *(
                query_complete.replace(
                    b"failed_check=post-general-wds",
                    b"failed_check=" + failed_check,
                )
                for failed_check in pre_completion_impossible
            ),
            quiet_complete.replace(
                b"failed_check=post-general-wds",
                b"failed_check=ims-owner-dfs-wds",
            ),
            v17_downstream_failure(runtime_base, legacy_nas_attempts=0),
            query_complete.rstrip(b"\n")
            + query_complete[query_complete.index(b" pre_strategy=") :],
            v17_downstream_failure(
                b"native IMS diagnostic reduction failed code=io"
            ),
            v17_downstream_failure(valid[0]),
        )
        for payload in invalid_downstream:
            with self.subTest(invalid_downstream_join=payload[-120:]):
                self.assertFalse(publisher(payload))
                self.assertFalse(runtime(payload))

    def test_runner_status_classifiers_close_full_v17_downstream_base(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")

        def embedded_namespace(anchor: str, closed_name: str):
            anchor_start = text.index(anchor)
            constants_start = text.index(
                f"{closed_name} = re.compile(", anchor_start
            )
            helper_start = text.index(
                "def closed_reducer_status(value):", constants_start
            )
            helper_end = text.index("\ndef ", helper_start + 4)
            namespace = {"re": __import__("re")}
            exec(
                text[constants_start:helper_start]
                + text[helper_start:helper_end],
                namespace,
            )
            return namespace

        namespaces = (
            embedded_namespace(
                "persist_failure_receipt() {", "CLOSED_REDUCER_STATUS"
            ),
            embedded_namespace("classify_reducer_status() {", "CLOSED"),
        )
        classifiers = tuple(
            namespace["closed_reducer_status"] for namespace in namespaces
        )

        def prerequisite_base(failed_check: bytes, transaction: int) -> bytes:
            base = (
                b"native IMS diagnostic reduction failed "
                b"code=imsa_final_observation_invalid "
                b"strategy=quiet-wds-rx-16x3s slot=-1 boundary=entry "
                b"reason=prerequisite failed_check="
                + failed_check
                + b" final_window_status=1 slots_completed=0 wds_drains=0 "
                b"imsa_registration_requests=0 imsa_voice_requests=0 "
                + f"ims_wds_next_transaction={transaction} ".encode("ascii")
                + b"final_age_3s_bucket=absent"
            )
            if failed_check == b"bootstrap-init-nas-primary":
                base += (
                    b" nas_primary_failure_phase=bind-open "
                    b"nas_primary_failure_outcome=lookup-failed"
                )
            elif failed_check == b"post-nas-health":
                base += (
                    b" post_nas_failure_phase=serving "
                    b"post_nas_failure_outcome=transport-failed "
                    b"post_nas_attempts=1"
                )
            return base + b"\n"

        for namespace in namespaces:
            helper = namespace["final_invalid_failure_valid"]
            not_attempted = namespace["PRE_NOT_ATTEMPTED_FAILED_CHECKS"]
            zero_transaction = namespace[
                "PRE_NOT_ATTEMPTED_TRANSACTION_ZERO_CHECKS"
            ]
            seven_transaction = namespace[
                "PRE_NOT_ATTEMPTED_TRANSACTION_SEVEN_CHECKS"
            ]
            imsa_transaction_three = namespace[
                "PRE_NOT_ATTEMPTED_IMSA_TRANSACTION_THREE_CHECKS"
            ]
            at_or_before_bootstrap_imsa = {
                b"bootstrap-init-syshealth",
                b"bootstrap-init-time-sync",
                b"bootstrap-init-pdc-primary",
                b"bootstrap-init-pdc-secondary",
                b"bootstrap-init-pdc-qms",
                b"bootstrap-init-voice-global",
                b"bootstrap-init-voice-secondary",
                b"bootstrap-init-voice-primary",
                b"bootstrap-init-imss-primary",
                b"bootstrap-init-imss-secondary",
                b"bootstrap-init-imsa",
            }
            self.assertEqual(len(not_attempted), 37)
            self.assertEqual(len(imsa_transaction_three), 26)
            self.assertEqual(
                not_attempted,
                at_or_before_bootstrap_imsa | imsa_transaction_three,
            )

            def wds_transaction_reachable(
                failed_check: bytes, transaction: int
            ) -> bool:
                return (
                    transaction == 0
                    if failed_check in zero_transaction
                    else transaction == 7
                    if failed_check in seven_transaction
                    else transaction in {7, 8}
                    if failed_check == b"post-dfs-settings-link"
                    else transaction <= 7
                    if failed_check == b"ims-owner-dfs-wds"
                    else True
                )

            for failed_check in not_attempted:
                for transaction in range(9):
                    self.assertEqual(
                        helper(
                            prerequisite_base(failed_check, transaction), b"3"
                        ),
                        wds_transaction_reachable(failed_check, transaction),
                        (failed_check, transaction),
                    )
                for imsa_transaction in range(4):
                    for wds_transaction in range(9):
                        payload = v17_downstream_failure(
                            prerequisite_base(failed_check, wds_transaction),
                            pre_status=3,
                            final_transaction=imsa_transaction,
                        )
                        expected = (
                            wds_transaction_reachable(
                                failed_check, wds_transaction
                            )
                            and (
                                failed_check not in imsa_transaction_three
                                or imsa_transaction == 3
                            )
                        )
                        self.assertEqual(
                            namespace["closed_reducer_status"](payload),
                            expected,
                            (
                                failed_check,
                                imsa_transaction,
                                wds_transaction,
                            ),
                        )

            completed_allowed = (
                {
                    *not_attempted,
                    b"post-general-wds",
                    b"post-nas-health",
                }
                - namespace["PRE_COMPLETION_IMPOSSIBLE_FAILED_CHECKS"]
            )
            self.assertEqual(len(completed_allowed), 22)
            all_checks = (
                not_attempted
                | namespace["PRE_COMPLETION_IMPOSSIBLE_FAILED_CHECKS"]
                | {b"post-general-wds", b"post-nas-health"}
            )
            for failed_check in all_checks:
                for transaction in range(9):
                    self.assertEqual(
                        helper(
                            prerequisite_base(failed_check, transaction), b"0"
                        ),
                        failed_check in completed_allowed and transaction == 8,
                        (failed_check, transaction),
                    )

        def final_failure(
            slot: int,
            boundary: str,
            reason: str,
            slots_completed: int,
            wds_drains: int,
        ) -> bytes:
            body = (
                "native IMS diagnostic reduction failed "
                "code=imsa_final_observation_invalid "
                "strategy=quiet-wds-rx-16x3s "
                f"slot={slot} boundary={boundary} reason={reason} "
                "failed_check=none final_window_status=1 "
                f"slots_completed={slots_completed} wds_drains={wds_drains} "
                "imsa_registration_requests=0 imsa_voice_requests=0 "
                "ims_wds_next_transaction=8 final_age_3s_bucket=absent"
            ).encode("ascii")
            return v17_downstream_failure(body, legacy_nas_attempts=1)

        valid_runtime = set()

        def add_runtime(
            slot: int,
            boundary: str,
            reason: str,
            slots_completed: int,
            wds_drains: int,
        ) -> None:
            valid_runtime.add(
                (
                    slot,
                    boundary.encode("ascii"),
                    reason.encode("ascii"),
                    slots_completed,
                    wds_drains,
                )
            )

        add_runtime(-1, "entry", "wds-drain", 0, 0)
        add_runtime(-1, "entry", "clock", 0, 1)
        for slot in range(16):
            before_start = 1 if slot == 0 else 2 * slot
            add_runtime(slot, "slot-start", "clock", slot, before_start)
            add_runtime(slot, "slot-start", "deadline", slot, before_start)
            add_runtime(
                slot,
                "slot-start",
                "imsa-drain",
                slot,
                before_start + (slot != 0),
            )
            if slot != 0:
                add_runtime(
                    slot, "slot-start", "deadline", slot, before_start + 1
                )
                add_runtime(
                    slot, "slot-start", "wds-drain", slot, before_start
                )
            before_post = 2 * slot + 1
            add_runtime(
                slot, "slot-post-subslots", "deadline", slot, before_post
            )
            add_runtime(
                slot,
                "slot-post-subslots",
                "deadline",
                slot,
                before_post + 1,
            )
            add_runtime(
                slot, "slot-post-subslots", "wds-drain", slot, before_post
            )
            add_runtime(
                slot,
                "slot-post-subslots",
                "imsa-drain",
                slot,
                before_post + 1,
            )
        add_runtime(16, "window-end", "deadline", 16, 32)
        add_runtime(16, "window-end", "deadline", 16, 33)
        add_runtime(16, "window-end", "wds-drain", 16, 32)
        add_runtime(16, "window-end", "imsa-drain", 16, 33)
        add_runtime(16, "window-end", "transaction", 16, 33)
        self.assertEqual(len(valid_runtime), 149)

        boundaries = (b"entry", b"slot-start", b"slot-post-subslots", b"window-end")
        reasons = (
            b"prerequisite",
            b"clock",
            b"deadline",
            b"wds-drain",
            b"imsa-drain",
            b"transaction",
        )
        for namespace in namespaces:
            helper = namespace["final_runtime_failure_valid"]
            for slot in range(-1, 17):
                for boundary in boundaries:
                    for reason in reasons:
                        for slots_completed in range(17):
                            for wds_drains in range(34):
                                observed = helper(
                                    slot,
                                    boundary,
                                    reason,
                                    slots_completed,
                                    wds_drains,
                                )
                                expected = (
                                    slot,
                                    boundary,
                                    reason,
                                    slots_completed,
                                    wds_drains,
                                ) in valid_runtime
                                if observed != expected:
                                    self.fail(
                                        "runtime schedule mismatch "
                                        f"{(slot, boundary, reason, slots_completed, wds_drains)}"
                                    )

        for values in sorted(valid_runtime):
            slot, boundary, reason, slots_completed, wds_drains = values
            payload = final_failure(
                slot,
                boundary.decode("ascii"),
                reason.decode("ascii"),
                slots_completed,
                wds_drains,
            )
            with self.subTest(valid_final_schedule=values):
                self.assertTrue(all(classifier(payload) for classifier in classifiers))

        prerequisite = v17_downstream_failure(
            b"native IMS diagnostic reduction failed "
            b"code=imsa_final_observation_invalid "
            b"strategy=quiet-wds-rx-16x3s slot=-1 boundary=entry "
            b"reason=prerequisite failed_check=post-general-wds "
            b"final_window_status=1 slots_completed=0 wds_drains=0 "
            b"imsa_registration_requests=0 imsa_voice_requests=0 "
            b"ims_wds_next_transaction=8 final_age_3s_bucket=absent",
            legacy_nas_attempts=3,
        )
        invalid_final = (
            prerequisite.replace(b"slot=-1", b"slot=16", 1),
            prerequisite.replace(b"boundary=entry", b"boundary=window-end", 1),
            prerequisite.replace(b"reason=prerequisite", b"reason=observer", 1),
            prerequisite.replace(b"final_window_status=1", b"final_window_status=2", 1),
            prerequisite.replace(b"slots_completed=0", b"slots_completed=16", 1),
            prerequisite.replace(b"wds_drains=0", b"wds_drains=33", 1),
            prerequisite.replace(
                b"imsa_registration_requests=0",
                b"imsa_registration_requests=16",
                1,
            ),
            prerequisite.replace(b"imsa_voice_requests=0", b"imsa_voice_requests=16", 1),
            prerequisite.replace(
                b"ims_wds_next_transaction=8",
                b"ims_wds_next_transaction=65535",
                1,
            ),
            prerequisite.replace(
                b"final_age_3s_bucket=absent",
                b"final_age_3s_bucket=16plus",
                1,
            ),
            prerequisite.replace(
                b"final_age_3s_bucket=absent",
                b"final_age_3s_bucket=absent stray=1",
                1,
            ),
            final_failure(0, "slot-start", "wds-drain", 0, 1),
            final_failure(6, "slot-post-subslots", "deadline", 6, 15),
            final_failure(16, "window-end", "clock", 16, 33),
        )
        for payload in invalid_final:
            with self.subTest(invalid_final_base=payload[:180]):
                self.assertFalse(any(classifier(payload) for classifier in classifiers))

        def continuity_base(
            attempt: int,
            boundary: str,
            slots_completed: int,
            wds_drains: int,
            final_age: str,
            *,
            status: str = "disconnected",
            flags: tuple[int, int, int, int, int, int] = (0, 0, 0, 0, 0, 0),
            cause: tuple[str, str, str, str] = (
                "none",
                "absent",
                "absent",
                "absent",
            ),
            bearer_age: str = "24plus",
        ) -> bytes:
            reconfiguration, wrong_family, recovered, current, malformed, drain = flags
            cause_shape, basic_end, verbose_type, verbose_end = cause
            return (
                "native IMS diagnostic reduction failed "
                "code=ims_wds_continuity_invalid phase=final-observation "
                f"attempt={attempt} boundary={boundary} status={status} "
                f"reconfiguration={reconfiguration} wrong_family={wrong_family} "
                f"recovered={recovered} current_connected={current} "
                f"malformed={malformed} drain={drain} cause_shape={cause_shape} "
                f"basic_end={basic_end} verbose_type={verbose_type} "
                f"verbose_end={verbose_end} bearer_age_5s_bucket={bearer_age} "
                "dfs_policy_success_steps=5 imsa_registration_samples=0 "
                "imsa_registration_max=0 imsa_voice_samples=0 "
                "imsa_voice_available_wwan_samples=0 imsa_query_failures=0 "
                "dfs_socket_query_batches=0 "
                f"final_age_3s_bucket={final_age} "
                "strategy=quiet-wds-rx-16x3s "
                f"slots_completed={slots_completed} wds_drains={wds_drains} "
                "imsa_registration_requests=0 imsa_voice_requests=0 "
                "final_window_status=2\n"
            ).encode("ascii")

        valid_continuity_schedule = {
            (-1, b"entry", 0, 0),
            *((slot, b"slot-start", slot, 2 * slot) for slot in range(1, 16)),
            *((slot, b"slot-post-subslots", slot, 2 * slot + 1) for slot in range(16)),
            (16, b"window-end", 16, 32),
        }
        self.assertEqual(len(valid_continuity_schedule), 33)
        for namespace in namespaces:
            helper = namespace["final_continuity_failure_valid"]
            for attempt in range(-1, 17):
                final_age = (
                    "absent"
                    if attempt == -1
                    else "16plus"
                    if attempt == 16
                    else str(attempt)
                )
                for boundary in boundaries:
                    for slots_completed in range(17):
                        for wds_drains in range(34):
                            base = continuity_base(
                                attempt,
                                boundary.decode("ascii"),
                                slots_completed,
                                wds_drains,
                                final_age,
                            )
                            observed = helper(base, b"0")
                            expected = (
                                attempt,
                                boundary,
                                slots_completed,
                                wds_drains,
                            ) in valid_continuity_schedule
                            if observed != expected:
                                self.fail(
                                    "continuity schedule mismatch "
                                    f"{(attempt, boundary, slots_completed, wds_drains)}"
                                )

        for attempt, boundary, slots_completed, wds_drains in sorted(
            valid_continuity_schedule
        ):
            final_age = (
                "absent"
                if attempt == -1
                else "16plus"
                if attempt == 16
                else str(attempt)
            )
            payload = v17_downstream_failure(
                continuity_base(
                    attempt,
                    boundary.decode("ascii"),
                    slots_completed,
                    wds_drains,
                    final_age,
                ),
                legacy_nas_attempts=1,
            )
            with self.subTest(valid_continuity_schedule=(attempt, boundary)):
                self.assertTrue(all(classifier(payload) for classifier in classifiers))

        final_bearer_ages = (
            ("absent",)
            + tuple(str(age) for age in range(24))
            + ("24plus",)
        )
        for attempt, boundary, slots_completed, wds_drains in sorted(
            valid_continuity_schedule
        ):
            final_age = (
                "absent"
                if attempt == -1
                else "16plus"
                if attempt == 16
                else str(attempt)
            )
            minimum_bearer_age = (
                13
                if boundary == b"entry"
                else (68 + 3 * attempt) // 5
                if boundary == b"slot-start"
                else (70 + 3 * attempt) // 5
                if boundary == b"slot-post-subslots"
                else 23
            )
            for bearer_age in final_bearer_ages:
                base = continuity_base(
                    attempt,
                    boundary.decode("ascii"),
                    slots_completed,
                    wds_drains,
                    final_age,
                    bearer_age=bearer_age,
                )
                expected = (
                    bearer_age == "24plus"
                    or bearer_age != "absent"
                    and int(bearer_age) >= minimum_bearer_age
                )
                payload = v17_downstream_failure(
                    base, legacy_nas_attempts=1
                )
                for namespace, classifier in zip(namespaces, classifiers):
                    self.assertEqual(
                        namespace["final_continuity_failure_valid"](
                            base, b"0"
                        ),
                        expected,
                        (attempt, boundary, bearer_age),
                    )
                    self.assertEqual(
                        classifier(payload),
                        expected,
                        (attempt, boundary, bearer_age),
                    )

        for bearer_age in final_bearer_ages:
            base = continuity_base(
                -1,
                "entry",
                0,
                0,
                "absent",
                status="connected",
                flags=(1, 0, 0, 1, 0, 0),
                bearer_age=bearer_age,
            )
            expected = bearer_age == "absent"
            payload = v17_downstream_failure(base, legacy_nas_attempts=1)
            for namespace, classifier in zip(namespaces, classifiers):
                self.assertEqual(
                    namespace["final_continuity_failure_valid"](base, b"0"),
                    expected,
                    ("connected", bearer_age),
                )
                self.assertEqual(
                    classifier(payload),
                    expected,
                    ("connected", bearer_age),
                )

        statuses = (
            "none",
            "connected",
            "unknown",
            "disconnected",
            "suspended",
            "authenticating",
            "reserved",
            "mixed",
        )
        nonconnected = set(statuses[2:])
        for status in statuses:
            for bits in range(64):
                flags = tuple((bits >> shift) & 1 for shift in range(6))
                reconfiguration, wrong_family, recovered, current, malformed, _ = flags
                if status == "connected":
                    cause = ("none", "absent", "absent", "absent")
                    bearer_age = final_age = "absent"
                    expected = (
                        current == 1
                        and recovered == 0
                        and bool(reconfiguration or wrong_family or malformed)
                    )
                elif status in nonconnected:
                    cause = ("none", "absent", "absent", "absent")
                    bearer_age = "13"
                    final_age = "absent"
                    expected = not (current == 1 and recovered != 1)
                else:
                    cause = ("none", "absent", "absent", "absent")
                    bearer_age = final_age = "absent"
                    expected = False
                base = continuity_base(
                    -1,
                    "entry",
                    0,
                    0,
                    final_age,
                    status=status,
                    flags=flags,
                    cause=cause,
                    bearer_age=bearer_age,
                )
                for namespace in namespaces:
                    self.assertEqual(
                        namespace["final_continuity_failure_valid"](base, b"0"),
                        expected,
                        (status, flags),
                    )

        cause_shapes = ("none", "basic", "verbose", "both")
        basic_ends = (
            "absent",
            "client-end",
            "network-end",
            "regular-deactivation",
            "filter-tft",
            "other",
        )
        verbose_types = (
            "absent",
            "mip",
            "internal",
            "cm",
            "3gpp",
            "ppp",
            "ehrpd",
            "ipv6",
            "other",
        )
        verbose_ends = (
            "absent",
            "pdn-inactivity-timer",
            "mpit-expired",
            "network-initiated",
            "app-preempted",
            "regular-deactivation",
            "data-policy",
            "radio-mobility",
            "resource-interface",
            "filter-tft",
            "auth-profile",
            "protocol",
            "protocol-timeout",
            "client-end",
            "explicit-deactivation",
            "other",
        )
        for cause_shape in cause_shapes:
            for basic_end in basic_ends:
                for verbose_type in verbose_types:
                    for verbose_end in verbose_ends:
                        for bearer_age in ("absent", "13"):
                            cause = (
                                cause_shape,
                                basic_end,
                                verbose_type,
                                verbose_end,
                            )
                            base = continuity_base(
                                -1,
                                "entry",
                                0,
                                0,
                                "absent",
                                cause=cause,
                                bearer_age=bearer_age,
                            )
                            expected = reducer._continuity_cause_state_reachable(
                                "disconnected",
                                cause_shape,
                                basic_end,
                                verbose_type,
                                verbose_end,
                                bearer_age,
                            )
                            for namespace in namespaces:
                                self.assertEqual(
                                    namespace["final_continuity_failure_valid"](
                                        base, b"0"
                                    ),
                                    expected,
                                    (cause, bearer_age),
                                )

        valid_continuity = v17_downstream_failure(
            continuity_base(6, "slot-post-subslots", 6, 13, "6"),
            legacy_nas_attempts=1,
        )
        invalid_continuity = (
            valid_continuity.replace(b"attempt=6", b"attempt=99", 1),
            valid_continuity.replace(
                b"boundary=slot-post-subslots", b"boundary=entry", 1
            ),
            valid_continuity.replace(b"status=disconnected", b"status=none", 1),
            valid_continuity.replace(b"slots_completed=6", b"slots_completed=7", 1),
            valid_continuity.replace(b"wds_drains=13", b"wds_drains=14", 1),
            valid_continuity.replace(b"final_window_status=2", b"final_window_status=1", 1),
            valid_continuity.replace(
                b"strategy=quiet-wds-rx-16x3s",
                b"strategy=paired-imsa-16x3s",
                1,
            ),
            valid_continuity.replace(
                b"dfs_policy_success_steps=5",
                b"dfs_policy_success_steps=4",
                1,
            ),
            valid_continuity.replace(
                b"imsa_registration_requests=0",
                b"imsa_registration_requests=1",
                1,
            ),
            valid_continuity.replace(
                b"final_window_status=2",
                b"stray=1 final_window_status=2",
                1,
            ),
            v17_downstream_failure(
                continuity_base(6, "slot-post-subslots", 6, 13, "6"),
                pre_status=3,
                final_transaction=3,
                legacy_nas_attempts=1,
            ),
        )
        for payload in invalid_continuity:
            with self.subTest(invalid_continuity_base=payload[:180]):
                self.assertFalse(any(classifier(payload) for classifier in classifiers))

        nas_primary = prerequisite.replace(
            b"failed_check=post-general-wds",
            b"failed_check=bootstrap-init-nas-primary",
            1,
        ).replace(
            b" final_age_3s_bucket=absent",
            b" final_age_3s_bucket=absent "
            b"nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=lookup-failed",
            1,
        )
        self.assertTrue(all(classifier(nas_primary) for classifier in classifiers))
        for invalid in (
            nas_primary.replace(b"phase=bind-open", b"phase=serving", 1),
            nas_primary.replace(b"outcome=lookup-failed", b"outcome=transport-failed", 1),
        ):
            self.assertFalse(any(classifier(invalid) for classifier in classifiers))

    def test_runner_status_classifiers_share_exact_nas_primary_suffix(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")

        def embedded_classifier(anchor: str, closed_name: str):
            anchor_start = text.index(anchor)
            constants_start = text.index(
                f"{closed_name} = re.compile(", anchor_start
            )
            helper_start = text.index(
                "def closed_reducer_status(value):", constants_start
            )
            helper_end = text.index("\ndef ", helper_start + 4)
            namespace = {"re": __import__("re")}
            exec(
                text[constants_start:helper_start]
                + text[helper_start:helper_end],
                namespace,
            )
            return namespace["closed_reducer_status"]

        publisher = embedded_classifier(
            "persist_failure_receipt() {", "CLOSED_REDUCER_STATUS"
        )
        runtime = embedded_classifier("classify_reducer_status() {", "CLOSED")
        base = (
            b"native IMS diagnostic reduction failed "
            b"code=imsa_final_observation_invalid strategy=quiet-wds-rx-16x3s "
            b"slot=-1 boundary=entry reason=prerequisite "
            b"failed_check=bootstrap-init-nas-primary "
            b"final_window_status=1 slots_completed=0 wds_drains=0 "
            b"imsa_registration_requests=0 imsa_voice_requests=0 "
            b"ims_wds_next_transaction=8 final_age_3s_bucket=absent"
        )

        def prefix_failure(body: bytes) -> bytes:
            return v17_downstream_failure(
                body, pre_status=3, final_transaction=3
            )

        def completed_failure(body: bytes, attempts: int = 0) -> bytes:
            return v17_downstream_failure(
                body, legacy_nas_attempts=attempts
            )
        phases = (
            "bind-open", "bind", "serving", "signal", "event",
            "system-info", "indications", "dual-standby", "query-cc",
            "query-4d", "query-150", "query-7e", "query-7c",
        )
        qmi_error_classes = (
            "no-effect", "unsupported-command", "state-unavailable", "other",
        )
        qmi_error_details = (
            "malformed-message", "missing-argument", "argument-too-long",
            "invalid-data-format", "invalid-argument", "invalid-operation",
        )

        for phase in phases:
            outcomes = (
                ("lookup-failed",)
                if phase == "bind-open"
                else ("transport-failed", "response-status-minus-1")
            )
            for outcome in outcomes:
                with self.subTest(phase=phase, outcome=outcome):
                    payload = prefix_failure((
                        base
                        + f" nas_primary_failure_phase={phase} ".encode("ascii")
                        + f"nas_primary_failure_outcome={outcome}".encode(
                            "ascii"
                        )
                    ))
                    self.assertTrue(runtime(payload))
                    self.assertTrue(publisher(payload))

            if phase == "bind-open":
                continue
            for qmi_error_detail in qmi_error_details:
                with self.subTest(
                    phase=phase,
                    outcome="response-status-1",
                    qmi_error_class="request-invalid",
                    qmi_error_detail=qmi_error_detail,
                ):
                    payload = prefix_failure((
                        base
                        + f" nas_primary_failure_phase={phase} ".encode("ascii")
                        + b"nas_primary_failure_outcome=response-status-1 "
                        + b"nas_primary_failure_qmi_error_class=request-invalid "
                        + (
                            "nas_primary_failure_qmi_error_detail="
                            f"{qmi_error_detail}"
                        ).encode("ascii")
                    ))
                    self.assertTrue(runtime(payload))
                    self.assertTrue(publisher(payload))

            for qmi_error_class in qmi_error_classes:
                with self.subTest(
                    phase=phase,
                    outcome="response-status-1",
                    qmi_error_class=qmi_error_class,
                ):
                    payload = prefix_failure((
                        base
                        + f" nas_primary_failure_phase={phase} ".encode("ascii")
                        + b"nas_primary_failure_outcome=response-status-1 "
                        + (
                            "nas_primary_failure_qmi_error_class="
                            f"{qmi_error_class}"
                        ).encode("ascii")
                    ))
                    self.assertTrue(runtime(payload))
                    self.assertTrue(publisher(payload))

        valid_body = (
            base
            + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=lookup-failed"
        )
        valid = prefix_failure(valid_body)
        invalid_bodies = (
            base + b"\n",
            base + b" nas_primary_failure_phase=bind-open\n",
            base + b" nas_primary_failure_outcome=lookup-failed\n",
            base + b" nas_primary_failure_outcome=lookup-failed "
            b"nas_primary_failure_phase=bind-open\n",
            base + b" nas_primary_failure_phase=lookup "
            b"nas_primary_failure_outcome=lookup-failed\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=response-status-0\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=response-status-1\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=response-status-1 "
            b"nas_primary_failure_qmi_error_class=request-invalid\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=lookup-failed "
            b"nas_primary_failure_qmi_error_class=unsupported-command\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=lookup-failed "
            b"nas_primary_failure_qmi_error_detail=invalid-argument\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=lookup-failed "
            b"nas_primary_failure_qmi_error_class=request-invalid "
            b"nas_primary_failure_qmi_error_detail=invalid-argument\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=response-status-1 "
            b"nas_primary_failure_qmi_error_class=unknown\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=response-status-1 "
            b"nas_primary_failure_qmi_error_detail=invalid-argument\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=response-status-1 "
            b"nas_primary_failure_qmi_error_class=request-invalid "
            b"nas_primary_failure_qmi_error_detail=unknown\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=response-status-1 "
            b"nas_primary_failure_qmi_error_class=other "
            b"nas_primary_failure_qmi_error_detail=invalid-argument\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_qmi_error_class=unsupported-command "
            b"nas_primary_failure_outcome=response-status-1\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=response-status-1 "
            b"nas_primary_failure_qmi_error_detail=invalid-argument "
            b"nas_primary_failure_qmi_error_class=request-invalid\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=response-status-1 "
            b"nas_primary_failure_qmi_error_class=unsupported-command "
            b"nas_primary_failure_qmi_error_class=other\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=response-status-1 "
            b"nas_primary_failure_qmi_error_class=request-invalid "
            b"nas_primary_failure_qmi_error_detail=invalid-argument "
            b"nas_primary_failure_qmi_error_detail=invalid-operation\n",
            valid_body + b" extra=1\n",
            valid_body + b"\nnative IMS diagnostic reduction failed code=io\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_phase=bind "
            b"nas_primary_failure_outcome=lookup-failed\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=lookup-failed "
            b"nas_primary_failure_outcome=transport-failed\n",
            base.replace(
                b" final_window_status=",
                b" failed_check=bootstrap-init-nas-primary "
                b"final_window_status=",
            ) + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=lookup-failed\n",
            b"native IMS diagnostic reduction failed code=io "
            b"failed_check=other nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=lookup-failed\n",
            b"native IMS diagnostic reduction failed code=io "
            b"nas_primary_failure_phase=bind-open\n",
            base + b" nas_primary_failure_phasex=bind-open "
            b"nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=lookup-failed\n",
            base + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=lookup-failed "
            b"nas_primary_failure_detail=other\n",
        )
        invalid = tuple(prefix_failure(payload) for payload in invalid_bodies)
        for payload in invalid:
            with self.subTest(invalid=payload[-100:]):
                self.assertFalse(runtime(payload))
                self.assertFalse(publisher(payload))

        post_base = base.replace(
            b"failed_check=bootstrap-init-nas-primary",
            b"failed_check=post-nas-health",
        )
        valid_post_nas = [
            ("open", "lookup-failed", 0),
            *(
                ("bind", outcome, 0)
                for outcome in (
                    "transport-failed",
                    "response-status-1",
                    "response-status-minus-1",
                )
            ),
            *(
                ("serving", outcome, attempts)
                for outcome in (
                    "transport-failed",
                    "response-status-1",
                    "response-status-minus-1",
                    "tlv-missing",
                    "tlv-duplicate",
                    "tlv-malformed",
                    "enum-invalid",
                )
                for attempts in range(1, 8)
            ),
        ]
        for phase, outcome, attempts in valid_post_nas:
            payload = completed_failure((
                post_base
                + f" post_nas_failure_phase={phase} ".encode("ascii")
                + f"post_nas_failure_outcome={outcome} ".encode("ascii")
                + f"post_nas_attempts={attempts}".encode("ascii")
            ), attempts)
            with self.subTest(
                post_nas_phase=phase,
                post_nas_outcome=outcome,
                post_nas_attempts=attempts,
            ):
                self.assertTrue(runtime(payload))
                self.assertTrue(publisher(payload))

        post_valid_body = (
            post_base
            + b" post_nas_failure_phase=open "
            b"post_nas_failure_outcome=lookup-failed post_nas_attempts=0"
        )
        post_valid = completed_failure(post_valid_body)
        invalid_post_nas_bodies = (
            post_base + b"\n",
            post_base
            + b" post_nas_failure_phase=open "
            b"post_nas_failure_outcome=lookup-failed\n",
            post_base
            + b" post_nas_failure_outcome=lookup-failed "
            b"post_nas_failure_phase=open post_nas_attempts=0\n",
            post_base
            + b" post_nas_failure_phase=open "
            b"post_nas_failure_outcome=transport-failed post_nas_attempts=0\n",
            post_base
            + b" post_nas_failure_phase=bind "
            b"post_nas_failure_outcome=tlv-missing post_nas_attempts=0\n",
            post_base
            + b" post_nas_failure_phase=serving "
            b"post_nas_failure_outcome=tlv-missing post_nas_attempts=0\n",
            post_base
            + b" post_nas_failure_phase=serving "
            b"post_nas_failure_outcome=success post_nas_attempts=1\n",
            post_base
            + b" post_nas_failure_phase=serving "
            b"post_nas_failure_outcome=enum-invalid post_nas_attempts=8\n",
            post_base
            + b" post_nas_failure_phase=serving "
            b"post_nas_failure_outcome=enum-invalid post_nas_attempts=01\n",
            post_valid_body + b" raw=1\n",
            post_valid_body
            + b" post_nas_failure_outcome=lookup-failed\n",
            base
            + b" post_nas_failure_phase=open "
            b"post_nas_failure_outcome=lookup-failed post_nas_attempts=0\n",
            post_base
            + b" nas_primary_failure_phase=bind-open "
            b"nas_primary_failure_outcome=lookup-failed "
            b"post_nas_failure_phase=open "
            b"post_nas_failure_outcome=lookup-failed post_nas_attempts=0\n",
            post_base.replace(
                b"failed_check=post-nas-health",
                b"failed_check=post-nas-observation",
            )
            + b" post_nas_failure_phase=open "
            b"post_nas_failure_outcome=lookup-failed post_nas_attempts=0\n",
            post_base.replace(
                b"failed_check=post-nas-health",
                b"failed_check=post-nas-observation",
            )
            + b"\n",
        )
        invalid_post_nas = tuple(
            completed_failure(payload)
            for payload in invalid_post_nas_bodies
        )
        for payload in invalid_post_nas:
            with self.subTest(invalid_post_nas=payload[-120:]):
                self.assertFalse(runtime(payload))
                self.assertFalse(publisher(payload))

        unchanged_other_records = (
            b"native IMS diagnostic reduction failed code=io\n",
            b"native IMS diagnostic reduction failed code=io "
            b"failed_check=bootstrap-init-nas-primary-extra\n",
        )
        for payload in unchanged_other_records:
            with self.subTest(other=payload):
                self.assertTrue(runtime(payload))
                self.assertTrue(publisher(payload))

    def test_runner_does_not_reboot_stock_while_booting(self) -> None:
        text = RUNNER.read_text(encoding="utf-8")
        start = text.index("restore_adb_action() {")
        end = text.index("\n}\n\nfastboot_value()", start) + 2
        function = text[start:end]
        stock = "145da45aeccd8cddb2d5b5f2cd15b24bddddcf3d98e66a810ac6e822c55579ab"

        def action(observed: str) -> str:
            environment = os.environ.copy()
            environment["OBSERVED"] = observed
            result = subprocess.run(
                [
                    "bash",
                    "-c",
                    "set -eu\n"
                    f'EXPECTED_STOCK_KERNEL_SHA256="{stock}"\n'
                    f"{function}\n"
                    'restore_adb_action "$OBSERVED"\n',
                ],
                cwd=REPO,
                env=environment,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout

        self.assertEqual(action(""), "wait\n")
        self.assertEqual(action(stock), "wait\n")
        self.assertEqual(action("f" * 64), "reboot\n")
        restore_start = text.index("restore_stock() {")
        restore_end = text.index("\n}\n\nterminate_pid()", restore_start)
        restore = text[restore_start:restore_end]
        self.assertIn('kernel_sha="$(adb_kernel_sha256 || true)"', restore)
        self.assertIn('restore_adb_action "$kernel_sha"', restore)

    def test_builder_diagnostic_flags_are_closed(self) -> None:
        text = BUILDER.read_text(encoding="utf-8")
        for required in (
            "EXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS=1",
            'EXPOSE_RUNG17B_PUBLIC_TEST_DIAL="DIAGNOSTIC-NO-DIAL"',
            "variant=nclear-rung17b-ims-bootstrap-no-dial-diagnostic",
            "call_action=compile-time-disabled",
            "target=diagnostic-none",
            "target_credit=none",
            "RUNG17B_DIAGNOSTIC_PRE_STRATEGY",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUIET=1",
            "imsa_pre_window_schedule=absolute-monotonic-v1",
            "imsa_pre_window_imsa_drain_checkpoints=61",
            "imsa_pre_window_imsa_entry_drain_indication_cap=64",
            "imsa_pre_window_imsa_indication_cap_per_slot=64",
            "ims_wds_pre_window_drain_count=2",
            "ims_wds_pre_window_entry_required_clean=1",
            "ims_wds_pre_window_observation=clean-entry-and-cutoff-rx-only-v1",
            "imsa_pre_window_endpoint_pump=continues-after-response-v1",
            "imsa_pre_window_status_contract=complete0-infrastructure-invalid1-semantic-continuity-invalid2-not-attempted3-v1",
            "imsa_pre_window_failure_reachability=upstream-no-pre-status3-attempted-invalid-terminal-v1",
            "post_pre_delay_deadline_offset_ms=68000",
            "ims_wds_failure_recovery_window_ms=3000",
            "ims_wds_disconnect_cause_projection=closed-v2-cm",
            "ims_wds_bearer_age_bucket_ms=5000",
            "ims_wds_bearer_age_bucket_cap=24plus",
            "ims_wds_final_age_bucket_ms=3000",
            "ims_wds_final_age_bucket_cap=16plus",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW=1",
            "EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW_QUIET=1",
            "RUNG17B_DIAGNOSTIC_FINAL_OBSERVATION_STRATEGY",
            "ims_final_observation_strategy=quiet-wds-rx-16x3s",
            "ims_final_observation_window_ms=48000",
            "ims_final_observation_wds_drain_count=33",
            "ims_final_observation_request_timeout_ms=900",
            "ims_final_observation_max_lateness_ms=100",
            "query-imsa-registration-60x1s",
            "quiet-imsa-rx-60x1s",
            "quiet-wds-rx-16x3s",
            "the v18 IMS diagnostic forbids an unadmitted QMI trace patch",
            "producer_behavior_delta_from_v17=1",
            "qmi_tx_wire_delta_from_v17=0",
            "qmi_tx_schedule_delta_from_v17=0",
            "imsa_rx_indication_contract=registration-0x0023-service-0x0024-v1",
            "imsa_rx_allowlist_delta_from_v17=query-ids-0x0020-0x0021-to-indication-ids-0x0023-0x0024-v1",
            "imsa_rx_payload_retention=none",
            "imsa_rx_unknown_invalid=1",
            "imsa_rx_entry_failure_projection=closed-class-count-v1",
            'INITRAMFS_MTIME_EPOCH="1755302689"',
            'INITRAMFS_TOPOLOGY_SHA256="9aa09b3b707e71de8bc997c4a09bbf7b32f8f142c8e8c9f20164b5d9496c6127"',
            "builtin_initramfs_mtime_epoch=",
            "builtin_initramfs_topology_sha256=",
            "diagnostic_experiment=",
            "wds_policy_settings_request_count=",
            "ims_owner_post_dfs_settings_request_count=",
            "ims_owner_connection_status_request_count=",
            "ims_owner_connected_indication_required=",
            "ims_owner_immediate_settings_transaction=",
            "ims_owner_post_dfs_settings_transaction=",
            "ims_owner_total_settings_request_count=",
            "ims_owner_link_configuration_phase=",
            "ims-owner-passive-connected-sole-post-dfs-pre-imsa-60x1s-read-only",
            '"-ffile-prefix-map=$tmp_pd_mapper_source=/expose-build/pd-mapper"',
            "the v18 IMS diagnostic requires a pinned module-signing state",
            'MODULE_SIGNING_CERTS_STATE_DIR="$MODULE_SIGNING_CERTS_STATE_DIR"',
            'sha256sum "${module_signing_cert_files[@]}"',
        ):
            self.assertIn(required, text)
        self.assertNotIn("EXPOSE_RUNG17B_IMSA_PRE_SOCKET_ATTEMPTS", text)
        self.assertNotIn("EXPOSE_RUNG17B_IMSA_PRE_SOCKET_INTERVAL_US", text)
        self.assertNotIn("paired-imsa-16x3s", text)
        diagnostic_compile = text[
            text.index('elif [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then') :
            text.index('\nfi\n"$AARCH64_CC" -static', text.index(
                'elif [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then'
            ))
        ]
        self.assertEqual(
            diagnostic_compile.count(
                "EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY=1"
            ),
            1,
        )
        self.assertEqual(
            diagnostic_compile.count(
                "EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUIET=1"
            ),
            1,
        )
        self.assertEqual(
            diagnostic_compile.count(
                "EXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW_QUIET=1"
            ),
            1,
        )
        self.assertIn('"$AARCH64_CC" -static -Os -s -Wall -Wextra -Werror', text)
        self.assertIn("grep -c 'ARM aarch64.*statically linked'", text)
        self.assertIn("grep -qx '9'", text)
        self.assertIn(
            'die "diagnostic Current Settings hypotheses are mutually exclusive"',
            text,
        )
        self.assertIn(
            'module_signing_state_after="$(\n'
            '        sha256sum "${module_signing_cert_files[@]}"\n'
            '    )"',
            text,
        )
        self.assertIn(
            '[ "$module_signing_state_after" = "$module_signing_state_before" ] ||\n'
            '        die "the pinned module-signing state changed during the build"',
            text,
        )
        self.assertNotIn(
            '[ "$(sha256sum "${module_signing_cert_files[@]}")" !=',
            text,
        )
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

    def test_builder_canonicalizes_and_retains_initramfs_mtimes(self) -> None:
        builder = BUILDER.read_text(encoding="utf-8")
        kernel_builder = KERNEL_BUILDER.read_text(encoding="utf-8")
        final_payload = builder.index(
            'chmod 0644 "$NEW_ROOT/expose-noncredit-image.json"'
        )
        pinned_umask = builder.index("umask 0002")
        normalize = builder.index(
            'touch -h -d "@$INITRAMFS_MTIME_EPOCH" -- "$initramfs_path"'
        )
        kernel_launch = builder.index('BUILTIN_INITRAMFS_DIR="$NEW_ROOT"')
        self.assertLess(pinned_umask, final_payload)
        self.assertLess(final_payload, normalize)
        self.assertLess(normalize, kernel_launch)
        self.assertIn('find "$NEW_ROOT" -depth -print0 |', builder)
        self.assertNotIn('done < <(find "$NEW_ROOT"', builder)
        self.assertIn(
            '[ "$(stat -c \'%Y\' -- "$initramfs_path")" = \\\n'
            '            "$INITRAMFS_MTIME_EPOCH" ]',
            builder,
        )
        self.assertIn(
            'BUILTIN_INITRAMFS_MTIME_EPOCH="$INITRAMFS_MTIME_EPOCH"',
            builder,
        )
        self.assertIn(
            'BUILTIN_INITRAMFS_EXPECTED_TOPOLOGY_SHA256="$INITRAMFS_TOPOLOGY_SHA256"',
            builder,
        )
        self.assertIn("builtin_initramfs_manifest_version=3", kernel_builder)
        self.assertIn("builtin_initramfs_mtime_epoch=", kernel_builder)
        self.assertIn("builtin_initramfs_entry_count=", kernel_builder)
        self.assertIn("builtin_initramfs_regular_file_count=", kernel_builder)
        self.assertIn("builtin_initramfs_topology_sha256=", kernel_builder)
        self.assertIn("builtin_initramfs_archive_verified=", kernel_builder)
        self.assertIn(
            "find \"$BUILTIN_INITRAMFS_DIR\" -printf '%T@\\t%M\\t%s\\t%P -> %l\\n'",
            kernel_builder,
        )
        self.assertIn(
            'stat -c \'%Y\' -- "$initramfs_path"', kernel_builder
        )

    def test_kernel_builder_newc_verifier_checks_actual_archive(self) -> None:
        builder = KERNEL_BUILDER.read_text(encoding="utf-8")
        anchor = "import hashlib\nimport re\nimport stat\nimport sys\n"
        start = builder.index(anchor)
        end = builder.index("\nPY\n", start)
        verifier = builder[start:end]
        compile(verifier, "builtin-initramfs-newc-verifier", "exec")
        epoch = 1755302689

        def newc_row(name: str, mode: int, data: bytes, inode: int) -> bytes:
            name_bytes = name.encode("ascii") + b"\0"
            fields = (
                inode,
                mode,
                0,
                0,
                1,
                epoch,
                len(data),
                0,
                0,
                0,
                0,
                len(name_bytes),
                0,
            )
            row = b"070701" + b"".join(
                f"{value:08x}".encode("ascii") for value in fields
            )
            row += name_bytes
            row += b"\0" * ((-len(row)) % 4)
            row += data
            row += b"\0" * ((-len(row)) % 4)
            return row

        payload = b"proof\n"
        archive = newc_row("payload", stat.S_IFREG | 0o644, payload, 1)
        archive += newc_row("link", stat.S_IFLNK | 0o777, b"payload\0", 2)
        archive += newc_row("TRAILER!!!", 0, b"", 3)
        archive += b"\0" * ((-len(archive)) % 512)
        topology = bytearray(b"builtin-initramfs-topology-v1\0")
        for path, mode, target in (
            ("", "drwxr-xr-x", ""),
            ("link", "lrwxrwxrwx", "payload"),
            ("payload", "-rw-r--r--", ""),
        ):
            topology.extend(
                mode.encode("ascii")
                + b"\0"
                + path.encode("ascii")
                + b"\0"
                + target.encode("ascii")
                + b"\0"
            )
        topology_sha256 = hashlib.sha256(topology).hexdigest()
        manifest = (
            "builtin_initramfs_manifest_version=3\n"
            "builtin_initramfs_dir=<normalized>\n"
            f"builtin_initramfs_mtime_epoch={epoch}\n"
            "builtin_initramfs_entry_count=3\n"
            "builtin_initramfs_regular_file_count=1\n"
            f"builtin_initramfs_topology_sha256={topology_sha256}\n"
            f"{epoch}.0000000000\tdrwxr-xr-x\t4096\t -> \n"
            f"{epoch}.0000000000\t-rw-r--r--\t{len(payload)}\tpayload -> \n"
            f"{epoch}.0000000000\tlrwxrwxrwx\t7\tlink -> payload\n"
            f"{hashlib.sha256(payload).hexdigest()}  payload\n"
        ).encode("ascii")
        with tempfile.TemporaryDirectory() as temporary:
            archive_path = Path(temporary) / "initramfs_data.cpio"
            manifest_path = Path(temporary) / "builtin-initramfs.manifest"
            archive_path.write_bytes(archive)
            manifest_path.write_bytes(manifest)
            command = [
                sys.executable,
                "-c",
                verifier,
                str(archive_path),
                str(manifest_path),
                str(epoch),
                "3",
                "1",
                topology_sha256,
            ]
            accepted = subprocess.run(
                command,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(accepted.returncode, 0, accepted.stderr)
            self.assertEqual(accepted.stdout, "2 1\n")
            corrupted = bytearray(archive)
            corrupted[46:54] = f"{epoch + 1:08x}".encode("ascii")
            archive_path.write_bytes(corrupted)
            rejected = subprocess.run(
                command,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertNotEqual(rejected.returncode, 0)

            missing_link_nul = bytearray(archive)
            link_target_offset = archive.rfind(b"payload\0")
            self.assertGreaterEqual(link_target_offset, 0)
            missing_link_nul[link_target_offset + len(b"payload")] = ord("X")
            archive_path.write_bytes(missing_link_nul)
            rejected = subprocess.run(
                command,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertNotEqual(rejected.returncode, 0)

            corrupted = bytearray(archive)
            payload_offset = archive.index(payload)
            corrupted[payload_offset] ^= 0x01
            archive_path.write_bytes(corrupted)
            rejected = subprocess.run(
                command,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertNotEqual(rejected.returncode, 0)

    def test_builder_signing_state_recheck_fails_closed(self) -> None:
        text = BUILDER.read_text(encoding="utf-8")
        guard_start = text.index(
            'if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then\n'
            '    module_signing_state_after='
        )
        guard_end = text.index("\nfi", guard_start) + len("\nfi")
        guard = text[guard_start:guard_end]
        harness = (
            "set -euo pipefail\n"
            'die() { echo "ERROR: $*" >&2; exit 1; }\n'
            'module_signing_cert_files=("$@")\n'
            'module_signing_state_before="$(sha256sum '
            '"${module_signing_cert_files[@]}")"\n'
            'case "$MUTATION" in\n'
            '  none) ;;\n'
            '  change) printf x >>"${module_signing_cert_files[0]}" ;;\n'
            '  remove) rm "${module_signing_cert_files[0]}" ;;\n'
            '  *) exit 99 ;;\n'
            "esac\n"
            'RUNG17B_IMS_DIAGNOSTIC=1\n'
            f"{guard}\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            paths = []
            for index in range(5):
                path = Path(temporary) / f"cert-state-{index}"
                path.write_bytes(f"state-{index}\n".encode("ascii"))
                paths.append(str(path))

            def run(mutation: str) -> subprocess.CompletedProcess[str]:
                environment = os.environ.copy()
                environment["MUTATION"] = mutation
                return subprocess.run(
                    ["bash", "-c", harness, "signing-recheck", *paths],
                    cwd=REPO,
                    env=environment,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )

            unchanged = run("none")
            self.assertEqual(unchanged.returncode, 0, unchanged.stderr)
            self.assertEqual(unchanged.stderr, "")

            changed = run("change")
            self.assertNotEqual(changed.returncode, 0)
            self.assertEqual(
                changed.stderr,
                "ERROR: the pinned module-signing state changed during the build\n",
            )

            removed = run("remove")
            self.assertNotEqual(removed.returncode, 0)
            self.assertIn("No such file or directory", removed.stderr)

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

        fixture_builder = NclearImsAdmissionTest()
        production_topology_sha256 = admission.BUILTIN_INITRAMFS_TOPOLOGY_SHA256
        self.addCleanup(
            setattr,
            admission,
            "BUILTIN_INITRAMFS_TOPOLOGY_SHA256",
            production_topology_sha256,
        )
        admission.BUILTIN_INITRAMFS_TOPOLOGY_SHA256 = (
            fixture_builder.FIXTURE_TOPOLOGY_SHA256
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixture_root = root / "fixture"
            fixture_root.mkdir()
            fixture = fixture_builder.fixture(fixture_root)
            shutil.copyfile(Path(admission.__file__), Path(fixture.admission_tool))
            fixture_admission_tool = Path(fixture.admission_tool)
            fixture_admission_tool.write_text(
                fixture_admission_tool.read_text(encoding="utf-8").replace(
                    production_topology_sha256,
                    fixture_builder.FIXTURE_TOPOLOGY_SHA256,
                ),
                encoding="utf-8",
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
                    "EXPECTED_EXPERIMENT": admission.EXPERIMENT,
                    "EXPECTED_PRE_STRATEGY": fixture.pre_strategy,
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

            original_admission = admission_path.read_bytes()
            admission_mutations = (
                (
                    "v17",
                    lambda document: document.__setitem__(
                        "schema",
                        "nclear-rung17b-ims-diagnostic-admission-v17",
                    ),
                ),
                (
                    "v16",
                    lambda document: document.__setitem__(
                        "schema",
                        "nclear-rung17b-ims-diagnostic-admission-v16",
                    ),
                ),
                (
                    "v15",
                    lambda document: document.__setitem__(
                        "schema",
                        "nclear-rung17b-ims-diagnostic-admission-v15",
                    ),
                ),
                (
                    "v14",
                    lambda document: document.__setitem__(
                        "schema",
                        "nclear-rung17b-ims-diagnostic-admission-v14",
                    ),
                ),
                (
                    "v13",
                    lambda document: document.__setitem__(
                        "schema",
                        "nclear-rung17b-ims-diagnostic-admission-v13",
                    ),
                ),
                (
                    "v12",
                    lambda document: document.__setitem__(
                        "schema",
                        "nclear-rung17b-ims-diagnostic-admission-v12",
                    ),
                ),
                (
                    "v11",
                    lambda document: document.__setitem__(
                        "schema",
                        "nclear-rung17b-ims-diagnostic-admission-v11",
                    ),
                ),
                *(
                    (
                        "wrong-" + key,
                        lambda document, key=key, value=value: document[
                            "safety"
                        ].__setitem__(key, value),
                    )
                    for key, value in (
                        ("producer_behavior_delta_from_v17", 0),
                        ("qmi_tx_wire_delta_from_v17", 1),
                        ("qmi_tx_schedule_delta_from_v17", 1),
                        (
                            "imsa_rx_indication_contract",
                            "registration-0x0020-service-0x0021-v1",
                        ),
                        (
                            "imsa_rx_allowlist_delta_from_v17",
                            "none",
                        ),
                        ("imsa_rx_payload_retention", "raw"),
                        ("imsa_rx_unknown_invalid", 0),
                        ("imsa_rx_entry_failure_projection", "open"),
                        ("legacy_nas_health_contract", "any-query-success"),
                        ("legacy_nas_registration_role", "health-gating"),
                        ("legacy_nas_terminal_contract", "open"),
                        ("legacy_nas_max_attempts", 6),
                        ("legacy_nas_interval_ms", 7999),
                        ("legacy_nas_aux_queries_per_attempt", 2),
                        ("legacy_nas_auto_register_max_requests", 0),
                        ("legacy_nas_split_qmi_wire_delta", 1),
                    )
                ),
                (
                    "missing-wire-delta",
                    lambda document: document["host_reduction"].pop(
                        "producer_wire_delta"
                    ),
                ),
                (
                    "zero-wire-delta",
                    lambda document: document["host_reduction"].__setitem__(
                        "producer_wire_delta", 0
                    ),
                ),
                (
                    "boolean-wire-delta",
                    lambda document: document["host_reduction"].__setitem__(
                        "producer_wire_delta", False
                    ),
                ),
                (
                    "string-wire-delta",
                    lambda document: document["host_reduction"].__setitem__(
                        "producer_wire_delta", "1"
                    ),
                ),
                (
                    "wrong-positive-wire-delta",
                    lambda document: document["host_reduction"].__setitem__(
                        "producer_wire_delta", 2
                    ),
                ),
            )
            staged_admission = stage / "diagnostic-admission.json"
            for label, mutate in admission_mutations:
                with self.subTest(rooted_admission=label):
                    changed = json.loads(original_admission)
                    mutate(changed)
                    staged_admission.write_bytes(admission._canonical(changed))
                    environment["EXPECTED_ADMISSION_SHA256"] = hashlib.sha256(
                        staged_admission.read_bytes()
                    ).hexdigest()
                    rejected = subprocess.run(
                        command,
                        cwd=REPO,
                        env=environment,
                        text=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                    )
                    self.assertNotEqual(rejected.returncode, 0)
                    self.assertIn(
                        "diagnostic artifact admission failed", rejected.stderr
                    )
            staged_admission.write_bytes(original_admission)
            environment["EXPECTED_ADMISSION_SHA256"] = admission_digest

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

        runner = RUNNER.read_text(encoding="utf-8")
        inline_start = runner.index("verify_admission() {")
        inline_end = runner.index("\n}\n\npositive_remaining_seconds()", inline_start)
        inline = runner[inline_start:inline_end]
        rooted_bytes = inline.index(
            'retained, identity = snapshot(path, retain=(role in semantic_roles))'
        )
        semantic = inline.index(
            'admitted_verifier["_validate_document"](', rooted_bytes
        )
        host_reduction = inline.index(
            'document["host_reduction"] != {'
        )
        output = inline.index('for role in ("boot_image",', semantic)
        self.assertLess(host_reduction, rooted_bytes)
        self.assertLess(rooted_bytes, semantic)
        self.assertLess(semantic, output)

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
