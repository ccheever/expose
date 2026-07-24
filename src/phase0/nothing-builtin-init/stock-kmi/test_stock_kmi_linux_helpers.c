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

struct test_case {
    const char *name;
    int (*run)(void);
};

int main(void) {
    static const struct test_case tests[] = {
        { "clean_trace_stats", test_clean_stats },
        { "trace_loss_counters", test_each_loss_counter },
        { "malformed_trace_stats", test_malformed_or_incomplete_stats }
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
