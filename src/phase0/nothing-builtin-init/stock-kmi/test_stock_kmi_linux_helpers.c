#include "stock_kmi_linux.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *current_test;

#define TEST_CHECK(condition) do { \
    if (!(condition)) { \
        (void)fprintf(stderr, "not ok - %s:%d: %s\n", \
            current_test, __LINE__, #condition); \
        return -1; \
    } \
} while (0)

static int expect_clean(const char *text) {
    errno = 0;
    TEST_CHECK(stock_kmi_linux_trace_stats_are_clean(
        text, strlen(text)) == 0);
    return 0;
}

static int expect_rejected(const char *text, size_t length) {
    errno = 0;
    TEST_CHECK(stock_kmi_linux_trace_stats_are_clean(text, length) != 0);
    TEST_CHECK(errno != 0);
    return 0;
}

static int test_clean_stats(void) {
    return expect_clean(
        "entries: 12\n"
        "overrun: 0\n"
        "commit overrun:\t0\n"
        "bytes: 4096\n"
        "oldest event ts: 1.000000\n"
        "now ts: 2.000000\n"
        "dropped events: 0\n"
        "read events: 0\n");
}

static int test_each_loss_counter(void) {
    static const char *const cases[] = {
        "overrun: 1\ncommit overrun: 0\ndropped events: 0\n",
        "overrun: 0\ncommit overrun: 2\ndropped events: 0\n",
        "overrun: 0\ncommit overrun: 0\ndropped events: 3\n"
    };
    size_t i;

    for (i = 0U; i < sizeof(cases) / sizeof(cases[0]); i++) {
        TEST_CHECK(expect_rejected(cases[i], strlen(cases[i])) == 0);
    }
    return 0;
}

static int test_malformed_or_incomplete_stats(void) {
    static const char embedded_nul[] =
        "overrun: 0\ncommit overrun: 0\0\ndropped events: 0\n";
    static const char *const cases[] = {
        "overrun: 0\ncommit overrun: 0\n",
        "overrun: 0\noverrun: 0\ncommit overrun: 0\n"
            "dropped events: 0\n",
        "overrun: -1\ncommit overrun: 0\ndropped events: 0\n",
        "overrun: 0\ncommit overrun: nope\ndropped events: 0\n",
        "overrun: 0\ncommit overrun: 0\ndropped events: 0",
        "overrun: 184467440737095516160\ncommit overrun: 0\n"
            "dropped events: 0\n"
    };
    size_t i;

    for (i = 0U; i < sizeof(cases) / sizeof(cases[0]); i++) {
        TEST_CHECK(expect_rejected(cases[i], strlen(cases[i])) == 0);
    }
    TEST_CHECK(expect_rejected(embedded_nul,
        sizeof(embedded_nul) - 1U) == 0);
    return 0;
}

static int test_bootconfig_identity_values(void) {
    static const char bootconfig[] =
        "androidboot.bootloader = \"00324-PAKALA-1\"\n"
        "androidboot.slot_suffix = \"_a\"\n"
        "androidboot.vbmeta.device_state = \"unlocked\"\n"
        "androidboot.vbmeta.digest = "
            "\"b9e5252d9f66060d57bd122f58d92fa"
            "0123456789abcdef0123456789abcdef0\"\n"
        "androidboot.verifiedbootstate = \"orange\"\n";
    char value[128];

    errno = 0;
    TEST_CHECK(stock_kmi_linux_bootconfig_value(
        bootconfig, sizeof(bootconfig) - 1U,
        "androidboot.slot_suffix", value, sizeof(value)) == 0);
    TEST_CHECK(strcmp(value, "_a") == 0);
    TEST_CHECK(stock_kmi_linux_bootconfig_value(
        bootconfig, sizeof(bootconfig) - 1U,
        "androidboot.vbmeta.device_state", value, sizeof(value)) == 0);
    TEST_CHECK(strcmp(value, "unlocked") == 0);
    TEST_CHECK(stock_kmi_linux_bootconfig_value(
        bootconfig, sizeof(bootconfig) - 1U,
        "androidboot.verifiedbootstate", value, sizeof(value)) == 0);
    TEST_CHECK(strcmp(value, "orange") == 0);
    return 0;
}

static int test_bootconfig_prefix_is_not_identity(void) {
    static const char bootconfig[] =
        "androidboot.slot_suffix.extra = \"_b\"\n"
        "androidboot.slot_suffix = \"_a\"\n";
    char value[8];

    errno = 0;
    TEST_CHECK(stock_kmi_linux_bootconfig_value(
        bootconfig, sizeof(bootconfig) - 1U,
        "androidboot.slot_suffix", value, sizeof(value)) == 0);
    TEST_CHECK(strcmp(value, "_a") == 0);
    return 0;
}

static int test_bootconfig_rejects_ambiguous_or_truncated_values(void) {
    static const char *const cases[] = {
        ("androidboot.slot_suffix = \"_a\"\n"
            "androidboot.slot_suffix = \"_b\"\n"),
        "androidboot.slot_suffix=\"_a\"\n",
        "androidboot.slot_suffix = \"_a",
        "androidboot.slot_suffix = \"\"\n",
        "androidboot.slot_suffix = \"_a\\x\"\n",
        "androidboot.other = \"value\"\n"
    };
    char value[8];
    size_t i;

    for (i = 0U; i < sizeof(cases) / sizeof(cases[0]); i++) {
        errno = 0;
        TEST_CHECK(stock_kmi_linux_bootconfig_value(
            cases[i], strlen(cases[i]), "androidboot.slot_suffix",
            value, sizeof(value)) != 0);
        TEST_CHECK(errno != 0);
    }
    errno = 0;
    TEST_CHECK(stock_kmi_linux_bootconfig_value(
        "androidboot.slot_suffix = \"_a\"\n",
        strlen("androidboot.slot_suffix = \"_a\"\n"),
        "androidboot.slot_suffix", value, 2U) != 0);
    TEST_CHECK(errno == EOVERFLOW);
    return 0;
}

static int test_boot_id_nonce_is_canonical_and_nonzero(void) {
    static const char first[] = "00112233-4455-6677-8899-aabbccddeeff\n";
    static const char second[] = "10112233-4455-6677-8899-aabbccddeeff";
    static const char *const rejected[] = {
        "00112233-4455-6677-8899-aabbccddeef\n",
        "00112233-4455-6677-8899-AABBCCDDEEFF\n",
        "001122334455-6677-8899-aabbccddeeff\n",
        "00000000-0000-0000-0000-000000000000\n",
        "00112233-4455-6677-0011-223344556677\n"
    };
    unsigned long long first_nonce = 0ULL;
    unsigned long long second_nonce = 0ULL;
    size_t i;

    TEST_CHECK(stock_kmi_linux_boot_id_nonce(
        first, sizeof(first) - 1U, &first_nonce) == 0);
    TEST_CHECK(stock_kmi_linux_boot_id_nonce(
        second, sizeof(second) - 1U, &second_nonce) == 0);
    TEST_CHECK(first_nonce != 0ULL);
    TEST_CHECK(second_nonce != 0ULL);
    TEST_CHECK(first_nonce != second_nonce);
    for (i = 0U; i < sizeof(rejected) / sizeof(rejected[0]); i++) {
        errno = 0;
        TEST_CHECK(stock_kmi_linux_boot_id_nonce(
            rejected[i], strlen(rejected[i]), &second_nonce) != 0);
        TEST_CHECK(errno != 0);
    }
    return 0;
}

struct test_case {
    const char *name;
    int (*run)(void);
};

int main(void) {
    static const struct test_case tests[] = {
        { "clean_trace_stats", test_clean_stats },
        { "trace_loss_counters", test_each_loss_counter },
        { "malformed_trace_stats", test_malformed_or_incomplete_stats },
        { "bootconfig_identity_values", test_bootconfig_identity_values },
        { "bootconfig_prefix_is_not_identity",
            test_bootconfig_prefix_is_not_identity },
        { "bootconfig_rejects_ambiguous_or_truncated_values",
            test_bootconfig_rejects_ambiguous_or_truncated_values },
        { "boot_id_nonce_is_canonical_and_nonzero",
            test_boot_id_nonce_is_canonical_and_nonzero }
    };
    size_t i;
    unsigned int failures = 0U;

    for (i = 0U; i < sizeof(tests) / sizeof(tests[0]); i++) {
        current_test = tests[i].name;
        if (tests[i].run() != 0) {
            failures++;
        } else {
            (void)printf("ok %lu - %s\n", (unsigned long)(i + 1U),
                tests[i].name);
        }
    }
    (void)printf("1..%lu\n",
        (unsigned long)(sizeof(tests) / sizeof(tests[0])));
    return failures == 0U ? EXIT_SUCCESS : EXIT_FAILURE;
}
