#ifndef EXPOSE_STOCK_KMI_H
#define EXPOSE_STOCK_KMI_H

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define SKMI_MAX_MANIFEST_BYTES (256U * 1024U)
#define SKMI_MAX_LINE_BYTES 1024U
#define SKMI_MAX_IDENTITIES 128U
#define SKMI_MAX_MODULES 256U
#define SKMI_MAX_PARAMETERS 512U
#define SKMI_MAX_FIRMWARE 256U
#define SKMI_MAX_DEPENDENCIES 32U
#define SKMI_MAX_IDENTIFIER_BYTES 64U
#define SKMI_MAX_IDENTITY_VALUE_BYTES 256U
#define SKMI_MAX_PATH_BYTES 256U
#define SKMI_MAX_ARGUMENT_BYTES 256U
#define SKMI_MAX_PARAMETER_VALUE_BYTES 256U
#define SKMI_SHA256_HEX_BYTES 64U
#define SKMI_EVIDENCE_SINKS 2U

enum skmi_mode {
    SKMI_MODE_QUALIFICATION = 0,
    SKMI_MODE_CREDITABLE = 1
};

enum skmi_failure_code {
    SKMI_FAIL_NONE = 0,
    SKMI_FAIL_API,
    SKMI_FAIL_MANIFEST,
    SKMI_FAIL_EVIDENCE_PREFLIGHT,
    SKMI_FAIL_IDENTITY,
    SKMI_FAIL_KMI,
    SKMI_FAIL_SLOT,
    SKMI_FAIL_SIGNATURE_POLICY,
    SKMI_FAIL_CLOSURE_PREFLIGHT,
    SKMI_FAIL_MODPROBE_WRITE,
    SKMI_FAIL_MODPROBE_READBACK,
    SKMI_FAIL_MODULE_READ,
    SKMI_FAIL_MODULE_HASH,
    SKMI_FAIL_MODULE_SEAL,
    SKMI_FAIL_MODULE_LOAD,
    SKMI_FAIL_MODULE_EEXIST,
    SKMI_FAIL_AUTOLOAD_ATTEMPT,
    SKMI_FAIL_PARAMETER_ATTESTATION,
    SKMI_FAIL_FIRMWARE_ATTESTATION,
    SKMI_FAIL_MODULES_DISABLED_WRITE,
    SKMI_FAIL_MODULES_DISABLED_READBACK,
    SKMI_FAIL_UNION_ATTESTATION,
    SKMI_FAIL_TAINT_ATTESTATION,
    SKMI_FAIL_EVIDENCE_WRITE
};

enum skmi_module_outcome {
    SKMI_MODULE_LOADED = 0,
    SKMI_MODULE_READ_FAILED,
    SKMI_MODULE_HASH_MISMATCH,
    SKMI_MODULE_SEAL_FAILED,
    SKMI_MODULE_LOAD_FAILED,
    SKMI_MODULE_EEXIST,
    SKMI_MODULE_SIGNATURE_MISMATCH,
    SKMI_MODULE_FIRMWARE_MISMATCH
};

enum skmi_recovery_action {
    SKMI_RECOVER_NONE = 0,
    SKMI_RECOVER_RESET,
    SKMI_RECOVER_SAFE_HALT
};

struct skmi_failure {
    enum skmi_failure_code code;
    enum skmi_failure_code primary_code;
    size_t line;
    size_t module_index;
    int system_errno;
    char detail[160];
};

struct skmi_identity {
    char key[SKMI_MAX_IDENTIFIER_BYTES];
    char value[SKMI_MAX_IDENTITY_VALUE_BYTES + 1U];
};

struct skmi_policy {
    int module_sig_protect;
    int firmware_fallback_disabled;
    unsigned long expected_taint;
};

struct skmi_sink {
    unsigned int index;
    char kind[SKMI_MAX_IDENTIFIER_BYTES];
    char path[SKMI_MAX_PATH_BYTES];
    char independence_id[SKMI_MAX_IDENTITY_VALUE_BYTES + 1U];
    char proof[SKMI_SHA256_HEX_BYTES + 1U];
    int proof_pending;
};

struct skmi_module {
    size_t index;
    char kernel_name[SKMI_MAX_IDENTIFIER_BYTES];
    char path[SKMI_MAX_PATH_BYTES];
    char sha256[SKMI_SHA256_HEX_BYTES + 1U];
    char arguments[SKMI_MAX_ARGUMENT_BYTES + 1U];
    size_t dependency_count;
    char dependencies[SKMI_MAX_DEPENDENCIES][SKMI_MAX_IDENTIFIER_BYTES];
    char source_root_id[SKMI_MAX_IDENTIFIER_BYTES];
    char artifact_id[SKMI_MAX_IDENTIFIER_BYTES];
    int expected_sig_ok;
};

struct skmi_parameter {
    char module[SKMI_MAX_IDENTIFIER_BYTES];
    char name[SKMI_MAX_IDENTIFIER_BYTES];
    char expected[SKMI_MAX_PARAMETER_VALUE_BYTES + 1U];
};

struct skmi_firmware {
    char path[SKMI_MAX_PATH_BYTES];
    char sha256[SKMI_SHA256_HEX_BYTES + 1U];
    char requester_module[SKMI_MAX_IDENTIFIER_BYTES];
    char request_timing[16];
};

struct skmi_manifest {
    enum skmi_mode mode;
    size_t identity_count;
    struct skmi_identity identities[SKMI_MAX_IDENTITIES];
    struct skmi_policy policy;
    struct skmi_sink sinks[SKMI_EVIDENCE_SINKS];
    size_t module_count;
    struct skmi_module modules[SKMI_MAX_MODULES];
    size_t parameter_count;
    struct skmi_parameter parameters[SKMI_MAX_PARAMETERS];
    size_t firmware_count;
    struct skmi_firmware firmware[SKMI_MAX_FIRMWARE];
    char *canonical_text;
    size_t canonical_length;
};

struct skmi_module_observation {
    enum skmi_module_outcome outcome;
    int system_errno;
    unsigned int autoload_attempts;
};

struct skmi_ops {
    int (*preflight_sink)(void *context, unsigned int sink_index,
        const struct skmi_sink *sink);
    int (*attest_identity)(void *context,
        const struct skmi_manifest *manifest);
    int (*attest_kmi)(void *context, const struct skmi_manifest *manifest);
    int (*attest_slot)(void *context, const struct skmi_manifest *manifest);
    int (*attest_signature_policy)(void *context,
        const struct skmi_policy *policy);
    int (*preflight_closure)(void *context,
        const struct skmi_manifest *manifest);
    int (*set_modprobe_empty)(void *context);
    int (*readback_modprobe_empty)(void *context);
    int (*load_module_once)(void *context, const struct skmi_module *module,
        struct skmi_module_observation *observation);
    int (*attest_parameters)(void *context,
        const struct skmi_manifest *manifest);
    int (*attest_firmware)(void *context,
        const struct skmi_manifest *manifest);
    int (*set_modules_disabled)(void *context);
    int (*readback_modules_disabled)(void *context);
    int (*attest_union)(void *context,
        const struct skmi_manifest *manifest);
    int (*attest_taint)(void *context, unsigned long expected_taint);
    int (*write_failure_evidence)(void *context, unsigned int sink_index,
        const struct skmi_sink *sink, const struct skmi_failure *failure);
    void (*recover)(void *context, enum skmi_recovery_action action,
        const struct skmi_failure *failure);
};

struct skmi_result {
    int success;
    size_t modules_loaded;
    unsigned int evidence_write_failures;
    enum skmi_recovery_action recovery_action;
    struct skmi_failure failure;
};

int skmi_manifest_parse(const char *bytes, size_t length,
    struct skmi_manifest **manifest_out, struct skmi_failure *failure_out);
void skmi_manifest_free(struct skmi_manifest *manifest);

const char *skmi_identity_value(const struct skmi_manifest *manifest,
    const char *key);
const char *skmi_failure_code_name(enum skmi_failure_code code);

struct skmi_result skmi_execute_bytes(const char *bytes, size_t length,
    const struct skmi_ops *ops, void *context);

#ifdef __cplusplus
}
#endif

#endif
