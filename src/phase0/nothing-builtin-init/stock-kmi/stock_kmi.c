#include "stock_kmi.h"

#include <errno.h>
#include <limits.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void skmi_failure_clear(struct skmi_failure *failure) {
    if (failure == NULL) {
        return;
    }
    memset(failure, 0, sizeof(*failure));
    failure->code = SKMI_FAIL_NONE;
    failure->primary_code = SKMI_FAIL_NONE;
    failure->module_index = (size_t)-1;
}

static void skmi_failure_set(struct skmi_failure *failure,
        enum skmi_failure_code code, size_t line, size_t module_index,
        int system_errno, const char *format, ...) {
    va_list args;

    if (failure == NULL) {
        return;
    }
    skmi_failure_clear(failure);
    failure->code = code;
    failure->primary_code = code;
    failure->line = line;
    failure->module_index = module_index;
    failure->system_errno = system_errno;
    if (format == NULL) {
        return;
    }
    va_start(args, format);
    (void)vsnprintf(failure->detail, sizeof(failure->detail), format, args);
    va_end(args);
    failure->detail[sizeof(failure->detail) - 1U] = '\0';
}

static int skmi_is_identifier_first(char value) {
    return (value >= 'a' && value <= 'z') ||
        (value >= '0' && value <= '9');
}

static int skmi_is_identifier_rest(char value) {
    return skmi_is_identifier_first(value) || value == '_' || value == '.' ||
        value == '-';
}

static int skmi_identifier_valid(const char *value) {
    size_t i;
    size_t length;

    if (value == NULL || !skmi_is_identifier_first(value[0])) {
        return 0;
    }
    length = strlen(value);
    if (length >= SKMI_MAX_IDENTIFIER_BYTES) {
        return 0;
    }
    for (i = 1U; i < length; i++) {
        if (!skmi_is_identifier_rest(value[i])) {
            return 0;
        }
    }
    return 1;
}

static int skmi_lower_hex_digit(char value) {
    if (value >= '0' && value <= '9') {
        return value - '0';
    }
    if (value >= 'a' && value <= 'f') {
        return value - 'a' + 10;
    }
    return -1;
}

static int skmi_sha256_valid(const char *value) {
    size_t i;

    if (value == NULL || strlen(value) != SKMI_SHA256_HEX_BYTES) {
        return 0;
    }
    for (i = 0U; i < SKMI_SHA256_HEX_BYTES; i++) {
        if (skmi_lower_hex_digit(value[i]) < 0) {
            return 0;
        }
    }
    return 1;
}

static int skmi_decode_hex_text(const char *encoded, char *decoded,
        size_t decoded_size, int require_nonempty) {
    size_t encoded_length;
    size_t decoded_length;
    size_t i;

    if (encoded == NULL || decoded == NULL || decoded_size == 0U) {
        return -1;
    }
    encoded_length = strlen(encoded);
    if ((encoded_length % 2U) != 0U) {
        return -1;
    }
    decoded_length = encoded_length / 2U;
    if ((require_nonempty && decoded_length == 0U) ||
            decoded_length + 1U > decoded_size) {
        return -1;
    }
    for (i = 0U; i < decoded_length; i++) {
        int high = skmi_lower_hex_digit(encoded[i * 2U]);
        int low = skmi_lower_hex_digit(encoded[i * 2U + 1U]);
        unsigned int byte;

        if (high < 0 || low < 0) {
            return -1;
        }
        byte = ((unsigned int)high << 4) | (unsigned int)low;
        if (byte < 0x20U || byte > 0x7eU) {
            return -1;
        }
        decoded[i] = (char)byte;
    }
    decoded[decoded_length] = '\0';
    return 0;
}

static int skmi_path_is_absolute_and_safe(const char *path) {
    const char *segment;
    const char *cursor;

    if (path == NULL || path[0] != '/' || path[1] == '\0') {
        return 0;
    }
    segment = path + 1;
    cursor = segment;
    for (;;) {
        if (*cursor == '/' || *cursor == '\0') {
            size_t length = (size_t)(cursor - segment);

            if (length == 0U ||
                    (length == 1U && segment[0] == '.') ||
                    (length == 2U && segment[0] == '.' &&
                        segment[1] == '.')) {
                return 0;
            }
            if (*cursor == '\0') {
                break;
            }
            segment = cursor + 1;
        }
        cursor++;
    }
    return 1;
}

static int skmi_parse_size_decimal(const char *text, size_t *value_out) {
    size_t value = 0U;
    size_t i;

    if (text == NULL || value_out == NULL || text[0] == '\0' ||
            (text[0] == '0' && text[1] != '\0')) {
        return -1;
    }
    for (i = 0U; text[i] != '\0'; i++) {
        unsigned int digit;

        if (text[i] < '0' || text[i] > '9') {
            return -1;
        }
        digit = (unsigned int)(text[i] - '0');
        if (value > (((size_t)-1) - (size_t)digit) / 10U) {
            return -1;
        }
        value = value * 10U + (size_t)digit;
    }
    *value_out = value;
    return 0;
}

static int skmi_parse_ulong_decimal(const char *text,
        unsigned long *value_out) {
    unsigned long value = 0UL;
    size_t i;

    if (text == NULL || value_out == NULL || text[0] == '\0' ||
            (text[0] == '0' && text[1] != '\0')) {
        return -1;
    }
    for (i = 0U; text[i] != '\0'; i++) {
        unsigned long digit;

        if (text[i] < '0' || text[i] > '9') {
            return -1;
        }
        digit = (unsigned long)(text[i] - '0');
        if (value > (ULONG_MAX - digit) / 10UL) {
            return -1;
        }
        value = value * 10UL + digit;
    }
    *value_out = value;
    return 0;
}

static size_t skmi_split_fields(char *line, char **fields,
        size_t field_capacity) {
    size_t count = 0U;
    char *cursor;

    if (line == NULL || fields == NULL || field_capacity == 0U) {
        return 0U;
    }
    fields[count++] = line;
    for (cursor = line; *cursor != '\0'; cursor++) {
        if (*cursor == '\t') {
            *cursor = '\0';
            if (count >= field_capacity) {
                return field_capacity + 1U;
            }
            fields[count++] = cursor + 1;
        }
    }
    return count;
}

static int skmi_module_position(const struct skmi_manifest *manifest,
        const char *name, size_t *position_out) {
    size_t i;

    for (i = 0U; i < manifest->module_count; i++) {
        if (strcmp(manifest->modules[i].kernel_name, name) == 0) {
            if (position_out != NULL) {
                *position_out = i;
            }
            return 0;
        }
    }
    return -1;
}

static int skmi_parse_dependencies(char *field,
        const struct skmi_manifest *manifest, struct skmi_module *module) {
    char *cursor;

    if (strcmp(field, "-") == 0) {
        module->dependency_count = 0U;
        return 0;
    }
    cursor = field;
    while (cursor != NULL) {
        char *comma = strchr(cursor, ',');
        size_t i;

        if (comma != NULL) {
            *comma = '\0';
        }
        if (!skmi_identifier_valid(cursor) ||
                module->dependency_count >= SKMI_MAX_DEPENDENCIES ||
                skmi_module_position(manifest, cursor, NULL) != 0) {
            return -1;
        }
        if (module->dependency_count > 0U &&
                strcmp(module->dependencies[module->dependency_count - 1U],
                    cursor) >= 0) {
            return -1;
        }
        for (i = 0U; i < module->dependency_count; i++) {
            if (strcmp(module->dependencies[i], cursor) == 0) {
                return -1;
            }
        }
        (void)snprintf(module->dependencies[module->dependency_count],
            sizeof(module->dependencies[module->dependency_count]), "%s",
            cursor);
        module->dependency_count++;
        cursor = comma == NULL ? NULL : comma + 1;
        if (cursor != NULL && cursor[0] == '\0') {
            return -1;
        }
    }
    return 0;
}

static int skmi_required_identities_present(
        const struct skmi_manifest *manifest) {
    static const char *const required[] = {
        "abi_sha256",
        "boot_chain_sha256",
        "bootconfig_sha256",
        "bootloader_version",
        "cmdline_sha256",
        "compiler",
        "compiler_sha256",
        "device_tree_sha256",
        "kernel_config_sha256",
        "kernel_release",
        "kernel_source_sha256",
        "kmi_sha256",
        "module_signing_cert_sha256",
        "slot",
        "stock_build",
        "vbmeta_device_state",
        "vbmeta_sha256",
        "verified_boot_state"
    };
    size_t i;

    for (i = 0U; i < sizeof(required) / sizeof(required[0]); i++) {
        if (skmi_identity_value(manifest, required[i]) == NULL) {
            return 0;
        }
    }
    return 1;
}

const char *skmi_identity_value(const struct skmi_manifest *manifest,
        const char *key) {
    size_t i;

    if (manifest == NULL || key == NULL) {
        return NULL;
    }
    for (i = 0U; i < manifest->identity_count; i++) {
        if (strcmp(manifest->identities[i].key, key) == 0) {
            return manifest->identities[i].value;
        }
    }
    return NULL;
}

static int skmi_parse_identity(struct skmi_manifest *manifest, char **fields,
        size_t field_count, size_t line, struct skmi_failure *failure) {
    struct skmi_identity *identity;

    if (field_count != 3U ||
            manifest->identity_count >= SKMI_MAX_IDENTITIES ||
            !skmi_identifier_valid(fields[1])) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
            EINVAL, "invalid identity record");
        return -1;
    }
    if (manifest->identity_count > 0U &&
            strcmp(manifest->identities[manifest->identity_count - 1U].key,
                fields[1]) >= 0) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
            EINVAL, "identity keys are not strictly sorted");
        return -1;
    }
    identity = &manifest->identities[manifest->identity_count];
    if (skmi_decode_hex_text(fields[2], identity->value,
            sizeof(identity->value), 1) != 0) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
            EINVAL, "identity value is not canonical lowercase text hex");
        return -1;
    }
    (void)snprintf(identity->key, sizeof(identity->key), "%s", fields[1]);
    manifest->identity_count++;
    return 0;
}

static int skmi_parse_policy(struct skmi_manifest *manifest, char **fields,
        size_t field_count, size_t line, struct skmi_failure *failure) {
    if (field_count != 4U ||
            strcmp(fields[1], "module_sig_protect=1") != 0 ||
            strcmp(fields[2], "firmware_fallback_disabled=1") != 0 ||
            skmi_parse_ulong_decimal(fields[3],
                &manifest->policy.expected_taint) != 0) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
            EINVAL, "invalid fail-closed policy record");
        return -1;
    }
    manifest->policy.module_sig_protect = 1;
    manifest->policy.firmware_fallback_disabled = 1;
    return 0;
}

static int skmi_parse_sink(struct skmi_manifest *manifest, char **fields,
        size_t field_count, size_t line, size_t sink_count,
        struct skmi_failure *failure) {
    struct skmi_sink *sink;
    size_t parsed_index;

    if (field_count != 6U || sink_count >= SKMI_EVIDENCE_SINKS ||
            skmi_parse_size_decimal(fields[1], &parsed_index) != 0 ||
            parsed_index != sink_count ||
            !skmi_identifier_valid(fields[2])) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
            EINVAL, "invalid or out-of-order evidence sink");
        return -1;
    }
    sink = &manifest->sinks[sink_count];
    sink->index = (unsigned int)parsed_index;
    (void)snprintf(sink->kind, sizeof(sink->kind), "%s", fields[2]);
    if (skmi_decode_hex_text(fields[3], sink->path, sizeof(sink->path), 1) !=
            0 || !skmi_path_is_absolute_and_safe(sink->path) ||
            skmi_decode_hex_text(fields[4], sink->independence_id,
                sizeof(sink->independence_id), 1) != 0) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
            EINVAL, "sink path or independence id is invalid");
        return -1;
    }
    if (strcmp(fields[5], "pending") == 0) {
        if (manifest->mode == SKMI_MODE_CREDITABLE) {
            skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
                EPERM, "creditable manifests require a proven sink");
            return -1;
        }
        sink->proof_pending = 1;
        (void)snprintf(sink->proof, sizeof(sink->proof), "%s", fields[5]);
    } else if (skmi_sha256_valid(fields[5])) {
        sink->proof_pending = 0;
        (void)snprintf(sink->proof, sizeof(sink->proof), "%s", fields[5]);
    } else {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
            EINVAL, "sink proof must be pending or lowercase sha256");
        return -1;
    }
    if (sink_count == 1U &&
            (strcmp(manifest->sinks[0].path, sink->path) == 0 ||
             strcmp(manifest->sinks[0].independence_id,
                sink->independence_id) == 0)) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
            EINVAL, "evidence sinks are not independent");
        return -1;
    }
    return 0;
}

static int skmi_parse_module(struct skmi_manifest *manifest, char **fields,
        size_t field_count, size_t line, struct skmi_failure *failure) {
    struct skmi_module *module;
    size_t parsed_index;
    size_t i;

    if (field_count != 10U ||
            manifest->module_count >= SKMI_MAX_MODULES ||
            skmi_parse_size_decimal(fields[1], &parsed_index) != 0 ||
            parsed_index != manifest->module_count ||
            !skmi_identifier_valid(fields[2]) ||
            !skmi_sha256_valid(fields[4]) ||
            !skmi_identifier_valid(fields[7]) ||
            !skmi_identifier_valid(fields[8]) ||
            (strcmp(fields[9], "sig_ok=0") != 0 &&
                strcmp(fields[9], "sig_ok=1") != 0)) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line,
            manifest->module_count, EINVAL,
            "invalid or out-of-order module record");
        return -1;
    }
    module = &manifest->modules[manifest->module_count];
    module->index = parsed_index;
    (void)snprintf(module->kernel_name, sizeof(module->kernel_name), "%s",
        fields[2]);
    if (skmi_decode_hex_text(fields[3], module->path, sizeof(module->path), 1)
            != 0 || !skmi_path_is_absolute_and_safe(module->path) ||
            skmi_decode_hex_text(fields[5], module->arguments,
                sizeof(module->arguments), 0) != 0) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line,
            manifest->module_count, EINVAL,
            "module path or exact argument string is invalid");
        return -1;
    }
    (void)snprintf(module->sha256, sizeof(module->sha256), "%s", fields[4]);
    (void)snprintf(module->source_root_id, sizeof(module->source_root_id),
        "%s", fields[7]);
    (void)snprintf(module->artifact_id, sizeof(module->artifact_id), "%s",
        fields[8]);
    module->expected_sig_ok = strcmp(fields[9], "sig_ok=1") == 0;
    for (i = 0U; i < manifest->module_count; i++) {
        if (strcmp(manifest->modules[i].kernel_name,
                    module->kernel_name) == 0 ||
                strcmp(manifest->modules[i].path, module->path) == 0 ||
                strcmp(manifest->modules[i].artifact_id,
                    module->artifact_id) == 0) {
            skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line,
                manifest->module_count, EEXIST,
                "duplicate module name, path, or artifact id");
            return -1;
        }
    }
    if (skmi_parse_dependencies(fields[6], manifest, module) != 0) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line,
            manifest->module_count, ENOENT,
            "module dependency is missing, duplicate, or not dependency-first");
        return -1;
    }
    manifest->module_count++;
    return 0;
}

static int skmi_parameter_order(const struct skmi_parameter *left,
        const char *module, const char *name) {
    int result = strcmp(left->module, module);

    if (result != 0) {
        return result;
    }
    return strcmp(left->name, name);
}

static int skmi_parse_parameter(struct skmi_manifest *manifest, char **fields,
        size_t field_count, size_t line, struct skmi_failure *failure) {
    struct skmi_parameter *parameter;

    if (field_count != 4U ||
            manifest->parameter_count >= SKMI_MAX_PARAMETERS ||
            !skmi_identifier_valid(fields[1]) ||
            !skmi_identifier_valid(fields[2]) ||
            skmi_module_position(manifest, fields[1], NULL) != 0) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
            EINVAL, "invalid parameter record or unknown module");
        return -1;
    }
    if (manifest->parameter_count > 0U &&
            skmi_parameter_order(
                &manifest->parameters[manifest->parameter_count - 1U],
                fields[1], fields[2]) >= 0) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
            EINVAL, "parameter records are not strictly sorted");
        return -1;
    }
    parameter = &manifest->parameters[manifest->parameter_count];
    if (skmi_decode_hex_text(fields[3], parameter->expected,
            sizeof(parameter->expected), 0) != 0) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
            EINVAL, "parameter value is not canonical lowercase text hex");
        return -1;
    }
    (void)snprintf(parameter->module, sizeof(parameter->module), "%s",
        fields[1]);
    (void)snprintf(parameter->name, sizeof(parameter->name), "%s",
        fields[2]);
    manifest->parameter_count++;
    return 0;
}

static int skmi_parse_firmware(struct skmi_manifest *manifest, char **fields,
        size_t field_count, size_t line, struct skmi_failure *failure) {
    struct skmi_firmware *firmware;

    if (field_count != 5U ||
            manifest->firmware_count >= SKMI_MAX_FIRMWARE ||
            !skmi_sha256_valid(fields[2]) ||
            !skmi_identifier_valid(fields[3]) ||
            (strcmp(fields[4], "synchronous") != 0 &&
                strcmp(fields[4], "late") != 0 &&
                strcmp(fields[4], "asynchronous") != 0) ||
            skmi_module_position(manifest, fields[3], NULL) != 0) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
            EINVAL, "invalid firmware record or requester");
        return -1;
    }
    firmware = &manifest->firmware[manifest->firmware_count];
    if (skmi_decode_hex_text(fields[1], firmware->path,
            sizeof(firmware->path), 1) != 0 ||
            !skmi_path_is_absolute_and_safe(firmware->path)) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
            EINVAL, "firmware path is invalid");
        return -1;
    }
    if (manifest->firmware_count > 0U &&
            strcmp(manifest->firmware[manifest->firmware_count - 1U].path,
                firmware->path) >= 0) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
            EINVAL, "firmware records are not strictly sorted");
        return -1;
    }
    (void)snprintf(firmware->sha256, sizeof(firmware->sha256), "%s",
        fields[2]);
    (void)snprintf(firmware->requester_module,
        sizeof(firmware->requester_module), "%s", fields[3]);
    (void)snprintf(firmware->request_timing,
        sizeof(firmware->request_timing), "%s", fields[4]);
    manifest->firmware_count++;
    return 0;
}

static int skmi_parse_end(const struct skmi_manifest *manifest, char **fields,
        size_t field_count, size_t line, struct skmi_failure *failure) {
    size_t module_count;
    size_t parameter_count;
    size_t firmware_count;

    if (field_count != 4U ||
            skmi_parse_size_decimal(fields[1], &module_count) != 0 ||
            skmi_parse_size_decimal(fields[2], &parameter_count) != 0 ||
            skmi_parse_size_decimal(fields[3], &firmware_count) != 0 ||
            module_count != manifest->module_count ||
            parameter_count != manifest->parameter_count ||
            firmware_count != manifest->firmware_count) {
        skmi_failure_set(failure, SKMI_FAIL_MANIFEST, line, (size_t)-1,
            EINVAL, "manifest end counts do not match parsed records");
        return -1;
    }
    return 0;
}

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — Parse the entire canonical
 * manifest before allowing the transaction backend to insert any kernel code.
 */
int skmi_manifest_parse(const char *bytes, size_t length,
        struct skmi_manifest **manifest_out,
        struct skmi_failure *failure_out) {
    struct skmi_manifest *manifest = NULL;
    char *work = NULL;
    size_t offset = 0U;
    size_t line_number = 0U;
    size_t sink_count = 0U;
    int seen_header = 0;
    int seen_mode = 0;
    int seen_policy = 0;
    int seen_parameter = 0;
    int seen_firmware = 0;
    int seen_end = 0;
    int result = -1;

    skmi_failure_clear(failure_out);
    if (manifest_out != NULL) {
        *manifest_out = NULL;
    }
    if (bytes == NULL || manifest_out == NULL || length == 0U ||
            length > SKMI_MAX_MANIFEST_BYTES) {
        skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST, 0U, (size_t)-1,
            EINVAL, "manifest is absent or exceeds %u bytes",
            (unsigned int)SKMI_MAX_MANIFEST_BYTES);
        return -1;
    }
    if (bytes[length - 1U] != '\n') {
        skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST, 0U, (size_t)-1,
            EINVAL, "manifest is not terminated by a trailing newline");
        return -1;
    }
    for (offset = 0U; offset < length; offset++) {
        unsigned char value = (unsigned char)bytes[offset];

        if (value == '\0' || value == '\r' ||
                (value < 0x20U && value != '\n' && value != '\t') ||
                value > 0x7eU) {
            skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST, 0U,
                (size_t)-1, EINVAL,
                "manifest contains a forbidden byte at offset %lu",
                (unsigned long)offset);
            return -1;
        }
    }

    manifest = (struct skmi_manifest *)calloc(1U, sizeof(*manifest));
    work = (char *)malloc(length + 1U);
    if (manifest == NULL || work == NULL) {
        skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST, 0U, (size_t)-1,
            ENOMEM, "manifest allocation failed");
        goto out;
    }
    memcpy(work, bytes, length);
    work[length] = '\0';

    offset = 0U;
    while (offset < length) {
        char *line = work + offset;
        char *newline = strchr(line, '\n');
        char *fields[16];
        size_t line_length;
        size_t field_count;

        if (newline == NULL) {
            skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST, line_number + 1U,
                (size_t)-1, EINVAL, "unterminated manifest line");
            goto out;
        }
        line_length = (size_t)(newline - line);
        line_number++;
        if (line_length == 0U || line_length > SKMI_MAX_LINE_BYTES) {
            skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST, line_number,
                (size_t)-1, E2BIG,
                "manifest line length is zero or exceeds %u bytes",
                (unsigned int)SKMI_MAX_LINE_BYTES);
            goto out;
        }
        *newline = '\0';
        offset += line_length + 1U;

        if (seen_end) {
            skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST, line_number,
                (size_t)-1, EINVAL, "record follows canonical end record");
            goto out;
        }
        if (!seen_header) {
            if (strcmp(line, "stock-kmi-manifest-v1") != 0) {
                skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST, line_number,
                    (size_t)-1, EINVAL, "invalid manifest header");
                goto out;
            }
            seen_header = 1;
            continue;
        }

        field_count = skmi_split_fields(line, fields,
            sizeof(fields) / sizeof(fields[0]));
        if (field_count == 0U ||
                field_count > sizeof(fields) / sizeof(fields[0])) {
            skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST, line_number,
                (size_t)-1, E2BIG, "too many manifest fields");
            goto out;
        }
        if (!seen_mode) {
            if (field_count != 2U || strcmp(fields[0], "mode") != 0) {
                skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST, line_number,
                    (size_t)-1, EINVAL, "mode must follow the header");
                goto out;
            }
            if (strcmp(fields[1], "qualification") == 0) {
                manifest->mode = SKMI_MODE_QUALIFICATION;
            } else if (strcmp(fields[1], "creditable") == 0) {
                manifest->mode = SKMI_MODE_CREDITABLE;
            } else {
                skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST, line_number,
                    (size_t)-1, EINVAL, "invalid manifest mode");
                goto out;
            }
            seen_mode = 1;
            continue;
        }

        if (!seen_policy) {
            if (strcmp(fields[0], "identity") == 0) {
                if (skmi_parse_identity(manifest, fields, field_count,
                        line_number, failure_out) != 0) {
                    goto out;
                }
                continue;
            }
            if (strcmp(fields[0], "policy") != 0 ||
                    manifest->identity_count == 0U ||
                    skmi_parse_policy(manifest, fields, field_count,
                        line_number, failure_out) != 0) {
                if (failure_out->code == SKMI_FAIL_NONE) {
                    skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST,
                        line_number, (size_t)-1, EINVAL,
                        "policy must follow one or more identities");
                }
                goto out;
            }
            seen_policy = 1;
            continue;
        }

        if (sink_count < SKMI_EVIDENCE_SINKS) {
            if (strcmp(fields[0], "sink") != 0 ||
                    skmi_parse_sink(manifest, fields, field_count, line_number,
                        sink_count, failure_out) != 0) {
                if (failure_out->code == SKMI_FAIL_NONE) {
                    skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST,
                        line_number, (size_t)-1, EINVAL,
                        "two canonical sinks must follow policy");
                }
                goto out;
            }
            sink_count++;
            continue;
        }

        if (strcmp(fields[0], "module") == 0) {
            if (seen_parameter || seen_firmware ||
                    skmi_parse_module(manifest, fields, field_count,
                        line_number, failure_out) != 0) {
                if (failure_out->code == SKMI_FAIL_NONE) {
                    skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST,
                        line_number, manifest->module_count, EINVAL,
                        "module appears outside the module section");
                }
                goto out;
            }
            continue;
        }
        if (strcmp(fields[0], "parameter") == 0) {
            seen_parameter = 1;
            if (seen_firmware ||
                    skmi_parse_parameter(manifest, fields, field_count,
                        line_number, failure_out) != 0) {
                if (failure_out->code == SKMI_FAIL_NONE) {
                    skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST,
                        line_number, (size_t)-1, EINVAL,
                        "parameter appears after firmware");
                }
                goto out;
            }
            continue;
        }
        if (strcmp(fields[0], "firmware") == 0) {
            seen_firmware = 1;
            if (skmi_parse_firmware(manifest, fields, field_count, line_number,
                    failure_out) != 0) {
                goto out;
            }
            continue;
        }
        if (strcmp(fields[0], "end") == 0) {
            if (manifest->module_count == 0U ||
                    skmi_parse_end(manifest, fields, field_count, line_number,
                        failure_out) != 0) {
                if (failure_out->code == SKMI_FAIL_NONE) {
                    skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST,
                        line_number, (size_t)-1, EINVAL,
                        "manifest must contain at least one module");
                }
                goto out;
            }
            seen_end = 1;
            continue;
        }
        skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST, line_number,
            (size_t)-1, EINVAL, "unknown or out-of-order record");
        goto out;
    }

    if (!seen_header || !seen_mode || !seen_policy ||
            sink_count != SKMI_EVIDENCE_SINKS || !seen_end ||
            !skmi_required_identities_present(manifest)) {
        skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST, line_number,
            (size_t)-1, EINVAL,
            "manifest is incomplete or lacks required identity keys");
        goto out;
    }

    /*
     * Every alternate representation was rejected above: section order,
     * sorting, decimal spelling, lowercase hex, indices, and counts are unique.
     * The accepted input is therefore the canonical byte representation.
     */
    manifest->canonical_text = (char *)malloc(length + 1U);
    if (manifest->canonical_text == NULL) {
        skmi_failure_set(failure_out, SKMI_FAIL_MANIFEST, 0U, (size_t)-1,
            ENOMEM, "canonical manifest allocation failed");
        goto out;
    }
    memcpy(manifest->canonical_text, bytes, length);
    manifest->canonical_text[length] = '\0';
    manifest->canonical_length = length;
    *manifest_out = manifest;
    manifest = NULL;
    result = 0;

out:
    free(work);
    skmi_manifest_free(manifest);
    return result;
}

void skmi_manifest_free(struct skmi_manifest *manifest) {
    if (manifest == NULL) {
        return;
    }
    free(manifest->canonical_text);
    manifest->canonical_text = NULL;
    free(manifest);
}

const char *skmi_failure_code_name(enum skmi_failure_code code) {
    switch (code) {
        case SKMI_FAIL_NONE: return "none";
        case SKMI_FAIL_API: return "api";
        case SKMI_FAIL_MANIFEST: return "manifest";
        case SKMI_FAIL_EVIDENCE_PREFLIGHT: return "evidence_preflight";
        case SKMI_FAIL_IDENTITY: return "identity";
        case SKMI_FAIL_KMI: return "kmi";
        case SKMI_FAIL_SLOT: return "slot";
        case SKMI_FAIL_SIGNATURE_POLICY: return "signature_policy";
        case SKMI_FAIL_CLOSURE_PREFLIGHT: return "closure_preflight";
        case SKMI_FAIL_MODPROBE_WRITE: return "modprobe_write";
        case SKMI_FAIL_MODPROBE_READBACK: return "modprobe_readback";
        case SKMI_FAIL_MODULE_READ: return "module_read";
        case SKMI_FAIL_MODULE_HASH: return "module_hash";
        case SKMI_FAIL_MODULE_SEAL: return "module_seal";
        case SKMI_FAIL_MODULE_LOAD: return "module_load";
        case SKMI_FAIL_MODULE_EEXIST: return "module_eexist";
        case SKMI_FAIL_AUTOLOAD_ATTEMPT: return "autoload_attempt";
        case SKMI_FAIL_PARAMETER_ATTESTATION: return "parameter_attestation";
        case SKMI_FAIL_FIRMWARE_ATTESTATION: return "firmware_attestation";
        case SKMI_FAIL_MODULES_DISABLED_WRITE: return "modules_disabled_write";
        case SKMI_FAIL_MODULES_DISABLED_READBACK:
            return "modules_disabled_readback";
        case SKMI_FAIL_UNION_ATTESTATION: return "union_attestation";
        case SKMI_FAIL_TAINT_ATTESTATION: return "taint_attestation";
        case SKMI_FAIL_EVIDENCE_WRITE: return "evidence_write";
    }
    return "unknown";
}

static int skmi_ops_complete(const struct skmi_ops *ops) {
    return ops != NULL &&
        ops->preflight_sink != NULL &&
        ops->attest_identity != NULL &&
        ops->attest_kmi != NULL &&
        ops->attest_slot != NULL &&
        ops->attest_signature_policy != NULL &&
        ops->preflight_closure != NULL &&
        ops->set_modprobe_empty != NULL &&
        ops->readback_modprobe_empty != NULL &&
        ops->load_module_once != NULL &&
        ops->attest_parameters != NULL &&
        ops->attest_firmware != NULL &&
        ops->set_modules_disabled != NULL &&
        ops->readback_modules_disabled != NULL &&
        ops->attest_union != NULL &&
        ops->attest_taint != NULL &&
        ops->write_failure_evidence != NULL &&
        ops->recover != NULL;
}

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — Both independent evidence
 * writes are attempted before the single reset-or-safe-halt recovery decision.
 */
static void skmi_recover_failure(struct skmi_result *result,
        const struct skmi_manifest *manifest, const struct skmi_ops *ops,
        void *context, int sinks_preflighted) {
    struct skmi_failure primary;
    unsigned int i;

    primary = result->failure;
    result->evidence_write_failures = 0U;
    for (i = 0U; i < SKMI_EVIDENCE_SINKS; i++) {
        const struct skmi_sink *sink = manifest == NULL ? NULL :
            &manifest->sinks[i];

        if (ops == NULL || ops->write_failure_evidence == NULL ||
                ops->write_failure_evidence(context, i, sink, &primary) != 0) {
            result->evidence_write_failures++;
        }
    }
    if (!sinks_preflighted || result->evidence_write_failures != 0U) {
        result->recovery_action = SKMI_RECOVER_SAFE_HALT;
    } else {
        result->recovery_action = SKMI_RECOVER_RESET;
    }
    if (result->evidence_write_failures != 0U) {
        result->failure.primary_code = primary.primary_code;
        result->failure.code = SKMI_FAIL_EVIDENCE_WRITE;
        result->failure.system_errno = EIO;
        (void)snprintf(result->failure.detail,
            sizeof(result->failure.detail),
            "%u of %u independent evidence writes failed after %s",
            result->evidence_write_failures,
            (unsigned int)SKMI_EVIDENCE_SINKS,
            skmi_failure_code_name(primary.code));
    }
    if (ops != NULL && ops->recover != NULL) {
        ops->recover(context, result->recovery_action, &result->failure);
    }
}

static void skmi_runtime_failure(struct skmi_result *result,
        enum skmi_failure_code code, size_t module_index, int system_errno,
        const char *detail) {
    skmi_failure_set(&result->failure, code, 0U, module_index, system_errno,
        "%s", detail);
}

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — This ordered state machine
 * is the sole admission path: seal autoload, insert each artifact once, lock
 * module loading irreversibly, then attest the exact union at credit boundary.
 */
struct skmi_result skmi_execute_bytes(const char *bytes, size_t length,
        const struct skmi_ops *ops, void *context) {
    struct skmi_result result;
    struct skmi_manifest *manifest = NULL;
    struct skmi_failure parse_failure;
    unsigned int sink_failures = 0U;
    size_t i;

    memset(&result, 0, sizeof(result));
    skmi_failure_clear(&result.failure);
    result.recovery_action = SKMI_RECOVER_NONE;

    if (!skmi_ops_complete(ops)) {
        skmi_failure_set(&result.failure, SKMI_FAIL_API, 0U, (size_t)-1,
            EINVAL, "transaction operations table is incomplete");
        skmi_recover_failure(&result, NULL, ops, context, 0);
        return result;
    }

    if (skmi_manifest_parse(bytes, length, &manifest, &parse_failure) != 0) {
        result.failure = parse_failure;
        skmi_recover_failure(&result, NULL, ops, context, 0);
        return result;
    }

    for (i = 0U; i < SKMI_EVIDENCE_SINKS; i++) {
        if (ops->preflight_sink(context, (unsigned int)i,
                &manifest->sinks[i]) != 0) {
            sink_failures++;
        }
    }
    if (sink_failures != 0U) {
        skmi_runtime_failure(&result, SKMI_FAIL_EVIDENCE_PREFLIGHT,
            (size_t)-1, EIO, "one or more evidence sinks failed preflight");
        skmi_recover_failure(&result, manifest, ops, context, 0);
        skmi_manifest_free(manifest);
        return result;
    }
    if (ops->attest_identity(context, manifest) != 0) {
        skmi_runtime_failure(&result, SKMI_FAIL_IDENTITY, (size_t)-1,
            EPERM, "stock-build or kernel identity mismatch");
        goto fail;
    }
    if (ops->attest_kmi(context, manifest) != 0) {
        skmi_runtime_failure(&result, SKMI_FAIL_KMI, (size_t)-1, EPERM,
            "KMI identity mismatch");
        goto fail;
    }
    if (ops->attest_slot(context, manifest) != 0) {
        skmi_runtime_failure(&result, SKMI_FAIL_SLOT, (size_t)-1, EPERM,
            "boot slot or boot-chain artifact mismatch");
        goto fail;
    }
    if (ops->attest_signature_policy(context, &manifest->policy) != 0) {
        skmi_runtime_failure(&result, SKMI_FAIL_SIGNATURE_POLICY,
            (size_t)-1, EPERM, "module signature policy mismatch");
        goto fail;
    }
    if (ops->preflight_closure(context, manifest) != 0) {
        skmi_runtime_failure(&result, SKMI_FAIL_CLOSURE_PREFLIGHT,
            (size_t)-1, ENOENT,
            "dependency closure or artifact preflight failed");
        goto fail;
    }
    if (ops->set_modprobe_empty(context) != 0) {
        skmi_runtime_failure(&result, SKMI_FAIL_MODPROBE_WRITE,
            (size_t)-1, EIO, "failed to empty kernel.modprobe");
        goto fail;
    }
    if (ops->readback_modprobe_empty(context) != 0) {
        skmi_runtime_failure(&result, SKMI_FAIL_MODPROBE_READBACK,
            (size_t)-1, EIO, "kernel.modprobe readback was not empty");
        goto fail;
    }

    for (i = 0U; i < manifest->module_count; i++) {
        struct skmi_module_observation observation;
        int callback_result;

        memset(&observation, 0, sizeof(observation));
        observation.outcome = SKMI_MODULE_LOAD_FAILED;
        callback_result = ops->load_module_once(context,
            &manifest->modules[i], &observation);
        if (callback_result != 0) {
            skmi_runtime_failure(&result, SKMI_FAIL_MODULE_LOAD, i,
                observation.system_errno,
                "module backend failed without a valid observation");
            goto fail;
        }
        if (observation.autoload_attempts != 0U) {
            skmi_runtime_failure(&result, SKMI_FAIL_AUTOLOAD_ATTEMPT, i,
                observation.system_errno,
                "request_module/autoload was attempted during module init");
            goto fail;
        }
        switch (observation.outcome) {
            case SKMI_MODULE_LOADED:
                result.modules_loaded++;
                break;
            case SKMI_MODULE_READ_FAILED:
                skmi_runtime_failure(&result, SKMI_FAIL_MODULE_READ, i,
                    observation.system_errno,
                    "module artifact read failed");
                goto fail;
            case SKMI_MODULE_HASH_MISMATCH:
                skmi_runtime_failure(&result, SKMI_FAIL_MODULE_HASH, i,
                    observation.system_errno,
                    "same-fd module digest mismatch");
                goto fail;
            case SKMI_MODULE_SEAL_FAILED:
                skmi_runtime_failure(&result, SKMI_FAIL_MODULE_SEAL, i,
                    observation.system_errno,
                    "module memfd seal or seal readback failed");
                goto fail;
            case SKMI_MODULE_LOAD_FAILED:
                skmi_runtime_failure(&result, SKMI_FAIL_MODULE_LOAD, i,
                    observation.system_errno, "finit_module failed");
                goto fail;
            case SKMI_MODULE_EEXIST:
                skmi_runtime_failure(&result, SKMI_FAIL_MODULE_EEXIST, i,
                    EEXIST,
                    "EEXIST cannot identify the reviewed module artifact");
                goto fail;
            case SKMI_MODULE_SIGNATURE_MISMATCH:
                skmi_runtime_failure(&result, SKMI_FAIL_SIGNATURE_POLICY, i,
                    observation.system_errno,
                    "loaded module sig_ok class differs from manifest");
                goto fail;
            case SKMI_MODULE_FIRMWARE_MISMATCH:
                skmi_runtime_failure(&result,
                    SKMI_FAIL_FIRMWARE_ATTESTATION, i,
                    observation.system_errno,
                    "synchronous firmware request differs from manifest");
                goto fail;
        }
    }

    if (ops->attest_parameters(context, manifest) != 0) {
        skmi_runtime_failure(&result, SKMI_FAIL_PARAMETER_ATTESTATION,
            (size_t)-1, EIO,
            "effective module parameter attestation failed");
        goto fail;
    }
    if (ops->attest_firmware(context, manifest) != 0) {
        skmi_runtime_failure(&result, SKMI_FAIL_FIRMWARE_ATTESTATION,
            (size_t)-1, EIO,
            "firmware artifact/request attestation failed");
        goto fail;
    }
    if (ops->set_modules_disabled(context) != 0) {
        skmi_runtime_failure(&result, SKMI_FAIL_MODULES_DISABLED_WRITE,
            (size_t)-1, EIO, "failed to set kernel.modules_disabled=1");
        goto fail;
    }
    if (ops->readback_modules_disabled(context) != 0) {
        skmi_runtime_failure(&result, SKMI_FAIL_MODULES_DISABLED_READBACK,
            (size_t)-1, EIO,
            "kernel.modules_disabled readback was not one");
        goto fail;
    }
    if (ops->attest_union(context, manifest) != 0) {
        skmi_runtime_failure(&result, SKMI_FAIL_UNION_ATTESTATION,
            (size_t)-1, EIO,
            "loaded module set differs from exact reviewed union");
        goto fail;
    }
    if (ops->attest_taint(context, manifest->policy.expected_taint) != 0) {
        skmi_runtime_failure(&result, SKMI_FAIL_TAINT_ATTESTATION,
            (size_t)-1, EIO, "kernel taint state mismatch or record failure");
        goto fail;
    }

    result.success = 1;
    skmi_manifest_free(manifest);
    return result;

fail:
    skmi_recover_failure(&result, manifest, ops, context, 1);
    skmi_manifest_free(manifest);
    return result;
}
