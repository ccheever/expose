#ifndef EXPOSE_RUNG17B_PEER_WIRE_H
#define EXPOSE_RUNG17B_PEER_WIRE_H

#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define EXPOSE_RUNG17B_PEER_NONCE_BYTES 32u
#define EXPOSE_RUNG17B_PEER_HEX_BYTES 64u
#define EXPOSE_RUNG17B_PEER_FRAME_MAX 384u

struct expose_rung17b_peer_attestation {
    char transcript_sha256[65];
};

static inline int expose_rung17b_peer_is_lower_hex(uint8_t value) {
    return (value >= (uint8_t)'0' && value <= (uint8_t)'9') ||
        (value >= (uint8_t)'a' && value <= (uint8_t)'f');
}

static inline uint8_t expose_rung17b_peer_hex_digit(uint8_t value) {
    static const uint8_t digits[] = "0123456789abcdef";
    return digits[value & 0x0fu];
}

static inline void expose_rung17b_peer_encode_hex(const uint8_t *input,
        size_t input_length, char *output) {
    size_t index;

    for (index = 0; index < input_length; index++) {
        output[index * 2u] = (char)expose_rung17b_peer_hex_digit(
            input[index] >> 4u);
        output[index * 2u + 1u] = (char)expose_rung17b_peer_hex_digit(
            input[index]);
    }
    output[input_length * 2u] = '\0';
}

static inline int expose_rung17b_peer_consume_literal(const uint8_t *frame,
        size_t frame_length, size_t *offset, const char *literal) {
    size_t index = 0;

    if (frame == NULL || offset == NULL || literal == NULL) return -1;
    while (literal[index] != '\0') {
        if (*offset >= frame_length ||
                frame[*offset] != (uint8_t)literal[index])
            return -1;
        (*offset)++;
        index++;
    }
    return 0;
}

static inline int expose_rung17b_peer_consume_expected_hex(
        const uint8_t *frame, size_t frame_length, size_t *offset,
        const char *expected) {
    size_t index;

    if (expected == NULL) return -1;
    for (index = 0; index < EXPOSE_RUNG17B_PEER_HEX_BYTES; index++) {
        uint8_t value = (uint8_t)expected[index];

        if (!expose_rung17b_peer_is_lower_hex(value) ||
                *offset >= frame_length || frame[*offset] != value)
            return -1;
        (*offset)++;
    }
    return expected[EXPOSE_RUNG17B_PEER_HEX_BYTES] == '\0' ? 0 : -1;
}

static inline int expose_rung17b_peer_consume_expected_call(
        const uint8_t *frame, size_t frame_length, size_t *offset,
        uint8_t call_id) {
    uint8_t call_high = expose_rung17b_peer_hex_digit(call_id >> 4u);
    uint8_t call_low = expose_rung17b_peer_hex_digit(call_id);

    if (frame == NULL || offset == NULL || call_id == 0u ||
            *offset + 2u > frame_length || frame[*offset] != call_high ||
            frame[*offset + 1u] != call_low)
        return -1;
    *offset += 2u;
    return 0;
}

static inline int expose_rung17b_peer_phase_valid(const char *phase) {
    return phase != NULL &&
        (strcmp(phase, "outgoing") == 0 || strcmp(phase, "incoming") == 0);
}

/* The outgoing dial is not authorized by building or booting the image.  The
 * native client emits a fresh challenge only after every modem/data
 * prerequisite is ready, and accepts this exact response before constructing
 * the Voice Dial request.  Input buffered before the challenge is rejected by
 * the caller, while the nonce makes stale and cross-run commands fail closed.
 *
 * @ref LLP 0157#17b-phone-call — a real carrier call requires a fresh attended
 * action after native readiness; temporary boot alone must never place it.
 */
static inline int expose_rung17b_peer_parse_dial_go(
        const uint8_t *frame, size_t frame_length, const char *dial_hex) {
    size_t offset = 0;

    if (frame == NULL || frame_length == 0u ||
            frame_length > EXPOSE_RUNG17B_PEER_FRAME_MAX)
        return -1;
    if (expose_rung17b_peer_consume_literal(frame, frame_length, &offset,
            "EXPOSE_RUNG17B_DIAL_GO_V1 dial=") != 0 ||
            expose_rung17b_peer_consume_expected_hex(frame, frame_length,
                &offset, dial_hex) != 0 || offset >= frame_length ||
            frame[offset++] != (uint8_t)'\n' || offset != frame_length)
        return -1;
    return 0;
}

/* The attended callback command is run-bound and reaches the native client
 * before it starts polling for an incoming call. This makes "callback
 * placed" a causal action, rather than a retrospective host-side label that
 * could be reordered with already-buffered modem evidence.
 *
 * @ref LLP 0157#17b-phone-call — the incoming leg must be an attended,
 * exact-peer action in the same retained evidence capsule.
 */
static inline int expose_rung17b_peer_parse_callback_go(
        const uint8_t *frame, size_t frame_length, const char *run_hex) {
    size_t offset = 0;

    if (frame == NULL || frame_length == 0u ||
            frame_length > EXPOSE_RUNG17B_PEER_FRAME_MAX)
        return -1;
    if (expose_rung17b_peer_consume_literal(frame, frame_length, &offset,
            "EXPOSE_RUNG17B_PEER_CALLBACK_GO_V1 run=") != 0 ||
            expose_rung17b_peer_consume_expected_hex(frame, frame_length,
                &offset, run_hex) != 0 || offset >= frame_length ||
            frame[offset++] != (uint8_t)'\n' || offset != frame_length)
        return -1;
    return 0;
}

/* A human confirmation becomes causal only after the controller has seen the
 * fresh device challenge and the native client has accepted the exact
 * phase/call/nonce response. A token buffered on a different host fd cannot
 * by itself advance the native call hold.
 *
 * @ref LLP 0157#17b-phone-call — each two-way-audio observation must be bound
 * to the exact still-connected call leg rather than host selector ordering.
 */
static inline int expose_rung17b_peer_parse_audio_confirmation(
        const uint8_t *frame, size_t frame_length, const char *phase,
        uint8_t call_id, const char *nonce_hex) {
    size_t offset = 0;

    if (frame == NULL || frame_length == 0u ||
            frame_length > EXPOSE_RUNG17B_PEER_FRAME_MAX ||
            !expose_rung17b_peer_phase_valid(phase) || call_id == 0u)
        return -1;
    if (expose_rung17b_peer_consume_literal(frame, frame_length, &offset,
            "EXPOSE_RUNG17B_AUDIO_CONFIRM_V1 phase=") != 0 ||
            expose_rung17b_peer_consume_literal(frame, frame_length, &offset,
                phase) != 0 ||
            expose_rung17b_peer_consume_literal(frame, frame_length, &offset,
                " call=") != 0 ||
            expose_rung17b_peer_consume_expected_call(frame, frame_length,
                &offset, call_id) != 0 ||
            expose_rung17b_peer_consume_literal(frame, frame_length, &offset,
                " nonce=") != 0 ||
            expose_rung17b_peer_consume_expected_hex(frame, frame_length,
                &offset, nonce_hex) != 0 || offset >= frame_length ||
            frame[offset++] != (uint8_t)'\n' || offset != frame_length)
        return -1;
    return 0;
}

/* READY merely announces that the native call is eligible for a peer-side
 * termination attempt. This nonce-bound command is the causal barrier: the
 * native client rechecks the same call in CONVERSATION after accepting it and
 * only then starts observing terminal state.
 *
 * @ref LLP 0157#17b-phone-call — peer-ended credit joins an explicit attended
 * command to the exact native call generation before terminal observation.
 */
static inline int expose_rung17b_peer_parse_hangup_go(
        const uint8_t *frame, size_t frame_length, const char *run_hex,
        const char *ready_hex, uint8_t call_id) {
    size_t offset = 0;

    if (frame == NULL || frame_length == 0u ||
            frame_length > EXPOSE_RUNG17B_PEER_FRAME_MAX || call_id == 0u)
        return -1;
    if (expose_rung17b_peer_consume_literal(frame, frame_length, &offset,
            "EXPOSE_RUNG17B_PEER_HANGUP_GO_V1 run=") != 0 ||
            expose_rung17b_peer_consume_expected_hex(frame, frame_length,
                &offset, run_hex) != 0 ||
            expose_rung17b_peer_consume_literal(frame, frame_length, &offset,
                " ready=") != 0 ||
            expose_rung17b_peer_consume_expected_hex(frame, frame_length,
                &offset, ready_hex) != 0 ||
            expose_rung17b_peer_consume_literal(frame, frame_length, &offset,
                " call=") != 0 ||
            expose_rung17b_peer_consume_expected_call(frame, frame_length,
                &offset, call_id) != 0 || offset >= frame_length ||
            frame[offset++] != (uint8_t)'\n' || offset != frame_length)
        return -1;
    return 0;
}

/* Parse exactly one canonical host-to-device attestation frame. The nonces
 * make stale/cross-run input fail, while the transcript digest lets the final
 * host verifier join this native record to its peer-side event sequence.
 * They do not authenticate a malicious live host.
 *
 * @ref LLP 0157#17b-phone-call — peer hangup credit requires correlated
 * peer-side evidence; modem end state alone cannot attribute the actor.
 */
static inline int expose_rung17b_peer_parse_attestation(
        const uint8_t *frame, size_t frame_length, const char *run_hex,
        const char *ready_hex, const char *final_hex, uint8_t call_id,
        struct expose_rung17b_peer_attestation *attestation) {
    char transcript_sha256[65];
    size_t offset = 0;
    size_t index;

    if (frame == NULL || attestation == NULL || frame_length == 0u ||
            frame_length > EXPOSE_RUNG17B_PEER_FRAME_MAX)
        return -1;
    if (expose_rung17b_peer_consume_literal(frame, frame_length, &offset,
            "EXPOSE_RUNG17B_PEER_ATTEST_V1 run=") != 0 ||
            expose_rung17b_peer_consume_expected_hex(frame, frame_length,
                &offset, run_hex) != 0 ||
            expose_rung17b_peer_consume_literal(frame, frame_length, &offset,
                " ready=") != 0 ||
            expose_rung17b_peer_consume_expected_hex(frame, frame_length,
                &offset, ready_hex) != 0 ||
            expose_rung17b_peer_consume_literal(frame, frame_length, &offset,
                " final=") != 0 ||
            expose_rung17b_peer_consume_expected_hex(frame, frame_length,
                &offset, final_hex) != 0 ||
            expose_rung17b_peer_consume_literal(frame, frame_length, &offset,
                " call=") != 0 ||
            expose_rung17b_peer_consume_expected_call(frame, frame_length,
                &offset, call_id) != 0)
        return -1;
    if (expose_rung17b_peer_consume_literal(frame, frame_length, &offset,
            " action=hangup result=peer-ended transcript=") != 0)
        return -1;
    for (index = 0; index < 64u; index++) {
        if (offset >= frame_length ||
                !expose_rung17b_peer_is_lower_hex(frame[offset]))
            return -1;
        transcript_sha256[index] = (char)frame[offset++];
    }
    transcript_sha256[64] = '\0';
    if (offset >= frame_length || frame[offset++] != (uint8_t)'\n' ||
            offset != frame_length)
        return -1;
    for (index = 0; index <= 64u; index++)
        attestation->transcript_sha256[index] = transcript_sha256[index];
    return 0;
}

#endif
