#ifndef EXPOSE_QMI_WDS_WIRE_H
#define EXPOSE_QMI_WDS_WIRE_H

#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "expose-qmi-voice-wire.h"

#define EXPOSE_QMI_WDS_START_NETWORK 0x0020u
#define EXPOSE_QMI_WDS_GET_PACKET_SERVICE_STATUS 0x0022u
#define EXPOSE_QMI_WDS_GET_PACKET_STATISTICS 0x0024u
#define EXPOSE_QMI_WDS_GET_CURRENT_SETTINGS 0x002du
#define EXPOSE_QMI_WDS_CONNECTION_STATUS_UNKNOWN 0x00u
#define EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED 0x01u
#define EXPOSE_QMI_WDS_CONNECTION_STATUS_CONNECTED 0x02u
#define EXPOSE_QMI_WDS_CONNECTION_STATUS_SUSPENDED 0x03u
#define EXPOSE_QMI_WDS_CONNECTION_STATUS_AUTHENTICATING 0x04u

#define EXPOSE_QMI_NAS_INITIATE_NETWORK_REGISTER 0x0022u
#define EXPOSE_QMI_NAS_GET_SERVING_SYSTEM 0x0024u
#define EXPOSE_QMI_NAS_GET_RF_BAND_INFO 0x0031u
#define EXPOSE_QMI_NAS_BIND_SUBSCRIPTION 0x0045u
#define EXPOSE_QMI_NAS_GET_SYSTEM_INFO 0x004du
#define EXPOSE_QMI_NAS_GET_SIGNAL_INFO 0x004fu

/*
 * The shared package preserves the v19-v22 transaction-6 discriminator and
 * adds the v23 tail discriminator without changing its absolute schedule.
 * Every reservation is host-local: it advances the cursor but never counts
 * as a sent datagram or response.
 *
 * @ref LLP 0157#images-155-and-156-results-and-v23-nas-tail-query-discriminator
 * — reserve transaction 6 in both v23 arms, then isolate the whole 24-query
 * request/response/pump package at transactions 7..30.
 */
#define EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS 7u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_TAIL_SLOTS 6u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_SLOT_MS 9000u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_REQUEST_WINDOW_MS 900u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_RX_CUTOFF_MS 1000u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_MAX_LATE_MS 100u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_TAIL_CUTOFF_MS 63000u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_HORIZON_MS 111000u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_RECEIVE_CAP 64u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_PREFIX_REQUESTS 5u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_TREATMENT_TRANSACTION 6u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_TAIL_FIRST_TRANSACTION 7u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_FINAL_TRANSACTION 31u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_REQUESTS_PER_SLOT 4u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_TAIL_REQUESTS 24u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_DRAIN_CHECKPOINTS 15u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_SEND_TOTAL_REQUESTS 30u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_OMIT_TOTAL_REQUESTS 29u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_POLL24_TOTAL_REQUESTS 29u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_POLL24_TOTAL_RESPONSES 29u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_POLL24_TOTAL_RESERVATIONS 1u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE24_TOTAL_REQUESTS 5u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE24_TOTAL_RESPONSES 5u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE24_TOTAL_RESERVATIONS 25u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_SLOTS 2u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_SLOT_MS 1000u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_REQUEST_WINDOW_MS 900u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RECEIVE_CAP 64u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_FINAL_TRANSACTION 5u
#define EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_MARKER \
    "nas_auto_register_cellular_done phase=invalid"
#define EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_FAMILY \
    "nas-auto-register-cellular-done-invalid-v1"
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER
#define EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_FIELD_ORDER \
    "cellular-done-invalid-18-field-order-v2"
#else
#define EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_FIELD_ORDER \
    "cellular-done-invalid-17-field-order-v1"
#endif
#define EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_INVALID_CARDINALITY \
    "exactly-one-on-projected-failure-otherwise-zero"

enum expose_qmi_nas_auto_register_strategy {
    EXPOSE_QMI_NAS_AUTO_REGISTER_SEND_ONCE = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_OMIT,
    EXPOSE_QMI_NAS_AUTO_REGISTER_POLL_TAIL_24,
    EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE_TAIL_24,
};

enum expose_qmi_nas_auto_register_boundary {
    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_OPEN = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_BIND_RESPONSE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_SERVING_RESPONSE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_SYSTEM_RESPONSE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_SIGNAL_RESPONSE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_RF_BAND_RESPONSE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_ENTRY_IMSA_DRAIN,
    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_ENTRY_WDS_DRAIN,
    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_ORIGIN,
    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_SLOT_START,
    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_REQUEST_WINDOW,
    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_RX_CUTOFF,
    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_SLOT_END,
    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_WINDOW_END,
    EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_OWNER_CLOSE,
};

enum expose_qmi_nas_auto_register_invalid_reason {
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_INTERNAL_CONTRACT = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_LOOKUP,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSPORT,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_RESPONSE_STATUS,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_RESPONSE_SHAPE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_SERVING_STATE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_IMSA_DRAIN,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_WDS_DRAIN,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_WDS_CONTINUITY,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_CLOCK,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_DEADLINE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_UNEXPECTED_RESPONSE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_UNEXPECTED_PACKET_TYPE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_PEER_MISMATCH,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_PACKET_OVERSIZE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_WIRE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_INDICATION_CAP,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSACTION,
    EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_OWNER_CLOSE,
};

enum expose_qmi_nas_auto_register_failed_check {
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_INTERNAL_CONTRACT = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_OPEN,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_BIND_SEND,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_BIND_RESPONSE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SERVING_SEND,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SERVING_RESPONSE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SYSTEM_SEND,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SYSTEM_RESPONSE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SIGNAL_SEND,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SIGNAL_RESPONSE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_RF_BAND_SEND,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_RF_BAND_RESPONSE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_ENTRY_IMSA_DRAIN,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_ENTRY_WDS_DRAIN,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_ENTRY_WDS_CONTINUITY,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_ORIGIN_CLOCK,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_SLOT_START_CLOCK,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_SLOT_START_DEADLINE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_TREATMENT_RESERVE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_REQUEST_SEND,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_REQUEST_RESPONSE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_REQUEST_WINDOW_RX,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_REQUEST_WINDOW_DEADLINE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_RX_CUTOFF_RX,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_RX_CUTOFF_DEADLINE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_SLOT_END_DEADLINE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_TRANSACTION,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_WINDOW_END_CLOCK,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_WINDOW_END_DEADLINE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_WINDOW_END_RX,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_OWNER_CLOSE,
};

enum expose_qmi_nas_auto_register_response_result {
    EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SUCCESS = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_WIRE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_STATUS,
    EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_MISSING,
    EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_DUPLICATE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_MALFORMED,
    EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_ENUM,
};

enum expose_qmi_nas_auto_register_continuity_status {
    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_INFRASTRUCTURE_INVALID,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_TARGET_DISCONNECTED,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED,
};

enum expose_qmi_nas_auto_register_action_status {
    EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_INFRASTRUCTURE_INVALID,
    EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_PRETREATMENT_SEMANTIC_LOSS,
    EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_NOT_ATTEMPTED,
};

enum expose_qmi_nas_auto_register_readiness_status {
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_COMPLETE = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INFRASTRUCTURE_INVALID,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED,
};

/* The v23 producer reports only the same closed 17-field failure projection
 * consumed by the host.  These enums cannot carry raw QMI results, errno,
 * packet content, identifiers, timing, or counters.
 *
 * @ref LLP 0157#images-155-and-156-results-and-v23-nas-tail-query-discriminator
 * — classify the actual producer branch instead of reconstructing it on host.
 */
enum expose_qmi_nas_auto_register_cellular_done_gate {
    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_NONE = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_DMS,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_PRE_WINDOW,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_POST_GENERAL_WDS,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_CELLULAR_FIXED,
};

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER
enum expose_qmi_nas_auto_register_pre_window_entry_blocker {
    EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_NOT_REACHED = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_IMS_WDS_PREFIX,
    EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_DFS_POLICY_PREFIX,
    EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_POST_DFS_SETTINGS,
    EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_NONE,
};
#endif

enum expose_qmi_nas_auto_register_cellular_done_action_state {
    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_BEFORE_PREFIX = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_CUTOFF,
};

enum expose_qmi_nas_auto_register_cellular_done_continuity_state {
    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_CONTINUITY_BEFORE_ENTRY = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_CONTINUITY_TERMINAL,
};

enum expose_qmi_nas_auto_register_cellular_done_continuity_result {
    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_ABSENT = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_SURVIVED,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_TARGET_DISCONNECTED,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_NON_TARGET,
};

enum expose_qmi_nas_auto_register_cellular_done_fixed_failure {
    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_FIXED_NONE = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_FIXED_SYSHEALTH,
};

struct expose_qmi_nas_auto_register_cellular_done_projection {
    enum expose_qmi_nas_auto_register_cellular_done_gate failed_gate;
#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER
    enum expose_qmi_nas_auto_register_pre_window_entry_blocker
        pre_window_entry_blocker;
#endif
    enum expose_qmi_nas_auto_register_cellular_done_action_state action_state;
    unsigned int action_slots_completed;
    enum expose_qmi_nas_auto_register_cellular_done_continuity_state
        continuity_state;
    enum expose_qmi_nas_auto_register_cellular_done_continuity_result
        continuity_result;
    unsigned int readiness_slots_completed;
    unsigned int dms_success;
    unsigned int imsa_pre_window_status;
    unsigned int post_general_wds_success;
    unsigned int nas_action_status;
    unsigned int nas_continuity_status;
    unsigned int nas_readiness_status;
    unsigned int nas_serving_observation;
    unsigned int nas_legacy_registration_one;
    unsigned int expected_nas_legacy_registration_one;
    enum expose_qmi_nas_auto_register_cellular_done_fixed_failure
        cellular_fixed_failure;
};

enum expose_qmi_nas_auto_register_readiness_boundary {
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_ENTRY = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_REGISTRATION_REQUEST,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_REGISTRATION_SLOT_END,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_VOICE_REQUEST,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_VOICE_SLOT_END,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_TERMINAL,
};

enum expose_qmi_nas_auto_register_readiness_invalid_reason {
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_INTERNAL_CONTRACT = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_CLOCK,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_DEADLINE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_TRANSPORT,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_PEER_MISMATCH,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_PACKET_OVERSIZE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_WIRE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_UNEXPECTED_RESPONSE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_UNEXPECTED_PACKET_TYPE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_UNEXPECTED_INDICATION,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_INDICATION_CAP,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_RESPONSE_STATUS,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_RESPONSE_SHAPE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_TRANSACTION,
};

enum expose_qmi_nas_auto_register_readiness_failed_check {
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_INTERNAL_CONTRACT = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_ENTRY_TRANSACTION,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_ORIGIN_CLOCK,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_SLOT_START_DEADLINE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_REQUEST_SEND,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_REQUEST_RESPONSE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_REQUEST_WINDOW_RX,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_SLOT_END_RX,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_SLOT_END_DEADLINE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_TERMINAL_TRANSACTION,
};

enum expose_qmi_nas_auto_register_readiness_response_result {
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_SUCCESS = 0,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_WIRE,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_STATUS,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_MISSING,
    EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_DUPLICATE,
};

struct expose_qmi_nas_auto_register_progress {
    unsigned int nas_requests_sent;
    unsigned int nas_responses;
    unsigned int nas_transactions_reserved;
    unsigned int nas_slots_completed;
    unsigned int nas_drain_checkpoints;
    unsigned int nas_indications_consumed;
    unsigned int nas_legacy_registration_one;
    unsigned int owner_closed;
    unsigned int ims_wds_drains;
    unsigned int imsa_drain_checkpoints;
    uint16_t nas_next_transaction;
    uint16_t ims_wds_next_transaction;
    uint16_t imsa_next_transaction;
};

/*
 * Project the terminal legacy NAS exchange into a closed health result while
 * retaining registration==1 as a separate, non-authoritative observation.
 *
 * @ref LLP 0157#17b-phone-call — the fixed-window gate requires a healthy,
 * unambiguous serving-system response, but the legacy registration enum may
 * lag an otherwise ready IMS bearer and therefore cannot gate admission.
 */
enum expose_qmi_nas_terminal_phase {
    EXPOSE_QMI_NAS_TERMINAL_PHASE_OPEN = 0,
    EXPOSE_QMI_NAS_TERMINAL_PHASE_BIND,
    EXPOSE_QMI_NAS_TERMINAL_PHASE_SERVING,
};

enum expose_qmi_nas_terminal_outcome {
    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_SUCCESS = 0,
    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_LOOKUP_FAILED,
    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TRANSPORT_FAILED,
    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_1,
    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_MINUS_1,
    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MISSING,
    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_DUPLICATE,
    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MALFORMED,
    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_ENUM_INVALID,
};

struct expose_qmi_nas_terminal_observation {
    enum expose_qmi_nas_terminal_phase phase;
    enum expose_qmi_nas_terminal_outcome outcome;
    unsigned int attempts;
    unsigned int nas_serving_observation;
    unsigned int nas_legacy_registration_one;
};

enum expose_qmi_wds_cause_shape {
    EXPOSE_QMI_WDS_CAUSE_SHAPE_NONE = 0,
    EXPOSE_QMI_WDS_CAUSE_SHAPE_BASIC,
    EXPOSE_QMI_WDS_CAUSE_SHAPE_VERBOSE,
    EXPOSE_QMI_WDS_CAUSE_SHAPE_BOTH,
};

enum expose_qmi_wds_basic_end {
    EXPOSE_QMI_WDS_BASIC_END_ABSENT = 0,
    EXPOSE_QMI_WDS_BASIC_END_CLIENT_END,
    EXPOSE_QMI_WDS_BASIC_END_NETWORK_END,
    EXPOSE_QMI_WDS_BASIC_END_REGULAR_DEACTIVATION,
    EXPOSE_QMI_WDS_BASIC_END_FILTER_TFT,
    EXPOSE_QMI_WDS_BASIC_END_OTHER,
};

enum expose_qmi_wds_verbose_type {
    EXPOSE_QMI_WDS_VERBOSE_TYPE_ABSENT = 0,
    EXPOSE_QMI_WDS_VERBOSE_TYPE_MIP,
    EXPOSE_QMI_WDS_VERBOSE_TYPE_INTERNAL,
    EXPOSE_QMI_WDS_VERBOSE_TYPE_CM,
    EXPOSE_QMI_WDS_VERBOSE_TYPE_3GPP,
    EXPOSE_QMI_WDS_VERBOSE_TYPE_PPP,
    EXPOSE_QMI_WDS_VERBOSE_TYPE_EHRPD,
    EXPOSE_QMI_WDS_VERBOSE_TYPE_IPV6,
    EXPOSE_QMI_WDS_VERBOSE_TYPE_OTHER,
};

enum expose_qmi_wds_verbose_end {
    EXPOSE_QMI_WDS_VERBOSE_END_ABSENT = 0,
    EXPOSE_QMI_WDS_VERBOSE_END_PDN_INACTIVITY_TIMER,
    EXPOSE_QMI_WDS_VERBOSE_END_MPIT_EXPIRED,
    EXPOSE_QMI_WDS_VERBOSE_END_NETWORK_INITIATED,
    EXPOSE_QMI_WDS_VERBOSE_END_APP_PREEMPTED,
    EXPOSE_QMI_WDS_VERBOSE_END_REGULAR_DEACTIVATION,
    EXPOSE_QMI_WDS_VERBOSE_END_DATA_POLICY,
    EXPOSE_QMI_WDS_VERBOSE_END_RADIO_MOBILITY,
    EXPOSE_QMI_WDS_VERBOSE_END_RESOURCE_INTERFACE,
    EXPOSE_QMI_WDS_VERBOSE_END_FILTER_TFT,
    EXPOSE_QMI_WDS_VERBOSE_END_AUTH_PROFILE,
    EXPOSE_QMI_WDS_VERBOSE_END_PROTOCOL,
    EXPOSE_QMI_WDS_VERBOSE_END_PROTOCOL_TIMEOUT,
    EXPOSE_QMI_WDS_VERBOSE_END_CLIENT_END,
    EXPOSE_QMI_WDS_VERBOSE_END_EXPLICIT_DEACTIVATION,
    EXPOSE_QMI_WDS_VERBOSE_END_OTHER,
};

#define EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS 16u
#define EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOT_MS 3000u
#define EXPOSE_QMI_WDS_FINAL_OBSERVATION_SUBSLOT_MS 1000u
#define EXPOSE_QMI_WDS_FINAL_OBSERVATION_REQUEST_DEADLINE_MS 900u
#define EXPOSE_QMI_WDS_FINAL_OBSERVATION_MAX_LATE_MS 100u
#define EXPOSE_QMI_WDS_FINAL_OBSERVATION_WINDOW_MS 48000u
#define EXPOSE_QMI_WDS_FINAL_OBSERVATION_WDS_DRAINS 33u
#define EXPOSE_QMI_WDS_FINAL_OBSERVATION_POLL_COMPLETE 3
#define EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE 4
#define EXPOSE_QMI_WDS_FINAL_OBSERVATION_TARGET_DISCONNECTED_COMPLETE 5
#define EXPOSE_QMI_WDS_FINAL_OBSERVATION_NON_TARGET_COMPLETE 6

#define EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE 0x0020u
#define EXPOSE_QMI_IMSA_VOICE_REQUEST_MESSAGE 0x0021u
#define EXPOSE_QMI_IMSA_BOOTSTRAP_INDICATIONS_REQUEST_MESSAGE 0x0022u
#define EXPOSE_QMI_IMSA_REGISTRATION_INDICATION_MESSAGE 0x0023u
#define EXPOSE_QMI_IMSA_SERVICES_INDICATION_MESSAGE 0x0024u
#define EXPOSE_QMI_IMSA_BOOTSTRAP_BIND_REQUEST_MESSAGE 0x0033u
#define EXPOSE_QMI_IMSA_PRE_WINDOW_SLOTS 60u
#define EXPOSE_QMI_IMSA_PRE_WINDOW_SLOT_MS 1000u
#define EXPOSE_QMI_IMSA_PRE_WINDOW_REQUEST_DEADLINE_MS 900u
#define EXPOSE_QMI_IMSA_PRE_WINDOW_MAX_LATE_MS 100u
#define EXPOSE_QMI_IMSA_PRE_WINDOW_WINDOW_MS 60000u
#define EXPOSE_QMI_IMSA_PRE_WINDOW_POST_DELAY_MS 8000u
#define EXPOSE_QMI_IMSA_PRE_WINDOW_POST_DELAY_OFFSET_MS 68000u
#define EXPOSE_QMI_IMSA_PRE_WINDOW_DRAIN_CHECKPOINTS 61u
#define EXPOSE_QMI_IMSA_PRE_WINDOW_WDS_DRAINS 2u
#define EXPOSE_QMI_IMSA_PRE_WINDOW_IMSA_INDICATION_CAP 64u
#define EXPOSE_QMI_IMSA_PRE_WINDOW_INITIAL_TRANSACTION 3u
#define EXPOSE_QMI_IMSA_PRE_WINDOW_IMS_WDS_TRANSACTION 8u
#define EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE 0
#define EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_INFRASTRUCTURE_INVALID 1
#define EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_SEMANTIC_CONTINUITY_INVALID 2
#define EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED 3

/* The v17 discriminator changes only the sixty pre-window registration
 * requests.  Both arms retain the same absolute IMSA receive schedule, the
 * same two RX-only WDS boundaries, and the already-quiet final window.
 *
 * @ref LLP 0157#v17-pre-window-imsa-package-discriminator — isolate the
 * common pre-window query package without reintroducing final IMSA polling or
 * a dial-capable path. */
enum expose_qmi_imsa_pre_window_strategy {
    EXPOSE_QMI_IMSA_PRE_WINDOW_QUERY_REGISTRATION = 0,
    EXPOSE_QMI_IMSA_PRE_WINDOW_QUIET_RX,
};

enum expose_qmi_imsa_pre_window_boundary {
    EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_ENTRY = 0,
    EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_START,
    EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_REQUEST_WINDOW,
    EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_END,
    EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_WINDOW_END,
    EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_POST_DELAY,
};

enum expose_qmi_imsa_pre_window_invalid_reason {
    EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_INTERNAL_CONTRACT = 0,
    EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_CLOCK,
    EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_DEADLINE,
    EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_IMSA_DRAIN,
    EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_UNEXPECTED_RESPONSE,
    EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_TRANSPORT,
    EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_RESPONSE,
    EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_MISSING,
    EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_NONZERO,
    EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_TRANSACTION,
    EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_WDS_DRAIN,
    EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_WDS_CONTINUITY,
    EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_OBSERVER,
};

enum expose_qmi_imsa_pre_window_failed_check {
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_INTERNAL_CONTRACT = 0,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ENTRY_IMSA_DRAIN,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ENTRY_WDS_DRAIN,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ENTRY_WDS_CONTINUITY,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ORIGIN_CLOCK,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_START_CLOCK,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_START_DEADLINE,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_SEND,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_RESPONSE,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_MISSING,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_NONZERO,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REQUEST_WINDOW_RX,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REQUEST_WINDOW_DEADLINE,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_END_RX,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_END_DEADLINE,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_UNEXPECTED_RESPONSE,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_TRANSACTION,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_CUTOFF_CLOCK,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_CUTOFF_WDS_DRAIN,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_CUTOFF_WDS_CONTINUITY,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_POST_DELAY_CLOCK,
    EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_POST_DELAY_DEADLINE,
};

enum expose_qmi_imsa_pre_window_response_result {
    EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_ZERO = 0,
    EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE,
    EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_STATUS,
    EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_MISSING,
    EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_NONZERO,
};

enum expose_qmi_imsa_pre_window_receive_errno_result {
    EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_FAIL = -1,
    EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_EMPTY = 0,
    EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_RETRY = 1,
};

/* The entry drain is the only receive checkpoint whose detailed failure is
 * retained.  These names intentionally disclose neither errno, numeric QMI
 * IDs, peer coordinates, nor packet bytes.
 *
 * @ref LLP 0157#v18-imsa-message-identity-and-entry-drain-classification —
 * distinguish request/indication identity and close the failed entry drain
 * without widening any later receive projection. */
enum expose_qmi_imsa_entry_drain_failure_class {
    EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_STOPPED = 0,
    EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_TRANSPORT,
    EXPOSE_QMI_IMSA_ENTRY_DRAIN_PEER_MISMATCH,
    EXPOSE_QMI_IMSA_ENTRY_DRAIN_PACKET_OVERSIZE,
    EXPOSE_QMI_IMSA_ENTRY_DRAIN_WIRE_INVALID,
    EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_INDICATION,
    EXPOSE_QMI_IMSA_ENTRY_DRAIN_INDICATION_CAP,
    EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_BOOTSTRAP_BIND_RESPONSE,
    EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_BOOTSTRAP_INDICATIONS_RESPONSE,
    EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_OTHER_RESPONSE,
    EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_PACKET_TYPE,
};

struct expose_qmi_imsa_pre_window_progress {
    unsigned int slots_completed;
    unsigned int imsa_drain_checkpoints;
    unsigned int ims_wds_drains;
    unsigned int imsa_registration_requests;
    unsigned int imsa_response_successes;
    unsigned int imsa_registration_present;
    unsigned int imsa_registration_nonzero;
    uint16_t imsa_next_transaction;
    uint16_t ims_wds_next_transaction;
};

static inline int expose_qmi_imsa_pre_window_credit_indication(
        unsigned int *indications) {
    if (indications == NULL ||
            *indications >= EXPOSE_QMI_IMSA_PRE_WINDOW_IMSA_INDICATION_CAP)
        return -1;
    (*indications)++;
    return 0;
}

static inline int expose_qmi_imsa_pre_window_datagram_complete(
        size_t request_length, ptrdiff_t sent_length) {
    return sent_length >= 0 && (size_t)sent_length == request_length;
}

enum expose_qmi_wds_final_observation_strategy {
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_PAIRED_IMSA = 0,
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_WDS_RX,
};

enum expose_qmi_wds_final_observation_boundary {
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_ENTRY = 0,
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START,
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_POST_SUBSLOTS,
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_WINDOW_END,
};

enum expose_qmi_wds_final_observation_invalid_reason {
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_PREREQUISITE = 0,
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_CLOCK,
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_DEADLINE,
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_WDS_DRAIN,
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_WDS_CONTINUITY,
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_IMSA_DRAIN,
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_REGISTRATION_QUERY,
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_VOICE_QUERY,
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_TRANSACTION,
    EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_OBSERVER,
};

/* Keep read-only PDC/QMS bootstrap integrity separate from the attested
 * selector required to admit an actual call.  A targetless diagnostic may
 * inspect the bootstrap result, but the call gate still fails closed because
 * no selector was admitted.
 *
 * @ref LLP 0157#17b-phone-call — diagnostic bootstrap evidence cannot grant
 * call-target credit, and missing call-target credit cannot falsify bootstrap. */
struct expose_qmi_wds_pdc_qms_contract {
    int bootstrap_result;
    int call_target_admission_result;
};

static inline struct expose_qmi_wds_pdc_qms_contract
expose_qmi_wds_pdc_qms_contract_result(int bootstrap_result,
        int target_selector, int target_selector_result) {
    struct expose_qmi_wds_pdc_qms_contract contract = {
        .bootstrap_result = bootstrap_result,
        .call_target_admission_result =
            target_selector >= 0 && target_selector <= 2 &&
            target_selector_result == 0 ? 0 : 1,
    };

    return contract;
}

static inline int expose_qmi_wds_pdc_qms_bootstrap_ok(
        const struct expose_qmi_wds_pdc_qms_contract *contract) {
    return contract != NULL && contract->bootstrap_result == 0;
}

static inline int expose_qmi_wds_pdc_qms_call_admitted(
        const struct expose_qmi_wds_pdc_qms_contract *contract) {
    return expose_qmi_wds_pdc_qms_bootstrap_ok(contract) &&
        contract->call_target_admission_result == 0;
}

/*
 * Classify the first failed fixed-window entry gate without retaining the
 * underlying result, descriptor, packet, timestamp, or modem value.  The
 * order follows the producer's causal execution order so a skipped downstream
 * stage cannot mask the earlier prerequisite that caused it to be skipped.
 *
 * @ref LLP 0157#17b-phone-call — invalid final-window evidence may retain only
 * a closed, privacy-safe prerequisite phase and never change the wire schedule.
 */
enum expose_qmi_wds_final_observation_failed_check {
    EXPOSE_QMI_WDS_FINAL_CHECK_NONE = 0,
    EXPOSE_QMI_WDS_FINAL_CHECK_INTERNAL_CONTRACT,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_SYSHEALTH,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_TIME_SYNC,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_PDC_PRIMARY,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_PDC_SECONDARY,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_PDC_QMS,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_VOICE_GLOBAL,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_VOICE_SECONDARY,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_VOICE_PRIMARY,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_IMSS_PRIMARY,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_IMSS_SECONDARY,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_IMSA,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_DFS_WATCH,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_NAS_PRIMARY,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_NAS_SECONDARY,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_WDS_PRIMARY,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_WDS_SECONDARY,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_DSD_SECONDARY,
    EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_DSD_PRIMARY,
    EXPOSE_QMI_WDS_FINAL_CHECK_DATA_DPM,
    EXPOSE_QMI_WDS_FINAL_CHECK_DATA_WDA,
    EXPOSE_QMI_WDS_FINAL_CHECK_DATA_IPA,
    EXPOSE_QMI_WDS_FINAL_CHECK_UIM_PRIMARY,
    EXPOSE_QMI_WDS_FINAL_CHECK_UIM_QUERY,
    EXPOSE_QMI_WDS_FINAL_CHECK_UIM_PROVISIONING,
    EXPOSE_QMI_WDS_FINAL_CHECK_DATA_DMS,
    EXPOSE_QMI_WDS_FINAL_CHECK_IMS_IMSS_REBIND,
    EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DSD_SECONDARY_REBIND,
    EXPOSE_QMI_WDS_FINAL_CHECK_IMS_ADMIN_WDS,
    EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DSD_PRIMARY_REBIND,
    EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DSD,
    EXPOSE_QMI_WDS_FINAL_CHECK_IMS_CONTROL,
    EXPOSE_QMI_WDS_FINAL_CHECK_IMS_WDS,
    EXPOSE_QMI_WDS_FINAL_CHECK_IMS_QOS_INVARIANT,
    EXPOSE_QMI_WDS_FINAL_CHECK_IMS_LINK_OBSERVER,
    EXPOSE_QMI_WDS_FINAL_CHECK_IMS_WDS_POLICY,
    EXPOSE_QMI_WDS_FINAL_CHECK_IMS_IPA_FILTER,
    EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DFS_POLICY,
    EXPOSE_QMI_WDS_FINAL_CHECK_POST_DFS_SETTINGS_LINK,
    EXPOSE_QMI_WDS_FINAL_CHECK_PRE_WINDOW_COMPLETE,
    EXPOSE_QMI_WDS_FINAL_CHECK_PRE_DFS_SOCKET_PREPARE,
    EXPOSE_QMI_WDS_FINAL_CHECK_PRE_DFS_SOCKET_QUERY,
    EXPOSE_QMI_WDS_FINAL_CHECK_POST_GENERAL_WDS,
    EXPOSE_QMI_WDS_FINAL_CHECK_POST_NAS_HEALTH,
    EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMSA_FD,
    EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMS_WDS_FD,
    EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMSA_TRANSACTION_EXACT,
    EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMS_WDS_TRANSACTION_8,
    EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_SEEN,
    EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_TRANSITION,
    EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_MALFORMED,
    EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_RECONFIGURATION,
    EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_WRONG_FAMILY,
    EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_FAILED,
    EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_CURRENT,
};

struct expose_qmi_wds_final_observation_contract {
    unsigned int bootstrap_syshealth_ok;
    unsigned int bootstrap_time_sync_ok;
    unsigned int bootstrap_pdc_primary_ok;
    unsigned int bootstrap_pdc_secondary_ok;
    unsigned int bootstrap_pdc_qms_ok;
    unsigned int bootstrap_voice_global_ok;
    unsigned int bootstrap_voice_secondary_ok;
    unsigned int bootstrap_voice_primary_ok;
    unsigned int bootstrap_imss_primary_ok;
    unsigned int bootstrap_imss_secondary_ok;
    unsigned int bootstrap_imsa_ok;
    unsigned int bootstrap_dfs_watch_ok;
    unsigned int bootstrap_nas_primary_ok;
    unsigned int bootstrap_nas_secondary_ok;
    unsigned int bootstrap_wds_primary_ok;
    unsigned int bootstrap_wds_secondary_ok;
    unsigned int bootstrap_dsd_secondary_ok;
    unsigned int bootstrap_dsd_primary_ok;
    unsigned int data_dpm_ok;
    unsigned int data_wda_ok;
    unsigned int data_ipa_ok;
    unsigned int uim_primary_ok;
    unsigned int uim_query_ok;
    unsigned int uim_provisioning_ok;
    unsigned int data_dms_ok;
    unsigned int ims_imss_rebind_ok;
    unsigned int ims_dsd_secondary_rebind_ok;
    unsigned int ims_admin_wds_ok;
    unsigned int ims_dsd_primary_rebind_ok;
    unsigned int ims_dsd_ok;
    unsigned int ims_control_ok;
    unsigned int ims_wds_ok;
    unsigned int ims_qos_invariant_ok;
    unsigned int ims_link_observer_ok;
    unsigned int ims_wds_policy_ok;
    unsigned int ims_ipa_filter_ok;
    unsigned int ims_dfs_policy_ok;
    unsigned int post_dfs_settings_link_ok;
    unsigned int pre_window_complete;
    unsigned int pre_dfs_socket_prepare_skipped;
    unsigned int pre_dfs_socket_query_skipped;
    unsigned int post_general_wds_ok;
    unsigned int post_nas_health_ok;
    unsigned int entry_imsa_fd_ok;
    unsigned int entry_ims_wds_fd_ok;
    unsigned int entry_imsa_transaction_exact;
    unsigned int entry_ims_wds_transaction_8;
    unsigned int entry_observer_seen;
    unsigned int entry_observer_no_transition;
    unsigned int entry_observer_not_malformed;
    unsigned int entry_observer_no_reconfiguration;
    unsigned int entry_observer_right_family;
    unsigned int entry_observer_not_failed;
    unsigned int entry_observer_current;
};

struct expose_qmi_wds_statistics {
    uint32_t tx_packets;
    uint32_t rx_packets;
    uint64_t tx_bytes;
    uint64_t rx_bytes;
};

struct expose_qmi_wds_ipv4_settings {
    uint32_t address;
    uint32_t gateway;
    uint32_t netmask;
    uint32_t dns_primary;
    uint32_t dns_secondary;
    uint32_t mtu;
    int dns_secondary_present;
};

struct expose_qmi_wds_status_indication {
    uint8_t status;
    uint8_t reconfiguration_required;
    uint8_t family;
    uint8_t bearer_id;
    int family_present;
    int bearer_id_present;
    enum expose_qmi_wds_cause_shape cause_shape;
    enum expose_qmi_wds_basic_end basic_end;
    enum expose_qmi_wds_verbose_type verbose_type;
    enum expose_qmi_wds_verbose_end verbose_end;
};

struct expose_qmi_wds_continuity {
    uint8_t bearer_id;
    uint32_t indications_seen;
    int bearer_id_present;
    int failed;
};

enum expose_qmi_wds_connected_failure {
    EXPOSE_QMI_WDS_CONNECTED_FAILURE_NONE = 0,
    EXPOSE_QMI_WDS_CONNECTED_FAILURE_MALFORMED = 1,
    EXPOSE_QMI_WDS_CONNECTED_FAILURE_NOT_CONNECTED = 2,
    EXPOSE_QMI_WDS_CONNECTED_FAILURE_RECONFIGURATION = 3,
    EXPOSE_QMI_WDS_CONNECTED_FAILURE_WRONG_FAMILY = 4,
};

enum expose_qmi_wds_status_class {
    EXPOSE_QMI_WDS_STATUS_CLASS_NONE = 0,
    EXPOSE_QMI_WDS_STATUS_CLASS_UNKNOWN = 1,
    EXPOSE_QMI_WDS_STATUS_CLASS_DISCONNECTED = 2,
    EXPOSE_QMI_WDS_STATUS_CLASS_SUSPENDED = 3,
    EXPOSE_QMI_WDS_STATUS_CLASS_AUTHENTICATING = 4,
    EXPOSE_QMI_WDS_STATUS_CLASS_RESERVED = 5,
    EXPOSE_QMI_WDS_STATUS_CLASS_MIXED = 6,
};

enum expose_qmi_wds_passive_connect_result {
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_OK = 0,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_OWNER_SETUP,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_START_TRANSPORT,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_START_RESULT,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_TIMEOUT,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_WIRE,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSPORT,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_MALFORMED,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_NOT_CONNECTED,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_RECONFIGURATION,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_WRONG_FAMILY,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSACTION_INVARIANT,
    EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT,
};

enum expose_qmi_wds_passive_connect_boundary {
    EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_BEFORE_START = 0,
    EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_START_RESPONSE,
    EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_START_RESPONSE_OBSERVER,
    EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_START_WAIT,
    EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_OBSERVATION,
};

struct expose_qmi_wds_connected_observation {
    unsigned int seen;
    int failed;
    enum expose_qmi_wds_connected_failure failure;
    enum expose_qmi_wds_status_class transition_class;
    unsigned int transition_seen;
    unsigned int reconfiguration_seen;
    unsigned int wrong_family_seen;
    unsigned int recovered_after_transition;
    unsigned int current_connected;
    unsigned int malformed_seen;
    int64_t first_connected_ms;
    int64_t last_monotonic_ms;
    uint64_t first_nonconnected_age_ms;
    int64_t final_observation_start_ms;
    uint64_t first_nonconnected_final_age_ms;
    unsigned int first_connected_ms_present;
    unsigned int last_monotonic_ms_present;
    unsigned int first_nonconnected_age_present;
    unsigned int final_observation_start_ms_present;
    unsigned int first_nonconnected_final_age_present;
    enum expose_qmi_wds_cause_shape first_nonconnected_cause_shape;
    enum expose_qmi_wds_basic_end first_nonconnected_basic_end;
    enum expose_qmi_wds_verbose_type first_nonconnected_verbose_type;
    enum expose_qmi_wds_verbose_end first_nonconnected_verbose_end;
};

static inline uint32_t expose_qmi_wds_le32(const uint8_t *value) {
    return (uint32_t)value[0] | ((uint32_t)value[1] << 8) |
        ((uint32_t)value[2] << 16) | ((uint32_t)value[3] << 24);
}

static inline uint64_t expose_qmi_wds_le64(const uint8_t *value) {
    uint64_t result = 0;
    unsigned int byte;

    for (byte = 0; byte < 8u; byte++)
        result |= (uint64_t)value[byte] << (byte * 8u);
    return result;
}

/*
 * Project public WDS disconnect causes into a deliberately small vocabulary.
 * The wire values are used only while parsing; callers retain neither raw
 * reason numbers nor packet bytes. Unlisted values always collapse to other.
 *
 * @ref LLP 0157#17b-phone-call — RX-only disconnect evidence is bounded,
 * privacy-preserving context rather than a new modem operation.
 */
static inline enum expose_qmi_wds_basic_end
expose_qmi_wds_basic_end_project(uint16_t reason) {
    switch (reason) {
    case 2u: /* GENERIC_CLIENT_END */
        return EXPOSE_QMI_WDS_BASIC_END_CLIENT_END;
    case 1003u: /* GSM_WCDMA_NETWORK_END */
        return EXPOSE_QMI_WDS_BASIC_END_NETWORK_END;
    case 1008u: /* GSM_WCDMA_REGULAR_DEACTIVATION */
        return EXPOSE_QMI_WDS_BASIC_END_REGULAR_DEACTIVATION;
    case 1020u: /* GSM_WCDMA_TFT_SEMANTIC_ERROR */
    case 1021u: /* GSM_WCDMA_TFT_SYNTAX_ERROR */
    case 1023u: /* GSM_WCDMA_FILTER_SEMANTIC_ERROR */
    case 1024u: /* GSM_WCDMA_FILTER_SYNTAX_ERROR */
    case 1025u: /* GSM_WCDMA_PDP_WITHOUT_ACTIVE_TFT */
        return EXPOSE_QMI_WDS_BASIC_END_FILTER_TFT;
    default:
        return EXPOSE_QMI_WDS_BASIC_END_OTHER;
    }
}

static inline enum expose_qmi_wds_verbose_type
expose_qmi_wds_verbose_type_project(uint16_t type) {
    switch (type) {
    case 1u: return EXPOSE_QMI_WDS_VERBOSE_TYPE_MIP;
    case 2u: return EXPOSE_QMI_WDS_VERBOSE_TYPE_INTERNAL;
    case 3u: return EXPOSE_QMI_WDS_VERBOSE_TYPE_CM;
    case 6u: return EXPOSE_QMI_WDS_VERBOSE_TYPE_3GPP;
    case 7u: return EXPOSE_QMI_WDS_VERBOSE_TYPE_PPP;
    case 8u: return EXPOSE_QMI_WDS_VERBOSE_TYPE_EHRPD;
    case 9u: return EXPOSE_QMI_WDS_VERBOSE_TYPE_IPV6;
    default: return EXPOSE_QMI_WDS_VERBOSE_TYPE_OTHER;
    }
}

static inline enum expose_qmi_wds_verbose_end
expose_qmi_wds_verbose_end_project(uint16_t type, int16_t reason) {
    if (type == 2u) {
        switch (reason) {
        case 206: /* INTERNAL_NETWORK_INITIATED_TERMINATION */
            return EXPOSE_QMI_WDS_VERBOSE_END_NETWORK_INITIATED;
        case 207: /* INTERNAL_APP_PREEMPTED */
            return EXPOSE_QMI_WDS_VERBOSE_END_APP_PREEMPTED;
        case 214: /* INTERNAL_UNPREFERRED_RAT */
            return EXPOSE_QMI_WDS_VERBOSE_END_RADIO_MOBILITY;
        case 221: /* INTERNAL_MPIT_EXPIRED */
            return EXPOSE_QMI_WDS_VERBOSE_END_MPIT_EXPIRED;
        case 227: /* INTERNAL_PDN_INACTIVITY_TIMER_EXPIRED */
            return EXPOSE_QMI_WDS_VERBOSE_END_PDN_INACTIVITY_TIMER;
        case 237: /* INTERNAL_INTERFACE_IN_USE */
            return EXPOSE_QMI_WDS_VERBOSE_END_RESOURCE_INTERFACE;
        case 245: /* INTERNAL_DATA_SETTINGS_DISABLED */
            return EXPOSE_QMI_WDS_VERBOSE_END_DATA_POLICY;
        default: return EXPOSE_QMI_WDS_VERBOSE_END_OTHER;
        }
    }
    if (type == 6u) {
        switch (reason) {
        case 29: /* 3GPP_AUTHENTICATION_FAILED */
            return EXPOSE_QMI_WDS_VERBOSE_END_AUTH_PROFILE;
        case 36: /* 3GPP_REGULAR_DEACTIVATION */
            return EXPOSE_QMI_WDS_VERBOSE_END_REGULAR_DEACTIVATION;
        case 41: /* 3GPP_TFT_SEMANTIC_ERROR */
        case 42: /* 3GPP_TFT_SYNTAX_ERROR */
        case 44: /* 3GPP_FILTER_SEMANTIC_ERROR */
        case 45: /* 3GPP_FILTER_SYNTAX_ERROR */
        case 46: /* 3GPP_PDP_WITHOUT_ACTIVE_TFT */
            return EXPOSE_QMI_WDS_VERBOSE_END_FILTER_TFT;
        case 111: /* 3GPP_PROTOCOL_ERROR */
            return EXPOSE_QMI_WDS_VERBOSE_END_PROTOCOL;
        default: return EXPOSE_QMI_WDS_VERBOSE_END_OTHER;
        }
    }
    if (type == 3u) {
        switch (reason) {
        case 1077: /* CM_PDP_INACTIVE_MAX_TIMEOUT */
            return EXPOSE_QMI_WDS_VERBOSE_END_PDN_INACTIVITY_TIMER;
        case 1069: /* CM_NO_RESPONSE_FROM_BASE_STATION */
        case 1075: /* CM_RETRY_ORDER */
        case 1076: /* CM_ACCESS_BLOCK */
            return EXPOSE_QMI_WDS_VERBOSE_END_PROTOCOL_TIMEOUT;
        case 2000: /* CM_CLIENT_END */
            return EXPOSE_QMI_WDS_VERBOSE_END_CLIENT_END;
        case 2003: /* CM_RELEASE_NORMAL */
            return EXPOSE_QMI_WDS_VERBOSE_END_REGULAR_DEACTIVATION;
        case 1039: /* CM_CLIENT_END_WITH_REASON */
        case 1119: /* CM_PDN_DISCONNECTED */
            return EXPOSE_QMI_WDS_VERBOSE_END_EXPLICIT_DEACTIVATION;
        case 1014: /* CM_FADE */
        case 2006: /* CM_ACCESS_HANDOFF */
            return EXPOSE_QMI_WDS_VERBOSE_END_RADIO_MOBILITY;
        default:
            return EXPOSE_QMI_WDS_VERBOSE_END_OTHER;
        }
    }
    return EXPOSE_QMI_WDS_VERBOSE_END_OTHER;
}

static inline const char *expose_qmi_wds_cause_shape_name(
        enum expose_qmi_wds_cause_shape shape) {
    switch (shape) {
    case EXPOSE_QMI_WDS_CAUSE_SHAPE_NONE: return "none";
    case EXPOSE_QMI_WDS_CAUSE_SHAPE_BASIC: return "basic";
    case EXPOSE_QMI_WDS_CAUSE_SHAPE_VERBOSE: return "verbose";
    case EXPOSE_QMI_WDS_CAUSE_SHAPE_BOTH: return "both";
    default: return NULL;
    }
}

static inline const char *expose_qmi_wds_basic_end_name(
        enum expose_qmi_wds_basic_end end) {
    switch (end) {
    case EXPOSE_QMI_WDS_BASIC_END_ABSENT: return "absent";
    case EXPOSE_QMI_WDS_BASIC_END_CLIENT_END: return "client-end";
    case EXPOSE_QMI_WDS_BASIC_END_NETWORK_END: return "network-end";
    case EXPOSE_QMI_WDS_BASIC_END_REGULAR_DEACTIVATION:
        return "regular-deactivation";
    case EXPOSE_QMI_WDS_BASIC_END_FILTER_TFT: return "filter-tft";
    case EXPOSE_QMI_WDS_BASIC_END_OTHER: return "other";
    default: return NULL;
    }
}

static inline const char *expose_qmi_wds_verbose_type_name(
        enum expose_qmi_wds_verbose_type type) {
    switch (type) {
    case EXPOSE_QMI_WDS_VERBOSE_TYPE_ABSENT: return "absent";
    case EXPOSE_QMI_WDS_VERBOSE_TYPE_MIP: return "mip";
    case EXPOSE_QMI_WDS_VERBOSE_TYPE_INTERNAL: return "internal";
    case EXPOSE_QMI_WDS_VERBOSE_TYPE_CM: return "cm";
    case EXPOSE_QMI_WDS_VERBOSE_TYPE_3GPP: return "3gpp";
    case EXPOSE_QMI_WDS_VERBOSE_TYPE_PPP: return "ppp";
    case EXPOSE_QMI_WDS_VERBOSE_TYPE_EHRPD: return "ehrpd";
    case EXPOSE_QMI_WDS_VERBOSE_TYPE_IPV6: return "ipv6";
    case EXPOSE_QMI_WDS_VERBOSE_TYPE_OTHER: return "other";
    default: return NULL;
    }
}

static inline const char *expose_qmi_wds_verbose_end_name(
        enum expose_qmi_wds_verbose_end end) {
    switch (end) {
    case EXPOSE_QMI_WDS_VERBOSE_END_ABSENT: return "absent";
    case EXPOSE_QMI_WDS_VERBOSE_END_PDN_INACTIVITY_TIMER:
        return "pdn-inactivity-timer";
    case EXPOSE_QMI_WDS_VERBOSE_END_MPIT_EXPIRED: return "mpit-expired";
    case EXPOSE_QMI_WDS_VERBOSE_END_NETWORK_INITIATED:
        return "network-initiated";
    case EXPOSE_QMI_WDS_VERBOSE_END_APP_PREEMPTED: return "app-preempted";
    case EXPOSE_QMI_WDS_VERBOSE_END_REGULAR_DEACTIVATION:
        return "regular-deactivation";
    case EXPOSE_QMI_WDS_VERBOSE_END_DATA_POLICY: return "data-policy";
    case EXPOSE_QMI_WDS_VERBOSE_END_RADIO_MOBILITY:
        return "radio-mobility";
    case EXPOSE_QMI_WDS_VERBOSE_END_RESOURCE_INTERFACE:
        return "resource-interface";
    case EXPOSE_QMI_WDS_VERBOSE_END_FILTER_TFT: return "filter-tft";
    case EXPOSE_QMI_WDS_VERBOSE_END_AUTH_PROFILE: return "auth-profile";
    case EXPOSE_QMI_WDS_VERBOSE_END_PROTOCOL: return "protocol";
    case EXPOSE_QMI_WDS_VERBOSE_END_PROTOCOL_TIMEOUT:
        return "protocol-timeout";
    case EXPOSE_QMI_WDS_VERBOSE_END_CLIENT_END: return "client-end";
    case EXPOSE_QMI_WDS_VERBOSE_END_EXPLICIT_DEACTIVATION:
        return "explicit-deactivation";
    case EXPOSE_QMI_WDS_VERBOSE_END_OTHER: return "other";
    default: return NULL;
    }
}

static inline int expose_qmi_wds_response_header_is(const uint8_t *packet,
        size_t packet_length, uint16_t message_id) {
    return expose_qmi_wire_validate(packet, packet_length) == 0 &&
        packet[0] == 0x02u &&
        expose_qmi_wire_le16(packet + 3u) == message_id;
}

static inline int expose_qmi_wds_response_is_success(const uint8_t *packet,
        size_t packet_length, uint16_t message_id) {
    size_t offset;
    unsigned int seen = 0;

    if (!expose_qmi_wds_response_header_is(packet, packet_length, message_id))
        return 0;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);

        offset += 3u;
        if (type == 0x02u) {
            if (seen != 0u || value_length != 4u) return 0;
            if (expose_qmi_wire_le16(packet + offset) != 0u ||
                    expose_qmi_wire_le16(packet + offset + 2u) != 0u)
                return 0;
            seen++;
        }
        offset += value_length;
    }
    return seen == 1u;
}

static inline const char *expose_qmi_nas_auto_register_strategy_name(
        enum expose_qmi_nas_auto_register_strategy strategy) {
    switch (strategy) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_SEND_ONCE:
        return "send-nas-auto-register-once";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_OMIT:
        return "omit-nas-auto-register";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_POLL_TAIL_24:
        return "poll-nas-tail-24";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE_TAIL_24:
        return "reserve-nas-tail-24";
    default:
        return NULL;
    }
}

/* Return one for a wire send, zero for a local reservation, and -1 for an
 * invalid strategy.  Keeping these decisions pure lets the count lattice and
 * the producer branch share one exhaustive strategy domain. */
static inline int expose_qmi_nas_auto_register_treatment_sends(
        enum expose_qmi_nas_auto_register_strategy strategy) {
    switch (strategy) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_SEND_ONCE:
        return 1;
    case EXPOSE_QMI_NAS_AUTO_REGISTER_OMIT:
    case EXPOSE_QMI_NAS_AUTO_REGISTER_POLL_TAIL_24:
    case EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE_TAIL_24:
        return 0;
    default:
        return -1;
    }
}

static inline int expose_qmi_nas_auto_register_tail_sends(
        enum expose_qmi_nas_auto_register_strategy strategy) {
    switch (strategy) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_SEND_ONCE:
    case EXPOSE_QMI_NAS_AUTO_REGISTER_OMIT:
    case EXPOSE_QMI_NAS_AUTO_REGISTER_POLL_TAIL_24:
        return 1;
    case EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE_TAIL_24:
        return 0;
    default:
        return -1;
    }
}

static inline const char *expose_qmi_nas_auto_register_boundary_name(
        enum expose_qmi_nas_auto_register_boundary boundary) {
    switch (boundary) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_OPEN:
        return "prefix-open";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_BIND_RESPONSE:
        return "prefix-bind-response";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_SERVING_RESPONSE:
        return "prefix-serving-response";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_SYSTEM_RESPONSE:
        return "prefix-system-response";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_SIGNAL_RESPONSE:
        return "prefix-signal-response";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_PREFIX_RF_BAND_RESPONSE:
        return "prefix-rf-band-response";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_ENTRY_IMSA_DRAIN:
        return "entry-imsa-drain";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_ENTRY_WDS_DRAIN:
        return "entry-wds-drain";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_ORIGIN: return "origin";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_SLOT_START:
        return "slot-start";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_REQUEST_WINDOW:
        return "request-window";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_RX_CUTOFF:
        return "rx-cutoff";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_SLOT_END:
        return "slot-end";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_WINDOW_END:
        return "window-end";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_BOUNDARY_OWNER_CLOSE:
        return "owner-close";
    default: return NULL;
    }
}

static inline const char *expose_qmi_nas_auto_register_invalid_reason_name(
        enum expose_qmi_nas_auto_register_invalid_reason reason) {
    switch (reason) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_INTERNAL_CONTRACT:
        return "internal-contract";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_LOOKUP: return "lookup";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSPORT: return "transport";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_RESPONSE_STATUS:
        return "response-status";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_RESPONSE_SHAPE:
        return "response-shape";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_SERVING_STATE:
        return "serving-state";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_IMSA_DRAIN:
        return "imsa-drain";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_WDS_DRAIN:
        return "wds-drain";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_WDS_CONTINUITY:
        return "wds-continuity";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_CLOCK: return "clock";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_DEADLINE: return "deadline";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_UNEXPECTED_RESPONSE:
        return "unexpected-response";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_UNEXPECTED_PACKET_TYPE:
        return "unexpected-packet-type";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_PEER_MISMATCH:
        return "peer-mismatch";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_PACKET_OVERSIZE:
        return "packet-oversize";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_WIRE: return "wire-invalid";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_INDICATION_CAP:
        return "indication-cap";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_TRANSACTION:
        return "transaction";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_INVALID_OWNER_CLOSE:
        return "owner-close";
    default: return NULL;
    }
}

static inline const char *expose_qmi_nas_auto_register_failed_check_name(
        enum expose_qmi_nas_auto_register_failed_check check) {
    switch (check) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_INTERNAL_CONTRACT:
        return "internal-contract";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_OPEN:
        return "prefix-open";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_BIND_SEND:
        return "prefix-bind-send";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_BIND_RESPONSE:
        return "prefix-bind-response";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SERVING_SEND:
        return "prefix-serving-send";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SERVING_RESPONSE:
        return "prefix-serving-response";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SYSTEM_SEND:
        return "prefix-system-send";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SYSTEM_RESPONSE:
        return "prefix-system-response";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SIGNAL_SEND:
        return "prefix-signal-send";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_SIGNAL_RESPONSE:
        return "prefix-signal-response";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_RF_BAND_SEND:
        return "prefix-rf-band-send";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_PREFIX_RF_BAND_RESPONSE:
        return "prefix-rf-band-response";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_ENTRY_IMSA_DRAIN:
        return "entry-imsa-drain";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_ENTRY_WDS_DRAIN:
        return "entry-wds-drain";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_ENTRY_WDS_CONTINUITY:
        return "entry-wds-continuity";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_ORIGIN_CLOCK:
        return "origin-clock";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_SLOT_START_CLOCK:
        return "slot-start-clock";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_SLOT_START_DEADLINE:
        return "slot-start-deadline";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_TREATMENT_RESERVE:
        return "treatment-reserve";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_REQUEST_SEND:
        return "request-send";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_REQUEST_RESPONSE:
        return "request-response";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_REQUEST_WINDOW_RX:
        return "request-window-rx";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_REQUEST_WINDOW_DEADLINE:
        return "request-window-deadline";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_RX_CUTOFF_RX:
        return "rx-cutoff-rx";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_RX_CUTOFF_DEADLINE:
        return "rx-cutoff-deadline";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_SLOT_END_DEADLINE:
        return "slot-end-deadline";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_TRANSACTION:
        return "transaction";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_WINDOW_END_CLOCK:
        return "window-end-clock";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_WINDOW_END_DEADLINE:
        return "window-end-deadline";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_WINDOW_END_RX:
        return "window-end-rx";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CHECK_OWNER_CLOSE:
        return "owner-close";
    default: return NULL;
    }
}

static inline int expose_qmi_nas_auto_register_offset_ms(unsigned int slot,
        unsigned int within_slot_ms, uint32_t *offset_ms) {
    uint64_t offset;

    if (offset_ms == NULL || slot > EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS ||
            within_slot_ms > EXPOSE_QMI_NAS_AUTO_REGISTER_SLOT_MS ||
            (slot == EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS &&
             within_slot_ms != 0u))
        return -1;
    offset = (uint64_t)slot * EXPOSE_QMI_NAS_AUTO_REGISTER_SLOT_MS +
        within_slot_ms;
    if (offset > EXPOSE_QMI_NAS_AUTO_REGISTER_TAIL_CUTOFF_MS) return -1;
    *offset_ms = (uint32_t)offset;
    return 0;
}

static inline int expose_qmi_nas_auto_register_prefix_request(
        unsigned int ordinal, uint16_t *transaction, uint16_t *message) {
    static const uint16_t messages[] = {
        EXPOSE_QMI_NAS_BIND_SUBSCRIPTION,
        EXPOSE_QMI_NAS_GET_SERVING_SYSTEM,
        EXPOSE_QMI_NAS_GET_SYSTEM_INFO,
        EXPOSE_QMI_NAS_GET_SIGNAL_INFO,
        EXPOSE_QMI_NAS_GET_RF_BAND_INFO,
    };

    if (transaction == NULL || message == NULL ||
            ordinal >= EXPOSE_QMI_NAS_AUTO_REGISTER_PREFIX_REQUESTS)
        return -1;
    *transaction = (uint16_t)(ordinal + 1u);
    *message = messages[ordinal];
    return 0;
}

static inline int expose_qmi_nas_auto_register_common_request(
        unsigned int slot, unsigned int ordinal, uint16_t *transaction,
        uint16_t *message) {
    static const uint16_t messages[] = {
        EXPOSE_QMI_NAS_GET_SERVING_SYSTEM,
        EXPOSE_QMI_NAS_GET_SYSTEM_INFO,
        EXPOSE_QMI_NAS_GET_SIGNAL_INFO,
        EXPOSE_QMI_NAS_GET_RF_BAND_INFO,
    };

    if (transaction == NULL || message == NULL || slot == 0u ||
            slot >= EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS ||
            ordinal >= EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_REQUESTS_PER_SLOT)
        return -1;
    *transaction = (uint16_t)
        (EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_TAIL_FIRST_TRANSACTION +
         (slot - 1u) * EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_REQUESTS_PER_SLOT +
         ordinal);
    *message = messages[ordinal];
    return 0;
}

static inline int expose_qmi_nas_auto_register_tlv_is_exact(
        const uint8_t *tlvs, size_t tlv_length) {
    static const uint8_t exact[] = { 0x01u, 0x01u, 0x00u, 0x01u };

    return tlvs != NULL && tlv_length == sizeof(exact) &&
        memcmp(tlvs, exact, sizeof(exact)) == 0;
}

static inline int expose_qmi_nas_auto_register_datagram_complete(
        size_t request_length, ptrdiff_t sent_length) {
    return sent_length >= 0 && (size_t)sent_length == request_length;
}

static inline enum expose_qmi_nas_auto_register_response_result
expose_qmi_nas_auto_register_response(const uint8_t *packet,
        size_t packet_length, uint16_t expected_transaction,
        uint16_t expected_message, unsigned int require_serving,
        uint8_t *registration_state) {
    size_t offset;
    unsigned int result_seen = 0u;
    unsigned int serving_seen = 0u;
    uint16_t result = UINT16_MAX;
    uint16_t error = UINT16_MAX;
    uint8_t registration = UINT8_MAX;

    if (require_serving > 1u ||
            (require_serving != 0u && registration_state == NULL) ||
            expose_qmi_wire_validate(packet, packet_length) != 0 ||
            packet[0] != 0x02u ||
            expose_qmi_wire_le16(packet + 1u) != expected_transaction ||
            expose_qmi_wire_le16(packet + 3u) != expected_message)
        return EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_WIRE;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);
        const uint8_t *value;

        offset += 3u;
        value = packet + offset;
        if (type == 0x02u) {
            if (result_seen++ != 0u || value_length != 4u)
                return EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_WIRE;
            result = expose_qmi_wire_le16(value);
            error = expose_qmi_wire_le16(value + 2u);
        } else if (type == 0x01u && require_serving != 0u) {
            if (serving_seen++ != 0u)
                return EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_DUPLICATE;
            if (value_length < 5u ||
                    value_length != (uint16_t)(5u + value[4]))
                return EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_MALFORMED;
            registration = value[0];
        }
        offset += value_length;
    }
    if (result_seen != 1u)
        return EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_WIRE;
    if (result != 0u || error != 0u)
        return EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_STATUS;
    if (require_serving == 0u)
        return EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SUCCESS;
    if (serving_seen == 0u)
        return EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_MISSING;
    if (registration > 4u)
        return EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SERVING_ENUM;
    *registration_state = registration;
    return EXPOSE_QMI_NAS_AUTO_REGISTER_RESPONSE_SUCCESS;
}

static inline int expose_qmi_nas_auto_register_expected_progress(
        enum expose_qmi_nas_auto_register_strategy strategy,
        unsigned int slots_completed, unsigned int cutoff_complete,
        struct expose_qmi_nas_auto_register_progress *progress) {
    unsigned int sent;
    unsigned int reserved;
    int treatment_sends;
    int tail_sends;

    if (progress == NULL ||
            expose_qmi_nas_auto_register_strategy_name(strategy) == NULL ||
            slots_completed > EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS ||
            cutoff_complete > 1u || (cutoff_complete != 0u &&
             slots_completed != EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS))
        return -1;
    treatment_sends = expose_qmi_nas_auto_register_treatment_sends(strategy);
    tail_sends = expose_qmi_nas_auto_register_tail_sends(strategy);
    if (treatment_sends < 0 || tail_sends < 0) return -1;
    sent = EXPOSE_QMI_NAS_AUTO_REGISTER_PREFIX_REQUESTS;
    reserved = 0u;
    if (slots_completed != 0u) {
        if (treatment_sends != 0) sent++;
        else reserved++;
        if (tail_sends != 0)
            sent += (slots_completed - 1u) *
                EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_REQUESTS_PER_SLOT;
        else
            reserved += (slots_completed - 1u) *
                EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_REQUESTS_PER_SLOT;
    }
    *progress = (struct expose_qmi_nas_auto_register_progress) {
        .nas_requests_sent = sent,
        .nas_responses = sent,
        .nas_transactions_reserved = reserved,
        .nas_slots_completed = slots_completed,
        .nas_drain_checkpoints = slots_completed * 2u + cutoff_complete,
        .nas_indications_consumed = 0u,
        .nas_legacy_registration_one = 0u,
        .owner_closed = cutoff_complete,
        .ims_wds_drains = 1u,
        .imsa_drain_checkpoints = 1u,
        .nas_next_transaction = slots_completed == 0u ?
            EXPOSE_QMI_NAS_AUTO_REGISTER_TREATMENT_TRANSACTION :
            (uint16_t)(EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_TAIL_FIRST_TRANSACTION +
                (slots_completed - 1u) *
                    EXPOSE_QMI_NAS_AUTO_REGISTER_COMMON_REQUESTS_PER_SLOT),
        .ims_wds_next_transaction =
            EXPOSE_QMI_IMSA_PRE_WINDOW_IMS_WDS_TRANSACTION,
        .imsa_next_transaction =
            EXPOSE_QMI_IMSA_PRE_WINDOW_INITIAL_TRANSACTION,
    };
    return 0;
}

static inline int expose_qmi_nas_auto_register_progress_is_exact(
        enum expose_qmi_nas_auto_register_strategy strategy,
        unsigned int cutoff_complete,
        const struct expose_qmi_nas_auto_register_progress *progress) {
    struct expose_qmi_nas_auto_register_progress expected;

    return progress != NULL &&
        progress->nas_indications_consumed <=
            EXPOSE_QMI_NAS_AUTO_REGISTER_RECEIVE_CAP &&
        progress->nas_legacy_registration_one <= 1u &&
        (progress->nas_slots_completed > 1u ||
         progress->nas_legacy_registration_one == 0u) &&
        (strategy != EXPOSE_QMI_NAS_AUTO_REGISTER_RESERVE_TAIL_24 ||
         progress->nas_legacy_registration_one == 0u) &&
        expose_qmi_nas_auto_register_expected_progress(strategy,
            progress->nas_slots_completed, cutoff_complete, &expected) == 0 &&
        progress->nas_requests_sent == expected.nas_requests_sent &&
        progress->nas_responses == expected.nas_responses &&
        progress->nas_transactions_reserved ==
            expected.nas_transactions_reserved &&
        progress->nas_drain_checkpoints == expected.nas_drain_checkpoints &&
        progress->owner_closed == expected.owner_closed &&
        progress->ims_wds_drains == expected.ims_wds_drains &&
        progress->imsa_drain_checkpoints ==
            expected.imsa_drain_checkpoints &&
        progress->nas_next_transaction == expected.nas_next_transaction &&
        progress->ims_wds_next_transaction ==
            expected.ims_wds_next_transaction &&
        progress->imsa_next_transaction == expected.imsa_next_transaction;
}

static inline enum expose_qmi_nas_auto_register_continuity_status
expose_qmi_nas_auto_register_continuity_classify(
        const struct expose_qmi_wds_connected_observation *observation,
        unsigned int drain_failed, unsigned int window_complete) {
    if (observation == NULL || drain_failed > 1u || window_complete > 1u ||
            drain_failed != 0u || observation->malformed_seen != 0u)
        return EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_INFRASTRUCTURE_INVALID;
    if (observation->transition_seen == 0u &&
            observation->reconfiguration_seen == 0u &&
            observation->wrong_family_seen == 0u &&
            !observation->failed && observation->current_connected == 1u)
        return window_complete != 0u ?
            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED :
            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED;
    if (observation->transition_seen != 0u &&
            observation->transition_class ==
                EXPOSE_QMI_WDS_STATUS_CLASS_DISCONNECTED &&
            observation->reconfiguration_seen == 0u &&
            observation->wrong_family_seen == 0u &&
            observation->recovered_after_transition == 0u &&
            observation->current_connected == 0u)
        return EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_TARGET_DISCONNECTED;
    if (observation->failed &&
            (observation->transition_seen != 0u ||
             observation->reconfiguration_seen != 0u ||
             observation->wrong_family_seen != 0u))
        return EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET;
    return EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_INFRASTRUCTURE_INVALID;
}

static inline const char *expose_qmi_nas_auto_register_continuity_result_name(
        enum expose_qmi_nas_auto_register_continuity_status status) {
    switch (status) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED: return "survived";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_INFRASTRUCTURE_INVALID:
        return "infrastructure-invalid";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_TARGET_DISCONNECTED:
        return "target-disconnected";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET:
        return "non-target";
    default: return NULL;
    }
}

static inline const char *
expose_qmi_nas_auto_register_cellular_done_gate_name(
        enum expose_qmi_nas_auto_register_cellular_done_gate gate) {
    switch (gate) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_DMS: return "dms";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_PRE_WINDOW:
        return "pre-window";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_POST_GENERAL_WDS:
        return "post-general-wds";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_CELLULAR_FIXED:
        return "cellular-fixed";
    default: return NULL;
    }
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER
static inline const char *
expose_qmi_nas_auto_register_pre_window_entry_blocker_name(
        enum expose_qmi_nas_auto_register_pre_window_entry_blocker blocker) {
    switch (blocker) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_NOT_REACHED:
        return "not-reached";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_IMS_WDS_PREFIX:
        return "ims-wds-prefix";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_DFS_POLICY_PREFIX:
        return "dfs-policy-prefix";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_POST_DFS_SETTINGS:
        return "post-dfs-settings";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_NONE:
        return "none";
    default: return NULL;
    }
}
#endif

static inline const char *
expose_qmi_nas_auto_register_cellular_done_action_state_name(
        enum expose_qmi_nas_auto_register_cellular_done_action_state state) {
    switch (state) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_BEFORE_PREFIX:
        return "before-prefix";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_CUTOFF:
        return "cutoff";
    default: return NULL;
    }
}

static inline const char *
expose_qmi_nas_auto_register_cellular_done_continuity_state_name(
        enum expose_qmi_nas_auto_register_cellular_done_continuity_state
            state) {
    switch (state) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_CONTINUITY_BEFORE_ENTRY:
        return "before-entry";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_CONTINUITY_TERMINAL:
        return "terminal";
    default: return NULL;
    }
}

static inline const char *
expose_qmi_nas_auto_register_cellular_done_continuity_result_name(
        enum expose_qmi_nas_auto_register_cellular_done_continuity_result
            result) {
    switch (result) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_ABSENT:
        return "absent";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_SURVIVED:
        return "survived";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_TARGET_DISCONNECTED:
        return "target-disconnected";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_NON_TARGET:
        return "non-target";
    default: return NULL;
    }
}

static inline const char *
expose_qmi_nas_auto_register_cellular_done_fixed_failure_name(
        enum expose_qmi_nas_auto_register_cellular_done_fixed_failure
            failure) {
    switch (failure) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_FIXED_NONE:
        return "none";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_FIXED_SYSHEALTH:
        return "syshealth";
    default: return NULL;
    }
}

/* This pure classifier runs only after the producer has either completed or
 * skipped the NAS action branch.  It changes no descriptor, transaction,
 * deadline, receive loop, or decision; success authorizes one stdout record.
 *
 * @ref LLP 0157#images-155-and-156-results-and-v23-nas-tail-query-discriminator
 * — bind the no-action marker to the branch that actually prevented entry. */
static inline int expose_qmi_nas_auto_register_cellular_done_no_action(
        int dms_status, int imsa_pre_window_status, int wds_status,
        int nas_action_status, int nas_continuity_status,
        int nas_readiness_status, unsigned int nas_serving_observation,
        unsigned int nas_legacy_registration_one,
        struct expose_qmi_nas_auto_register_cellular_done_projection
            *projection) {
    enum expose_qmi_nas_auto_register_cellular_done_gate gate;
    unsigned int dms_success;

    if (projection == NULL ||
            nas_action_status !=
                EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_NOT_ATTEMPTED ||
            nas_continuity_status !=
                EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NOT_ATTEMPTED ||
            nas_readiness_status !=
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED ||
            nas_serving_observation != 1u ||
            nas_legacy_registration_one != 0u)
        return 0;
    if ((dms_status == -1 || dms_status == 1) &&
            imsa_pre_window_status ==
                EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED &&
            wds_status == 1) {
        gate = EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_DMS;
        dms_success = 0u;
    } else if (dms_status == 0 &&
            imsa_pre_window_status ==
                EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_NOT_ATTEMPTED &&
            wds_status == 1) {
        gate = EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_PRE_WINDOW;
        dms_success = 1u;
    } else if (dms_status == 0 &&
            imsa_pre_window_status ==
                EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE &&
            (wds_status == -1 || wds_status == 1)) {
        gate =
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_POST_GENERAL_WDS;
        dms_success = 1u;
    } else {
        return 0;
    }
    *projection =
        (struct expose_qmi_nas_auto_register_cellular_done_projection) {
        .failed_gate = gate,
        .action_state =
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_BEFORE_PREFIX,
        .action_slots_completed = 0u,
        .continuity_state =
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_CONTINUITY_BEFORE_ENTRY,
        .continuity_result =
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_ABSENT,
        .readiness_slots_completed = 0u,
        .dms_success = dms_success,
        .imsa_pre_window_status = (unsigned int)imsa_pre_window_status,
        .post_general_wds_success = 0u,
        .nas_action_status = (unsigned int)nas_action_status,
        .nas_continuity_status = (unsigned int)nas_continuity_status,
        .nas_readiness_status = (unsigned int)nas_readiness_status,
        .nas_serving_observation = nas_serving_observation,
        .nas_legacy_registration_one = nas_legacy_registration_one,
        .expected_nas_legacy_registration_one = 0u,
        .cellular_fixed_failure =
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_FIXED_NONE,
    };
    return 1;
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER
/* Retained prefix results are interpreted only after the legacy closed gate
 * classifier succeeds.  The first nonzero source-local PRE prerequisite wins;
 * an otherwise unexplained PRE non-entry is rejected instead of reconstructed.
 *
 * @ref LLP 0157#v25-closed-pre-entry-blocker-projection — preserve the first
 * closed producer prerequisite without exposing its raw result. */
static inline int
expose_qmi_nas_auto_register_cellular_done_no_action_with_entry_blocker(
        int dms_status, int imsa_pre_window_status, int wds_status,
        int nas_action_status, int nas_continuity_status,
        int nas_readiness_status, unsigned int nas_serving_observation,
        unsigned int nas_legacy_registration_one, int ims_wds_prefix_result,
        int dfs_policy_prefix_result, int post_dfs_settings_result,
        struct expose_qmi_nas_auto_register_cellular_done_projection
            *projection) {
    struct expose_qmi_nas_auto_register_cellular_done_projection candidate;
    enum expose_qmi_nas_auto_register_pre_window_entry_blocker blocker;

    if (projection == NULL ||
            !expose_qmi_nas_auto_register_cellular_done_no_action(
                dms_status, imsa_pre_window_status, wds_status,
                nas_action_status, nas_continuity_status,
                nas_readiness_status, nas_serving_observation,
                nas_legacy_registration_one, &candidate))
        return 0;
    switch (candidate.failed_gate) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_DMS:
        blocker =
            EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_NOT_REACHED;
        break;
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_PRE_WINDOW:
        if (ims_wds_prefix_result != 0) {
            blocker =
                EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_IMS_WDS_PREFIX;
        } else if (dfs_policy_prefix_result != 0) {
            blocker =
                EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_DFS_POLICY_PREFIX;
        } else if (post_dfs_settings_result != 0) {
            blocker =
                EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_POST_DFS_SETTINGS;
        } else {
            return 0;
        }
        break;
    case EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_POST_GENERAL_WDS:
        blocker = EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_NONE;
        break;
    default:
        return 0;
    }
    candidate.pre_window_entry_blocker = blocker;
    *projection = candidate;
    return 1;
}
#endif

/* A terminal fixed failure is source-reachable only when syshealth started,
 * its stop was attempted and failed, every other cellular field stayed fixed,
 * and the already-completed action/continuity/readiness tuple is exact.
 *
 * @ref LLP 0157#images-155-and-156-results-and-v23-nas-tail-query-discriminator
 * — distinguish the sole late fixed failure at its producer observation point.
 */
static inline int expose_qmi_nas_auto_register_cellular_done_syshealth(
        unsigned int syshealth_stop_attempted, int syshealth_status,
        unsigned int other_cellular_fixed_ok, int dms_status,
        int imsa_pre_window_status, int wds_status, int nas_action_status,
        int nas_continuity_status, int nas_readiness_status,
        unsigned int nas_serving_observation,
        unsigned int nas_legacy_registration_one, int imsa_status,
        struct expose_qmi_nas_auto_register_cellular_done_projection
            *projection) {
    enum expose_qmi_nas_auto_register_cellular_done_continuity_result result;
    unsigned int readiness_slots_completed;

    if (projection == NULL || syshealth_stop_attempted != 1u ||
            syshealth_status != 1 || other_cellular_fixed_ok != 1u ||
            dms_status != 0 ||
            imsa_pre_window_status !=
                EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE ||
            wds_status != 0 ||
            nas_action_status != EXPOSE_QMI_NAS_AUTO_REGISTER_ACTION_COMPLETE ||
            nas_serving_observation != 0u ||
            nas_legacy_registration_one > 1u)
        return 0;
    if (nas_continuity_status ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_SURVIVED &&
            nas_readiness_status ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_COMPLETE &&
            imsa_status ==
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_COMPLETE) {
        result =
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_SURVIVED;
        readiness_slots_completed =
            EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_SLOTS;
    } else if (nas_continuity_status ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_TARGET_DISCONNECTED &&
            nas_readiness_status ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED &&
            imsa_status ==
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_TARGET_DISCONNECTED_COMPLETE) {
        result = EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_TARGET_DISCONNECTED;
        readiness_slots_completed = 0u;
    } else if (nas_continuity_status ==
            EXPOSE_QMI_NAS_AUTO_REGISTER_CONTINUITY_NON_TARGET &&
            nas_readiness_status ==
                EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_NOT_ATTEMPTED &&
            imsa_status ==
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_NON_TARGET_COMPLETE) {
        result =
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_RESULT_NON_TARGET;
        readiness_slots_completed = 0u;
    } else {
        return 0;
    }
    *projection =
        (struct expose_qmi_nas_auto_register_cellular_done_projection) {
        .failed_gate =
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_GATE_CELLULAR_FIXED,
        .action_state =
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_ACTION_CUTOFF,
        .action_slots_completed = EXPOSE_QMI_NAS_AUTO_REGISTER_SLOTS,
        .continuity_state =
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_CONTINUITY_TERMINAL,
        .continuity_result = result,
        .readiness_slots_completed = readiness_slots_completed,
        .dms_success = 1u,
        .imsa_pre_window_status = EXPOSE_QMI_IMSA_PRE_WINDOW_STATUS_COMPLETE,
        .post_general_wds_success = 1u,
        .nas_action_status = (unsigned int)nas_action_status,
        .nas_continuity_status = (unsigned int)nas_continuity_status,
        .nas_readiness_status = (unsigned int)nas_readiness_status,
        .nas_serving_observation = nas_serving_observation,
        .nas_legacy_registration_one = nas_legacy_registration_one,
        .expected_nas_legacy_registration_one =
            nas_legacy_registration_one,
        .cellular_fixed_failure =
            EXPOSE_QMI_NAS_AUTO_REGISTER_CELLULAR_DONE_FIXED_SYSHEALTH,
    };
    return 1;
}

#ifdef EXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER
static inline int
expose_qmi_nas_auto_register_cellular_done_syshealth_with_entry_blocker(
        unsigned int syshealth_stop_attempted, int syshealth_status,
        unsigned int other_cellular_fixed_ok, int dms_status,
        int imsa_pre_window_status, int wds_status, int nas_action_status,
        int nas_continuity_status, int nas_readiness_status,
        unsigned int nas_serving_observation,
        unsigned int nas_legacy_registration_one, int imsa_status,
        struct expose_qmi_nas_auto_register_cellular_done_projection
            *projection) {
    struct expose_qmi_nas_auto_register_cellular_done_projection candidate;

    if (projection == NULL ||
            !expose_qmi_nas_auto_register_cellular_done_syshealth(
                syshealth_stop_attempted, syshealth_status,
                other_cellular_fixed_ok, dms_status, imsa_pre_window_status,
                wds_status, nas_action_status, nas_continuity_status,
                nas_readiness_status, nas_serving_observation,
                nas_legacy_registration_one, imsa_status, &candidate))
        return 0;
    candidate.pre_window_entry_blocker =
        EXPOSE_QMI_NAS_AUTO_REGISTER_PRE_WINDOW_ENTRY_BLOCKER_NONE;
    *projection = candidate;
    return 1;
}
#endif

static inline const char *expose_qmi_nas_auto_register_final_boundary_name(
        enum expose_qmi_wds_final_observation_boundary boundary) {
    switch (boundary) {
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_ENTRY:
        return "final-entry";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START:
        return "slot-start";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_POST_SUBSLOTS:
        return "slot-post-subslots";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_WINDOW_END:
        return "final-cutoff";
    default: return NULL;
    }
}

static inline int expose_qmi_nas_auto_register_final_progress_valid(
        enum expose_qmi_wds_final_observation_boundary boundary,
        unsigned int slots_completed, unsigned int clean_wds_drains) {
    switch (boundary) {
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_ENTRY:
        return slots_completed == 0u && clean_wds_drains == 0u;
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START:
        return slots_completed < EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS &&
            clean_wds_drains == slots_completed * 2u;
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_POST_SUBSLOTS:
        return slots_completed < EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS &&
            clean_wds_drains == slots_completed * 2u + 1u;
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_WINDOW_END:
        return slots_completed == EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS &&
            clean_wds_drains ==
                EXPOSE_QMI_WDS_FINAL_OBSERVATION_WDS_DRAINS - 1u;
    default: return 0;
    }
}

static inline const char *
expose_qmi_nas_auto_register_readiness_boundary_name(
        enum expose_qmi_nas_auto_register_readiness_boundary boundary) {
    switch (boundary) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_ENTRY:
        return "entry";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_REGISTRATION_REQUEST:
        return "registration-request";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_REGISTRATION_SLOT_END:
        return "registration-slot-end";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_VOICE_REQUEST:
        return "voice-request";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_VOICE_SLOT_END:
        return "voice-slot-end";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_BOUNDARY_TERMINAL:
        return "terminal";
    default: return NULL;
    }
}

static inline const char *
expose_qmi_nas_auto_register_readiness_invalid_reason_name(
        enum expose_qmi_nas_auto_register_readiness_invalid_reason reason) {
    switch (reason) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_INTERNAL_CONTRACT:
        return "internal-contract";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_CLOCK: return "clock";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_DEADLINE:
        return "deadline";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_TRANSPORT:
        return "transport";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_PEER_MISMATCH:
        return "peer-mismatch";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_PACKET_OVERSIZE:
        return "packet-oversize";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_WIRE:
        return "wire-invalid";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_UNEXPECTED_RESPONSE:
        return "unexpected-response";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_UNEXPECTED_PACKET_TYPE:
        return "unexpected-packet-type";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_UNEXPECTED_INDICATION:
        return "unexpected-indication";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_INDICATION_CAP:
        return "indication-cap";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_RESPONSE_STATUS:
        return "response-status";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_RESPONSE_SHAPE:
        return "response-shape";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_INVALID_TRANSACTION:
        return "transaction";
    default: return NULL;
    }
}

static inline const char *
expose_qmi_nas_auto_register_readiness_failed_check_name(
        enum expose_qmi_nas_auto_register_readiness_failed_check check) {
    switch (check) {
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_INTERNAL_CONTRACT:
        return "internal-contract";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_ENTRY_TRANSACTION:
        return "entry-transaction";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_ORIGIN_CLOCK:
        return "origin-clock";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_SLOT_START_DEADLINE:
        return "slot-start-deadline";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_REQUEST_SEND:
        return "request-send";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_REQUEST_RESPONSE:
        return "request-response";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_REQUEST_WINDOW_RX:
        return "request-window-rx";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_SLOT_END_RX:
        return "slot-end-rx";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_SLOT_END_DEADLINE:
        return "slot-end-deadline";
    case EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_CHECK_TERMINAL_TRANSACTION:
        return "terminal-transaction";
    default: return NULL;
    }
}

static inline enum expose_qmi_nas_auto_register_readiness_response_result
expose_qmi_nas_auto_register_readiness_response(const uint8_t *packet,
        size_t packet_length, uint16_t expected_transaction,
        uint16_t expected_message, uint8_t value_type,
        unsigned int *ready) {
    size_t offset;
    unsigned int result_seen = 0u;
    unsigned int value_seen = 0u;
    unsigned int technology_seen = 0u;
    uint16_t result = UINT16_MAX;
    uint16_t error = UINT16_MAX;
    uint32_t value = UINT32_MAX;
    uint32_t technology = UINT32_MAX;

    if (ready == NULL ||
            (expected_message != EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE &&
             expected_message != EXPOSE_QMI_IMSA_VOICE_REQUEST_MESSAGE) ||
            (expected_message == EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE ?
                value_type != 0x12u : value_type != 0x11u) ||
            expose_qmi_wire_validate(packet, packet_length) != 0 ||
            packet[0] != 0x02u ||
            expose_qmi_wire_le16(packet + 1u) != expected_transaction ||
            expose_qmi_wire_le16(packet + 3u) != expected_message)
        return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_WIRE;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);
        const uint8_t *field;

        offset += 3u;
        field = packet + offset;
        if (type == 0x02u) {
            if (result_seen++ != 0u || value_length != 4u)
                return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_WIRE;
            result = expose_qmi_wire_le16(field);
            error = expose_qmi_wire_le16(field + 2u);
        } else if (type == value_type) {
            if (value_seen++ != 0u || value_length != 4u)
                return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_DUPLICATE;
            value = expose_qmi_wds_le32(field);
        } else if (type == 0x14u) {
            if (technology_seen++ != 0u || value_length != 4u)
                return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_DUPLICATE;
            technology = expose_qmi_wds_le32(field);
        }
        offset += value_length;
    }
    if (result_seen != 1u)
        return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_WIRE;
    if (result != 0u || error != 0u)
        return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_STATUS;
    if (value_seen != 1u || technology_seen != 1u)
        return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_MISSING;
    *ready = value == 2u && technology == 1u;
    return EXPOSE_QMI_NAS_AUTO_REGISTER_READINESS_RESPONSE_SUCCESS;
}

static inline const char *expose_qmi_imsa_pre_window_strategy_name(
        enum expose_qmi_imsa_pre_window_strategy strategy) {
    switch (strategy) {
    case EXPOSE_QMI_IMSA_PRE_WINDOW_QUERY_REGISTRATION:
        return "query-imsa-registration-60x1s";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_QUIET_RX:
        return "quiet-imsa-rx-60x1s";
    default:
        return NULL;
    }
}

static inline const char *expose_qmi_imsa_pre_window_boundary_name(
        enum expose_qmi_imsa_pre_window_boundary boundary) {
    switch (boundary) {
    case EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_ENTRY: return "entry";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_START:
        return "slot-start";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_REQUEST_WINDOW:
        return "request-window";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_SLOT_END: return "slot-end";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_WINDOW_END:
        return "window-end";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_BOUNDARY_POST_DELAY:
        return "post-delay";
    default: return NULL;
    }
}

static inline const char *expose_qmi_imsa_pre_window_invalid_reason_name(
        enum expose_qmi_imsa_pre_window_invalid_reason reason) {
    switch (reason) {
    case EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_INTERNAL_CONTRACT:
        return "internal-contract";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_CLOCK: return "clock";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_DEADLINE: return "deadline";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_IMSA_DRAIN:
        return "imsa-drain";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_UNEXPECTED_RESPONSE:
        return "unexpected-response";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_TRANSPORT:
        return "registration-transport";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_RESPONSE:
        return "registration-response";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_MISSING:
        return "registration-missing";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_REGISTRATION_NONZERO:
        return "registration-nonzero";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_TRANSACTION:
        return "transaction";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_WDS_DRAIN:
        return "wds-drain";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_WDS_CONTINUITY:
        return "wds-continuity";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_INVALID_OBSERVER: return "observer";
    default: return NULL;
    }
}

static inline const char *expose_qmi_imsa_pre_window_failed_check_name(
        enum expose_qmi_imsa_pre_window_failed_check check) {
    switch (check) {
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_INTERNAL_CONTRACT:
        return "internal-contract";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ENTRY_IMSA_DRAIN:
        return "entry-imsa-drain";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ENTRY_WDS_DRAIN:
        return "entry-wds-drain";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ENTRY_WDS_CONTINUITY:
        return "entry-wds-continuity";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_ORIGIN_CLOCK:
        return "origin-clock";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_START_CLOCK:
        return "slot-start-clock";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_START_DEADLINE:
        return "slot-start-deadline";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_SEND:
        return "registration-send";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_RESPONSE:
        return "registration-response";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_MISSING:
        return "registration-missing";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REGISTRATION_NONZERO:
        return "registration-nonzero";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REQUEST_WINDOW_RX:
        return "request-window-rx";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_REQUEST_WINDOW_DEADLINE:
        return "request-window-deadline";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_END_RX:
        return "slot-end-rx";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_SLOT_END_DEADLINE:
        return "slot-end-deadline";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_UNEXPECTED_RESPONSE:
        return "unexpected-response";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_TRANSACTION:
        return "transaction";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_CUTOFF_CLOCK:
        return "cutoff-clock";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_CUTOFF_WDS_DRAIN:
        return "cutoff-wds-drain";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_CUTOFF_WDS_CONTINUITY:
        return "cutoff-wds-continuity";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_POST_DELAY_CLOCK:
        return "post-delay-clock";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_CHECK_POST_DELAY_DEADLINE:
        return "post-delay-deadline";
    default: return NULL;
    }
}

static inline const char *expose_qmi_imsa_pre_window_response_result_name(
        enum expose_qmi_imsa_pre_window_response_result result) {
    switch (result) {
    case EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_ZERO: return "zero";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE: return "wire";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_STATUS: return "status";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_MISSING: return "missing";
    case EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_NONZERO: return "nonzero";
    default: return NULL;
    }
}

static inline const char *expose_qmi_imsa_entry_drain_failure_class_name(
        enum expose_qmi_imsa_entry_drain_failure_class failure_class) {
    switch (failure_class) {
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_STOPPED:
        return "receive-stopped";
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_TRANSPORT:
        return "receive-transport";
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_PEER_MISMATCH:
        return "peer-mismatch";
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_PACKET_OVERSIZE:
        return "packet-oversize";
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_WIRE_INVALID:
        return "wire-invalid";
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_INDICATION:
        return "unexpected-indication";
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_INDICATION_CAP:
        return "indication-cap";
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_BOOTSTRAP_BIND_RESPONSE:
        return "unexpected-bootstrap-bind-response";
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_BOOTSTRAP_INDICATIONS_RESPONSE:
        return "unexpected-bootstrap-indications-response";
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_OTHER_RESPONSE:
        return "unexpected-other-response";
    case EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_PACKET_TYPE:
        return "unexpected-packet-type";
    default:
        return NULL;
    }
}

static inline int expose_qmi_imsa_indication_message_is_expected(
        uint16_t message_id) {
    return message_id == EXPOSE_QMI_IMSA_REGISTRATION_INDICATION_MESSAGE ||
        message_id == EXPOSE_QMI_IMSA_SERVICES_INDICATION_MESSAGE;
}

static inline enum expose_qmi_imsa_entry_drain_failure_class
expose_qmi_imsa_entry_drain_unexpected_packet_class(uint8_t packet_type,
        uint16_t message_id) {
    if (packet_type == 4u)
        return EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_INDICATION;
    if (packet_type != 2u)
        return EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_PACKET_TYPE;
    if (message_id == EXPOSE_QMI_IMSA_BOOTSTRAP_BIND_REQUEST_MESSAGE)
        return EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_BOOTSTRAP_BIND_RESPONSE;
    if (message_id ==
            EXPOSE_QMI_IMSA_BOOTSTRAP_INDICATIONS_REQUEST_MESSAGE)
        return
            EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_BOOTSTRAP_INDICATIONS_RESPONSE;
    return EXPOSE_QMI_IMSA_ENTRY_DRAIN_UNEXPECTED_OTHER_RESPONSE;
}

static inline int expose_qmi_imsa_entry_drain_failure_is_valid(
        enum expose_qmi_imsa_entry_drain_failure_class failure_class,
        unsigned int indications_consumed) {
    if (expose_qmi_imsa_entry_drain_failure_class_name(failure_class) == NULL ||
            indications_consumed >
                EXPOSE_QMI_IMSA_PRE_WINDOW_IMSA_INDICATION_CAP)
        return 0;
    return (failure_class == EXPOSE_QMI_IMSA_ENTRY_DRAIN_INDICATION_CAP) ==
        (indications_consumed ==
            EXPOSE_QMI_IMSA_PRE_WINDOW_IMSA_INDICATION_CAP);
}

static inline enum expose_qmi_imsa_pre_window_receive_errno_result
expose_qmi_imsa_pre_window_receive_errno(int receive_errno,
        unsigned int stop_requested) {
    if (stop_requested > 1u)
        return EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_FAIL;
    if (receive_errno == EAGAIN || receive_errno == EWOULDBLOCK)
        return EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_EMPTY;
    if (receive_errno == EINTR && stop_requested == 0u)
        return EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_RETRY;
    return EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_FAIL;
}

static inline int expose_qmi_imsa_entry_drain_receive_failure_class(
        int receive_errno, unsigned int stop_requested,
        enum expose_qmi_imsa_entry_drain_failure_class *failure_class) {
    if (failure_class == NULL || stop_requested > 1u ||
            expose_qmi_imsa_pre_window_receive_errno(receive_errno,
                stop_requested) != EXPOSE_QMI_IMSA_PRE_WINDOW_RECEIVE_FAIL)
        return -1;
    *failure_class = receive_errno == EINTR && stop_requested != 0u ?
        EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_STOPPED :
        EXPOSE_QMI_IMSA_ENTRY_DRAIN_RECEIVE_TRANSPORT;
    return 0;
}

static inline enum expose_qmi_imsa_pre_window_response_result
expose_qmi_imsa_pre_window_registration_response(
        const uint8_t *packet, size_t packet_length,
        uint16_t expected_transaction) {
    size_t offset;
    unsigned int result_seen = 0u;
    unsigned int registration_seen = 0u;
    uint16_t result = UINT16_MAX;
    uint16_t error = UINT16_MAX;
    uint32_t registration = UINT32_MAX;

    if (expose_qmi_wire_validate(packet, packet_length) != 0 ||
            packet[0] != 0x02u ||
            expose_qmi_wire_le16(packet + 1u) != expected_transaction ||
            expose_qmi_wire_le16(packet + 3u) !=
                EXPOSE_QMI_IMSA_REGISTRATION_REQUEST_MESSAGE)
        return EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);

        offset += 3u;
        if (type == 0x02u) {
            if (result_seen != 0u || value_length != 4u)
                return EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE;
            result = expose_qmi_wire_le16(packet + offset);
            error = expose_qmi_wire_le16(packet + offset + 2u);
            result_seen++;
        } else if (type == 0x12u) {
            if (registration_seen != 0u || value_length != 4u)
                return EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE;
            registration = expose_qmi_wds_le32(packet + offset);
            registration_seen++;
        }
        offset += value_length;
    }
    if (result_seen != 1u)
        return EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_WIRE;
    if (result != 0u || error != 0u)
        return EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_STATUS;
    if (registration_seen == 0u)
        return EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_MISSING;
    return registration == 0u ? EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_ZERO :
        EXPOSE_QMI_IMSA_PRE_WINDOW_RESPONSE_NONZERO;
}

static inline int expose_qmi_imsa_pre_window_offset_ms(unsigned int slot,
        uint32_t *offset_ms) {
    uint64_t offset;

    if (offset_ms == NULL || slot > EXPOSE_QMI_IMSA_PRE_WINDOW_SLOTS)
        return -1;
    offset = (uint64_t)slot * EXPOSE_QMI_IMSA_PRE_WINDOW_SLOT_MS;
    if (offset > EXPOSE_QMI_IMSA_PRE_WINDOW_WINDOW_MS) return -1;
    *offset_ms = (uint32_t)offset;
    return 0;
}

static inline int expose_qmi_imsa_pre_window_expected_progress(
        enum expose_qmi_imsa_pre_window_strategy strategy,
        unsigned int slots_completed, unsigned int cutoff_complete,
        struct expose_qmi_imsa_pre_window_progress *progress) {
    unsigned int requests;

    if (progress == NULL || slots_completed >
            EXPOSE_QMI_IMSA_PRE_WINDOW_SLOTS || cutoff_complete > 1u ||
            (cutoff_complete != 0u && slots_completed !=
                EXPOSE_QMI_IMSA_PRE_WINDOW_SLOTS) ||
            expose_qmi_imsa_pre_window_strategy_name(strategy) == NULL)
        return -1;
    requests = strategy == EXPOSE_QMI_IMSA_PRE_WINDOW_QUERY_REGISTRATION ?
        slots_completed : 0u;
    *progress = (struct expose_qmi_imsa_pre_window_progress) {
        .slots_completed = slots_completed,
        .imsa_drain_checkpoints = slots_completed + 1u,
        .ims_wds_drains = 1u + cutoff_complete,
        .imsa_registration_requests = requests,
        .imsa_response_successes = requests,
        .imsa_registration_present = requests,
        .imsa_registration_nonzero = 0u,
        .imsa_next_transaction = (uint16_t)
            (EXPOSE_QMI_IMSA_PRE_WINDOW_INITIAL_TRANSACTION + requests),
        .ims_wds_next_transaction =
            EXPOSE_QMI_IMSA_PRE_WINDOW_IMS_WDS_TRANSACTION,
    };
    return 0;
}

static inline int expose_qmi_imsa_pre_window_progress_is_exact(
        enum expose_qmi_imsa_pre_window_strategy strategy,
        unsigned int cutoff_complete,
        const struct expose_qmi_imsa_pre_window_progress *progress) {
    struct expose_qmi_imsa_pre_window_progress expected;

    return progress != NULL &&
        expose_qmi_imsa_pre_window_expected_progress(strategy,
            progress->slots_completed, cutoff_complete, &expected) == 0 &&
        progress->imsa_drain_checkpoints ==
            expected.imsa_drain_checkpoints &&
        progress->ims_wds_drains == expected.ims_wds_drains &&
        progress->imsa_registration_requests ==
            expected.imsa_registration_requests &&
        progress->imsa_response_successes ==
            expected.imsa_response_successes &&
        progress->imsa_registration_present ==
            expected.imsa_registration_present &&
        progress->imsa_registration_nonzero ==
            expected.imsa_registration_nonzero &&
        progress->imsa_next_transaction ==
            expected.imsa_next_transaction &&
        progress->ims_wds_next_transaction ==
            expected.ims_wds_next_transaction;
}

static inline const char *expose_qmi_nas_terminal_phase_name(
        enum expose_qmi_nas_terminal_phase phase) {
    switch (phase) {
    case EXPOSE_QMI_NAS_TERMINAL_PHASE_OPEN: return "open";
    case EXPOSE_QMI_NAS_TERMINAL_PHASE_BIND: return "bind";
    case EXPOSE_QMI_NAS_TERMINAL_PHASE_SERVING: return "serving";
    default: return NULL;
    }
}

static inline const char *expose_qmi_nas_terminal_outcome_name(
        enum expose_qmi_nas_terminal_outcome outcome) {
    switch (outcome) {
    case EXPOSE_QMI_NAS_TERMINAL_OUTCOME_SUCCESS: return "success";
    case EXPOSE_QMI_NAS_TERMINAL_OUTCOME_LOOKUP_FAILED:
        return "lookup-failed";
    case EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TRANSPORT_FAILED:
        return "transport-failed";
    case EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_1:
        return "response-status-1";
    case EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_MINUS_1:
        return "response-status-minus-1";
    case EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MISSING:
        return "tlv-missing";
    case EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_DUPLICATE:
        return "tlv-duplicate";
    case EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MALFORMED:
        return "tlv-malformed";
    case EXPOSE_QMI_NAS_TERMINAL_OUTCOME_ENUM_INVALID:
        return "enum-invalid";
    default: return NULL;
    }
}

static inline int expose_qmi_nas_terminal_observation_valid(
        const struct expose_qmi_nas_terminal_observation *observation) {
    if (observation == NULL) return 0;
    if (observation->outcome == EXPOSE_QMI_NAS_TERMINAL_OUTCOME_SUCCESS)
        return observation->phase == EXPOSE_QMI_NAS_TERMINAL_PHASE_SERVING &&
            observation->attempts >= 1u && observation->attempts <= 7u &&
            observation->nas_serving_observation == 0u &&
            observation->nas_legacy_registration_one <= 1u;
    if (observation->nas_serving_observation != 1u ||
            observation->nas_legacy_registration_one != 0u)
        return 0;
    switch (observation->phase) {
    case EXPOSE_QMI_NAS_TERMINAL_PHASE_OPEN:
        return observation->outcome ==
                EXPOSE_QMI_NAS_TERMINAL_OUTCOME_LOOKUP_FAILED &&
            observation->attempts == 0u;
    case EXPOSE_QMI_NAS_TERMINAL_PHASE_BIND:
        return (observation->outcome ==
                    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TRANSPORT_FAILED ||
                observation->outcome ==
                    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_1 ||
                observation->outcome ==
                    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_MINUS_1) &&
            observation->attempts == 0u;
    case EXPOSE_QMI_NAS_TERMINAL_PHASE_SERVING:
        return (observation->outcome ==
                    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TRANSPORT_FAILED ||
                observation->outcome ==
                    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_1 ||
                observation->outcome ==
                    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_MINUS_1 ||
                observation->outcome ==
                    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MISSING ||
                observation->outcome ==
                    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_DUPLICATE ||
                observation->outcome ==
                    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MALFORMED ||
                observation->outcome ==
                    EXPOSE_QMI_NAS_TERMINAL_OUTCOME_ENUM_INVALID) &&
            observation->attempts >= 1u && observation->attempts <= 7u;
    default:
        return 0;
    }
}

/* Preserve the pre-v16, deliberately loose registration scalar exactly. */
static inline int expose_qmi_nas_legacy_registration(
        const uint8_t *packet, size_t packet_length) {
    size_t offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    int registration = -1;

    if (packet == NULL) return -1;
    while (offset <= packet_length && packet_length - offset >= 3u) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);

        offset += 3u;
        if ((size_t)value_length > packet_length - offset) break;
        if (type == 0x01u && value_length >= 5u)
            registration = packet[offset];
        offset += value_length;
    }
    return registration;
}

/*
 * Classify only the terminal 0x0024 response. A successful result needs one
 * and only one TLV 0x01, whose five fixed bytes are followed by exactly the
 * advertised number of radio-interface bytes. Intermediate attempts cannot
 * lend registration or syntax credit to a later terminal response.
 *
 * @ref LLP 0157#17b-phone-call — preserve the Image 143 NAS request schedule
 * while separating terminal exchange health from the legacy enum value.
 */
static inline int expose_qmi_nas_terminal_from_serving_response(
        const uint8_t *packet, size_t packet_length, int response_status,
        unsigned int attempts,
        struct expose_qmi_nas_terminal_observation *observation) {
    size_t offset;
    const uint8_t *serving = NULL;
    uint16_t serving_length = 0u;
    unsigned int serving_seen = 0u;

    if (observation == NULL || attempts < 1u || attempts > 7u ||
            (response_status != -1 && response_status != 0 &&
             response_status != 1))
        return -1;
    memset(observation, 0, sizeof(*observation));
    observation->phase = EXPOSE_QMI_NAS_TERMINAL_PHASE_SERVING;
    observation->attempts = attempts;
    observation->nas_serving_observation = 1u;
    if (response_status == 1) {
        observation->outcome =
            EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_1;
        return 0;
    }
    if (response_status == -1) {
        observation->outcome =
            EXPOSE_QMI_NAS_TERMINAL_OUTCOME_RESPONSE_STATUS_MINUS_1;
        return 0;
    }
    if (!expose_qmi_wds_response_is_success(packet, packet_length,
            EXPOSE_QMI_NAS_GET_SERVING_SYSTEM)) {
        observation->outcome =
            EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MALFORMED;
        return 0;
    }
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);

        offset += 3u;
        if (type == 0x01u) {
            serving_seen++;
            if (serving_seen == 1u) {
                serving = packet + offset;
                serving_length = value_length;
            }
        }
        offset += value_length;
    }
    if (serving_seen == 0u) {
        observation->outcome =
            EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MISSING;
        return 0;
    }
    if (serving_seen != 1u) {
        observation->outcome =
            EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_DUPLICATE;
        return 0;
    }
    if (serving_length < 5u ||
            serving_length != (uint16_t)(5u + serving[4])) {
        observation->outcome =
            EXPOSE_QMI_NAS_TERMINAL_OUTCOME_TLV_MALFORMED;
        return 0;
    }
    if (serving[0] > 4u) {
        observation->outcome =
            EXPOSE_QMI_NAS_TERMINAL_OUTCOME_ENUM_INVALID;
        return 0;
    }
    observation->outcome = EXPOSE_QMI_NAS_TERMINAL_OUTCOME_SUCCESS;
    observation->nas_serving_observation = 0u;
    observation->nas_legacy_registration_one = serving[0] == 1u;
    return 0;
}

static inline int expose_qmi_wds_parse_start_network_response(
        const uint8_t *packet, size_t packet_length, uint32_t *handle) {
    size_t offset;
    unsigned int seen = 0;
    uint32_t parsed_handle = 0;

    if (handle == NULL || !expose_qmi_wds_response_is_success(packet,
            packet_length, EXPOSE_QMI_WDS_START_NETWORK))
        return -1;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);

        offset += 3u;
        if (type == 0x01u) {
            if (seen++ != 0u || value_length != 4u) return -1;
            parsed_handle = expose_qmi_wds_le32(packet + offset);
        }
        offset += value_length;
    }
    if (seen != 1u || parsed_handle == 0u) return -1;
    *handle = parsed_handle;
    return 0;
}

/*
 * Require the one-byte WDS connection-status TLV exactly once. Oversized,
 * duplicate, absent, or partially framed status evidence is non-credit.
 *
 * @ref LLP 0157#17b-phone-call — usable cellular data is independently
 * required before, during, and after the native call.
 */
static inline int expose_qmi_wds_parse_connection_status(
        const uint8_t *packet, size_t packet_length, uint8_t *status) {
    size_t offset;
    unsigned int seen = 0;

    if (status == NULL || !expose_qmi_wds_response_is_success(packet,
            packet_length, EXPOSE_QMI_WDS_GET_PACKET_SERVICE_STATUS))
        return -1;
    *status = 0xffu;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);

        offset += 3u;
        if (type == 0x01u) {
            if (seen != 0u || value_length != 1u) return -1;
            *status = packet[offset];
            seen++;
        }
        offset += value_length;
    }
    return seen == 1u ? 0 : -1;
}

static inline int expose_qmi_wds_parse_status_indication(
        const uint8_t *packet, size_t packet_length,
        struct expose_qmi_wds_status_indication *status) {
    struct expose_qmi_wds_status_indication parsed = { 0 };
    size_t offset;
    unsigned int status_seen = 0;
    unsigned int basic_seen = 0;
    unsigned int verbose_seen = 0;
    unsigned int family_seen = 0;
    unsigned int bearer_seen = 0;
    uint16_t basic_reason = 0;
    uint16_t verbose_type = 0;
    int16_t verbose_reason = 0;

    if (status == NULL || !expose_qmi_wire_has_envelope(packet,
            packet_length, 0x04u,
            EXPOSE_QMI_WDS_GET_PACKET_SERVICE_STATUS))
        return -1;
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);
        const uint8_t *value = packet + offset + 3u;

        offset += 3u;
        if (type == 0x01u) {
            if (status_seen++ != 0u || value_length != 2u) return -1;
            parsed.status = value[0];
            parsed.reconfiguration_required = value[1];
        } else if (type == 0x10u) {
            if (basic_seen++ != 0u || value_length != 2u) return -1;
            basic_reason = expose_qmi_wire_le16(value);
        } else if (type == 0x11u) {
            uint16_t encoded_reason;

            if (verbose_seen++ != 0u || value_length != 4u) return -1;
            verbose_type = expose_qmi_wire_le16(value);
            encoded_reason = expose_qmi_wire_le16(value + 2u);
            verbose_reason = encoded_reason <= 0x7fffu ?
                (int16_t)encoded_reason :
                (int16_t)((int32_t)encoded_reason - 0x10000);
        } else if (type == 0x12u) {
            if (family_seen++ != 0u || value_length != 1u) return -1;
            parsed.family = value[0];
            parsed.family_present = 1;
        } else if (type == 0x14u) {
            if (bearer_seen++ != 0u || value_length != 1u) return -1;
            parsed.bearer_id = value[0];
            parsed.bearer_id_present = 1;
        }
        offset += value_length;
    }
    if (status_seen != 1u || basic_seen > 1u || verbose_seen > 1u ||
            family_seen > 1u || bearer_seen > 1u)
        return -1;
    if (basic_seen != 0u && verbose_seen != 0u)
        parsed.cause_shape = EXPOSE_QMI_WDS_CAUSE_SHAPE_BOTH;
    else if (basic_seen != 0u)
        parsed.cause_shape = EXPOSE_QMI_WDS_CAUSE_SHAPE_BASIC;
    else if (verbose_seen != 0u)
        parsed.cause_shape = EXPOSE_QMI_WDS_CAUSE_SHAPE_VERBOSE;
    else
        parsed.cause_shape = EXPOSE_QMI_WDS_CAUSE_SHAPE_NONE;
    parsed.basic_end = basic_seen != 0u ?
        expose_qmi_wds_basic_end_project(basic_reason) :
        EXPOSE_QMI_WDS_BASIC_END_ABSENT;
    parsed.verbose_type = verbose_seen != 0u ?
        expose_qmi_wds_verbose_type_project(verbose_type) :
        EXPOSE_QMI_WDS_VERBOSE_TYPE_ABSENT;
    parsed.verbose_end = verbose_seen != 0u ?
        expose_qmi_wds_verbose_end_project(verbose_type, verbose_reason) :
        EXPOSE_QMI_WDS_VERBOSE_END_ABSENT;
    *status = parsed;
    return 0;
}

/*
 * Admit one or more strict CONNECTED indications for a selected WDS family.
 * Family omission is allowed by the wire grammar, but an explicit family
 * must match. Every malformed, non-CONNECTED, reconfiguration, or wrong-
 * family indication poisons the observation permanently; repeated valid
 * CONNECTED indications are continuity rather than a second credit. The
 * retained state distinguishes unknown, disconnected, suspended,
 * authenticating, reserved, and mixed transitions without retaining bytes.
 *
 * The helper retains only bounded semantic state; bearer IDs and packet bytes
 * never cross this interface.
 *
 * @ref LLP 0157#17b-phone-call — the N-CLEAR IMS discriminator compares an
 * active status request with a fail-closed passive indication observation.
 */
static inline enum expose_qmi_wds_status_class
expose_qmi_wds_status_classify(uint8_t status) {
    switch (status) {
    case EXPOSE_QMI_WDS_CONNECTION_STATUS_UNKNOWN:
        return EXPOSE_QMI_WDS_STATUS_CLASS_UNKNOWN;
    case EXPOSE_QMI_WDS_CONNECTION_STATUS_DISCONNECTED:
        return EXPOSE_QMI_WDS_STATUS_CLASS_DISCONNECTED;
    case EXPOSE_QMI_WDS_CONNECTION_STATUS_SUSPENDED:
        return EXPOSE_QMI_WDS_STATUS_CLASS_SUSPENDED;
    case EXPOSE_QMI_WDS_CONNECTION_STATUS_AUTHENTICATING:
        return EXPOSE_QMI_WDS_STATUS_CLASS_AUTHENTICATING;
    default:
        return EXPOSE_QMI_WDS_STATUS_CLASS_RESERVED;
    }
}

static inline int expose_qmi_wds_monotonic_accept(
        struct expose_qmi_wds_connected_observation *state,
        int64_t monotonic_ms) {
    if (state == NULL || monotonic_ms < 0 ||
            (state->first_connected_ms_present != 0u &&
             (state->first_connected_ms < 0 ||
              monotonic_ms < state->first_connected_ms)) ||
            (state->last_monotonic_ms_present != 0u &&
             (state->last_monotonic_ms < 0 ||
              monotonic_ms < state->last_monotonic_ms)))
        return -1;
    state->last_monotonic_ms = monotonic_ms;
    state->last_monotonic_ms_present = 1u;
    return 0;
}

/*
 * Give active status responses and passive indications the same CONNECTED-age
 * origin. The first valid monotonic timestamp is immutable, and later credit
 * cannot erase a sticky transition or failure.
 *
 * @ref LLP 0157#17b-phone-call — matched arms use one bounded bearer-age
 * definition even though their CONNECTED evidence arrives on different paths.
 */
static inline int expose_qmi_wds_connected_credit(
        struct expose_qmi_wds_connected_observation *state,
        int64_t monotonic_ms) {
    if (expose_qmi_wds_monotonic_accept(state, monotonic_ms) != 0)
        return -1;
    if (state->first_connected_ms_present == 0u) {
        state->first_connected_ms = monotonic_ms;
        state->first_connected_ms_present = 1u;
    }
    state->seen = 1u;
    state->current_connected = 1u;
    if (state->transition_seen != 0u)
        state->recovered_after_transition = 1u;
    return 0;
}

static inline int expose_qmi_wds_first_nonconnected_age(
        const struct expose_qmi_wds_connected_observation *state,
        uint64_t *age_ms) {
    if (state == NULL || age_ms == NULL) return -1;
    *age_ms = 0u;
    if (state->first_nonconnected_age_present == 0u) return 0;
    if (state->first_connected_ms_present == 0u ||
            state->transition_seen == 0u)
        return -1;
    *age_ms = state->first_nonconnected_age_ms;
    return 1;
}

static inline const char *expose_qmi_wds_first_nonconnected_age_bucket_name(
        const struct expose_qmi_wds_connected_observation *state) {
    static const char *const names[] = {
        "0", "1", "2", "3", "4", "5", "6", "7",
        "8", "9", "10", "11", "12", "13", "14", "15",
        "16", "17", "18", "19", "20", "21", "22", "23",
    };
    uint64_t age_ms;
    int present = expose_qmi_wds_first_nonconnected_age(state, &age_ms);

    if (present < 0) return NULL;
    if (present == 0) return "absent";
    age_ms /= 5000u;
    return age_ms < 24u ? names[age_ms] : "24plus";
}

static inline const char *expose_qmi_wds_final_age_3s_bucket_name(
        const struct expose_qmi_wds_connected_observation *state) {
    static const char *const names[] = {
        "0", "1", "2", "3", "4", "5", "6", "7",
        "8", "9", "10", "11", "12", "13", "14", "15",
    };
    uint64_t age_ms;

    if (state == NULL) return NULL;
    if (state->first_nonconnected_final_age_present == 0u) return "absent";
    if (state->final_observation_start_ms_present == 0u ||
            state->transition_seen == 0u)
        return NULL;
    age_ms = state->first_nonconnected_final_age_ms / 3000u;
    return age_ms < 16u ? names[age_ms] : "16plus";
}

static inline int expose_qmi_wds_final_observation_start(
        struct expose_qmi_wds_connected_observation *state,
        int64_t monotonic_ms) {
    if (state == NULL || state->final_observation_start_ms_present != 0u ||
            state->seen != 1u || state->current_connected != 1u ||
            state->failed != 0 || state->transition_seen != 0u ||
            expose_qmi_wds_monotonic_accept(state, monotonic_ms) != 0)
        return -1;
    state->final_observation_start_ms = monotonic_ms;
    state->final_observation_start_ms_present = 1u;
    return 0;
}

static inline const char *expose_qmi_wds_final_observation_strategy_name(
        enum expose_qmi_wds_final_observation_strategy strategy) {
    switch (strategy) {
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_PAIRED_IMSA:
        return "paired-imsa-16x3s";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_QUIET_WDS_RX:
        return "quiet-wds-rx-16x3s";
    default:
        return NULL;
    }
}

static inline const char *expose_qmi_wds_final_observation_boundary_name(
        enum expose_qmi_wds_final_observation_boundary boundary) {
    switch (boundary) {
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_ENTRY:
        return "entry";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_START:
        return "slot-start";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_SLOT_POST_SUBSLOTS:
        return "slot-post-subslots";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_BOUNDARY_WINDOW_END:
        return "window-end";
    default:
        return NULL;
    }
}

static inline const char *expose_qmi_wds_final_observation_invalid_name(
        enum expose_qmi_wds_final_observation_invalid_reason reason) {
    switch (reason) {
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_PREREQUISITE:
        return "prerequisite";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_CLOCK:
        return "clock";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_DEADLINE:
        return "deadline";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_WDS_DRAIN:
        return "wds-drain";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_WDS_CONTINUITY:
        return "wds-continuity";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_IMSA_DRAIN:
        return "imsa-drain";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_REGISTRATION_QUERY:
        return "registration-query";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_VOICE_QUERY:
        return "voice-query";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_TRANSACTION:
        return "transaction";
    case EXPOSE_QMI_WDS_FINAL_OBSERVATION_INVALID_OBSERVER:
        return "observer";
    default:
        return NULL;
    }
}

static inline const char *expose_qmi_wds_final_observation_failed_check_name(
        enum expose_qmi_wds_final_observation_failed_check check) {
    switch (check) {
    case EXPOSE_QMI_WDS_FINAL_CHECK_NONE:
        return "none";
    case EXPOSE_QMI_WDS_FINAL_CHECK_INTERNAL_CONTRACT:
        return "internal-contract";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_SYSHEALTH:
        return "bootstrap-init-syshealth";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_TIME_SYNC:
        return "bootstrap-init-time-sync";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_PDC_PRIMARY:
        return "bootstrap-init-pdc-primary";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_PDC_SECONDARY:
        return "bootstrap-init-pdc-secondary";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_PDC_QMS:
        return "bootstrap-init-pdc-qms";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_VOICE_GLOBAL:
        return "bootstrap-init-voice-global";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_VOICE_SECONDARY:
        return "bootstrap-init-voice-secondary";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_VOICE_PRIMARY:
        return "bootstrap-init-voice-primary";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_IMSS_PRIMARY:
        return "bootstrap-init-imss-primary";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_IMSS_SECONDARY:
        return "bootstrap-init-imss-secondary";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_IMSA:
        return "bootstrap-init-imsa";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_DFS_WATCH:
        return "bootstrap-init-dfs-watch";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_NAS_PRIMARY:
        return "bootstrap-init-nas-primary";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_NAS_SECONDARY:
        return "bootstrap-init-nas-secondary";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_WDS_PRIMARY:
        return "bootstrap-init-wds-primary";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_WDS_SECONDARY:
        return "bootstrap-init-wds-secondary";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_DSD_SECONDARY:
        return "bootstrap-init-dsd-secondary";
    case EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_DSD_PRIMARY:
        return "bootstrap-init-dsd-primary";
    case EXPOSE_QMI_WDS_FINAL_CHECK_DATA_DPM:
        return "uim-data-plane-dpm";
    case EXPOSE_QMI_WDS_FINAL_CHECK_DATA_WDA:
        return "uim-data-plane-wda";
    case EXPOSE_QMI_WDS_FINAL_CHECK_DATA_IPA:
        return "uim-data-plane-ipa";
    case EXPOSE_QMI_WDS_FINAL_CHECK_UIM_PRIMARY:
        return "uim-data-plane-uim-primary";
    case EXPOSE_QMI_WDS_FINAL_CHECK_UIM_QUERY:
        return "uim-data-plane-uim-query";
    case EXPOSE_QMI_WDS_FINAL_CHECK_UIM_PROVISIONING:
        return "uim-data-plane-provisioning";
    case EXPOSE_QMI_WDS_FINAL_CHECK_DATA_DMS:
        return "uim-data-plane-dms";
    case EXPOSE_QMI_WDS_FINAL_CHECK_IMS_IMSS_REBIND:
        return "ims-owner-dfs-imss-rebind";
    case EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DSD_SECONDARY_REBIND:
        return "ims-owner-dfs-dsd-secondary-rebind";
    case EXPOSE_QMI_WDS_FINAL_CHECK_IMS_ADMIN_WDS:
        return "ims-owner-dfs-admin-wds";
    case EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DSD_PRIMARY_REBIND:
        return "ims-owner-dfs-dsd-primary-rebind";
    case EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DSD:
        return "ims-owner-dfs-dsd-ims";
    case EXPOSE_QMI_WDS_FINAL_CHECK_IMS_CONTROL:
        return "ims-owner-dfs-control";
    case EXPOSE_QMI_WDS_FINAL_CHECK_IMS_WDS:
        return "ims-owner-dfs-wds";
    case EXPOSE_QMI_WDS_FINAL_CHECK_IMS_QOS_INVARIANT:
        return "ims-owner-dfs-qos-invariant";
    case EXPOSE_QMI_WDS_FINAL_CHECK_IMS_LINK_OBSERVER:
        return "ims-owner-dfs-link-observer";
    case EXPOSE_QMI_WDS_FINAL_CHECK_IMS_WDS_POLICY:
        return "ims-owner-dfs-wds-policy";
    case EXPOSE_QMI_WDS_FINAL_CHECK_IMS_IPA_FILTER:
        return "ims-owner-dfs-ipa-filter";
    case EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DFS_POLICY:
        return "ims-owner-dfs-policy";
    case EXPOSE_QMI_WDS_FINAL_CHECK_POST_DFS_SETTINGS_LINK:
        return "post-dfs-settings-link";
    case EXPOSE_QMI_WDS_FINAL_CHECK_PRE_WINDOW_COMPLETE:
        return "pre-window-incomplete";
    case EXPOSE_QMI_WDS_FINAL_CHECK_PRE_DFS_SOCKET_PREPARE:
        return "pre-window-dfs-socket-prepare";
    case EXPOSE_QMI_WDS_FINAL_CHECK_PRE_DFS_SOCKET_QUERY:
        return "pre-window-dfs-socket-query";
    case EXPOSE_QMI_WDS_FINAL_CHECK_POST_GENERAL_WDS:
        return "post-general-wds";
    case EXPOSE_QMI_WDS_FINAL_CHECK_POST_NAS_HEALTH:
        return "post-nas-health";
    case EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMSA_FD:
        return "entry-imsa-fd";
    case EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMS_WDS_FD:
        return "entry-ims-wds-fd";
    case EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMSA_TRANSACTION_EXACT:
        return "entry-imsa-transaction-mismatch";
    case EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMS_WDS_TRANSACTION_8:
        return "entry-ims-wds-transaction-not-8";
    case EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_SEEN:
        return "entry-observer-unseen";
    case EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_TRANSITION:
        return "entry-observer-transition";
    case EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_MALFORMED:
        return "entry-observer-malformed";
    case EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_RECONFIGURATION:
        return "entry-observer-reconfiguration";
    case EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_WRONG_FAMILY:
        return "entry-observer-wrong-family";
    case EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_FAILED:
        return "entry-observer-failed";
    case EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_CURRENT:
        return "entry-observer-not-current";
    default:
        return NULL;
    }
}

static inline enum expose_qmi_wds_final_observation_failed_check
expose_qmi_wds_final_observation_first_failed_check(
        const struct expose_qmi_wds_final_observation_contract *contract) {
#define EXPOSE_FINAL_REQUIRE(member, failure) \
    do { if (contract->member != 1u) return failure; } while (0)
    if (contract == NULL)
        return EXPOSE_QMI_WDS_FINAL_CHECK_INTERNAL_CONTRACT;
    EXPOSE_FINAL_REQUIRE(bootstrap_syshealth_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_SYSHEALTH);
    EXPOSE_FINAL_REQUIRE(bootstrap_time_sync_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_TIME_SYNC);
    EXPOSE_FINAL_REQUIRE(bootstrap_pdc_primary_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_PDC_PRIMARY);
    EXPOSE_FINAL_REQUIRE(bootstrap_pdc_secondary_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_PDC_SECONDARY);
    EXPOSE_FINAL_REQUIRE(bootstrap_pdc_qms_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_PDC_QMS);
    EXPOSE_FINAL_REQUIRE(bootstrap_voice_global_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_VOICE_GLOBAL);
    EXPOSE_FINAL_REQUIRE(bootstrap_voice_secondary_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_VOICE_SECONDARY);
    EXPOSE_FINAL_REQUIRE(bootstrap_voice_primary_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_VOICE_PRIMARY);
    EXPOSE_FINAL_REQUIRE(bootstrap_imss_primary_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_IMSS_PRIMARY);
    EXPOSE_FINAL_REQUIRE(bootstrap_imss_secondary_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_IMSS_SECONDARY);
    EXPOSE_FINAL_REQUIRE(bootstrap_imsa_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_IMSA);
    EXPOSE_FINAL_REQUIRE(bootstrap_dfs_watch_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_DFS_WATCH);
    EXPOSE_FINAL_REQUIRE(bootstrap_nas_primary_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_NAS_PRIMARY);
    EXPOSE_FINAL_REQUIRE(bootstrap_nas_secondary_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_NAS_SECONDARY);
    EXPOSE_FINAL_REQUIRE(bootstrap_wds_primary_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_WDS_PRIMARY);
    EXPOSE_FINAL_REQUIRE(bootstrap_wds_secondary_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_WDS_SECONDARY);
    EXPOSE_FINAL_REQUIRE(bootstrap_dsd_secondary_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_DSD_SECONDARY);
    EXPOSE_FINAL_REQUIRE(bootstrap_dsd_primary_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_BOOTSTRAP_DSD_PRIMARY);
    EXPOSE_FINAL_REQUIRE(data_dpm_ok, EXPOSE_QMI_WDS_FINAL_CHECK_DATA_DPM);
    EXPOSE_FINAL_REQUIRE(data_wda_ok, EXPOSE_QMI_WDS_FINAL_CHECK_DATA_WDA);
    EXPOSE_FINAL_REQUIRE(data_ipa_ok, EXPOSE_QMI_WDS_FINAL_CHECK_DATA_IPA);
    EXPOSE_FINAL_REQUIRE(uim_primary_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_UIM_PRIMARY);
    EXPOSE_FINAL_REQUIRE(uim_query_ok, EXPOSE_QMI_WDS_FINAL_CHECK_UIM_QUERY);
    EXPOSE_FINAL_REQUIRE(uim_provisioning_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_UIM_PROVISIONING);
    EXPOSE_FINAL_REQUIRE(data_dms_ok, EXPOSE_QMI_WDS_FINAL_CHECK_DATA_DMS);
    EXPOSE_FINAL_REQUIRE(ims_imss_rebind_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_IMS_IMSS_REBIND);
    EXPOSE_FINAL_REQUIRE(ims_dsd_secondary_rebind_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DSD_SECONDARY_REBIND);
    EXPOSE_FINAL_REQUIRE(ims_admin_wds_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_IMS_ADMIN_WDS);
    EXPOSE_FINAL_REQUIRE(ims_dsd_primary_rebind_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DSD_PRIMARY_REBIND);
    EXPOSE_FINAL_REQUIRE(ims_dsd_ok, EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DSD);
    EXPOSE_FINAL_REQUIRE(ims_control_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_IMS_CONTROL);
    EXPOSE_FINAL_REQUIRE(ims_wds_ok, EXPOSE_QMI_WDS_FINAL_CHECK_IMS_WDS);
    EXPOSE_FINAL_REQUIRE(ims_qos_invariant_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_IMS_QOS_INVARIANT);
    EXPOSE_FINAL_REQUIRE(ims_link_observer_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_IMS_LINK_OBSERVER);
    EXPOSE_FINAL_REQUIRE(ims_wds_policy_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_IMS_WDS_POLICY);
    EXPOSE_FINAL_REQUIRE(ims_ipa_filter_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_IMS_IPA_FILTER);
    EXPOSE_FINAL_REQUIRE(ims_dfs_policy_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_IMS_DFS_POLICY);
    EXPOSE_FINAL_REQUIRE(post_dfs_settings_link_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_POST_DFS_SETTINGS_LINK);
    EXPOSE_FINAL_REQUIRE(pre_window_complete,
        EXPOSE_QMI_WDS_FINAL_CHECK_PRE_WINDOW_COMPLETE);
    EXPOSE_FINAL_REQUIRE(pre_dfs_socket_prepare_skipped,
        EXPOSE_QMI_WDS_FINAL_CHECK_PRE_DFS_SOCKET_PREPARE);
    EXPOSE_FINAL_REQUIRE(pre_dfs_socket_query_skipped,
        EXPOSE_QMI_WDS_FINAL_CHECK_PRE_DFS_SOCKET_QUERY);
    EXPOSE_FINAL_REQUIRE(post_general_wds_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_POST_GENERAL_WDS);
    EXPOSE_FINAL_REQUIRE(post_nas_health_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_POST_NAS_HEALTH);
    EXPOSE_FINAL_REQUIRE(entry_imsa_fd_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMSA_FD);
    EXPOSE_FINAL_REQUIRE(entry_ims_wds_fd_ok,
        EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMS_WDS_FD);
    EXPOSE_FINAL_REQUIRE(entry_imsa_transaction_exact,
        EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMSA_TRANSACTION_EXACT);
    EXPOSE_FINAL_REQUIRE(entry_ims_wds_transaction_8,
        EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_IMS_WDS_TRANSACTION_8);
    EXPOSE_FINAL_REQUIRE(entry_observer_seen,
        EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_SEEN);
    EXPOSE_FINAL_REQUIRE(entry_observer_no_transition,
        EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_TRANSITION);
    EXPOSE_FINAL_REQUIRE(entry_observer_not_malformed,
        EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_MALFORMED);
    EXPOSE_FINAL_REQUIRE(entry_observer_no_reconfiguration,
        EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_RECONFIGURATION);
    EXPOSE_FINAL_REQUIRE(entry_observer_right_family,
        EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_WRONG_FAMILY);
    EXPOSE_FINAL_REQUIRE(entry_observer_not_failed,
        EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_FAILED);
    EXPOSE_FINAL_REQUIRE(entry_observer_current,
        EXPOSE_QMI_WDS_FINAL_CHECK_ENTRY_OBSERVER_CURRENT);
#undef EXPOSE_FINAL_REQUIRE
    return EXPOSE_QMI_WDS_FINAL_CHECK_NONE;
}

static inline int expose_qmi_wds_final_observation_offset_ms(
        unsigned int slot, unsigned int subslot_ms, uint32_t *offset_ms) {
    uint64_t offset;

    if (offset_ms == NULL || slot > EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS ||
            subslot_ms > EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOT_MS ||
            (slot == EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOTS &&
             subslot_ms != 0u))
        return -1;
    offset = (uint64_t)slot * EXPOSE_QMI_WDS_FINAL_OBSERVATION_SLOT_MS +
        subslot_ms;
    if (offset > EXPOSE_QMI_WDS_FINAL_OBSERVATION_WINDOW_MS)
        return -1;
    *offset_ms = (uint32_t)offset;
    return 0;
}

static inline int expose_qmi_wds_connected_observe(
        struct expose_qmi_wds_connected_observation *state,
        const uint8_t *packet, size_t packet_length,
        uint8_t required_family, int64_t monotonic_ms) {
    struct expose_qmi_wds_status_indication status;
    enum expose_qmi_wds_status_class status_class;

    if (expose_qmi_wds_monotonic_accept(state, monotonic_ms) != 0)
        return -1;
    if (expose_qmi_wds_parse_status_indication(packet, packet_length,
            &status) != 0) {
        state->failed = 1;
        state->malformed_seen = 1u;
        if (state->failure == EXPOSE_QMI_WDS_CONNECTED_FAILURE_NONE)
            state->failure = EXPOSE_QMI_WDS_CONNECTED_FAILURE_MALFORMED;
        return 0;
    }
    if (status.status != EXPOSE_QMI_WDS_CONNECTION_STATUS_CONNECTED) {
        status_class = expose_qmi_wds_status_classify(status.status);
        if (state->transition_seen == 0u) {
            state->transition_class = status_class;
            state->first_nonconnected_cause_shape = status.cause_shape;
            state->first_nonconnected_basic_end = status.basic_end;
            state->first_nonconnected_verbose_type = status.verbose_type;
            state->first_nonconnected_verbose_end = status.verbose_end;
            if (state->first_connected_ms_present != 0u) {
                state->first_nonconnected_age_ms = (uint64_t)
                    (monotonic_ms - state->first_connected_ms);
                state->first_nonconnected_age_present = 1u;
            }
            if (state->final_observation_start_ms_present != 0u) {
                state->first_nonconnected_final_age_ms = (uint64_t)
                    (monotonic_ms - state->final_observation_start_ms);
                state->first_nonconnected_final_age_present = 1u;
            }
        } else if (state->transition_class != status_class) {
            state->transition_class = EXPOSE_QMI_WDS_STATUS_CLASS_MIXED;
        }
        state->transition_seen = 1u;
        state->current_connected = 0u;
        state->failed = 1;
        if (state->failure == EXPOSE_QMI_WDS_CONNECTED_FAILURE_NONE)
            state->failure = EXPOSE_QMI_WDS_CONNECTED_FAILURE_NOT_CONNECTED;
    } else if (expose_qmi_wds_connected_credit(state, monotonic_ms) != 0) {
        return -1;
    }
    if (status.reconfiguration_required != 0u) {
        state->reconfiguration_seen = 1u;
        state->failed = 1;
        if (state->failure == EXPOSE_QMI_WDS_CONNECTED_FAILURE_NONE)
            state->failure = EXPOSE_QMI_WDS_CONNECTED_FAILURE_RECONFIGURATION;
    }
    if (status.family_present && status.family != required_family) {
        state->wrong_family_seen = 1u;
        state->failed = 1;
        if (state->failure == EXPOSE_QMI_WDS_CONNECTED_FAILURE_NONE)
            state->failure = EXPOSE_QMI_WDS_CONNECTED_FAILURE_WRONG_FAMILY;
    }
    return 0;
}

/*
 * Collapse only public observer state and local wait failures to a closed
 * passive-boundary category. The caller retains the boundary separately and
 * never emits errno, packet contents, endpoint identity, or bearer identity.
 *
 * @ref LLP 0157#17b-phone-call — a missing passive CONNECTED indication is
 * infrastructure evidence, not a fabricated later bearer transition.
 */
static inline enum expose_qmi_wds_passive_connect_result
expose_qmi_wds_passive_observation_result(
        const struct expose_qmi_wds_connected_observation *observation) {
    if (observation == NULL)
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT;
    switch (observation->failure) {
    case EXPOSE_QMI_WDS_CONNECTED_FAILURE_MALFORMED:
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_MALFORMED;
    case EXPOSE_QMI_WDS_CONNECTED_FAILURE_NOT_CONNECTED:
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_NOT_CONNECTED;
    case EXPOSE_QMI_WDS_CONNECTED_FAILURE_RECONFIGURATION:
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_RECONFIGURATION;
    case EXPOSE_QMI_WDS_CONNECTED_FAILURE_WRONG_FAMILY:
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_WRONG_FAMILY;
    case EXPOSE_QMI_WDS_CONNECTED_FAILURE_NONE:
    default:
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT;
    }
}

static inline enum expose_qmi_wds_passive_connect_result
expose_qmi_wds_passive_wait_result(int wait_error) {
    if (wait_error == ETIMEDOUT)
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_TIMEOUT;
    if (wait_error == EPROTO || wait_error == EMSGSIZE)
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_WIRE;
    return EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSPORT;
}

static inline enum expose_qmi_wds_passive_connect_result
expose_qmi_wds_passive_state_result(
        const struct expose_qmi_wds_connected_observation *observation,
        uint16_t next_transaction) {
    if (observation == NULL)
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT;
    if (observation->failed)
        return expose_qmi_wds_passive_observation_result(observation);
    if (observation->seen != 1u || observation->current_connected != 1u)
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT;
    if (next_transaction != 7u)
        return EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSACTION_INVARIANT;
    return EXPOSE_QMI_WDS_PASSIVE_CONNECT_OK;
}

static inline const char *expose_qmi_wds_passive_connect_result_name(
        enum expose_qmi_wds_passive_connect_result result) {
    switch (result) {
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_OK:
        return "ok";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_OWNER_SETUP:
        return "owner-setup";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_START_TRANSPORT:
        return "start-transport";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_START_RESULT:
        return "start-result";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_TIMEOUT:
        return "timeout";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_WIRE:
        return "wire";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSPORT:
        return "transport";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_MALFORMED:
        return "malformed";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_NOT_CONNECTED:
        return "not-connected";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_RECONFIGURATION:
        return "reconfiguration";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_WRONG_FAMILY:
        return "wrong-family";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_TRANSACTION_INVARIANT:
        return "transaction-invariant";
    case EXPOSE_QMI_WDS_PASSIVE_CONNECT_OBSERVER_INVARIANT:
        return "observer-invariant";
    default:
        return NULL;
    }
}

static inline const char *expose_qmi_wds_passive_connect_boundary_name(
        enum expose_qmi_wds_passive_connect_boundary boundary) {
    switch (boundary) {
    case EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_BEFORE_START:
        return "before-start";
    case EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_START_RESPONSE:
        return "start-response";
    case EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_START_RESPONSE_OBSERVER:
        return "start-response-observer";
    case EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_START_WAIT:
        return "post-start-wait";
    case EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_OBSERVATION:
        return "post-observation";
    default:
        return NULL;
    }
}

static inline unsigned int expose_qmi_wds_passive_connect_wait_started(
        enum expose_qmi_wds_passive_connect_boundary boundary) {
    return boundary == EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_START_WAIT ||
        boundary == EXPOSE_QMI_WDS_PASSIVE_BOUNDARY_POST_OBSERVATION;
}

/*
 * Consume every retained-client packet-service indication without aborting
 * the request that happened to receive it.  A malformed or discontinuous
 * indication is sticky evidence failure: a later CONNECTED packet cannot
 * rehabilitate the same six-phase data epoch.
 *
 * The return value deliberately means "packet drained", not "proof valid".
 * Callers inspect state->failed only after the matching QMI response has been
 * consumed, so an indication cannot orphan that transaction in the socket.
 *
 * @ref LLP 0157#17b-phone-call — data continuity must survive every observed
 * packet-service transition before, during, and after both calls.
 */
static inline int expose_qmi_wds_continuity_observe(
        struct expose_qmi_wds_continuity *state, const uint8_t *packet,
        size_t packet_length) {
    struct expose_qmi_wds_status_indication status;

    if (state == NULL || state->failed) return 0;
    if (expose_qmi_wds_parse_status_indication(packet, packet_length,
            &status) != 0 ||
            status.status != EXPOSE_QMI_WDS_CONNECTION_STATUS_CONNECTED ||
            status.reconfiguration_required != 0u ||
            (status.family_present && status.family != 4u) ||
            (status.bearer_id_present && state->bearer_id_present &&
             status.bearer_id != state->bearer_id)) {
        state->failed = 1;
        return 0;
    }
    if (status.bearer_id_present && !state->bearer_id_present) {
        state->bearer_id = status.bearer_id;
        state->bearer_id_present = 1;
    }
    state->indications_seen++;
    return 0;
}

static inline int expose_qmi_wds_parse_statistics(const uint8_t *packet,
        size_t packet_length, struct expose_qmi_wds_statistics *statistics) {
    size_t offset;
    unsigned int tx_packets_seen = 0;
    unsigned int rx_packets_seen = 0;
    unsigned int tx_bytes_seen = 0;
    unsigned int rx_bytes_seen = 0;

    if (statistics == NULL || !expose_qmi_wds_response_is_success(packet,
            packet_length, EXPOSE_QMI_WDS_GET_PACKET_STATISTICS))
        return -1;
    memset(statistics, 0, sizeof(*statistics));
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);
        const uint8_t *value;

        offset += 3u;
        value = packet + offset;
        if (type == 0x10u) {
            if (tx_packets_seen++ != 0u || value_length != 4u) return -1;
            statistics->tx_packets = expose_qmi_wds_le32(value);
        } else if (type == 0x11u) {
            if (rx_packets_seen++ != 0u || value_length != 4u) return -1;
            statistics->rx_packets = expose_qmi_wds_le32(value);
        } else if (type == 0x19u) {
            if (tx_bytes_seen++ != 0u || value_length != 8u) return -1;
            statistics->tx_bytes = expose_qmi_wds_le64(value);
        } else if (type == 0x1au) {
            if (rx_bytes_seen++ != 0u || value_length != 8u) return -1;
            statistics->rx_bytes = expose_qmi_wds_le64(value);
        }
        offset += value_length;
    }
    return tx_packets_seen == 1u && rx_packets_seen == 1u &&
        tx_bytes_seen == 1u && rx_bytes_seen == 1u ? 0 : -1;
}

static inline int expose_qmi_wds_statistics_increased(
        const struct expose_qmi_wds_statistics *before,
        const struct expose_qmi_wds_statistics *after) {
    return before != NULL && after != NULL &&
        after->tx_packets > before->tx_packets &&
        after->rx_packets > before->rx_packets &&
        after->tx_bytes > before->tx_bytes &&
        after->rx_bytes > before->rx_bytes;
}

static inline int expose_qmi_wds_build_current_settings_request(
        uint8_t *request, size_t request_capacity, size_t *request_length) {
    static const uint8_t exact_request[] = {
        0x10, 0x04, 0x00, 0x10, 0xa3, 0x00, 0x00,
    };

    if (request == NULL || request_length == NULL ||
            request_capacity < sizeof(exact_request))
        return -1;
    memcpy(request, exact_request, sizeof(exact_request));
    *request_length = sizeof(exact_request);
    return 0;
}

static inline int expose_qmi_wds_parse_ipv4_settings(const uint8_t *packet,
        size_t packet_length, struct expose_qmi_wds_ipv4_settings *settings) {
    size_t offset;
    unsigned int primary_dns_seen = 0;
    unsigned int secondary_dns_seen = 0;
    unsigned int address_seen = 0;
    unsigned int gateway_seen = 0;
    unsigned int netmask_seen = 0;
    unsigned int mtu_seen = 0;
    unsigned int family_seen = 0;

    if (settings == NULL || !expose_qmi_wds_response_is_success(packet,
            packet_length, EXPOSE_QMI_WDS_GET_CURRENT_SETTINGS))
        return -1;
    memset(settings, 0, sizeof(*settings));
    offset = EXPOSE_QMI_WIRE_HEADER_SIZE;
    while (offset < packet_length) {
        uint8_t type = packet[offset];
        uint16_t value_length = expose_qmi_wire_le16(packet + offset + 1u);
        const uint8_t *value;

        offset += 3u;
        value = packet + offset;
        if (type == 0x15u) {
            if (primary_dns_seen++ != 0u || value_length != 4u) return -1;
            settings->dns_primary = expose_qmi_wds_le32(value);
        } else if (type == 0x16u) {
            if (secondary_dns_seen++ != 0u || value_length != 4u) return -1;
            settings->dns_secondary = expose_qmi_wds_le32(value);
            settings->dns_secondary_present = 1;
        } else if (type == 0x1eu) {
            if (address_seen++ != 0u || value_length != 4u) return -1;
            settings->address = expose_qmi_wds_le32(value);
        } else if (type == 0x20u) {
            if (gateway_seen++ != 0u || value_length != 4u) return -1;
            settings->gateway = expose_qmi_wds_le32(value);
        } else if (type == 0x21u) {
            if (netmask_seen++ != 0u || value_length != 4u) return -1;
            settings->netmask = expose_qmi_wds_le32(value);
        } else if (type == 0x29u) {
            if (mtu_seen++ != 0u || value_length != 4u) return -1;
            settings->mtu = expose_qmi_wds_le32(value);
        } else if (type == 0x2bu) {
            if (family_seen++ != 0u || value_length != 1u || value[0] != 4u)
                return -1;
        }
        offset += value_length;
    }
    return primary_dns_seen == 1u && secondary_dns_seen <= 1u &&
        address_seen == 1u && gateway_seen == 1u && netmask_seen == 1u &&
        mtu_seen == 1u && family_seen == 1u ? 0 : -1;
}

#endif
