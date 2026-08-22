#!/usr/bin/env python3
"""Create or verify one closed N-CLEAR no-dial diagnostic admission.

The admission is an out-of-band trust anchor for the unattended runner.  It
binds the temporary boot image to the exact native binary, source/recipe,
builder inputs, privacy reducer, runner, and verifier that are allowed to see
the ACM stream.  It contains no modem output or subscriber/counterpart data.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys


SCHEMA = "nclear-rung17b-ims-diagnostic-admission-v37"
BUILTIN_INITRAMFS_MTIME_EPOCH = "1755302689"
BUILTIN_INITRAMFS_ENTRY_COUNT = 207
BUILTIN_INITRAMFS_REGULAR_FILE_COUNT = 197
BUILTIN_INITRAMFS_TOPOLOGY_SHA256 = (
    "9aa09b3b707e71de8bc997c4a09bbf7b32f8f142c8e8c9f20164b5d9496c6127"
)
BASE_KERNEL_COMMIT = "3637f4904cf55eb3e7eccb9d747d754a4e199740"
EXPERIMENT = (
    "post-dfs-wms-transport-registration-query-quiet-pre-no-dial-read-only"
)
EXPERIMENTS = {
    EXPERIMENT: {
        "ims_owner_connected_indication_required": 1,
        "ims_owner_connection_status_request_count": 0,
        "ims_owner_immediate_settings_transaction": 0,
        "ims_owner_link_configuration_phase": "post-dfs",
        "ims_owner_post_dfs_settings_transaction": 7,
        "ims_owner_post_dfs_settings_request_count": 1,
        "ims_owner_total_settings_request_count": 1,
        "wds_policy_settings_request_count": 0,
    },
}
NAS_TAIL_STRATEGY = "reserve-nas-tail-24"
NAS_TAIL_SAFETY = {
    "nas_action_strategy": NAS_TAIL_STRATEGY,
    "nas_tail_transactions_reserved": 25,
    "nas_tail_requests": 0,
    "nas_tail_responses": 0,
    "nas_total_requests_sent": 5,
    "nas_total_responses": 5,
}
# @ref LLP 0157#v29-a0-plus63000-nas-owner-lifetime-discriminator — the late
# liveness package is fixed to its reserve/no-send arm while the owner-close
# boundary alone varies.
IMS_LINK_LIVENESS_STRATEGY = "reserve-late-ims-rs-once"
IMS_LINK_LIVENESS_SAFETY = {
    "ims_link_liveness_packets_reserved": 1,
    "ims_link_liveness_packets_sent": 0,
    "ims_link_liveness_send_successes": 0,
}
NAS_OWNER_LIFETIME_STRATEGY = "close-nas-owner-at-cutoff"
NAS_OWNER_LIFETIME_SAFETY = {
    "nas_owner_lifetime_close_at_cutoff_strategy": 1,
    "nas_owner_lifetime_retain_through_continuity_strategy": 0,
    "nas_owner_lifetime_cutoff_terminal": 1,
    "nas_owner_lifetime_deadline_met": 1,
    "nas_owner_lifetime_entry_wds_drains": 1,
    "nas_owner_lifetime_owner_closed_at_cutoff": 1,
    "nas_owner_lifetime_owner_retained_at_cutoff": 0,
    "nas_owner_lifetime_owner_released_after_continuity": 0,
    "nas_owner_lifetime_total_close_calls": 1,
}
# @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
# — vary only whether transaction 8 is locally reserved or sent as the exact
# second Start request on the already-bound IMS WDS owner.
IMS_WDS_SECOND_START_RESERVE_STRATEGY = (
    "reserve-second-same-owner-ims-wds-start"
)
IMS_WDS_SECOND_START_SEND_STRATEGY = (
    "send-second-same-owner-ims-wds-start-once"
)
IMS_WDS_SECOND_START_STRATEGIES = {
    IMS_WDS_SECOND_START_RESERVE_STRATEGY: {
        "ims_wds_second_start_reserve_strategy": 1,
        "ims_wds_second_start_send_strategy": 0,
        "ims_wds_second_start_terminal": 1,
        "ims_wds_second_start_deadline_met": 1,
        "ims_wds_second_start_wds_drains": 2,
        "ims_wds_second_start_transactions_reserved": 1,
        "ims_wds_second_start_requests_sent": 0,
        "ims_wds_second_start_response_successes": 0,
        "ims_wds_second_start_accepted": 0,
    },
    IMS_WDS_SECOND_START_SEND_STRATEGY: {
        "ims_wds_second_start_reserve_strategy": 0,
        "ims_wds_second_start_send_strategy": 1,
        "ims_wds_second_start_terminal": 1,
        "ims_wds_second_start_deadline_met": 1,
        "ims_wds_second_start_wds_drains": 2,
        "ims_wds_second_start_transactions_reserved": 0,
        "ims_wds_second_start_requests_sent": 1,
        "ims_wds_second_start_response_successes": 1,
        "ims_wds_second_start_accepted": 1,
    },
}
NAS_AUTO_REGISTER_ORDER_PROJECTION = (
    "closed-checkpoint-subordinate-error-code-no-raw-v1"
)
STAGE0_PAYLOAD_COMPLETION_PROJECTION = (
    "pid1-exit-snapshot-control-done-consecutive-ticks-through10-eof-"
    "no-raw-v1"
)
NAS_OWNER_LIFETIME_PROJECTION = (
    "producer-a0-plus63000-clean-wds-close-vs-retain-through-continuity-"
    "no-raw-closed-v1"
)
IMS_WDS_SECOND_START_PROJECTION = (
    "same-owner-tx8-reserve-vs-accepted-start-a0-plus46000-two-drains-"
    "no-raw-closed-v1"
)
IMS_WDS_SECOND_START_ORDER_PROJECTION = (
    "closed-checkpoint-subordinate-error-code-no-raw-v1"
)
POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION = (
    "fixed-label-path-optional-missing-marker-or-stat-success-values-"
    "validated-dropped-no-raw-v1"
)
NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION = (
    "closed-checkpoint-subordinate-error-code-no-raw-v1"
)
NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION = (
    "closed-checkpoint-subordinate-error-code-source-ordered-first-failed-"
    "check-no-raw-v1"
)
POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION = (
    "fixed-status1-buffered-wait-command-failed-line79-payload-done-"
    "failures1-stage0-exit-status1-values-validated-dropped-no-raw-v1"
)
IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION = (
    "result1-error26-no-effect-result1-other-nonzero-error-noncanonical-"
    "rejected-pair-values-validated-dropped-no-raw-v1"
)
# @ref LLP 0157#17b-phone-call — v37 admits the sole newly observed stock
# pre-registration row only as one exact, value-dropping WMS projection.
WMS_TRANSPORT_REGISTRATION_PROJECTION = (
    "exact-service5-message004a-empty-request-success-after-post-dfs-link-"
    "before-imsa-pre-registration-value-dropped-no-raw-v1"
)
# @ref LLP 0157#v26-c0-plus110-late-ims-router-solicitation-discriminator — v26
# preserves the v24 host repair and v25 PRE projection around the late RS axis.
HOST_REDUCTION = {
    "bootstrap_nas_primary_projection": (
        "first-required-substep-qmi-error-class-detail-closed-v8"
    ),
    # @ref LLP 0157#images-157-and-158-outcomes-and-v24-acm-returned-transport-repair
    # — this is a host capture closure, not a producer/reducer grammar change.
    "acm_capture_completion_projection": (
        "returned-transport-after-acm-closed-v9"
    ),
    "acm_capture_completion_transport_contract": (
        "pinned-fastboot-or-full-exact-stock-after-acm-v1"
    ),
    "acm_capture_completion_requires_acm_observed": 1,
    "acm_capture_completion_descriptor_contract": (
        "full-stage0-descriptor-single-tty-v1"
    ),
    "acm_capture_completion_eof_policy": (
        "reader-0-or1-reenumerate-124-child-done-v1"
    ),
    "acm_capture_completion_default_deadline_seconds": 600,
    "acm_capture_completion_deadline_range_seconds": "240-600",
    "acm_capture_completion_modem_qmi_wire_delta": 0,
    "acm_capture_completion_treatment_schedule_delta": 0,
    "acm_capture_completion_raw_retention": "none",
    "cellular_done_invalid_projection": (
        "producer-marker-joined-closed-first-gate-pre-entry-blocker-"
        "ims-link-liveness-nas-owner-lifetime-ims-wds-second-start-no-raw-v5"
    ),
    "ims_link_liveness_projection": (
        "producer-c0-plus110-slot4-single-rs-no-raw-closed-v1"
    ),
    # @ref LLP 0157#v27-closed-nas-order-checkpoint-projection — replace the
    # non-attributable bare order code with one closed reducer checkpoint.
    "nas_auto_register_order_projection": NAS_AUTO_REGISTER_ORDER_PROJECTION,
    # @ref LLP 0157#v28-closed-pid1-payload-completion-tail-projection —
    # consume PID1's exact post-child ACM tail without exposing its dynamic
    # process/count fields in the public reducer output.
    "stage0_payload_completion_projection": (
        STAGE0_PAYLOAD_COMPLETION_PROJECTION
    ),
    # @ref LLP 0157#v29-a0-plus63000-nas-owner-lifetime-discriminator — join
    # one exact cutoff action to the sealed continuity endpoint without raw
    # owner traffic or timestamps.
    "nas_owner_lifetime_projection": NAS_OWNER_LIFETIME_PROJECTION,
    # @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
    # — validate and discard the second-Start wire detail before publishing a
    # closed endpoint projection.
    "ims_wds_second_start_projection": IMS_WDS_SECOND_START_PROJECTION,
    # @ref LLP 0157#v31-closed-ims-wds-second-start-order-checkpoint-projection
    # — classify the v30 code-only order surface without retaining the record
    # that failed the reducer's closed state relation.
    "ims_wds_second_start_order_projection": (
        IMS_WDS_SECOND_START_ORDER_PROJECTION
    ),
    # @ref LLP 0157#v32-post-qmi-wlan0-optional-stat-tail-normalization —
    # admit either the fixed optional-missing marker or one fully validated
    # stat-success record, then discard both its branch and field values.
    "post_qmi_wlan0_optional_stat_projection": (
        POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION
    ),
    # @ref LLP 0157#v33-closed-nas-auto-register-continuity-order-checkpoint-projection
    # — expose only a frozen checkpoint and caught finite subordinate error
    # code for the otherwise code-only continuity-order surface.
    "nas_auto_register_continuity_order_projection": (
        NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION
    ),
    # @ref LLP 0157#v34-closed-voice-gate-state-source-ordered-first-failed-check-projection
    # — refine only the composite voice-gate checkpoint into its first failed
    # closed state check while every producer body and value stays private.
    "nas_auto_register_voice_gate_state_projection": (
        NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION
    ),
    # @ref LLP 0157#v35-post-qmi-failed-buffered-wait-wrapper-tail-normalization
    # — join the held second-Start-invalid result to its one fixed optional
    # command-failure marker and exact failure-valued wrapper/PID1 tail.
    "post_qmi_cellular_failed_wait_tail_projection": (
        POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION
    ),
    # @ref LLP 0157#v36-privacy-closed-ims-wds-second-start-rejection-class-projection
    # — select the fresh producer-classified row grammar while retaining no
    # QMI result/error pair, handle, packet, or branch-local value.
    "ims_wds_second_start_rejection_class_projection": (
        IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION
    ),
    "wms_transport_registration_projection": (
        WMS_TRANSPORT_REGISTRATION_PROJECTION
    ),
    "producer_explicit_qmi_request_delta": 1,
    "producer_explicit_qmi_response_delta": 1,
    "producer_application_packet_delta": 0,
    "producer_owner_close_boundary_delta": 0,
    "producer_total_wire_delta": (
        "one-wms-transport-registration-query-request-response-v1"
    ),
    "raw_retention": "forbidden",
}
VERIFIER_OUTPUT_FILE_ROLES = (
    "boot_image",
    "build_identity",
    "reducer",
    "runner",
)
VERIFIER_OUTPUT_HOST_REDUCTION_KEYS = (
    "bootstrap_nas_primary_projection",
    "cellular_done_invalid_projection",
    "ims_link_liveness_projection",
    "nas_auto_register_order_projection",
    "stage0_payload_completion_projection",
    "nas_owner_lifetime_projection",
    "ims_wds_second_start_projection",
    "ims_wds_second_start_order_projection",
    "post_qmi_wlan0_optional_stat_projection",
    "nas_auto_register_continuity_order_projection",
    "nas_auto_register_voice_gate_state_projection",
    "post_qmi_cellular_failed_wait_tail_projection",
    "ims_wds_second_start_rejection_class_projection",
    "wms_transport_registration_projection",
)
VERIFIER_OUTPUT_LINE_COUNT = (
    len(VERIFIER_OUTPUT_FILE_ROLES)
    + len(VERIFIER_OUTPUT_HOST_REDUCTION_KEYS)
)
if (
    VERIFIER_OUTPUT_LINE_COUNT != 18
    or any(key not in HOST_REDUCTION for key in VERIFIER_OUTPUT_HOST_REDUCTION_KEYS)
):
    raise RuntimeError("v37 admission verifier output contract changed")
WMS_TRANSPORT_QUERY_SAFETY = {
    "wms_transport_query_strategy": "send-empty-once-post-dfs-pre-imsa",
    "wms_transport_query_service": 5,
    "wms_transport_query_message": "0x004a",
    "wms_transport_query_request_body_bytes": 0,
    "wms_transport_query_requests_sent": 1,
    "wms_transport_query_owner_retained_through_observation": 1,
}
COMMON_SAFETY = {
    "call_action": "compile-time-disabled",
    "cellular_ui_publication": "disabled-diagnostic",
    "dial_literal": "invalid-diagnostic-sentinel",
    "target": "diagnostic-none",
    "nas_action_terminal_failure_projection": (
        "closed-first-gate-pre-entry-blocker-ims-link-liveness-"
        "nas-owner-lifetime-ims-wds-second-start-no-raw-v5"
    ),
    "nas_action_terminal_failure_causal_behavior_delta": 0,
    "nas_action_terminal_failure_report_line_delta": 1,
    "nas_action_terminal_failure_success_report_line_delta": 0,
    "nas_action_terminal_failure_qmi_wire_delta": 0,
    "nas_action_terminal_failure_marker_family": (
        "nas-auto-register-cellular-done-invalid-v1"
    ),
    "nas_action_terminal_failure_field_order": (
        "cellular-done-invalid-21-field-order-v5"
    ),
    "nas_action_terminal_failure_field_count": 21,
    "nas_action_terminal_failure_emission_cardinality": (
        "exactly-one-on-projected-failure-otherwise-zero"
    ),
    "pre_window_entry_blocker_projection": (
        "first-blocking-prefix-closed-enum-v1"
    ),
    "pre_window_entry_blocker_field": "pre_window_entry_blocker",
    "pre_window_entry_blocker_field_position": "after-failed-gate-v1",
    "pre_window_entry_blocker_values": (
        "not-reached|ims-wds-prefix|dfs-policy-prefix|post-dfs-settings|none"
    ),
    "pre_window_entry_blocker_priority": (
        "ims-wds-prefix-then-dfs-policy-prefix-then-post-dfs-settings-v1"
    ),
    "pre_window_entry_blocker_report_field_delta": 1,
    "pre_window_entry_blocker_qmi_wire_delta": 0,
    "pre_window_entry_blocker_schedule_delta": 0,
    "pre_window_entry_blocker_owner_lifetime_delta": 0,
    "pre_window_entry_blocker_raw_retention": "none",
    "producer_behavior_delta_from_v18": 1,
    "qmi_tx_schedule_delta_from_v18": 1,
    "imsa_rx_indication_contract": (
        "registration-0x0023-service-0x0024-v1"
    ),
    "imsa_rx_allowlist_delta_from_v17": (
        "query-ids-0x0020-0x0021-to-indication-ids-0x0023-0x0024-v1"
    ),
    "imsa_rx_payload_retention": "none",
    "imsa_rx_unknown_invalid": 1,
    "imsa_rx_entry_failure_projection": "closed-class-count-v1",
    "imsa_pre_window_strategy": "quiet-imsa-rx-60x1s",
    "imsa_pre_window_causal_target": "fixed-quiet-receive-control-v1",
    "imsa_pre_window_causal_projection": "receive-only-pump-package-v1",
    "imsa_pre_window_schedule": "absolute-monotonic-v1",
    "imsa_pre_window_slots": 60,
    "imsa_pre_window_slot_ms": 1000,
    "imsa_pre_window_window_ms": 60000,
    "imsa_pre_window_request_deadline_ms": 900,
    "imsa_pre_window_max_lateness_ms": 100,
    "imsa_pre_window_imsa_entry_drain_count": 1,
    "imsa_pre_window_imsa_cutoff_drain_count": 60,
    "imsa_pre_window_imsa_drain_checkpoints": 61,
    "imsa_pre_window_imsa_indication_message_type": 4,
    "imsa_pre_window_imsa_entry_drain_indication_cap": 64,
    "imsa_pre_window_imsa_indication_cap_per_slot": 64,
    "imsa_pre_window_imsa_type4_cap_exhaustion": "invalid",
    "ims_wds_pre_window_entry_drain_count": 1,
    "ims_wds_pre_window_entry_required_clean": 1,
    "ims_wds_pre_window_cutoff_drain_count": 1,
    "ims_wds_pre_window_drain_count": 2,
    "ims_wds_pre_window_drain_iteration_cap": 64,
    "ims_wds_pre_window_drain_cap_exhaustion": "invalid",
    "ims_wds_pre_window_request_delta": 0,
    "ims_wds_pre_window_transaction_delta": 0,
    "ims_wds_pre_window_cutoff_offset_ms": 60000,
    "ims_wds_pre_window_max_lateness_ms": 100,
    "ims_wds_pre_window_event_time": "host-boundary-only",
    "ims_wds_pre_window_observation": "clean-entry-and-cutoff-rx-only-v1",
    "imsa_pre_window_endpoint_pump": "continues-after-response-v1",
    "imsa_pre_window_status_contract": (
        "complete0-infrastructure-invalid1-semantic-continuity-invalid2-"
        "not-attempted3-v1"
    ),
    "imsa_pre_window_failure_reachability": (
        "upstream-no-pre-status3-attempted-invalid-terminal-v1"
    ),
    "imsa_pre_window_registration_requests": 0,
    "imsa_pre_window_response_successes": 0,
    "imsa_pre_window_registration_present": 0,
    "imsa_pre_window_registration_nonzero": 0,
    "imsa_pre_window_initial_transaction": 3,
    "imsa_pre_window_transaction_delta": 0,
    "imsa_pre_window_final_transaction": 3,
    "imsa_pre_window_registration_observation": "not-performed",
    "imsa_pre_reverse_filter_prepare": "skipped",
    "imsa_pre_reverse_filter_query": "skipped",
    "imsa_pre_reverse_filter_owner": "forbidden",
    "post_pre_delay_schedule": "absolute-monotonic-v1",
    "post_pre_delay_ms": 8000,
    "post_pre_delay_deadline_offset_ms": 68000,
    "nas_tail_common_role": "fixed-reserve-no-send-supporting-schedule-v1",
    "nas_tail_projection": "fixed-reserve-transaction-6-through-30-no-send-v1",
    "nas_tail_fixed_transaction_6_reserved": 1,
    "nas_tail_fixed_transactions_7_30_reserved": 24,
    "nas_tail_reserved_transaction_count": 25,
    "nas_tail_fixed_request_wire_delta": 0,
    "nas_tail_fixed_response_wire_delta": 0,
    "nas_tail_cursor_delta": 0,
    "nas_tail_schedule_delta": 0,
    "nas_tail_receive_pump_delta": 0,
    "nas_tail_final_qmi_wire_delta": 0,
    "nas_tail_raw_retention": "none",
    "nas_action_requests_sent": 0,
    "nas_action_response_successes": 0,
    "nas_action_transactions_reserved": 1,
    "nas_action_schedule": "absolute-monotonic-7x9s-v1",
    "nas_action_slots": 7,
    "nas_action_slot_ms": 9000,
    "nas_action_request_window_ms": 900,
    "nas_action_rx_cutoff_ms": 1000,
    "nas_action_tail_cutoff_ms": 63000,
    "nas_action_total_continuity_horizon_ms": 111000,
    "nas_action_message": "nas-0x0022-initiate-network-register",
    "nas_action_tlv_hex": "01010001",
    "nas_action_common_prefix_requests": 5,
    "nas_action_common_prefix_bind_requests": 1,
    "nas_action_common_prefix_serving_requests": 1,
    "nas_action_common_prefix_aux_requests": 3,
    "nas_action_common_prefix_registration": "known-public-non-one-v1",
    "nas_action_initial_transaction": 1,
    "nas_action_axis_transaction": 6,
    "nas_tail_initial_transaction": 7,
    "nas_tail_final_transaction": 30,
    "nas_action_final_transaction": 31,
    "nas_tail_reserved_tuple_count": 24,
    "nas_tail_reserved_groups": 6,
    "nas_tail_reserved_tuple_order": "0x0024-0x004d-0x004f-0x0031-v1",
    "nas_tail_reserve_response_policy": "type2-invalid-v1",
    "nas_tail_reserve_legacy_registration_one": 0,
    "nas_action_response_contract": "matching-qmi-success-v1",
    "nas_action_receive_iteration_cap": 64,
    "nas_action_entry_ims_wds_drain_count": 1,
    "nas_action_entry_imsa_drain_count": 1,
    "nas_action_entry_drains_required_clean": 1,
    "nas_action_ims_wds_imsa_receive_contract": (
        "clean-entry-unread-through-tail-cutoff-v1"
    ),
    "nas_owner_lifetime_second_start_role": (
        "fixed-close-at-cutoff-after-second-start-treatment-v1"
    ),
    "nas_owner_lifetime_action_offset_ms": 63000,
    "nas_owner_lifetime_action_deadline_ms": 100,
    "nas_owner_lifetime_entry_wds_drains": 1,
    "nas_owner_lifetime_entry_wds_required_clean": 1,
    "nas_owner_lifetime_explicit_nas_request_delta": 0,
    "nas_owner_lifetime_explicit_nas_response_delta": 0,
    "nas_owner_lifetime_nas_receive_pump_delta": 0,
    "nas_owner_lifetime_nas_transaction_delta": 0,
    "nas_owner_lifetime_ims_link_liveness_packet_delta": 0,
    "nas_owner_lifetime_final_observer_role": (
        "fixed-common-primary-endpoint-observer-v1"
    ),
    "nas_owner_lifetime_readiness_role": (
        "post-primary-conditional-after-common-owner-release-v1"
    ),
    "nas_owner_lifetime_total_close_call_delta": 0,
    "nas_owner_lifetime_close_boundary_delta": 0,
    "nas_owner_lifetime_status_contract": (
        "complete0-infrastructure-invalid1-pretreatment-semantic-loss2-"
        "not-attempted3-v1"
    ),
    "nas_owner_lifetime_status_field_position": (
        "after-ims-link-liveness-status-v1"
    ),
    "nas_owner_lifetime_second_start_queue_role": (
        "fixed-unread-unpumped-private-until-common-cutoff-v1"
    ),
    "nas_owner_lifetime_raw_retention": "none",
    "ims_link_liveness_causal_target": (
        "fixed-reserve-no-send-supporting-second-start-schedule-v1"
    ),
    "ims_link_liveness_treatment": (
        "packet-reservation-no-send-common-v1"
    ),
    "ims_link_liveness_packet_contract": (
        "icmpv6-type133-code0-reserved0-no-options-kernel-checksum-v1"
    ),
    "ims_link_liveness_transport_contract": (
        "raw-icmpv6-rmnet-data1-link-local-scoped-ff02-hoplimit255-v1"
    ),
    "ims_link_liveness_prior_rs_contract": (
        "ordinary-kernel-link-up-rs-common-not-first-traffic-v1"
    ),
    "ims_link_liveness_source_contract": (
        "one-usable-nontentative-link-local-transient-no-retention-v1"
    ),
    "ims_link_liveness_socket_contract": (
        "common-raw-icmpv6-preparation-no-send-v1"
    ),
    "ims_link_liveness_checksum_contract": (
        "built-kernel-icmpv6-pseudoheader-offset2-v1"
    ),
    "ims_link_liveness_kernel_raw_icmpv6_source_sha256": (
        "f792d79c359210913f36838a84bb36b8067830096d37a8e2bbb29c454e7699ce"
    ),
    "ims_link_liveness_kernel_addrconf_source_sha256": (
        "07873f2cab9081e0ffe8368367354432d9162e378cbcb5be2037a252f868bb16"
    ),
    "ims_link_liveness_kernel_ipv6_header_source_sha256": (
        "669cb9519f49760b7f90b27dd18b2e0de00996badeb4f25c0336b83ee96c1737"
    ),
    "ims_link_liveness_route_contract": "scoped-ff02-no-route-mutation-v1",
    "ims_link_liveness_response_contract": (
        "no-application-receive-no-ra-credit-v1"
    ),
    "ims_link_liveness_first_connected_age_ms": 110000,
    "ims_link_liveness_action_origin_offset_min_ms": 37000,
    "ims_link_liveness_action_origin_offset_max_ms": 44900,
    "ims_link_liveness_action_deadline_ms": 100,
    "ims_link_liveness_nas_slot": 4,
    "ims_link_liveness_terminal": 1,
    "ims_link_liveness_deadline_met": 1,
    "ims_link_liveness_entry_wds_drains": 1,
    "ims_link_liveness_packet_submission_delta": 0,
    "ims_link_liveness_qmi_wire_delta": 0,
    "ims_link_liveness_nas_wire_delta": 0,
    "ims_link_liveness_schedule_delta": 0,
    "ims_link_liveness_nas_receive_pump_delta": 0,
    "ims_link_liveness_second_start_role": (
        "fixed-common-before-second-start-treatment-v1"
    ),
    "ims_link_liveness_final_observer_role": (
        "fixed-common-primary-endpoint-observer-after-second-start-v1"
    ),
    "ims_link_liveness_entry_wds_drain_delta": 0,
    "ims_link_liveness_application_receive_delta": 0,
    "ims_link_liveness_raw_retention": "none",
    # @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
    # — the treatment is acceptance of one exact second Start request, not
    # proof that the already-active bearer was refreshed or reacquired.
    "ims_wds_second_start_causal_target": (
        "strict-persistent-ims-wds-disconnect-after-action-terminal-through-"
        "fixed-final-continuity-v1"
    ),
    "ims_wds_second_start_treatment": (
        "accepted-second-same-owner-ims-wds-start-once-v1"
    ),
    "ims_wds_second_start_action_offset_ms": 46000,
    "ims_wds_second_start_send_deadline_ms": 100,
    "ims_wds_second_start_response_window_ms": 900,
    "ims_wds_second_start_action_deadline_ms": 1000,
    "ims_wds_second_start_nas_slot": 5,
    "ims_wds_second_start_entry_wds_drains": 1,
    "ims_wds_second_start_exit_wds_drains": 1,
    "ims_wds_second_start_drains_required_clean": 1,
    "ims_wds_second_start_mux_id": 2,
    "ims_wds_second_start_subscription_id": 2,
    "ims_wds_second_start_ip_family": 6,
    "ims_wds_second_start_message_id": "0x0020",
    "ims_wds_second_start_transaction": 8,
    "ims_wds_second_start_next_transaction": 9,
    "ims_wds_second_start_request_tlv_order": (
        "0x19-family6-0x31-profile3gpp1-0x32-profile3gpp2-ff-"
        "0x35-call-type1-v1"
    ),
    "ims_wds_second_start_accepted_response_contract": (
        "qmi-result0-exact-sole-nonzero-handle-value-discarded-v1"
    ),
    "ims_wds_second_start_no_effect_contract": "invalid-not-accepted-v1",
    "ims_wds_second_start_transition_contract": (
        "clean-pre-window-post-wds-no-continuity-transition-v1"
    ),
    "ims_wds_second_start_owner_delta": 0,
    "ims_wds_second_start_new_client_delta": 0,
    "ims_wds_second_start_stop_request_delta": 0,
    "ims_wds_second_start_link_configuration_delta": 0,
    "ims_wds_second_start_nas_request_delta": 0,
    "ims_wds_second_start_imsa_request_delta": 0,
    "ims_wds_second_start_router_solicitation_delta": 0,
    "ims_wds_second_start_explicit_request_delta": 1,
    "ims_wds_second_start_explicit_response_delta": 1,
    "ims_wds_second_start_reservation_delta": -1,
    "ims_wds_second_start_transaction_delta": 0,
    "ims_wds_second_start_status_contract": (
        "complete0-infrastructure-invalid1-semantic-continuity-loss-invalid2-"
        "not-attempted3-v1"
    ),
    "ims_wds_second_start_status_field_position": (
        "after-nas-owner-lifetime-status-v1"
    ),
    "ims_wds_second_start_raw_retention": "none",
    "ims_wds_second_start_rejection_class_projection": (
        IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION
    ),
    "ims_wds_second_start_rejection_class_field_position": (
        "after-failed-check-universal-v1"
    ),
    "ims_wds_second_start_rejection_class_raw_retention": "none",
    "continuity_primary_endpoint": (
        "persistent-strict-disconnected-after-second-start-terminal-through-"
        "final-v1"
    ),
    "continuity_primary_endpoint_boundary_match_required": 0,
    "continuity_event_time": "host-consumption-secondary",
    "nas_continuity_status_contract": (
        "survived0-target-disconnected2-non-target3-v1"
    ),
    "ims_final_observation_continue_after_ready": 1,
    "ims_final_observation_survival_imsa_status": 4,
    "ims_final_observation_survival_final_window_status": 0,
    "ims_final_observation_target_disconnected_imsa_status": 5,
    "ims_final_observation_target_disconnected_final_window_status": 2,
    "ims_final_observation_non_target_imsa_status": 6,
    "ims_final_observation_non_target_final_window_status": 2,
    "ims_final_observation_imsa_registration_request_count": 0,
    "ims_final_observation_imsa_voice_request_count": 0,
    "ims_final_observation_ims_wds_request_delta": 0,
    "ims_final_observation_max_lateness_ms": 100,
    "ims_final_observation_prerequisite_classifier": "first-failing-v1",
    "ims_final_observation_readiness": "sealed-before-post-outcome-queries",
    "ims_final_observation_registration_deadline_offset_ms": 1000,
    "ims_final_observation_request_timeout_ms": 900,
    "ims_final_observation_schedule": "absolute-monotonic-v1",
    "ims_final_observation_slot_ms": 3000,
    "ims_final_observation_slots": 16,
    "ims_final_observation_strategy": "quiet-wds-rx-16x3s",
    "ims_final_observation_subslot_ms": 1000,
    "ims_final_observation_voice_deadline_offset_ms": 2000,
    "ims_final_observation_wds_cutoff_offset_ms": 48000,
    "ims_final_observation_wds_drain_count": 33,
    "ims_final_observation_wds_post_subslots_offset_ms": 2000,
    "ims_final_observation_wds_slot_start_offset_ms": 0,
    "ims_final_observation_window_ms": 48000,
    "ims_wds_bearer_age_bucket_cap": "24plus",
    "ims_wds_bearer_age_bucket_ms": 5000,
    "ims_wds_disconnect_cause_projection": "closed-v2-cm",
    "ims_wds_failure_recovery_window_ms": 3000,
    "ims_wds_final_age_bucket_cap": "16plus",
    "ims_wds_final_age_bucket_ms": 3000,
    "nas_registration_role": "informational-closed-boolean-v1",
    "post_outcome_readiness_contract": (
        "imsa-registration-and-services-two-absolute-1s-slots-v1"
    ),
    "post_outcome_readiness_only_after_continuity_terminal": 1,
    "post_outcome_readiness_slots": 2,
    "post_outcome_readiness_slot_ms": 1000,
    "post_outcome_readiness_request_timeout_ms": 900,
    "post_outcome_readiness_receive_iteration_cap": 64,
    "post_outcome_readiness_registration_requests": 1,
    "post_outcome_readiness_service_requests": 1,
    "post_outcome_readiness_initial_imsa_transaction": 3,
    "post_outcome_readiness_final_imsa_transaction": 5,
    "post_outcome_readiness_retention": (
        "registration-ready-and-voice-ready-wwan-booleans-only-v1"
    ),
    "pdc_qms_contract": "bootstrap-vs-call-admission-v1",
    "pdc_target_selector_contract": (
        "compile-time-minus1-call-admission-blocked-v1"
    ),
    "runner_child_status_contract": "closed-reducer-primary-v3",
    "runner_launch_receipt_schema": (
        "nclear-rung17b-ims-diagnostic-launch-v16"
    ),
    "runner_failure_receipt_schema": (
        "nclear-rung17b-ims-diagnostic-failure-v16"
    ),
    "runner_result_receipt_schema": (
        "nclear-rung17b-ims-diagnostic-result-v19"
    ),
    "runner_success_summary_field_count": 133,
    "nas_owner_lifetime_receipt_projection": (
        "launch-failure-selected-strategy-expected-nine-success-observed-"
        "status-nine-v1"
    ),
    "ims_wds_second_start_receipt_projection": (
        "launch-failure-selected-strategy-expected-nine-success-observed-"
        "status-nine-v1"
    ),
    # @ref LLP 0157#v19-nas-automatic-registration-package-discriminator —
    # v20 and later admit the public 81-line recipe only when the reducer
    # seals its exact normalization to the historical private-v18 80-line replay.
    "payload_done_public_physical_lines": 81,
    "payload_done_private_v18_physical_lines": 80,
    "payload_done_normalization": "public-v19-to-private-v18-v1",
    "target_credit": "none",
    **WMS_TRANSPORT_QUERY_SAFETY,
    **EXPERIMENTS[EXPERIMENT],
}
# The v31-v35 admissions and receipts are host-only.  The reused Images 167/168
# identities remain the exact v30 producer contract, including its receipt
# schema literals.  Keep that immutable identity namespace separate from the
# admitted host safety values rather than pretending the boot was rebuilt.
# Keep the prior producer identities explicit so retained v30/v36 artifacts can
# still be audited without pretending that they contain the v37 WMS fields.
V36_IDENTITY_COMMON_SAFETY = {
    **{
        key: value
        for key, value in COMMON_SAFETY.items()
        if key not in WMS_TRANSPORT_QUERY_SAFETY
    },
    "runner_success_summary_field_count": 132,
}
V30_IDENTITY_COMMON_SAFETY = {
    **{
        key: value
        for key, value in V36_IDENTITY_COMMON_SAFETY.items()
        if key
        not in {
            "ims_wds_second_start_rejection_class_projection",
            "ims_wds_second_start_rejection_class_field_position",
            "ims_wds_second_start_rejection_class_raw_retention",
        }
    },
    "runner_launch_receipt_schema": (
        "nclear-rung17b-ims-diagnostic-launch-v10"
    ),
    "runner_failure_receipt_schema": (
        "nclear-rung17b-ims-diagnostic-failure-v10"
    ),
    "runner_result_receipt_schema": (
        "nclear-rung17b-ims-diagnostic-result-v13"
    ),
}
V37_IDENTITY_COMMON_SAFETY = COMMON_SAFETY
if (
    HOST_REDUCTION["ims_wds_second_start_rejection_class_projection"]
    != V37_IDENTITY_COMMON_SAFETY[
        "ims_wds_second_start_rejection_class_projection"
    ]
):
    raise RuntimeError("v37 producer and reducer rejection projections differ")
ROLES = (
    "boot_image",
    "build_identity",
    "integration_inputs",
    "qmi_binary",
    "qmi_source",
    "payload",
    "builder",
    "runner",
    "reducer",
    "admission_tool",
    "kernel_manifest",
    "builtin_initramfs_manifest",
)
MAX_FILE_BYTES = 256 * 1024 * 1024
MAX_JSON_BYTES = 128 * 1024
SHA256_RE = re.compile(r"[0-9a-f]{64}")
COMMIT_RE = re.compile(r"[0-9a-f]{40}")

IMS_WDS_SECOND_START_STRATEGY_KEYS = frozenset(
    next(iter(IMS_WDS_SECOND_START_STRATEGIES.values()))
)
if any(
    frozenset(values) != IMS_WDS_SECOND_START_STRATEGY_KEYS
    for values in IMS_WDS_SECOND_START_STRATEGIES.values()
):
    raise RuntimeError("IMS-WDS-second-Start strategy safety fields differ")

IDENTITY_KEYS = frozenset(
    {
        "variant",
        "nas_tail_strategy",
        "ims_link_liveness_strategy",
        "nas_owner_lifetime_strategy",
        "ims_wds_second_start_strategy",
        *V37_IDENTITY_COMMON_SAFETY,
        *NAS_TAIL_SAFETY,
        *IMS_LINK_LIVENESS_SAFETY,
        *NAS_OWNER_LIFETIME_SAFETY,
        *IMS_WDS_SECOND_START_STRATEGY_KEYS,
        "builtin_initramfs_mtime_epoch",
        "builtin_initramfs_entry_count",
        "builtin_initramfs_regular_file_count",
        "builtin_initramfs_topology_sha256",
        "diagnostic_experiment",
        "wds_policy_settings_request_count",
        "ims_owner_post_dfs_settings_request_count",
        "ims_owner_connection_status_request_count",
        "ims_owner_connected_indication_required",
        "ims_owner_immediate_settings_transaction",
        "ims_owner_link_configuration_phase",
        "ims_owner_post_dfs_settings_transaction",
        "ims_owner_total_settings_request_count",
        "repo_commit",
        "builder_sha256",
        "qmi_cellular_source_sha256",
        "payload_sha256",
        "base_kernel_commit",
        "qrtr_source_commit",
        "qrtr_binary_sha256",
        "qmi_cellular_binary_sha256",
        "rung17b_public_test_dial",
        "rung17b_call_ready_target",
        "diagnostic_purpose",
        "cellular_fetch_binary_sha256",
        "exact_host_sha256",
        "rmtfs_source_commit",
        "rmtfs_patch_sha256",
        "rmtfs_binary_sha256",
        "pd_mapper_source_commit",
        "pd_mapper_patch_sha256",
        "pd_mapper_binary_sha256",
        "tqftpserv_source_commit",
        "tqftpserv_binary_sha256",
        "module_delta_from_base",
        "runtime_installed_module",
        "runtime_vendor_dlkm_offset",
        "runtime_vendor_dlkm_size",
        "smp2p_sha256",
        "smp2p_sleepstate_sha256",
        "qrtr_smd_sha256",
        "module_delta_provenance",
    }
)
IDENTITY_SHA_KEYS = frozenset(
    key for key in IDENTITY_KEYS if key.endswith("_sha256")
)
IDENTITY_COMMIT_KEYS = frozenset(
    {"repo_commit", "base_kernel_commit", "qrtr_source_commit", "rmtfs_source_commit", "pd_mapper_source_commit", "tqftpserv_source_commit"}
)


class AdmissionError(Exception):
    """The admission or one of its bound artifacts is invalid."""


def _snapshot(path: str) -> tuple[bytes, dict[str, int | str]]:
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError as error:
        raise AdmissionError("a diagnostic artifact could not be opened") from error
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_FILE_BYTES:
            raise AdmissionError("a diagnostic artifact is not a bounded regular file")
        if before.st_uid != os.geteuid() or before.st_nlink != 1:
            raise AdmissionError("a diagnostic artifact has unsafe ownership or links")
        if before.st_mode & 0o022:
            raise AdmissionError("a diagnostic artifact is group/other writable")
        digest = hashlib.sha256()
        chunks: list[bytes] = []
        consumed = 0
        while True:
            chunk = os.read(fd, min(1024 * 1024, MAX_FILE_BYTES - consumed + 1))
            if not chunk:
                break
            consumed += len(chunk)
            if consumed > MAX_FILE_BYTES:
                raise AdmissionError("a diagnostic artifact exceeds its bound")
            digest.update(chunk)
            if before.st_size <= MAX_JSON_BYTES:
                chunks.append(chunk)
        after = os.fstat(fd)
        stable = (
            before.st_dev,
            before.st_ino,
            before.st_mode,
            before.st_nlink,
            before.st_uid,
            before.st_gid,
            before.st_size,
            before.st_mtime_ns,
            before.st_ctime_ns,
        ) == (
            after.st_dev,
            after.st_ino,
            after.st_mode,
            after.st_nlink,
            after.st_uid,
            after.st_gid,
            after.st_size,
            after.st_mtime_ns,
            after.st_ctime_ns,
        )
        if not stable or consumed != before.st_size:
            raise AdmissionError("a diagnostic artifact changed while hashing")
        return b"".join(chunks), {
            "sha256": digest.hexdigest(),
            "size": consumed,
        }
    finally:
        os.close(fd)


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise AdmissionError("admission JSON has a duplicate key")
        result[key] = value
    return result


def _canonical(document: object) -> bytes:
    return (
        json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")


def _parse_document(raw: bytes) -> dict[str, object]:
    if not raw or len(raw) > MAX_JSON_BYTES or not raw.endswith(b"\n"):
        raise AdmissionError("admission JSON has invalid framing")
    try:
        document = json.loads(raw, object_pairs_hook=_strict_object)
    except (AdmissionError, UnicodeDecodeError, ValueError, json.JSONDecodeError) as error:
        raise AdmissionError("admission JSON is invalid") from error
    if not isinstance(document, dict) or _canonical(document) != raw:
        raise AdmissionError("admission JSON is not canonical")
    return document


def _safety_values(
    ims_wds_second_start_strategy: str,
) -> dict[str, int | str]:
    if ims_wds_second_start_strategy != IMS_WDS_SECOND_START_RESERVE_STRATEGY:
        raise AdmissionError("v37 requires the reserved IMS WDS second Start arm")
    return {
        **COMMON_SAFETY,
        **NAS_TAIL_SAFETY,
        **IMS_LINK_LIVENESS_SAFETY,
        **NAS_OWNER_LIFETIME_SAFETY,
        **IMS_WDS_SECOND_START_STRATEGIES[ims_wds_second_start_strategy],
    }


def _identity_safety_values(
    ims_wds_second_start_strategy: str,
) -> dict[str, int | str]:
    if ims_wds_second_start_strategy != IMS_WDS_SECOND_START_RESERVE_STRATEGY:
        raise AdmissionError("v37 requires the reserved IMS WDS second Start arm")
    return {
        **V37_IDENTITY_COMMON_SAFETY,
        **NAS_TAIL_SAFETY,
        **IMS_LINK_LIVENESS_SAFETY,
        **NAS_OWNER_LIFETIME_SAFETY,
        **IMS_WDS_SECOND_START_STRATEGIES[ims_wds_second_start_strategy],
    }


def _identity_values(
    raw: bytes,
    experiment: str,
    ims_wds_second_start_strategy: str,
    qmi_sha256: str,
) -> None:
    try:
        lines = raw.decode("ascii").splitlines()
    except UnicodeDecodeError as error:
        raise AdmissionError("build identity is not ASCII") from error
    values: dict[str, str] = {}
    for line in lines:
        if line.count("=") != 1:
            raise AdmissionError("build identity has invalid framing")
        key, value = line.split("=", 1)
        if not key or key in values:
            raise AdmissionError("build identity has duplicate or empty keys")
        values[key] = value
    if set(values) != IDENTITY_KEYS:
        raise AdmissionError("build identity field set changed")
    expected = {
        "variant": "nclear-rung17b-ims-bootstrap-no-dial-diagnostic",
        "nas_tail_strategy": NAS_TAIL_STRATEGY,
        "ims_link_liveness_strategy": IMS_LINK_LIVENESS_STRATEGY,
        "nas_owner_lifetime_strategy": NAS_OWNER_LIFETIME_STRATEGY,
        "ims_wds_second_start_strategy": ims_wds_second_start_strategy,
        **{
            key: str(value)
            for key, value in _identity_safety_values(
                ims_wds_second_start_strategy
            ).items()
        },
        "builtin_initramfs_mtime_epoch": BUILTIN_INITRAMFS_MTIME_EPOCH,
        "builtin_initramfs_entry_count": str(BUILTIN_INITRAMFS_ENTRY_COUNT),
        "builtin_initramfs_regular_file_count": str(
            BUILTIN_INITRAMFS_REGULAR_FILE_COUNT
        ),
        "builtin_initramfs_topology_sha256": BUILTIN_INITRAMFS_TOPOLOGY_SHA256,
        "diagnostic_experiment": experiment,
        "qmi_cellular_binary_sha256": qmi_sha256,
        "rung17b_public_test_dial": "compile-time-disabled",
        "rung17b_call_ready_target": "absent-by-design",
        "diagnostic_purpose": "ims-bootstrap-runtime-mutation-no-dial",
        "module_delta_from_base": "qrtr-smd.ko+smp2p.ko+smp2p_sleepstate.ko",
        "runtime_installed_module": "msm_sharedmem.ko",
        "runtime_vendor_dlkm_offset": "7610564608",
        "runtime_vendor_dlkm_size": "57991168",
        "module_delta_provenance": "byte-identical-to-2601281407-manifest",
        "base_kernel_commit": BASE_KERNEL_COMMIT,
    }
    if any(values.get(key) != value for key, value in expected.items()):
        raise AdmissionError("build identity does not match the no-dial experiment")
    if any(
        SHA256_RE.fullmatch(values[key]) is None or values[key] == "0" * 64
        for key in IDENTITY_SHA_KEYS
    ):
        raise AdmissionError("build identity contains an invalid SHA-256")
    if any(COMMIT_RE.fullmatch(values[key]) is None for key in IDENTITY_COMMIT_KEYS):
        raise AdmissionError("build identity contains an invalid source commit")


def _identity_document(raw: bytes) -> dict[str, str]:
    try:
        lines = raw.decode("ascii").splitlines()
    except UnicodeDecodeError as error:
        raise AdmissionError("build identity is not ASCII") from error
    values: dict[str, str] = {}
    for line in lines:
        if line.count("=") != 1:
            raise AdmissionError("build identity has invalid framing")
        key, value = line.split("=", 1)
        if not key or key in values:
            raise AdmissionError("build identity has duplicate or empty keys")
        values[key] = value
    return values


def _manifest_entries(raw: bytes) -> dict[str, list[str]]:
    try:
        lines = raw.decode("ascii").splitlines()
    except UnicodeDecodeError as error:
        raise AdmissionError("integration manifest is not text") from error
    entries: dict[str, list[str]] = {}
    for line in lines:
        if len(line) < 67 or line[64:66] != "  ":
            raise AdmissionError("integration manifest has invalid framing")
        digest = line[:64]
        if SHA256_RE.fullmatch(digest) is None:
            raise AdmissionError("integration manifest has invalid digest")
        path = line[66:]
        if not path or "\\" in path or "\x00" in path:
            raise AdmissionError("integration manifest has an invalid path")
        entries.setdefault(os.path.basename(path), []).append(digest)
    return entries


def _unique_manifest_digest(entries: dict[str, list[str]], basename: str) -> str:
    values = entries.get(basename, [])
    if len(values) != 1:
        raise AdmissionError("integration manifest role mapping is ambiguous")
    return values[0]


def _manifest_value(raw: bytes, key: str) -> str:
    prefix = (key + "=").encode("ascii")
    matches = [
        line[len(prefix) :].decode("utf-8")
        for line in raw.splitlines()
        if line.startswith(prefix)
    ]
    if len(matches) != 1:
        raise AdmissionError("kernel manifest field is absent or duplicated")
    return matches[0]


def _builtin_manifest_entries(
    raw: bytes,
) -> tuple[dict[str, str], dict[str, tuple[str, int, str]]]:
    lines = raw.splitlines()
    expected_header = [
        b"builtin_initramfs_manifest_version=3",
        b"builtin_initramfs_dir=<normalized>",
        ("builtin_initramfs_mtime_epoch=" + BUILTIN_INITRAMFS_MTIME_EPOCH).encode(
            "ascii"
        ),
        f"builtin_initramfs_entry_count={BUILTIN_INITRAMFS_ENTRY_COUNT}".encode(
            "ascii"
        ),
        (
            "builtin_initramfs_regular_file_count="
            f"{BUILTIN_INITRAMFS_REGULAR_FILE_COUNT}"
        ).encode("ascii"),
        (
            "builtin_initramfs_topology_sha256="
            + BUILTIN_INITRAMFS_TOPOLOGY_SHA256
        ).encode("ascii"),
    ]
    if lines[:6] != expected_header:
        raise AdmissionError("built-in initramfs manifest header changed")
    entries: dict[str, str] = {}
    metadata: dict[str, tuple[str, int, str]] = {}
    for line in lines[6:]:
        if len(line) < 67 or line[64:66] != b"  ":
            fields = line.split(b"\t", 3)
            if len(fields) != 4:
                raise AdmissionError("built-in initramfs metadata row is invalid")
            timestamp, mode, size, framed_path = fields
            if re.fullmatch(
                BUILTIN_INITRAMFS_MTIME_EPOCH.encode("ascii") + rb"\.0+",
                timestamp,
            ) is None or re.fullmatch(
                rb"[bcdlps-][r-][w-][xSs-][r-][w-][xSs-][r-][w-][xTt-]",
                mode,
            ) is None:
                raise AdmissionError("built-in initramfs metadata changed")
            if re.fullmatch(rb"0|[1-9][0-9]*", size) is None:
                raise AdmissionError("built-in initramfs metadata size is invalid")
            path_raw, separator, target_raw = framed_path.partition(b" -> ")
            if not separator:
                raise AdmissionError("built-in initramfs metadata path is invalid")
            try:
                path = path_raw.decode("ascii")
                target = target_raw.decode("ascii")
            except UnicodeDecodeError as error:
                raise AdmissionError(
                    "built-in initramfs metadata path is not ASCII"
                ) from error
            if (
                path in metadata
                or path.startswith("/")
                or "\\" in path
                or "\x00" in path
                or (
                    path != ""
                    and any(
                        part in {"", ".", ".."} for part in path.split("/")
                    )
                )
                or "\\" in target
                or "\x00" in target
            ):
                raise AdmissionError("built-in initramfs metadata path is invalid")
            if (mode.startswith(b"l") and not target) or (
                not mode.startswith(b"l") and target
            ):
                raise AdmissionError("built-in initramfs link metadata is invalid")
            metadata[path] = (mode.decode("ascii"), int(size), target)
            continue
        digest = line[:64].decode("ascii", errors="ignore")
        try:
            path = line[66:].decode("ascii")
        except UnicodeDecodeError as error:
            raise AdmissionError("built-in initramfs path is not ASCII") from error
        if SHA256_RE.fullmatch(digest) is None or not path or path in entries:
            raise AdmissionError("built-in initramfs digest row is invalid")
        entries[path] = digest
    regular_paths = {
        path for path, (mode, _size, _target) in metadata.items() if mode.startswith("-")
    }
    if (
        "" not in metadata
        or len(metadata) != BUILTIN_INITRAMFS_ENTRY_COUNT
        or len(regular_paths) != BUILTIN_INITRAMFS_REGULAR_FILE_COUNT
        or set(entries) != regular_paths
    ):
        raise AdmissionError("built-in initramfs metadata closure is incomplete")
    topology = bytearray(b"builtin-initramfs-topology-v1\0")
    for path in sorted(metadata):
        mode, _size, target = metadata[path]
        topology.extend(
            mode.encode("ascii")
            + b"\0"
            + path.encode("ascii")
            + b"\0"
            + target.encode("ascii")
            + b"\0"
        )
    if hashlib.sha256(topology).hexdigest() != BUILTIN_INITRAMFS_TOPOLOGY_SHA256:
        raise AdmissionError("built-in initramfs topology changed")
    return entries, metadata


def _validate_build_relation(
    snapshots: dict[str, tuple[bytes, dict[str, int | str]]]
) -> None:
    identity = _identity_document(snapshots["build_identity"][0])
    manifest_entries = _manifest_entries(snapshots["integration_inputs"][0])
    role_basenames = {
        "qmi_binary": "expose-qmi-cellular",
        "qmi_source": "expose-qmi-cellular.c",
        "payload": "expose-rung17b-n-clear-ims-diagnostic-target.rc",
        "builder": "build-nothing-phone-nclear-rung17-cellular-probe-from-acm163.sh",
    }
    for role, basename in role_basenames.items():
        digest = str(snapshots[role][1]["sha256"])
        if _unique_manifest_digest(manifest_entries, basename) != digest:
            raise AdmissionError("integration manifest role digest changed")
    identity_manifest_basenames = {
        "builder_sha256": "build-nothing-phone-nclear-rung17-cellular-probe-from-acm163.sh",
        "cellular_fetch_binary_sha256": "expose-rung17-cellular-fetch-input",
        "exact_host_sha256": "expose-exact-native-host-gate",
        "payload_sha256": "expose-rung17b-n-clear-ims-diagnostic-target.rc",
        "pd_mapper_binary_sha256": "expose-pd-mapper",
        "pd_mapper_patch_sha256": "pd-mapper-uncompressed-jsn.patch",
        "qmi_cellular_binary_sha256": "expose-qmi-cellular",
        "qmi_cellular_source_sha256": "expose-qmi-cellular.c",
        "qrtr_binary_sha256": "expose-qrtr-lookup",
        "qrtr_smd_sha256": "qrtr-smd.ko",
        "rmtfs_binary_sha256": "expose-rmtfs",
        "rmtfs_patch_sha256": "rmtfs-n-clear-direct-uio.patch",
        "smp2p_sha256": "smp2p.ko",
        "smp2p_sleepstate_sha256": "smp2p_sleepstate.ko",
        "tqftpserv_binary_sha256": "expose-tqftpserv",
    }
    for key, basename in identity_manifest_basenames.items():
        if identity.get(key) != _unique_manifest_digest(manifest_entries, basename):
            raise AdmissionError("build identity input digest changed")

    signing_state = {
        basename: _unique_manifest_digest(manifest_entries, basename)
        for basename in (
            ".signing_key.pem.cmd",
            ".signing_key.x509.cmd",
            "signing_key.pem",
            "signing_key.x509",
            "x509.genkey",
        )
    }
    trusted_key_sha256 = _unique_manifest_digest(
        manifest_entries, "cert-00-020a9b00.pem"
    )

    builtin_entries, builtin_metadata = _builtin_manifest_entries(
        snapshots["builtin_initramfs_manifest"][0]
    )
    expected_builtin = {
        "expose-qmi-cellular": str(snapshots["qmi_binary"][1]["sha256"]),
        "expose-rc": str(snapshots["payload"][1]["sha256"]),
        "expose-exact-native-host-gate": identity["exact_host_sha256"],
        "expose-pd-mapper": identity["pd_mapper_binary_sha256"],
        "expose-qrtr-lookup": identity["qrtr_binary_sha256"],
        "expose-rmtfs": identity["rmtfs_binary_sha256"],
        "expose-rung17-cellular-fetch-input": identity[
            "cellular_fetch_binary_sha256"
        ],
        "expose-tqftpserv": identity["tqftpserv_binary_sha256"],
        "lib/modules/qrtr-smd.ko": identity["qrtr_smd_sha256"],
        "lib/modules/smp2p.ko": identity["smp2p_sha256"],
        "lib/modules/smp2p_sleepstate.ko": identity["smp2p_sleepstate_sha256"],
    }
    if any(builtin_entries.get(path) != digest for path, digest in expected_builtin.items()):
        raise AdmissionError("built-in initramfs helper relation changed")
    expected_snapshot_metadata = {
        "expose-qmi-cellular": ("-rwxrwxr-x", snapshots["qmi_binary"][1]["size"]),
        "expose-rc": ("-rw-r--r--", snapshots["payload"][1]["size"]),
    }
    for path, (mode, size) in expected_snapshot_metadata.items():
        actual = builtin_metadata.get(path)
        if actual is None or actual[0] != mode or actual[1] != size or actual[2]:
            raise AdmissionError("built-in initramfs role metadata changed")

    kernel_manifest = snapshots["kernel_manifest"][0]
    expected_kernel_values = {
        "repo_commit": identity["repo_commit"],
        "repo_dirty": "no",
        "kernel_source_commit": identity["base_kernel_commit"],
        "builtin_initramfs_manifest_sha256": str(
            snapshots["builtin_initramfs_manifest"][1]["sha256"]
        ),
        "builtin_initramfs_mtime_epoch": BUILTIN_INITRAMFS_MTIME_EPOCH,
        "builtin_initramfs_entry_count": str(BUILTIN_INITRAMFS_ENTRY_COUNT),
        "builtin_initramfs_regular_file_count": str(
            BUILTIN_INITRAMFS_REGULAR_FILE_COUNT
        ),
        "builtin_initramfs_topology_sha256": BUILTIN_INITRAMFS_TOPOLOGY_SHA256,
        "builtin_initramfs_archive_entry_count": str(
            BUILTIN_INITRAMFS_ENTRY_COUNT - 1
        ),
        "builtin_initramfs_archive_regular_file_count": str(
            BUILTIN_INITRAMFS_REGULAR_FILE_COUNT
        ),
        "builtin_initramfs_archive_verified": "yes",
        "disable_module_sig_protect": "1",
        "require_stock_kmi_hardening": "0",
        "diagnostic_config_delta": "CONFIG_MODULE_SIG_PROTECT=n",
        "module_signing_key_pinned": "yes",
        "module_signing_key_sha256": signing_state["signing_key.pem"],
        "module_signing_cert_sha256": signing_state["signing_key.x509"],
        "system_trusted_keys_sha256": trusted_key_sha256,
        "replacement_kernel_marker": "KBUILD_BUILD_HOST=expose-rung17-builder1000",
        "output_boot_image_sha256": str(snapshots["boot_image"][1]["sha256"]),
        "output_boot_image_size_bytes": str(snapshots["boot_image"][1]["size"]),
    }
    for key, value in expected_kernel_values.items():
        if _manifest_value(kernel_manifest, key) != value:
            raise AdmissionError("kernel build manifest does not bind the admitted boot")
    archive_sha256 = _manifest_value(
        kernel_manifest, "builtin_initramfs_archive_sha256"
    )
    if SHA256_RE.fullmatch(archive_sha256) is None or archive_sha256 == "0" * 64:
        raise AdmissionError("built-in initramfs archive digest is invalid")
    source_archive_sha256 = _manifest_value(
        kernel_manifest, "kernel_source_archive_sha256"
    )
    if (
        SHA256_RE.fullmatch(source_archive_sha256) is None
        or source_archive_sha256 == "0" * 64
    ):
        raise AdmissionError("kernel source archive digest is invalid")


def _validate_document(
    document: dict[str, object],
    experiment: str,
    ims_wds_second_start_strategy: str,
    snapshots: dict[str, tuple[bytes, dict[str, int | str]]],
) -> None:
    if set(document) != {
        "experiment",
        "files",
        "host_reduction",
        "ims_link_liveness_strategy",
        "ims_wds_second_start_strategy",
        "nas_owner_lifetime_strategy",
        "nas_tail_strategy",
        "safety",
        "schema",
    }:
        raise AdmissionError("admission has an unexpected top-level schema")
    if (
        document.get("schema") != SCHEMA
        or experiment != EXPERIMENT
        or document.get("experiment") != experiment
        or document.get("nas_tail_strategy") != NAS_TAIL_STRATEGY
        or document.get("ims_link_liveness_strategy")
            != IMS_LINK_LIVENESS_STRATEGY
        or document.get("nas_owner_lifetime_strategy")
            != NAS_OWNER_LIFETIME_STRATEGY
        or document.get("ims_wds_second_start_strategy")
            != ims_wds_second_start_strategy
        or ims_wds_second_start_strategy
            != IMS_WDS_SECOND_START_RESERVE_STRATEGY
    ):
        raise AdmissionError(
            "admission schema, experiment, or second Start strategy changed"
        )
    expected_safety = _safety_values(ims_wds_second_start_strategy)
    safety = document.get("safety")
    if (
        not isinstance(safety, dict)
        or set(safety) != set(expected_safety)
        or any(
            type(safety[key]) is not type(value) or safety[key] != value
            for key, value in expected_safety.items()
        )
    ):
        raise AdmissionError("admission safety contract changed")
    host_reduction = document.get("host_reduction")
    if (
        not isinstance(host_reduction, dict)
        or set(host_reduction) != set(HOST_REDUCTION)
        or any(
            type(host_reduction[key]) is not type(value)
            or host_reduction[key] != value
            for key, value in HOST_REDUCTION.items()
        )
    ):
        raise AdmissionError("admission host-reduction contract changed")
    if (
        host_reduction["ims_wds_second_start_rejection_class_projection"]
        != safety["ims_wds_second_start_rejection_class_projection"]
    ):
        raise AdmissionError("producer and reducer rejection projections differ")
    files = document.get("files")
    if not isinstance(files, dict) or tuple(sorted(files)) != tuple(sorted(ROLES)):
        raise AdmissionError("admission file roles changed")
    for role in ROLES:
        if files.get(role) != snapshots[role][1]:
            raise AdmissionError("an admitted diagnostic artifact changed")
    qmi_sha = str(snapshots["qmi_binary"][1]["sha256"])
    _identity_values(
        snapshots["build_identity"][0],
        experiment,
        ims_wds_second_start_strategy,
        qmi_sha,
    )
    _validate_build_relation(snapshots)


def _role_paths(arguments: argparse.Namespace) -> dict[str, str]:
    return {role: getattr(arguments, role) for role in ROLES}


def _snapshots(paths: dict[str, str]) -> dict[str, tuple[bytes, dict[str, int | str]]]:
    return {role: _snapshot(paths[role]) for role in ROLES}


def create(arguments: argparse.Namespace) -> None:
    snapshots = _snapshots(_role_paths(arguments))
    document: dict[str, object] = {
        "experiment": arguments.experiment,
        "files": {role: snapshots[role][1] for role in ROLES},
        "host_reduction": HOST_REDUCTION,
        "ims_link_liveness_strategy": IMS_LINK_LIVENESS_STRATEGY,
        "ims_wds_second_start_strategy": (
            arguments.ims_wds_second_start_strategy
        ),
        "nas_owner_lifetime_strategy": NAS_OWNER_LIFETIME_STRATEGY,
        "nas_tail_strategy": NAS_TAIL_STRATEGY,
        "safety": _safety_values(arguments.ims_wds_second_start_strategy),
        "schema": SCHEMA,
    }
    _validate_document(
        document,
        arguments.experiment,
        arguments.ims_wds_second_start_strategy,
        snapshots,
    )
    payload = _canonical(document)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_CLOEXEC", 0)
    try:
        fd = os.open(arguments.output, flags, 0o600)
    except OSError as error:
        raise AdmissionError("refusing to replace an admission") from error
    try:
        written = 0
        while written < len(payload):
            written += os.write(fd, payload[written:])
        os.fsync(fd)
    finally:
        os.close(fd)


def verify(arguments: argparse.Namespace) -> None:
    if SHA256_RE.fullmatch(arguments.expected_sha256) is None:
        raise AdmissionError("expected admission SHA-256 is invalid")
    raw, identity = _snapshot(arguments.input)
    if identity["sha256"] != arguments.expected_sha256:
        raise AdmissionError("admission is not the externally reviewed artifact")
    document = _parse_document(raw)
    snapshots = _snapshots(_role_paths(arguments))
    _validate_document(
        document,
        arguments.experiment,
        arguments.ims_wds_second_start_strategy,
        snapshots,
    )


def _add_roles(parser: argparse.ArgumentParser) -> None:
    for role in ROLES:
        parser.add_argument("--" + role.replace("_", "-"), dest=role, required=True)


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser()
    commands = result.add_subparsers(dest="command", required=True)
    create_parser = commands.add_parser("create")
    create_parser.add_argument("--output", required=True)
    create_parser.add_argument("--experiment", choices=tuple(EXPERIMENTS), required=True)
    create_parser.add_argument(
        "--ims-wds-second-start-strategy",
        choices=(IMS_WDS_SECOND_START_RESERVE_STRATEGY,),
        required=True,
    )
    _add_roles(create_parser)
    verify_parser = commands.add_parser("verify")
    verify_parser.add_argument("--input", required=True)
    verify_parser.add_argument("--expected-sha256", required=True)
    verify_parser.add_argument("--experiment", choices=tuple(EXPERIMENTS), required=True)
    verify_parser.add_argument(
        "--ims-wds-second-start-strategy",
        choices=(IMS_WDS_SECOND_START_RESERVE_STRATEGY,),
        required=True,
    )
    _add_roles(verify_parser)
    return result


def main() -> int:
    arguments = parser().parse_args()
    try:
        if arguments.command == "create":
            create(arguments)
        else:
            verify(arguments)
        return 0
    except (AdmissionError, OSError):
        print("N-CLEAR diagnostic admission validation failed", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
