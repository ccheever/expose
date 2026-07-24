#include "stock_kmi.h"
#include "stock_kmi_sha256.h"

#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define TEST_TEXT_CAPACITY (64U * 1024U)
#define TEST_EVENT_CAPACITY 64U
#define TEST_NO_MODULE ((size_t)-1)

struct test_text {
    char bytes[TEST_TEXT_CAPACITY];
    size_t length;
    int failed;
};

struct manifest_options {
    const char *dependency;
    const char *arguments;
    size_t extra_identity_count;
};

enum test_stage {
    TEST_STAGE_NONE = 0,
    TEST_STAGE_IDENTITY,
    TEST_STAGE_KMI,
    TEST_STAGE_SLOT,
    TEST_STAGE_SIGNATURE,
    TEST_STAGE_CLOSURE,
    TEST_STAGE_MODPROBE_WRITE,
    TEST_STAGE_MODPROBE_READBACK,
    TEST_STAGE_PARAMETERS,
    TEST_STAGE_FIRMWARE,
    TEST_STAGE_DISABLED_WRITE,
    TEST_STAGE_DISABLED_READBACK,
    TEST_STAGE_UNION,
    TEST_STAGE_TAINT
};

enum test_event {
    TEST_EVENT_SINK_0 = 1,
    TEST_EVENT_SINK_1,
    TEST_EVENT_IDENTITY,
    TEST_EVENT_KMI,
    TEST_EVENT_SLOT,
    TEST_EVENT_SIGNATURE,
    TEST_EVENT_CLOSURE,
    TEST_EVENT_MODPROBE_WRITE,
    TEST_EVENT_MODPROBE_READBACK,
    TEST_EVENT_MODULE_0,
    TEST_EVENT_MODULE_1,
    TEST_EVENT_PARAMETERS,
    TEST_EVENT_FIRMWARE,
    TEST_EVENT_DISABLED_WRITE,
    TEST_EVENT_DISABLED_READBACK,
    TEST_EVENT_UNION,
    TEST_EVENT_TAINT,
    TEST_EVENT_EVIDENCE_0,
    TEST_EVENT_EVIDENCE_1,
    TEST_EVENT_RECOVER
};

struct fixture_context {
    enum test_stage fail_stage;
    unsigned int sink_preflight_failure_mask;
    unsigned int evidence_failure_mask;
    size_t module_fault_index;
    enum skmi_module_outcome module_fault;
    int module_fault_errno;
    size_t request_module_index;
    unsigned int request_module_calls;
    enum test_event events[TEST_EVENT_CAPACITY];
    size_t event_count;
    size_t load_calls;
    unsigned int evidence_calls[SKMI_EVIDENCE_SINKS];
    unsigned int evidence_failure_captured_mask;
    struct skmi_failure evidence_failures[SKMI_EVIDENCE_SINKS];
    unsigned int null_sink_evidence_calls;
    unsigned int recover_calls;
    enum skmi_recovery_action recovered_action;
    struct skmi_failure recovered_failure;
    int callback_contract_failed;
};

static const char *current_test;

static int test_fail(const char *expression, int line) {
    (void)fprintf(stderr, "FAIL %s:%d: %s\n", current_test, line,
        expression);
    return 1;
}

#define TEST_CHECK(expression) \
    do { \
        if (!(expression)) { \
            return test_fail(#expression, __LINE__); \
        } \
    } while (0)

static void text_append(struct test_text *text, const char *format, ...) {
    va_list arguments;
    int written;

    if (text->failed) {
        return;
    }
    va_start(arguments, format);
    written = vsnprintf(text->bytes + text->length,
        sizeof(text->bytes) - text->length, format, arguments);
    va_end(arguments);
    if (written < 0 ||
            (size_t)written >= sizeof(text->bytes) - text->length) {
        text->failed = 1;
        return;
    }
    text->length += (size_t)written;
}

static int encode_text_hex(const char *input, char *output,
        size_t output_size) {
    static const char digits[] = "0123456789abcdef";
    size_t input_length;
    size_t i;

    if (input == NULL || output == NULL) {
        return -1;
    }
    input_length = strlen(input);
    if (input_length > (output_size - 1U) / 2U) {
        return -1;
    }
    for (i = 0U; i < input_length; i++) {
        unsigned char value = (unsigned char)input[i];

        output[i * 2U] = digits[value >> 4];
        output[i * 2U + 1U] = digits[value & 0x0fU];
    }
    output[input_length * 2U] = '\0';
    return 0;
}

static void fill_repeated(char *output, size_t count, char value) {
    memset(output, (unsigned char)value, count);
    output[count] = '\0';
}

static void append_identity(struct test_text *text, const char *key,
        const char *value) {
    char encoded[1024];

    if (encode_text_hex(value, encoded, sizeof(encoded)) != 0) {
        text->failed = 1;
        return;
    }
    text_append(text, "identity\t%s\t%s\n", key, encoded);
}

static int build_manifest(struct test_text *text,
        const struct manifest_options *options) {
    char first[2048];
    char second[2048];
    char digest_a[SKMI_SHA256_HEX_BYTES + 1U];
    char digest_b[SKMI_SHA256_HEX_BYTES + 1U];
    char proof_a[SKMI_SHA256_HEX_BYTES + 1U];
    char proof_b[SKMI_SHA256_HEX_BYTES + 1U];
    const char *dependency = options == NULL || options->dependency == NULL ?
        "base_mod" : options->dependency;
    const char *arguments = options == NULL || options->arguments == NULL ?
        "panel=reviewed" : options->arguments;

    memset(text, 0, sizeof(*text));
    fill_repeated(digest_a, SKMI_SHA256_HEX_BYTES, 'a');
    fill_repeated(digest_b, SKMI_SHA256_HEX_BYTES, 'b');
    fill_repeated(proof_a, SKMI_SHA256_HEX_BYTES, 'c');
    fill_repeated(proof_b, SKMI_SHA256_HEX_BYTES, 'd');

    text_append(text, "stock-kmi-manifest-v1\n");
    text_append(text, "mode\tcreditable\n");
    append_identity(text, "abi_sha256", "reviewed-abi");
    append_identity(text, "boot_chain_sha256", "reviewed-boot-chain");
    append_identity(text, "bootconfig_sha256", "reviewed-bootconfig");
    append_identity(text, "bootloader_version", "reviewed-bootloader");
    append_identity(text, "cmdline_sha256", "reviewed-cmdline");
    append_identity(text, "compiler", "clang-reviewed");
    append_identity(text, "compiler_sha256", "reviewed-compiler");
    append_identity(text, "device_tree_sha256", "reviewed-device-tree");
    append_identity(text, "kernel_config_sha256", "reviewed-config");
    append_identity(text, "kernel_release", "6.1.0-reviewed");
    append_identity(text, "kernel_source_sha256", "reviewed-source");
    append_identity(text, "kmi_sha256", "reviewed-kmi");
    append_identity(text, "module_signing_cert_sha256", "reviewed-cert");
    if (options != NULL) {
        size_t i;

        for (i = 0U; i < options->extra_identity_count; i++) {
            char key[SKMI_MAX_IDENTIFIER_BYTES];
            char value[SKMI_MAX_IDENTITY_VALUE_BYTES + 1U];

            if (snprintf(key, sizeof(key), "root_%03lu",
                    (unsigned long)i) < 0 ||
                    snprintf(value, sizeof(value), "reviewed-root-%03lu",
                    (unsigned long)i) < 0) {
                text->failed = 1;
                break;
            }
            append_identity(text, key, value);
        }
    }
    append_identity(text, "slot", "_a");
    append_identity(text, "stock_build", "nothing-reviewed-build");
    append_identity(text, "vbmeta_device_state", "unlocked");
    append_identity(text, "vbmeta_sha256", "reviewed-vbmeta");
    append_identity(text, "verified_boot_state", "orange");
    text_append(text,
        "policy\tmodule_sig_protect=1\tfirmware_fallback_disabled=1\t0\n");

    if (encode_text_hex("/dev/pmsg0", first,
            sizeof(first)) != 0 ||
            encode_text_hex("reserved-ram-ramoops", second,
                sizeof(second)) != 0) {
        text->failed = 1;
    }
    text_append(text, "sink\t0\tpmsg\t%s\t%s\t%s\n", first, second,
        proof_a);
    if (encode_text_hex("/dev/expose_boot_record", first, sizeof(first)) != 0 ||
            encode_text_hex("independent-reserved-memory-channel", second,
                sizeof(second)) != 0) {
        text->failed = 1;
    }
    text_append(text, "sink\t1\tboot_record\t%s\t%s\t%s\n", first, second,
        proof_b);

    if (encode_text_hex("/lib/modules/base_mod.ko", first,
            sizeof(first)) != 0) {
        text->failed = 1;
    }
    text_append(text,
        "module\t0\tbase_mod\t%s\t%s\t\t-\tvendor_kernel_boot"
        "\tbase_artifact\tsig_ok=0\n",
        first, digest_a);

    if (encode_text_hex("/lib/modules/display_mod.ko", first,
            sizeof(first)) != 0 ||
            encode_text_hex(arguments, second, sizeof(second)) != 0) {
        text->failed = 1;
    }
    text_append(text,
        "module\t1\tdisplay_mod\t%s\t%s\t%s\t%s\tvendor_dlkm"
        "\tdisplay_artifact\tsig_ok=0\n",
        first, digest_b, second, dependency);

    if (encode_text_hex("reviewed", first, sizeof(first)) != 0) {
        text->failed = 1;
    }
    text_append(text, "parameter\tdisplay_mod\tpanel\t%s\n", first);
    if (encode_text_hex("/lib/firmware/display.bin", first,
            sizeof(first)) != 0) {
        text->failed = 1;
    }
    text_append(text,
        "firmware\t%s\t%s\tdisplay_mod\tsynchronous\n",
        first, digest_b);
    text_append(text, "end\t2\t1\t1\n");
    return text->failed ? -1 : 0;
}

static void fixture_init(struct fixture_context *context) {
    memset(context, 0, sizeof(*context));
    context->module_fault_index = TEST_NO_MODULE;
    context->module_fault = SKMI_MODULE_LOADED;
    context->request_module_index = TEST_NO_MODULE;
}

static void record_event(struct fixture_context *context,
        enum test_event event) {
    if (context->event_count >= TEST_EVENT_CAPACITY) {
        context->callback_contract_failed = 1;
        return;
    }
    context->events[context->event_count++] = event;
}

static int fixture_preflight_sink(void *opaque, unsigned int sink_index,
        const struct skmi_sink *sink) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    if (sink == NULL || sink_index >= SKMI_EVIDENCE_SINKS ||
            sink->index != sink_index) {
        context->callback_contract_failed = 1;
    }
    record_event(context, sink_index == 0U ? TEST_EVENT_SINK_0 :
        TEST_EVENT_SINK_1);
    return (context->sink_preflight_failure_mask & (1U << sink_index)) != 0U ?
        -1 : 0;
}

static int fixture_attest_identity(void *opaque,
        const struct skmi_manifest *manifest) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    record_event(context, TEST_EVENT_IDENTITY);
    if (manifest == NULL ||
            strcmp(skmi_identity_value(manifest, "stock_build"),
                "nothing-reviewed-build") != 0) {
        context->callback_contract_failed = 1;
    }
    return context->fail_stage == TEST_STAGE_IDENTITY ? -1 : 0;
}

static int fixture_attest_kmi(void *opaque,
        const struct skmi_manifest *manifest) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    record_event(context, TEST_EVENT_KMI);
    if (manifest == NULL ||
            strcmp(skmi_identity_value(manifest, "kmi_sha256"),
                "reviewed-kmi") != 0) {
        context->callback_contract_failed = 1;
    }
    return context->fail_stage == TEST_STAGE_KMI ? -1 : 0;
}

static int fixture_attest_slot(void *opaque,
        const struct skmi_manifest *manifest) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    record_event(context, TEST_EVENT_SLOT);
    if (manifest == NULL ||
            strcmp(skmi_identity_value(manifest, "slot"), "_a") != 0) {
        context->callback_contract_failed = 1;
    }
    return context->fail_stage == TEST_STAGE_SLOT ? -1 : 0;
}

static int fixture_attest_signature(void *opaque,
        const struct skmi_policy *policy) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    record_event(context, TEST_EVENT_SIGNATURE);
    if (policy == NULL || policy->module_sig_protect != 1 ||
            policy->firmware_fallback_disabled != 1) {
        context->callback_contract_failed = 1;
    }
    return context->fail_stage == TEST_STAGE_SIGNATURE ? -1 : 0;
}

static int fixture_preflight_closure(void *opaque,
        const struct skmi_manifest *manifest) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    record_event(context, TEST_EVENT_CLOSURE);
    if (manifest == NULL || manifest->module_count != 2U) {
        context->callback_contract_failed = 1;
    }
    return context->fail_stage == TEST_STAGE_CLOSURE ? -1 : 0;
}

static int fixture_set_modprobe_empty(void *opaque) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    record_event(context, TEST_EVENT_MODPROBE_WRITE);
    return context->fail_stage == TEST_STAGE_MODPROBE_WRITE ? -1 : 0;
}

static int fixture_readback_modprobe_empty(void *opaque) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    record_event(context, TEST_EVENT_MODPROBE_READBACK);
    return context->fail_stage == TEST_STAGE_MODPROBE_READBACK ? -1 : 0;
}

/*
 * This function is the fixture's module-init request_module path. It is
 * deliberately invoked from load_module_once, not synthesized after return.
 */
static void fixture_request_module_during_init(
        struct fixture_context *context) {
    context->request_module_calls++;
}

static int fixture_load_module_once(void *opaque,
        const struct skmi_module *module,
        struct skmi_module_observation *observation) {
    struct fixture_context *context = (struct fixture_context *)opaque;
    unsigned int requests_before = context->request_module_calls;

    if (module == NULL || observation == NULL || module->index > 1U ||
            module->index != context->load_calls) {
        context->callback_contract_failed = 1;
        return -1;
    }
    record_event(context, module->index == 0U ? TEST_EVENT_MODULE_0 :
        TEST_EVENT_MODULE_1);
    context->load_calls++;
    if (module->index == context->request_module_index) {
        fixture_request_module_during_init(context);
    }
    observation->autoload_attempts =
        context->request_module_calls - requests_before;
    observation->system_errno = context->module_fault_errno;
    observation->outcome = module->index == context->module_fault_index ?
        context->module_fault : SKMI_MODULE_LOADED;
    return 0;
}

static int fixture_attest_parameters(void *opaque,
        const struct skmi_manifest *manifest) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    record_event(context, TEST_EVENT_PARAMETERS);
    if (manifest == NULL || manifest->parameter_count != 1U ||
            strcmp(manifest->parameters[0].expected, "reviewed") != 0) {
        context->callback_contract_failed = 1;
    }
    return context->fail_stage == TEST_STAGE_PARAMETERS ? -1 : 0;
}

static int fixture_attest_firmware(void *opaque,
        const struct skmi_manifest *manifest) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    record_event(context, TEST_EVENT_FIRMWARE);
    if (manifest == NULL || manifest->firmware_count != 1U) {
        context->callback_contract_failed = 1;
    }
    return context->fail_stage == TEST_STAGE_FIRMWARE ? -1 : 0;
}

static int fixture_set_modules_disabled(void *opaque) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    record_event(context, TEST_EVENT_DISABLED_WRITE);
    return context->fail_stage == TEST_STAGE_DISABLED_WRITE ? -1 : 0;
}

static int fixture_readback_modules_disabled(void *opaque) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    record_event(context, TEST_EVENT_DISABLED_READBACK);
    return context->fail_stage == TEST_STAGE_DISABLED_READBACK ? -1 : 0;
}

static int fixture_attest_union(void *opaque,
        const struct skmi_manifest *manifest) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    record_event(context, TEST_EVENT_UNION);
    if (manifest == NULL || context->load_calls != manifest->module_count) {
        context->callback_contract_failed = 1;
    }
    return context->fail_stage == TEST_STAGE_UNION ? -1 : 0;
}

static int fixture_attest_taint(void *opaque, unsigned long expected_taint) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    record_event(context, TEST_EVENT_TAINT);
    if (expected_taint != 0UL) {
        context->callback_contract_failed = 1;
    }
    return context->fail_stage == TEST_STAGE_TAINT ? -1 : 0;
}

static int fixture_write_evidence(void *opaque, unsigned int sink_index,
        const struct skmi_sink *sink, const struct skmi_failure *failure) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    if (sink_index >= SKMI_EVIDENCE_SINKS || failure == NULL) {
        context->callback_contract_failed = 1;
        return -1;
    }
    record_event(context, sink_index == 0U ? TEST_EVENT_EVIDENCE_0 :
        TEST_EVENT_EVIDENCE_1);
    context->evidence_calls[sink_index]++;
    context->evidence_failures[sink_index] = *failure;
    context->evidence_failure_captured_mask |= 1U << sink_index;
    if (sink == NULL) {
        context->null_sink_evidence_calls++;
    }
    return (context->evidence_failure_mask & (1U << sink_index)) != 0U ?
        -1 : 0;
}

static void fixture_recover(void *opaque, enum skmi_recovery_action action,
        const struct skmi_failure *failure) {
    struct fixture_context *context = (struct fixture_context *)opaque;

    record_event(context, TEST_EVENT_RECOVER);
    context->recover_calls++;
    context->recovered_action = action;
    if (failure == NULL) {
        context->callback_contract_failed = 1;
    } else {
        context->recovered_failure = *failure;
    }
}

static const struct skmi_ops fixture_ops = {
    fixture_preflight_sink,
    fixture_attest_identity,
    fixture_attest_kmi,
    fixture_attest_slot,
    fixture_attest_signature,
    fixture_preflight_closure,
    fixture_set_modprobe_empty,
    fixture_readback_modprobe_empty,
    fixture_load_module_once,
    fixture_attest_parameters,
    fixture_attest_firmware,
    fixture_set_modules_disabled,
    fixture_readback_modules_disabled,
    fixture_attest_union,
    fixture_attest_taint,
    fixture_write_evidence,
    fixture_recover
};

static struct skmi_result execute_manifest(struct fixture_context *context,
        const struct manifest_options *options, struct test_text *text) {
    if (build_manifest(text, options) != 0) {
        struct skmi_result failed;

        memset(&failed, 0, sizeof(failed));
        failed.failure.code = SKMI_FAIL_API;
        return failed;
    }
    return skmi_execute_bytes(text->bytes, text->length, &fixture_ops,
        context);
}

static int events_match(const struct fixture_context *context,
        const enum test_event *expected, size_t expected_count) {
    if (context->event_count != expected_count) {
        (void)fprintf(stderr, "FAIL %s: event count %lu, expected %lu\n",
            current_test, (unsigned long)context->event_count,
            (unsigned long)expected_count);
        return 0;
    }
    if (memcmp(context->events, expected,
            expected_count * sizeof(expected[0])) != 0) {
        size_t i;

        (void)fprintf(stderr, "FAIL %s: event sequence:", current_test);
        for (i = 0U; i < context->event_count; i++) {
            (void)fprintf(stderr, " %d", (int)context->events[i]);
        }
        (void)fprintf(stderr, "\n");
        return 0;
    }
    return 1;
}

static int recovered_as(const struct fixture_context *context,
        const struct skmi_result *result, enum skmi_failure_code final_code,
        enum skmi_failure_code primary_code,
        enum skmi_recovery_action action) {
    TEST_CHECK(!result->success);
    TEST_CHECK(result->failure.code == final_code);
    TEST_CHECK(result->failure.primary_code == primary_code);
    TEST_CHECK(result->recovery_action == action);
    TEST_CHECK(context->evidence_calls[0] == 1U);
    TEST_CHECK(context->evidence_calls[1] == 1U);
    TEST_CHECK(context->recover_calls == 1U);
    TEST_CHECK(context->recovered_action == action);
    TEST_CHECK(context->recovered_failure.code == final_code);
    TEST_CHECK(!context->callback_contract_failed);
    return 0;
}

static int test_manifest_round_trip(void) {
    struct test_text text;
    struct skmi_manifest *manifest = NULL;
    struct skmi_failure failure;

    TEST_CHECK(build_manifest(&text, NULL) == 0);
    TEST_CHECK(skmi_manifest_parse(text.bytes, text.length, &manifest,
        &failure) == 0);
    TEST_CHECK(manifest != NULL);
    TEST_CHECK(manifest->mode == SKMI_MODE_CREDITABLE);
    TEST_CHECK(manifest->module_count == 2U);
    TEST_CHECK(manifest->modules[1].dependency_count == 1U);
    TEST_CHECK(manifest->modules[0].expected_sig_ok == 0);
    TEST_CHECK(strcmp(manifest->modules[1].arguments,
        "panel=reviewed") == 0);
    TEST_CHECK(manifest->firmware_count == 1U);
    TEST_CHECK(strcmp(manifest->firmware[0].request_timing,
        "synchronous") == 0);
    TEST_CHECK(manifest->canonical_length == text.length);
    TEST_CHECK(memcmp(manifest->canonical_text, text.bytes,
        text.length) == 0);
    skmi_manifest_free(manifest);
    return 0;
}

static int test_sha256_vectors(void) {
    static const char empty_expected[] =
        "e3b0c44298fc1c149afbf4c8996fb924"
        "27ae41e4649b934ca495991b7852b855";
    static const char abc_expected[] =
        "ba7816bf8f01cfea414140de5dae2223"
        "b00361a396177a9cb410ff61f20015ad";
    struct stock_kmi_sha256 sha256;
    unsigned char digest[STOCK_KMI_SHA256_BYTES];
    char hexadecimal[STOCK_KMI_SHA256_HEX_BYTES + 1U];

    stock_kmi_sha256_init(&sha256);
    stock_kmi_sha256_update(&sha256, "", 0U);
    stock_kmi_sha256_final(&sha256, digest);
    stock_kmi_sha256_hex(digest, hexadecimal);
    TEST_CHECK(strcmp(hexadecimal, empty_expected) == 0);
    TEST_CHECK(stock_kmi_sha256_hex_is_canonical(hexadecimal));

    stock_kmi_sha256_init(&sha256);
    stock_kmi_sha256_update(&sha256, "a", 1U);
    stock_kmi_sha256_update(&sha256, "bc", 2U);
    stock_kmi_sha256_final(&sha256, digest);
    stock_kmi_sha256_hex(digest, hexadecimal);
    TEST_CHECK(strcmp(hexadecimal, abc_expected) == 0);
    TEST_CHECK(stock_kmi_sha256_hex_is_canonical(hexadecimal));
    hexadecimal[0] = 'B';
    TEST_CHECK(!stock_kmi_sha256_hex_is_canonical(hexadecimal));
    return 0;
}

static int test_positive_transaction(void) {
    static const enum test_event expected[] = {
        TEST_EVENT_SINK_0, TEST_EVENT_SINK_1, TEST_EVENT_IDENTITY,
        TEST_EVENT_KMI, TEST_EVENT_SLOT, TEST_EVENT_SIGNATURE,
        TEST_EVENT_CLOSURE, TEST_EVENT_MODPROBE_WRITE,
        TEST_EVENT_MODPROBE_READBACK, TEST_EVENT_MODULE_0,
        TEST_EVENT_MODULE_1, TEST_EVENT_PARAMETERS, TEST_EVENT_FIRMWARE,
        TEST_EVENT_DISABLED_WRITE, TEST_EVENT_DISABLED_READBACK,
        TEST_EVENT_UNION, TEST_EVENT_TAINT
    };
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;

    fixture_init(&context);
    result = execute_manifest(&context, NULL, &text);
    TEST_CHECK(result.success);
    TEST_CHECK(result.failure.code == SKMI_FAIL_NONE);
    TEST_CHECK(result.modules_loaded == 2U);
    TEST_CHECK(result.recovery_action == SKMI_RECOVER_NONE);
    TEST_CHECK(events_match(&context, expected,
        sizeof(expected) / sizeof(expected[0])));
    TEST_CHECK(!context.callback_contract_failed);
    return 0;
}

static int test_multi_root_identity_inventory(void) {
    const struct manifest_options options = { NULL, NULL, 45U };
    struct test_text text;
    struct skmi_manifest *manifest = NULL;
    struct skmi_failure failure;

    TEST_CHECK(build_manifest(&text, &options) == 0);
    TEST_CHECK(skmi_manifest_parse(text.bytes, text.length, &manifest,
        &failure) == 0);
    TEST_CHECK(manifest != NULL);
    TEST_CHECK(manifest->identity_count == 63U);
    TEST_CHECK(strcmp(skmi_identity_value(manifest, "root_044"),
        "reviewed-root-044") == 0);
    skmi_manifest_free(manifest);
    return 0;
}

static int test_identity_mismatch(void) {
    static const enum test_event expected[] = {
        TEST_EVENT_SINK_0, TEST_EVENT_SINK_1, TEST_EVENT_IDENTITY,
        TEST_EVENT_EVIDENCE_0, TEST_EVENT_EVIDENCE_1, TEST_EVENT_RECOVER
    };
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;

    fixture_init(&context);
    context.fail_stage = TEST_STAGE_IDENTITY;
    result = execute_manifest(&context, NULL, &text);
    TEST_CHECK(recovered_as(&context, &result, SKMI_FAIL_IDENTITY,
        SKMI_FAIL_IDENTITY, SKMI_RECOVER_RESET) == 0);
    TEST_CHECK(events_match(&context, expected,
        sizeof(expected) / sizeof(expected[0])));
    TEST_CHECK(context.load_calls == 0U);
    return 0;
}

static int test_kmi_mismatch(void) {
    static const enum test_event expected[] = {
        TEST_EVENT_SINK_0, TEST_EVENT_SINK_1, TEST_EVENT_IDENTITY,
        TEST_EVENT_KMI, TEST_EVENT_EVIDENCE_0, TEST_EVENT_EVIDENCE_1,
        TEST_EVENT_RECOVER
    };
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;

    fixture_init(&context);
    context.fail_stage = TEST_STAGE_KMI;
    result = execute_manifest(&context, NULL, &text);
    TEST_CHECK(recovered_as(&context, &result, SKMI_FAIL_KMI,
        SKMI_FAIL_KMI, SKMI_RECOVER_RESET) == 0);
    TEST_CHECK(events_match(&context, expected,
        sizeof(expected) / sizeof(expected[0])));
    TEST_CHECK(context.load_calls == 0U);
    return 0;
}

static int test_wrong_slot_artifact(void) {
    static const enum test_event expected[] = {
        TEST_EVENT_SINK_0, TEST_EVENT_SINK_1, TEST_EVENT_IDENTITY,
        TEST_EVENT_KMI, TEST_EVENT_SLOT, TEST_EVENT_EVIDENCE_0,
        TEST_EVENT_EVIDENCE_1, TEST_EVENT_RECOVER
    };
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;

    fixture_init(&context);
    context.fail_stage = TEST_STAGE_SLOT;
    result = execute_manifest(&context, NULL, &text);
    TEST_CHECK(recovered_as(&context, &result, SKMI_FAIL_SLOT,
        SKMI_FAIL_SLOT, SKMI_RECOVER_RESET) == 0);
    TEST_CHECK(events_match(&context, expected,
        sizeof(expected) / sizeof(expected[0])));
    TEST_CHECK(context.load_calls == 0U);
    return 0;
}

static int test_signature_policy_failure(void) {
    static const enum test_event expected[] = {
        TEST_EVENT_SINK_0, TEST_EVENT_SINK_1, TEST_EVENT_IDENTITY,
        TEST_EVENT_KMI, TEST_EVENT_SLOT, TEST_EVENT_SIGNATURE,
        TEST_EVENT_EVIDENCE_0, TEST_EVENT_EVIDENCE_1, TEST_EVENT_RECOVER
    };
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;

    fixture_init(&context);
    context.fail_stage = TEST_STAGE_SIGNATURE;
    result = execute_manifest(&context, NULL, &text);
    TEST_CHECK(recovered_as(&context, &result,
        SKMI_FAIL_SIGNATURE_POLICY, SKMI_FAIL_SIGNATURE_POLICY,
        SKMI_RECOVER_RESET) == 0);
    TEST_CHECK(events_match(&context, expected,
        sizeof(expected) / sizeof(expected[0])));
    TEST_CHECK(context.load_calls == 0U);
    return 0;
}

static int test_missing_dependency(void) {
    static const enum test_event expected[] = {
        TEST_EVENT_EVIDENCE_0, TEST_EVENT_EVIDENCE_1, TEST_EVENT_RECOVER
    };
    const struct manifest_options options = { "missing_mod", NULL, 0U };
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;

    fixture_init(&context);
    result = execute_manifest(&context, &options, &text);
    TEST_CHECK(recovered_as(&context, &result, SKMI_FAIL_MANIFEST,
        SKMI_FAIL_MANIFEST, SKMI_RECOVER_SAFE_HALT) == 0);
    TEST_CHECK(events_match(&context, expected,
        sizeof(expected) / sizeof(expected[0])));
    TEST_CHECK(context.null_sink_evidence_calls == 2U);
    TEST_CHECK(context.load_calls == 0U);
    return 0;
}

static int test_missing_dependency_artifact(void) {
    static const enum test_event expected[] = {
        TEST_EVENT_SINK_0, TEST_EVENT_SINK_1, TEST_EVENT_IDENTITY,
        TEST_EVENT_KMI, TEST_EVENT_SLOT, TEST_EVENT_SIGNATURE,
        TEST_EVENT_CLOSURE, TEST_EVENT_EVIDENCE_0, TEST_EVENT_EVIDENCE_1,
        TEST_EVENT_RECOVER
    };
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;

    fixture_init(&context);
    context.fail_stage = TEST_STAGE_CLOSURE;
    result = execute_manifest(&context, NULL, &text);
    TEST_CHECK(recovered_as(&context, &result,
        SKMI_FAIL_CLOSURE_PREFLIGHT, SKMI_FAIL_CLOSURE_PREFLIGHT,
        SKMI_RECOVER_RESET) == 0);
    TEST_CHECK(events_match(&context, expected,
        sizeof(expected) / sizeof(expected[0])));
    TEST_CHECK(context.load_calls == 0U);
    return 0;
}

static int test_module_read_failure(void) {
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;

    fixture_init(&context);
    context.module_fault_index = 0U;
    context.module_fault = SKMI_MODULE_READ_FAILED;
    context.module_fault_errno = EIO;
    result = execute_manifest(&context, NULL, &text);
    TEST_CHECK(recovered_as(&context, &result, SKMI_FAIL_MODULE_READ,
        SKMI_FAIL_MODULE_READ, SKMI_RECOVER_RESET) == 0);
    TEST_CHECK(result.failure.module_index == 0U);
    TEST_CHECK(result.modules_loaded == 0U);
    TEST_CHECK(context.load_calls == 1U);
    TEST_CHECK(context.events[context.event_count - 4U] ==
        TEST_EVENT_MODULE_0);
    return 0;
}

static int test_module_integrity_failures(void) {
    static const struct {
        enum skmi_module_outcome outcome;
        enum skmi_failure_code code;
    } cases[] = {
        { SKMI_MODULE_HASH_MISMATCH, SKMI_FAIL_MODULE_HASH },
        { SKMI_MODULE_SEAL_FAILED, SKMI_FAIL_MODULE_SEAL }
    };
    size_t i;

    for (i = 0U; i < sizeof(cases) / sizeof(cases[0]); i++) {
        struct fixture_context context;
        struct test_text text;
        struct skmi_result result;

        fixture_init(&context);
        context.module_fault_index = 0U;
        context.module_fault = cases[i].outcome;
        context.module_fault_errno = EIO;
        result = execute_manifest(&context, NULL, &text);
        TEST_CHECK(recovered_as(&context, &result, cases[i].code,
            cases[i].code, SKMI_RECOVER_RESET) == 0);
        TEST_CHECK(result.failure.module_index == 0U);
        TEST_CHECK(result.modules_loaded == 0U);
        TEST_CHECK(context.load_calls == 1U);
    }
    return 0;
}

static int test_module_load_failure(void) {
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;

    fixture_init(&context);
    context.module_fault_index = 0U;
    context.module_fault = SKMI_MODULE_LOAD_FAILED;
    context.module_fault_errno = ENOEXEC;
    result = execute_manifest(&context, NULL, &text);
    TEST_CHECK(recovered_as(&context, &result, SKMI_FAIL_MODULE_LOAD,
        SKMI_FAIL_MODULE_LOAD, SKMI_RECOVER_RESET) == 0);
    TEST_CHECK(result.failure.module_index == 0U);
    TEST_CHECK(context.load_calls == 1U);
    TEST_CHECK(context.events[context.event_count - 4U] ==
        TEST_EVENT_MODULE_0);
    return 0;
}

static int test_module_signature_class_mismatch(void) {
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;

    fixture_init(&context);
    context.module_fault_index = 0U;
    context.module_fault = SKMI_MODULE_SIGNATURE_MISMATCH;
    context.module_fault_errno = EPERM;
    result = execute_manifest(&context, NULL, &text);
    TEST_CHECK(recovered_as(&context, &result, SKMI_FAIL_SIGNATURE_POLICY,
        SKMI_FAIL_SIGNATURE_POLICY, SKMI_RECOVER_RESET) == 0);
    TEST_CHECK(result.failure.module_index == 0U);
    TEST_CHECK(result.modules_loaded == 0U);
    TEST_CHECK(context.load_calls == 1U);
    return 0;
}

static int test_module_firmware_mismatch(void) {
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;

    fixture_init(&context);
    context.module_fault_index = 0U;
    context.module_fault = SKMI_MODULE_FIRMWARE_MISMATCH;
    context.module_fault_errno = EPROTO;
    result = execute_manifest(&context, NULL, &text);
    TEST_CHECK(recovered_as(&context, &result,
        SKMI_FAIL_FIRMWARE_ATTESTATION,
        SKMI_FAIL_FIRMWARE_ATTESTATION, SKMI_RECOVER_RESET) == 0);
    TEST_CHECK(result.failure.module_index == 0U);
    TEST_CHECK(result.modules_loaded == 0U);
    TEST_CHECK(context.load_calls == 1U);
    return 0;
}

static int test_postload_attestation_failures(void) {
    static const struct {
        enum test_stage stage;
        enum skmi_failure_code code;
        enum test_event final_normal_event;
    } cases[] = {
        { TEST_STAGE_PARAMETERS, SKMI_FAIL_PARAMETER_ATTESTATION,
            TEST_EVENT_PARAMETERS },
        { TEST_STAGE_FIRMWARE, SKMI_FAIL_FIRMWARE_ATTESTATION,
            TEST_EVENT_FIRMWARE },
        { TEST_STAGE_DISABLED_WRITE, SKMI_FAIL_MODULES_DISABLED_WRITE,
            TEST_EVENT_DISABLED_WRITE },
        { TEST_STAGE_DISABLED_READBACK, SKMI_FAIL_MODULES_DISABLED_READBACK,
            TEST_EVENT_DISABLED_READBACK },
        { TEST_STAGE_UNION, SKMI_FAIL_UNION_ATTESTATION, TEST_EVENT_UNION },
        { TEST_STAGE_TAINT, SKMI_FAIL_TAINT_ATTESTATION, TEST_EVENT_TAINT }
    };
    size_t i;

    for (i = 0U; i < sizeof(cases) / sizeof(cases[0]); i++) {
        struct fixture_context context;
        struct test_text text;
        struct skmi_result result;

        fixture_init(&context);
        context.fail_stage = cases[i].stage;
        result = execute_manifest(&context, NULL, &text);
        TEST_CHECK(recovered_as(&context, &result, cases[i].code,
            cases[i].code, SKMI_RECOVER_RESET) == 0);
        TEST_CHECK(result.modules_loaded == 2U);
        TEST_CHECK(context.load_calls == 2U);
        TEST_CHECK(context.events[context.event_count - 4U] ==
            cases[i].final_normal_event);
    }
    return 0;
}

static int test_preloaded_wrong_artifact_eexist(void) {
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;

    fixture_init(&context);
    context.module_fault_index = 0U;
    context.module_fault = SKMI_MODULE_EEXIST;
    context.module_fault_errno = EEXIST;
    result = execute_manifest(&context, NULL, &text);
    TEST_CHECK(recovered_as(&context, &result, SKMI_FAIL_MODULE_EEXIST,
        SKMI_FAIL_MODULE_EEXIST, SKMI_RECOVER_RESET) == 0);
    TEST_CHECK(result.failure.module_index == 0U);
    TEST_CHECK(result.modules_loaded == 0U);
    TEST_CHECK(context.load_calls == 1U);
    return 0;
}

static int test_module_argument_bound(void) {
    static const enum test_event expected[] = {
        TEST_EVENT_EVIDENCE_0, TEST_EVENT_EVIDENCE_1, TEST_EVENT_RECOVER
    };
    struct manifest_options options;
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;
    char arguments[SKMI_MAX_ARGUMENT_BYTES + 2U];

    memset(arguments, 'x', sizeof(arguments) - 1U);
    arguments[sizeof(arguments) - 1U] = '\0';
    options.dependency = NULL;
    options.arguments = arguments;
    options.extra_identity_count = 0U;
    fixture_init(&context);
    result = execute_manifest(&context, &options, &text);
    TEST_CHECK(recovered_as(&context, &result, SKMI_FAIL_MANIFEST,
        SKMI_FAIL_MANIFEST, SKMI_RECOVER_SAFE_HALT) == 0);
    TEST_CHECK(events_match(&context, expected,
        sizeof(expected) / sizeof(expected[0])));
    TEST_CHECK(strstr(result.failure.detail, "argument string") != NULL);
    TEST_CHECK(context.load_calls == 0U);
    return 0;
}

static int test_evidence_write_failure(void) {
    static const unsigned int masks[] = { 1U, 2U, 3U };
    size_t i;

    for (i = 0U; i < sizeof(masks) / sizeof(masks[0]); i++) {
        struct fixture_context context;
        struct test_text text;
        struct skmi_result result;

        fixture_init(&context);
        context.module_fault_index = 0U;
        context.module_fault = SKMI_MODULE_LOAD_FAILED;
        context.module_fault_errno = ENOEXEC;
        context.evidence_failure_mask = masks[i];
        result = execute_manifest(&context, NULL, &text);
        TEST_CHECK(recovered_as(&context, &result, SKMI_FAIL_EVIDENCE_WRITE,
            SKMI_FAIL_MODULE_LOAD, SKMI_RECOVER_SAFE_HALT) == 0);
        TEST_CHECK(result.evidence_write_failures ==
            (masks[i] == 3U ? 2U : 1U));
        /* @ref LLP 0137#stock-kmi-kernel-module-contract — surviving sinks
         * record the underlying fatal event; evidence_write promotion occurs
         * only after both callbacks have received that immutable snapshot. */
        TEST_CHECK(context.evidence_failure_captured_mask == 3U);
        TEST_CHECK(context.evidence_failures[0].code ==
            SKMI_FAIL_MODULE_LOAD);
        TEST_CHECK(context.evidence_failures[0].primary_code ==
            SKMI_FAIL_MODULE_LOAD);
        TEST_CHECK(context.evidence_failures[1].code ==
            SKMI_FAIL_MODULE_LOAD);
        TEST_CHECK(context.evidence_failures[1].primary_code ==
            SKMI_FAIL_MODULE_LOAD);
        TEST_CHECK(context.load_calls == 1U);
    }
    return 0;
}

static int test_evidence_preflight_failure(void) {
    static const enum test_event expected[] = {
        TEST_EVENT_SINK_0, TEST_EVENT_SINK_1, TEST_EVENT_EVIDENCE_0,
        TEST_EVENT_EVIDENCE_1, TEST_EVENT_RECOVER
    };
    static const unsigned int masks[] = { 1U, 2U, 3U };
    size_t i;

    for (i = 0U; i < sizeof(masks) / sizeof(masks[0]); i++) {
        struct fixture_context context;
        struct test_text text;
        struct skmi_result result;

        fixture_init(&context);
        context.sink_preflight_failure_mask = masks[i];
        result = execute_manifest(&context, NULL, &text);
        TEST_CHECK(recovered_as(&context, &result,
            SKMI_FAIL_EVIDENCE_PREFLIGHT, SKMI_FAIL_EVIDENCE_PREFLIGHT,
            SKMI_RECOVER_SAFE_HALT) == 0);
        TEST_CHECK(events_match(&context, expected,
            sizeof(expected) / sizeof(expected[0])));
        TEST_CHECK(context.load_calls == 0U);
    }
    return 0;
}

static int test_overlong_module_option_line(void) {
    static const enum test_event expected[] = {
        TEST_EVENT_EVIDENCE_0, TEST_EVENT_EVIDENCE_1, TEST_EVENT_RECOVER
    };
    struct manifest_options options;
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;
    char arguments[701];

    memset(arguments, 'x', sizeof(arguments) - 1U);
    arguments[sizeof(arguments) - 1U] = '\0';
    options.dependency = NULL;
    options.arguments = arguments;
    options.extra_identity_count = 0U;
    fixture_init(&context);
    result = execute_manifest(&context, &options, &text);
    TEST_CHECK(recovered_as(&context, &result, SKMI_FAIL_MANIFEST,
        SKMI_FAIL_MANIFEST, SKMI_RECOVER_SAFE_HALT) == 0);
    TEST_CHECK(events_match(&context, expected,
        sizeof(expected) / sizeof(expected[0])));
    TEST_CHECK(strstr(result.failure.detail, "line length") != NULL);
    TEST_CHECK(context.load_calls == 0U);
    return 0;
}

static int test_unterminated_module_option_line(void) {
    static const enum test_event expected[] = {
        TEST_EVENT_EVIDENCE_0, TEST_EVENT_EVIDENCE_1, TEST_EVENT_RECOVER
    };
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;
    char *module_line;
    char *cursor;
    unsigned int tabs = 0U;

    fixture_init(&context);
    TEST_CHECK(build_manifest(&text, NULL) == 0);
    module_line = strstr(text.bytes, "module\t1\tdisplay_mod\t");
    TEST_CHECK(module_line != NULL);
    cursor = module_line;
    while (*cursor != '\0' && tabs < 5U) {
        if (*cursor == '\t') {
            tabs++;
        }
        cursor++;
    }
    TEST_CHECK(tabs == 5U);
    TEST_CHECK(strlen(cursor) >= 8U);
    text.length = (size_t)(cursor - text.bytes) + 8U;
    text.bytes[text.length] = '\0';
    result = skmi_execute_bytes(text.bytes, text.length, &fixture_ops,
        &context);
    TEST_CHECK(recovered_as(&context, &result, SKMI_FAIL_MANIFEST,
        SKMI_FAIL_MANIFEST, SKMI_RECOVER_SAFE_HALT) == 0);
    TEST_CHECK(events_match(&context, expected,
        sizeof(expected) / sizeof(expected[0])));
    TEST_CHECK(strstr(result.failure.detail, "trailing newline") != NULL);
    TEST_CHECK(context.load_calls == 0U);
    return 0;
}

static int test_autoload_during_module_init(void) {
    struct fixture_context context;
    struct test_text text;
    struct skmi_result result;

    fixture_init(&context);
    context.request_module_index = 1U;
    result = execute_manifest(&context, NULL, &text);
    TEST_CHECK(recovered_as(&context, &result,
        SKMI_FAIL_AUTOLOAD_ATTEMPT, SKMI_FAIL_AUTOLOAD_ATTEMPT,
        SKMI_RECOVER_RESET) == 0);
    TEST_CHECK(result.failure.module_index == 1U);
    TEST_CHECK(result.modules_loaded == 1U);
    TEST_CHECK(context.request_module_calls == 1U);
    TEST_CHECK(context.load_calls == 2U);
    TEST_CHECK(context.events[context.event_count - 4U] ==
        TEST_EVENT_MODULE_1);
    return 0;
}

struct test_case {
    const char *name;
    int (*run)(void);
};

int main(void) {
    static const struct test_case tests[] = {
        { "manifest_round_trip", test_manifest_round_trip },
        { "sha256_vectors", test_sha256_vectors },
        { "positive_transaction", test_positive_transaction },
        { "multi_root_identity_inventory",
            test_multi_root_identity_inventory },
        { "identity_mismatch", test_identity_mismatch },
        { "kmi_mismatch", test_kmi_mismatch },
        { "wrong_slot_artifact", test_wrong_slot_artifact },
        { "signature_policy_failure", test_signature_policy_failure },
        { "missing_dependency", test_missing_dependency },
        { "missing_dependency_artifact",
            test_missing_dependency_artifact },
        { "module_read_failure", test_module_read_failure },
        { "module_integrity_failures", test_module_integrity_failures },
        { "module_load_failure", test_module_load_failure },
        { "module_signature_class_mismatch",
            test_module_signature_class_mismatch },
        { "module_firmware_mismatch",
            test_module_firmware_mismatch },
        { "postload_attestation_failures",
            test_postload_attestation_failures },
        { "preloaded_wrong_artifact_eexist",
            test_preloaded_wrong_artifact_eexist },
        { "module_argument_bound", test_module_argument_bound },
        { "evidence_write_failure", test_evidence_write_failure },
        { "evidence_preflight_failure", test_evidence_preflight_failure },
        { "overlong_module_option_line",
            test_overlong_module_option_line },
        { "unterminated_module_option_line",
            test_unterminated_module_option_line },
        { "autoload_during_module_init",
            test_autoload_during_module_init }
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
    if (failures != 0U) {
        (void)fprintf(stderr, "%u stock-KMI test(s) failed\n", failures);
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
