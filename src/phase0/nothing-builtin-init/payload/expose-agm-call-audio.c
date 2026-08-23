/* Native N-CLEAR voice-call audio graph.
 *
 * This process deliberately calls the open AudioReach Graph Manager API
 * directly. It does not load PAL, an Android audio HAL, Binder, or a vendor
 * audio service. The build must link the complete executing userspace closure
 * from pinned source; a stock libagm build is only a diagnostic oracle and is
 * ineligible for rung credit.
 *
 * @ref LLP 0104#required-for-bar-b-real-phone-viability — reference-phone
 * telephony is native-only; a vendor userspace island cannot satisfy it.
 * @ref LLP 0157#17b-phone-call — a connected VoLTE call needs a live native
 * RX/TX AudioReach graph and independently verified acoustic audio.
 */

#include <agm/agm_api.h>
#include <tinyalsa/asoundlib.h>

#include <dirent.h>
#include <errno.h>
#include <limits.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#include "expose-agm-metadata-wire.h"
#include "expose-agm-voice-wire.h"

#ifdef EXPOSE_RUNG17B_CALL_ENABLED
#include <expose-rung17b-target.generated.h>
#include "expose-rung17b-target-runtime.h"
#define EXPOSE_AGM_RX_SESSION EXPOSE_RUNG17B_AUDIO_RX_SESSION
#define EXPOSE_AGM_TX_SESSION EXPOSE_RUNG17B_AUDIO_TX_SESSION
#define EXPOSE_AGM_RX_AIF_NAME EXPOSE_RUNG17B_AUDIO_RX_AIF
#define EXPOSE_AGM_TX_AIF_NAME EXPOSE_RUNG17B_AUDIO_TX_AIF
#define EXPOSE_AGM_VOICE_VSID EXPOSE_RUNG17B_AUDIO_VSID
#define EXPOSE_AGM_ACDB_NAME EXPOSE_RUNG17B_AUDIO_ACDB_NAME
#define EXPOSE_AGM_ACDB_BYTES EXPOSE_RUNG17B_AUDIO_ACDB_SIZE
#define EXPOSE_AGM_ACDB_SHA256 EXPOSE_RUNG17B_AUDIO_ACDB_SHA256
#define EXPOSE_AGM_QWSP_NAME EXPOSE_RUNG17B_AUDIO_QWSP_NAME
#define EXPOSE_AGM_QWSP_BYTES EXPOSE_RUNG17B_AUDIO_QWSP_SIZE
#define EXPOSE_AGM_QWSP_SHA256 EXPOSE_RUNG17B_AUDIO_QWSP_SHA256
#else
/* Diagnostic-only defaults preserve the source-build oracle. They can never
 * enter a call-enabled artifact because that build includes the generated
 * target contract above. */
#define EXPOSE_AGM_RX_SESSION 106u
#define EXPOSE_AGM_TX_SESSION 108u
#define EXPOSE_AGM_RX_AIF_NAME "MI2S-LPAIF-RX-PRIMARY"
#define EXPOSE_AGM_TX_AIF_NAME "CODEC_DMA-LPAIF_RXTX-TX-3"
#define EXPOSE_AGM_VOICE_VSID UINT32_C(0x11c05000)
#define EXPOSE_AGM_ACDB_NAME "QRD_kera_acdb_cal.acdb"
#define EXPOSE_AGM_ACDB_BYTES 3367322LL
#define EXPOSE_AGM_ACDB_SHA256 \
    "22b69cc9d077bbadba84aa26b0d830dc9bceec7efce63dc0665c062acf848b6b"
#define EXPOSE_AGM_QWSP_NAME "QRD_kera_workspaceFileXml.qwsp"
#define EXPOSE_AGM_QWSP_BYTES 929792LL
#define EXPOSE_AGM_QWSP_SHA256 \
    "151c662e72708c6849e74e526bd915c04fc252d42354affa2fae699b6297516d"
#endif

#define EXPOSE_AGM_PROPERTY_ID 0x08000010u
#define EXPOSE_AGM_METADATA_MAX 96u
#define EXPOSE_AGM_AIF_LIMIT 256u
#define EXPOSE_AGM_TAG_INFO_LIMIT (1024u * 1024u)
#define EXPOSE_MIXER_VALUE_LIMIT 16u
#define EXPOSE_AGM_VOICE_PARAMETER_MAX 128u
#define EXPOSE_AGM_VOICE_VOLUME_INDEX 4u
#define EXPOSE_AGM_SPK_PRO_DEV_MAP 0xbe000000u
#define EXPOSE_AGM_SPK_PRO_DISABLED 0u
#define EXPOSE_AGM_ACDB_DIRECTORY "/expose-acdbdata"

#define EXPOSE_AGM_CALL_ROUTE_SPEAKER_DIAGNOSTIC 0
#define EXPOSE_AGM_CALL_ROUTE_HANDSET_TX_ONLY 1
#define EXPOSE_AGM_CALL_ROUTE_HANDSET_TWO_WAY 2
#ifndef EXPOSE_AGM_CALL_ROUTE
#define EXPOSE_AGM_CALL_ROUTE EXPOSE_AGM_CALL_ROUTE_SPEAKER_DIAGNOSTIC
#endif

#if EXPOSE_AGM_CALL_ROUTE == EXPOSE_AGM_CALL_ROUTE_SPEAKER_DIAGNOSTIC
#define EXPOSE_AGM_CALL_ROUTE_NAME "speaker-diagnostic"
#define EXPOSE_AGM_RX_ROUTE_NAME "protected-speaker-diagnostic"
#define EXPOSE_AGM_RX_DEVICE_VALUE 0xa2000001u
#define EXPOSE_AGM_TX_DEVICE_VALUE 0xa3000001u
#define EXPOSE_AGM_START_RX 1
#elif EXPOSE_AGM_CALL_ROUTE == EXPOSE_AGM_CALL_ROUTE_HANDSET_TX_ONLY
#define EXPOSE_AGM_CALL_ROUTE_NAME "handset-tx-only"
#define EXPOSE_AGM_RX_ROUTE_NAME "unstarted-handset-control-plane"
#define EXPOSE_AGM_RX_DEVICE_VALUE 0xa2000004u
#define EXPOSE_AGM_TX_DEVICE_VALUE 0xa3000004u
#define EXPOSE_AGM_START_RX 0
#elif EXPOSE_AGM_CALL_ROUTE == EXPOSE_AGM_CALL_ROUTE_HANDSET_TWO_WAY
#define EXPOSE_AGM_CALL_ROUTE_NAME "handset-two-way"
#define EXPOSE_AGM_RX_ROUTE_NAME "receiver-earpiece"
#define EXPOSE_AGM_RX_DEVICE_VALUE 0xa2000004u
#define EXPOSE_AGM_TX_DEVICE_VALUE 0xa3000004u
#define EXPOSE_AGM_START_RX 1
#else
#error "invalid EXPOSE_AGM_CALL_ROUTE"
#endif

static volatile sig_atomic_t expose_stop_requested;

struct expose_metadata_blob {
    uint8_t bytes[EXPOSE_AGM_METADATA_MAX];
    size_t length;
};

struct expose_tag_snapshot {
    uint8_t *payload;
    size_t length;
    uint32_t tags;
};

enum expose_mixer_target_kind {
    EXPOSE_MIXER_INTEGER,
    EXPOSE_MIXER_ENUM,
};

struct expose_mixer_target {
    const char *name;
    enum expose_mixer_target_kind kind;
    long integer;
    const char *enum_name;
    unsigned int saved_count;
    long saved_values[EXPOSE_MIXER_VALUE_LIMIT];
    char saved_enum[64];
    int saved;
};

struct expose_direction_observation {
    const char *direction;
    const char *route;
    const char *aif_name;
    uint32_t session_id;
    uint32_t device_value;
    int media_configured;
    int metadata_configured;
    int connected;
    int opened;
    int session_configured;
    int pre_graph_observed;
    int pre_guard_passed;
    int voice_parameters_set;
    int prepared;
    int prepared_graph_observed;
    int prepared_guard_passed;
    size_t physical_controls;
    int physical_route_applied;
    int started;
    int post_graph_observed;
    int post_guard_passed;
    int ready;
};

/* The TX-only build omits every RX/amp control. The handset two-way build uses
 * stock's unprotected handset graph and Awinic device-0 Receiver profile; it
 * must never substitute the speaker profile. The legacy speaker diagnostic is
 * retained only as a comparison mode; its runtime tag guard rejects the
 * protected graph before this route is applied. The original Image-205 binary
 * remains immutable in retained artifacts and is not rebuilt from this source.
 *
 * The microphone controls are the retained 2601281407 stock build's exact
 * handset-mic -> amic_1_3 expansion. Its resource manager exposes a logical
 * two-channel, 48 kHz, 16-bit voice device on CODEC_DMA-LPAIF_RXTX-TX-3. The
 * live kernel endpoint channel map is populated only after that safe input
 * route is active, so its verified count is applied immediately before TX
 * prepare. Every selected control is read before mutation, verified after
 * mutation, and restored on teardown.
 *
 * @ref LLP 0157#17b-phone-call — the Awinic loudspeaker graph is a recorded
 * architecture wall; only TX-only or Receiver-profile experiments are safe
 * without PAL-owned VI/CPS protection. */
static struct expose_mixer_target expose_rx_physical_route[] = {
#if EXPOSE_AGM_CALL_ROUTE == EXPOSE_AGM_CALL_ROUTE_SPEAKER_DIAGNOSTIC
    { "RX_MACRO RX0 MUX", EXPOSE_MIXER_ENUM, 0, "AIF1_PB", 0, {0}, "", 0 },
    { "RX_MACRO RX1 MUX", EXPOSE_MIXER_ENUM, 0, "AIF1_PB", 0, {0}, "", 0 },
    { "RX INT0_1 MIX1 INP0", EXPOSE_MIXER_ENUM, 0, "RX0", 0, {0}, "", 0 },
    { "RX INT0_2 MUX", EXPOSE_MIXER_ENUM, 0, "RX0", 0, {0}, "", 0 },
    { "RX INT1_1 MIX1 INP0", EXPOSE_MIXER_ENUM, 0, "RX0", 0, {0}, "", 0 },
    { "RX INT1_2 MUX", EXPOSE_MIXER_ENUM, 0, "RX0", 0, {0}, "", 0 },
    { "AUX_MIXER Switch", EXPOSE_MIXER_INTEGER, 1, NULL, 0, {0}, "", 0 },
    { "DAC1 Switch", EXPOSE_MIXER_INTEGER, 1, NULL, 0, {0}, "", 0 },
    { "DAC2 Switch", EXPOSE_MIXER_INTEGER, 1, NULL, 0, {0}, "", 0 },
    { "aw882xx_rx_switch", EXPOSE_MIXER_ENUM, 0, "Enable", 0, {0}, "", 0 },
    { "aw_dev_0_prof", EXPOSE_MIXER_ENUM, 0, "Music", 0, {0}, "", 0 },
    { "aw_dev_0_switch", EXPOSE_MIXER_ENUM, 0, "Enable", 0, {0}, "", 0 },
    { "aw_dev_1_switch", EXPOSE_MIXER_ENUM, 0, "Disable", 0, {0}, "", 0 },
    { "aw_dev_0_volume", EXPOSE_MIXER_INTEGER, 0, NULL, 0, {0}, "", 0 },
    { "aw_dev_1_volume", EXPOSE_MIXER_INTEGER, 0, NULL, 0, {0}, "", 0 },
#elif EXPOSE_AGM_CALL_ROUTE == EXPOSE_AGM_CALL_ROUTE_HANDSET_TWO_WAY
    /* Exact voice-handset-tmus -> handset expansion from retained 2601281407
     * stock XML. Its resource manager selects MI2S-LPAIF-RX-PRIMARY at 48 kHz,
     * two channels, 32-bit and explicitly sets handset_protection_enabled=0.
     * The AudioReach AIF graph owns MI2S; do not inherit the rung-11 raw PCM
     * speaker route's RX macro, DAC, or non-stock aw882xx controls. */
    { "aw_dev_0_prof", EXPOSE_MIXER_ENUM, 0, "Receiver", 0, {0}, "", 0 },
    { "aw_dev_0_switch", EXPOSE_MIXER_ENUM, 0, "Enable", 0, {0}, "", 0 },
    { "aw_dev_1_switch", EXPOSE_MIXER_ENUM, 0, "Disable", 0, {0}, "", 0 },
#else
    /* ISO C does not admit a zero-length array. This sentinel is never used:
     * EXPOSE_AGM_RX_PHYSICAL_COUNT is zero in the TX-only build. */
    { NULL, EXPOSE_MIXER_INTEGER, 0, NULL, 0, {0}, "", 0 },
#endif
};

static struct expose_mixer_target expose_tx_physical_route[] = {
    { "TX_AIF1_CAP Mixer DEC1", EXPOSE_MIXER_INTEGER, 1, NULL, 0, {0}, "", 0 },
    { "TX_AIF1_CAP Mixer DEC2", EXPOSE_MIXER_INTEGER, 1, NULL, 0, {0}, "", 0 },
    { "TX DEC1 MUX", EXPOSE_MIXER_ENUM, 0, "SWR_MIC", 0, {0}, "", 0 },
    { "TX DEC2 MUX", EXPOSE_MIXER_ENUM, 0, "SWR_MIC", 0, {0}, "", 0 },
    { "TX SMIC MUX1", EXPOSE_MIXER_ENUM, 0, "SWR_MIC0", 0, {0}, "", 0 },
    { "TX SMIC MUX2", EXPOSE_MIXER_ENUM, 0, "SWR_MIC4", 0, {0}, "", 0 },
    { "ADC1 MUX", EXPOSE_MIXER_ENUM, 0, "CH1_AMIC1", 0, {0}, "", 0 },
    { "ADC2 MUX", EXPOSE_MIXER_ENUM, 0, "CH2_AMIC3", 0, {0}, "", 0 },
    { "ADC1 ChMap", EXPOSE_MIXER_ENUM, 0, "SWRM_TX1_CH1", 0, {0}, "", 0 },
    { "ADC2 ChMap", EXPOSE_MIXER_ENUM, 0, "SWRM_TX2_CH1", 0, {0}, "", 0 },
    { "ADC2_BCS Disable", EXPOSE_MIXER_INTEGER, 1, NULL, 0, {0}, "", 0 },
    { "TX0 MODE", EXPOSE_MIXER_ENUM, 0, "ADC_NORMAL", 0, {0}, "", 0 },
    { "TX1 MODE", EXPOSE_MIXER_ENUM, 0, "ADC_NORMAL", 0, {0}, "", 0 },
    { "AMIC1_MIXER Switch", EXPOSE_MIXER_INTEGER, 1, NULL, 0, {0}, "", 0 },
    { "AMIC3_MIXER Switch", EXPOSE_MIXER_INTEGER, 1, NULL, 0, {0}, "", 0 },
    { "ADC1 Volume", EXPOSE_MIXER_INTEGER, 6, NULL, 0, {0}, "", 0 },
    { "ADC2 Volume", EXPOSE_MIXER_INTEGER, 6, NULL, 0, {0}, "", 0 },
};

#if EXPOSE_AGM_CALL_ROUTE == EXPOSE_AGM_CALL_ROUTE_SPEAKER_DIAGNOSTIC
_Static_assert(sizeof(expose_rx_physical_route) /
    sizeof(expose_rx_physical_route[0]) == 15u,
    "speaker diagnostic RX route control count changed");
#define EXPOSE_AGM_RX_PHYSICAL_COUNT 15u
#elif EXPOSE_AGM_CALL_ROUTE == EXPOSE_AGM_CALL_ROUTE_HANDSET_TX_ONLY
_Static_assert(sizeof(expose_rx_physical_route) /
    sizeof(expose_rx_physical_route[0]) == 1u,
    "TX-only RX sentinel count changed");
#define EXPOSE_AGM_RX_PHYSICAL_COUNT 0u
#else
_Static_assert(sizeof(expose_rx_physical_route) /
    sizeof(expose_rx_physical_route[0]) == 3u,
    "two-way handset RX route must contain only receiver controls");
#define EXPOSE_AGM_RX_PHYSICAL_COUNT 3u
#endif
_Static_assert(sizeof(expose_tx_physical_route) /
    sizeof(expose_tx_physical_route[0]) == 17u,
    "TX route must contain only handset microphone controls");
#define EXPOSE_AGM_TX_PHYSICAL_COUNT 17u

static const struct expose_agm_metadata_kv expose_rx_stream_kv[] = {
    { 0xa1000000u, 0xa1000010u },
    { 0xb3000000u, 0xb3000001u },
    { 0xaf000000u, 0xaf000001u },
};
static const struct expose_agm_metadata_kv expose_tx_stream_kv[] = {
    { 0xb1000000u, 0xb1000007u },
    { 0xb3000000u, 0xb3000001u },
};
static const struct expose_agm_metadata_kv expose_rx_device_kv[] = {
    { 0xa2000000u, EXPOSE_AGM_RX_DEVICE_VALUE },
};
#if EXPOSE_AGM_CALL_ROUTE == EXPOSE_AGM_CALL_ROUTE_SPEAKER_DIAGNOSTIC
static const struct expose_agm_metadata_kv expose_rx_device_cal[] = {
    /* N-PINK stock requests LEFT_RIGHT protection here, but the native stack
     * has no validated AW882xx protection owner yet. Explicitly request the
     * public SP_DISABLED calibration and separately reject every known SP,
     * VI, or CPS tag/module from the instantiated graph before start. This
     * CKV alone does not select topology. */
    { EXPOSE_AGM_SPK_PRO_DEV_MAP, EXPOSE_AGM_SPK_PRO_DISABLED },
};
#define EXPOSE_AGM_RX_DEVICE_CAL expose_rx_device_cal
#define EXPOSE_AGM_RX_DEVICE_CAL_COUNT 1u
#else
/* Stock explicitly disables protection for the handset/Receiver topology.
 * Passing no speaker-protection CKV is distinct from asking ACDB to disable a
 * protection module in the protected loudspeaker topology. */
#define EXPOSE_AGM_RX_DEVICE_CAL NULL
#define EXPOSE_AGM_RX_DEVICE_CAL_COUNT 0u
#endif
static const struct expose_agm_metadata_kv expose_tx_device_kv[] = {
    { 0xa3000000u, EXPOSE_AGM_TX_DEVICE_VALUE },
};
static const struct expose_agm_metadata_kv expose_rx_pair_kv[] = {
    { 0xa2000000u, EXPOSE_AGM_RX_DEVICE_VALUE },
    { 0xac000000u, 0xac000005u },
    { 0xa1000000u, 0xa1000010u },
    { 0xb3000000u, 0xb3000001u },
    { 0xa2000000u, EXPOSE_AGM_RX_DEVICE_VALUE },
};
static const struct expose_agm_metadata_kv expose_tx_pair_kv[] = {
    { 0xa3000000u, EXPOSE_AGM_TX_DEVICE_VALUE },
    { 0xad000000u, 0xad000009u },
    { 0xb1000000u, 0xb1000007u },
    { 0xb3000000u, 0xb3000001u },
    { 0xa3000000u, EXPOSE_AGM_TX_DEVICE_VALUE },
};
static const uint32_t expose_stream_property[] = { 1u };
static const uint32_t expose_device_property[] = { 2u, 5u };
static const uint32_t expose_pair_property[] = { 3u };

static void expose_signal_handler(int signal_number)
{
    (void)signal_number;
    expose_stop_requested = 1;
}

static int expose_install_signal_handlers(void)
{
    struct sigaction action;

    memset(&action, 0, sizeof(action));
    action.sa_handler = expose_signal_handler;
    if (sigemptyset(&action.sa_mask) != 0 ||
            sigaction(SIGTERM, &action, NULL) != 0 ||
            sigaction(SIGINT, &action, NULL) != 0)
        return -1;
    return 0;
}

static int expose_make_metadata(struct expose_metadata_blob *blob,
        const struct expose_agm_metadata_kv *graph, size_t graph_count,
        const struct expose_agm_metadata_kv *calibration,
        size_t calibration_count, const uint32_t *property,
        size_t property_count)
{
    memset(blob, 0, sizeof(*blob));
    return expose_agm_metadata_pack(blob->bytes, sizeof(blob->bytes), graph,
        graph_count, calibration, calibration_count, EXPOSE_AGM_PROPERTY_ID,
        property, property_count, &blob->length);
}

static int expose_agm_call(const char *step, int rc)
{
    printf("agm_call_audio_step step=%s status=%d\n", step, rc);
    return rc;
}

static int expose_preflight_regular_file(const char *path, off_t size)
{
    struct stat info;

    return lstat(path, &info) == 0 && S_ISREG(info.st_mode) &&
        info.st_size == size && access(path, R_OK) == 0 ? 0 : -1;
}

static int expose_preflight_character_device(const char *path)
{
    struct stat info;

    return lstat(path, &info) == 0 && S_ISCHR(info.st_mode) &&
        access(path, R_OK | W_OK) == 0 ? 0 : -1;
}

static int expose_preflight_absent(const char *path)
{
    struct stat info;

    errno = 0;
    return lstat(path, &info) != 0 && errno == ENOENT ? 0 : -1;
}

static int expose_preflight_acdb(void)
{
    char acdb_path[PATH_MAX];
    char qwsp_path[PATH_MAX];
    DIR *directory;
    struct dirent *entry;
    unsigned int entries = 0;
    unsigned int acdb = 0;
    unsigned int qwsp = 0;

    if (snprintf(acdb_path, sizeof(acdb_path), "%s/%s",
                EXPOSE_AGM_ACDB_DIRECTORY, EXPOSE_AGM_ACDB_NAME) >=
            (int)sizeof(acdb_path) ||
            snprintf(qwsp_path, sizeof(qwsp_path), "%s/%s",
                EXPOSE_AGM_ACDB_DIRECTORY, EXPOSE_AGM_QWSP_NAME) >=
            (int)sizeof(qwsp_path) ||
            expose_preflight_regular_file(acdb_path,
                (off_t)EXPOSE_AGM_ACDB_BYTES) != 0 ||
            expose_preflight_regular_file(qwsp_path,
                (off_t)EXPOSE_AGM_QWSP_BYTES) != 0)
        return -1;
    directory = opendir(EXPOSE_AGM_ACDB_DIRECTORY);
    if (directory == NULL) return -1;
    while ((entry = readdir(directory)) != NULL) {
        if (strcmp(entry->d_name, ".") == 0 ||
                strcmp(entry->d_name, "..") == 0)
            continue;
        entries++;
        if (strcmp(entry->d_name, EXPOSE_AGM_ACDB_NAME) == 0)
            acdb++;
        else if (strcmp(entry->d_name, EXPOSE_AGM_QWSP_NAME) == 0)
            qwsp++;
        else {
            (void)closedir(directory);
            return -1;
        }
    }
    if (closedir(directory) != 0 || entries != 2u || acdb != 1u ||
            qwsp != 1u)
        return -1;
    printf("agm_call_audio_acdb files=2 acdb_bytes=%lld acdb_expected_sha256=%s qwsp_bytes=%lld qwsp_expected_sha256=%s manifest_hash_required=1\n",
        EXPOSE_AGM_ACDB_BYTES, EXPOSE_AGM_ACDB_SHA256,
        EXPOSE_AGM_QWSP_BYTES, EXPOSE_AGM_QWSP_SHA256);
    return 0;
}

static int expose_preflight_asound(unsigned int *rx_device_out,
        unsigned int *tx_device_out)
{
    FILE *file;
    char line[512];
    unsigned int cards = 0;
    unsigned int pcm_entries = 0;
    unsigned int rx = 0;
    unsigned int tx = 0;
    unsigned int rx_device = UINT_MAX;
    unsigned int tx_device = UINT_MAX;

    if (rx_device_out == NULL || tx_device_out == NULL) return -1;

    file = fopen("/proc/asound/cards", "r");
    if (file == NULL) return -1;
    while (fgets(line, sizeof(line), file) != NULL) {
        unsigned int card;

        if (sscanf(line, " %u [", &card) == 1) {
            cards++;
            if (cards == 1u && card != 0u) {
                (void)fclose(file);
                return -1;
            }
        }
    }
    if (fclose(file) != 0 || cards == 0u) return -1;

    file = fopen("/proc/asound/pcm", "r");
    if (file == NULL) return -1;
    while (fgets(line, sizeof(line), file) != NULL) {
        unsigned int card;
        unsigned int device;

        if (sscanf(line, " %u-%u:", &card, &device) != 2) continue;
        pcm_entries++;
        if (pcm_entries == 1u && card != 0u) {
            (void)fclose(file);
            return -1;
        }
        if (strstr(line, EXPOSE_AGM_RX_AIF_NAME) != NULL) {
            if (card != 0u) {
                (void)fclose(file);
                return -1;
            }
            rx_device = device;
            rx++;
        }
        if (strstr(line, EXPOSE_AGM_TX_AIF_NAME) != NULL) {
            if (card != 0u) {
                (void)fclose(file);
                return -1;
            }
            tx_device = device;
            tx++;
        }
    }
    if (fclose(file) != 0 || pcm_entries == 0u || rx != 1u || tx != 1u)
        return -1;
    *rx_device_out = rx_device;
    *tx_device_out = tx_device;
    printf("agm_call_audio_asound first_card=0 first_pcm_card=0 rx_matches=%u rx_device=%u tx_matches=%u tx_device=%u\n",
        rx, rx_device, tx, tx_device);
    return 0;
}

static int expose_preflight_runtime(void)
{
    static const char *const devices[] = {
        "/dev/snd/controlC0",
        "/dev/dma_heap/system",
        "/dev/msm_audio_ion",
        "/dev/aud_pasthru_adsp",
    };
    char rx_pcm[PATH_MAX];
    char tx_pcm[PATH_MAX];
    unsigned int rx_device;
    unsigned int tx_device;
    size_t index;

    if (expose_preflight_acdb() != 0 ||
            expose_preflight_absent("/expose-card-defs.xml") != 0 ||
            expose_preflight_absent("/expose-card-defs-native.xml") != 0 ||
            expose_preflight_asound(&rx_device, &tx_device) != 0 ||
            snprintf(rx_pcm, sizeof(rx_pcm), "/dev/snd/pcmC0D%up",
                rx_device) >= (int)sizeof(rx_pcm) ||
            snprintf(tx_pcm, sizeof(tx_pcm), "/dev/snd/pcmC0D%uc",
                tx_device) >= (int)sizeof(tx_pcm))
        return -1;
    printf("agm_call_audio_card_defs status=disabled_by_absence\n");
    for (index = 0; index < sizeof(devices) / sizeof(devices[0]); index++) {
        if (expose_preflight_character_device(devices[index]) != 0)
            return -1;
        printf("agm_call_audio_device path=%s status=ready\n", devices[index]);
    }
    if (expose_preflight_character_device(rx_pcm) != 0 ||
            expose_preflight_character_device(tx_pcm) != 0)
        return -1;
    printf("agm_call_audio_device path=%s status=ready\n", rx_pcm);
    printf("agm_call_audio_device path=%s status=ready\n", tx_pcm);
    return 0;
}

static int expose_find_aif(uint32_t *rx_aif, uint32_t *tx_aif)
{
    struct aif_info *list = NULL;
    size_t count = 0;
    size_t index;
    unsigned int rx_matches = 0;
    unsigned int tx_matches = 0;
    int rc;

    rc = agm_get_aif_info_list(NULL, &count);
    if (rc != 0 || count == 0 || count > EXPOSE_AGM_AIF_LIMIT) return -1;
    if (count > SIZE_MAX / sizeof(*list)) return -1;
    list = calloc(count, sizeof(*list));
    if (list == NULL) return -1;
    rc = agm_get_aif_info_list(list, &count);
    if (rc != 0 || count == 0 || count > EXPOSE_AGM_AIF_LIMIT) {
        free(list);
        return -1;
    }
    for (index = 0; index < count; index++) {
        if (memchr(list[index].aif_name, '\0', AIF_NAME_MAX_LEN) == NULL)
            continue;
        if (list[index].dir == RX &&
                strcmp(list[index].aif_name, EXPOSE_AGM_RX_AIF_NAME) == 0) {
            if (index > UINT32_MAX) continue;
            *rx_aif = (uint32_t)index;
            rx_matches++;
        }
        if (list[index].dir == TX &&
                strcmp(list[index].aif_name, EXPOSE_AGM_TX_AIF_NAME) == 0) {
            if (index > UINT32_MAX) continue;
            *tx_aif = (uint32_t)index;
            tx_matches++;
        }
    }
    printf("agm_call_audio_aifs count=%zu rx_matches=%u tx_matches=%u\n",
        count, rx_matches, tx_matches);
    free(list);
    return rx_matches == 1 && tx_matches == 1 ? 0 : -1;
}

static int expose_save_and_set_control(struct mixer *mixer,
        struct expose_mixer_target *target)
{
    struct mixer_ctl *control = mixer_get_ctl_by_name(mixer, target->name);
    enum mixer_ctl_type type;
    unsigned int count;
    unsigned int index;

    if (control == NULL) return -1;
    type = mixer_ctl_get_type(control);
    count = mixer_ctl_get_num_values(control);
    if (count == 0 || count > EXPOSE_MIXER_VALUE_LIMIT) return -1;
    target->saved_count = count;
    if (target->kind == EXPOSE_MIXER_ENUM) {
        int raw_value;
        unsigned int value;
        const char *name;

        if (type != MIXER_CTL_TYPE_ENUM) return -1;
        raw_value = mixer_ctl_get_value(control, 0);
        if (raw_value < 0) return -1;
        value = (unsigned int)raw_value;
        name = mixer_ctl_get_enum_string(control, value);
        if (name == NULL || strlen(name) >= sizeof(target->saved_enum))
            return -1;
        memcpy(target->saved_enum, name, strlen(name) + 1);
        target->saved = 1;
        if (mixer_ctl_set_enum_by_string(control, target->enum_name) != 0)
            return -1;
        raw_value = mixer_ctl_get_value(control, 0);
        if (raw_value < 0) return -1;
        value = (unsigned int)raw_value;
        name = mixer_ctl_get_enum_string(control, value);
        if (name == NULL || strcmp(name, target->enum_name) != 0) return -1;
    } else {
        if (type != MIXER_CTL_TYPE_BOOL && type != MIXER_CTL_TYPE_INT)
            return -1;
        for (index = 0; index < count; index++) {
            int value = mixer_ctl_get_value(control, index);

            if (value < 0) return -1;
            target->saved_values[index] = value;
        }
        target->saved = 1;
        for (index = 0; index < count; index++) {
            int value;

            if (mixer_ctl_set_value(control, index, target->integer) != 0)
                return -1;
            value = mixer_ctl_get_value(control, index);
            if (value < 0 || value != target->integer)
                return -1;
        }
    }
    printf("agm_call_audio_route control=%s result=verified\n", target->name);
    return 0;
}

static int expose_restore_control(struct mixer *mixer,
        struct expose_mixer_target *target)
{
    struct mixer_ctl *control;
    unsigned int index;

    if (!target->saved) return 0;
    control = mixer_get_ctl_by_name(mixer, target->name);
    if (control == NULL) return -1;
    if (target->kind == EXPOSE_MIXER_ENUM) {
        if (mixer_ctl_set_enum_by_string(control, target->saved_enum) != 0)
            return -1;
    } else {
        for (index = 0; index < target->saved_count; index++)
            if (mixer_ctl_set_value(control, index,
                    target->saved_values[index]) != 0)
                return -1;
    }
    target->saved = 0;
    return 0;
}

static int expose_apply_physical_route(struct mixer **mixer_io,
        struct expose_mixer_target *targets, size_t target_count,
        size_t *applied_out)
{
    struct mixer *mixer;
    size_t index;

    if (mixer_io == NULL || applied_out == NULL ||
            (target_count != 0u && targets == NULL))
        return -1;
    *applied_out = 0;
    if (target_count == 0u) return 0;
    mixer = *mixer_io;
    if (mixer == NULL) {
        mixer = mixer_open(0);
        if (mixer == NULL) return -1;
        *mixer_io = mixer;
    }
    for (index = 0; index < target_count; index++) {
        *applied_out = index + 1;
        if (expose_save_and_set_control(mixer, &targets[index]) != 0)
            return -1;
    }
    return 0;
}

static int expose_read_tx_channel_map(struct mixer *mixer, uint32_t aif_id,
        uint32_t *channels_out, uint32_t *mask_out)
{
    struct mixer_ctl *control;
    uint32_t channel_map[16] = {0};
    char control_name[128];
    size_t payload_size;

    if (mixer == NULL || channels_out == NULL || mask_out == NULL) return -1;
    if (snprintf(control_name, sizeof(control_name), "%s Channel Map",
            EXPOSE_AGM_TX_AIF_NAME) >= (int)sizeof(control_name))
        return -1;
    control = mixer_get_ctl_by_name(mixer, control_name);
    payload_size = sizeof(channel_map);
    if (control == NULL) {
        control = mixer_get_ctl_by_name_and_device(mixer,
            "Capture Channel Map", aif_id);
        payload_size = 2u * sizeof(uint32_t);
    }
    if (control == NULL ||
            mixer_ctl_get_array(control, channel_map, payload_size) != 0 ||
            channel_map[0] == 0u || channel_map[0] > 2u ||
            channel_map[1] == 0u)
        return -1;
    *channels_out = channel_map[0];
    *mask_out = channel_map[1];
    printf("agm_call_audio_channel_map direction=tx aif=%s aif_id=%u channels=%u mask=0x%08x status=verified\n",
        EXPOSE_AGM_TX_AIF_NAME, aif_id, *channels_out, *mask_out);
    return 0;
}

static int expose_restore_physical_route(struct mixer *mixer,
        size_t rx_applied, size_t tx_applied)
{
    int failures = 0;

    while (tx_applied != 0) {
        tx_applied--;
        if (expose_restore_control(mixer,
                &expose_tx_physical_route[tx_applied]) != 0)
            failures++;
    }
    while (rx_applied != 0) {
        rx_applied--;
        if (expose_restore_control(mixer,
                &expose_rx_physical_route[rx_applied]) != 0)
            failures++;
    }
    if (mixer != NULL) mixer_close(mixer);
    printf("agm_call_audio_route_restore failures=%d\n", failures);
    return failures == 0 ? 0 : -1;
}

static void expose_report_direction(
        const struct expose_direction_observation *observation)
{
    if (observation == NULL) return;
    printf("agm_call_audio_direction direction=%s route=%s aif=%s session=%u device_value=0x%08x media=%d metadata=%d connected=%d opened=%d configured=%d pre_graph=%d pre_guard=%d voice_parameters=%d prepared=%d prepared_graph=%d prepared_guard=%d physical_controls=%zu physical_route=%d started=%d post_graph=%d post_guard=%d ready=%d\n",
        observation->direction, observation->route, observation->aif_name,
        observation->session_id, observation->device_value,
        observation->media_configured, observation->metadata_configured,
        observation->connected, observation->opened,
        observation->session_configured, observation->pre_graph_observed,
        observation->pre_guard_passed, observation->voice_parameters_set,
        observation->prepared, observation->prepared_graph_observed,
        observation->prepared_guard_passed, observation->physical_controls,
        observation->physical_route_applied, observation->started,
        observation->post_graph_observed, observation->post_guard_passed,
        observation->ready);
}

static void expose_free_tag_snapshot(struct expose_tag_snapshot *snapshot)
{
    if (snapshot == NULL) return;
    free(snapshot->payload);
    memset(snapshot, 0, sizeof(*snapshot));
}

static int expose_fetch_tag_snapshot(uint32_t session_id, uint32_t aif_id,
        const char *direction, struct expose_tag_snapshot *snapshot)
{
    uint8_t *payload;
    size_t size = 0;
    size_t capacity;
    uint32_t tags;
    int rc;

    if (snapshot == NULL) return -1;
    expose_free_tag_snapshot(snapshot);
    rc = agm_session_aif_get_tag_module_info(session_id, aif_id, NULL, &size);
    if (rc != 0 || size < sizeof(uint32_t) ||
            size > EXPOSE_AGM_TAG_INFO_LIMIT)
        return -1;
    capacity = size;
    payload = calloc(1, size);
    if (payload == NULL) return -1;
    rc = agm_session_aif_get_tag_module_info(session_id, aif_id, payload,
        &size);
    if (rc != 0 || size > capacity ||
            expose_agm_voice_validate_tag_list(payload, size, &tags) != 0 ||
            tags == 0u) {
        free(payload);
        return -1;
    }
    snapshot->payload = payload;
    snapshot->length = size;
    snapshot->tags = tags;
    printf("agm_call_audio_graph direction=%s bytes=%zu tags=%u status=%d\n",
        direction, size, tags, rc);
    return 0;
}

static int expose_set_voice_parameter(const char *step, uint32_t session_id,
        uint32_t aif_id, uint8_t *payload, size_t length)
{
    if (payload == NULL || length == 0u) return -1;
    return expose_agm_call(step,
        agm_session_aif_set_params(session_id, aif_id, payload, length));
}

static int expose_reject_protected_graph(const char *direction,
        const struct expose_tag_snapshot *snapshot)
{
    struct expose_agm_voice_protection_violation violation;
    int rc;

    if (direction == NULL || snapshot == NULL) return -1;
    rc = expose_agm_voice_find_protection_violation(snapshot->payload,
        snapshot->length, &violation);
    if (rc == 0) {
        printf("agm_call_audio_protection direction=%s status=absent\n",
            direction);
        return 0;
    }
    printf("agm_call_audio_protection direction=%s status=%s reason=%u tag=0x%08x modules=%u module_id=0x%08x module_iid=0x%08x\n",
        direction, rc > 0 ? "rejected" : "malformed", violation.reason,
        violation.tag, violation.module_count, violation.module_id,
        violation.module_iid);
    return -1;
}

static int expose_append_mfc(uint8_t *bundle, size_t capacity,
        size_t *bundle_length, const struct expose_tag_snapshot *snapshot,
        uint32_t tag, const char *step, int required)
{
    size_t length = 0;
    uint32_t miid = 0;
    int rc;

    if (bundle == NULL || bundle_length == NULL || snapshot == NULL ||
            *bundle_length > capacity) return -1;
    rc = expose_agm_voice_find_single_miid(snapshot->payload,
        snapshot->length, tag, &miid);
    if (rc == 1 && !required) {
        printf("agm_call_audio_optional_mfc step=%s tag=0x%08x result=absent\n",
            step, tag);
        return 0;
    }
    if (rc != 0 || expose_agm_voice_pack_stereo_mfc(
            bundle + *bundle_length, capacity - *bundle_length, miid,
            48000u, 32u, &length) != 0)
        return -1;
    printf("agm_call_audio_mfc step=%s tag=0x%08x miid=0x%08x\n",
        step, tag, miid);
    *bundle_length += length;
    return 0;
}

int main(void)
{
    struct expose_metadata_blob rx_stream;
    struct expose_metadata_blob tx_stream;
    struct expose_metadata_blob rx_device;
    struct expose_metadata_blob tx_device;
    struct expose_metadata_blob rx_pair;
    struct expose_metadata_blob tx_pair;
    struct expose_metadata_blob empty_stream;
    struct expose_metadata_blob empty_device;
    struct expose_metadata_blob empty_pair;
    struct agm_media_config rx_aif_media = {
        .rate = 48000u,
        .channels = 2u,
        .format = AGM_FORMAT_PCM_S32_LE,
        .data_format = AGM_DATA_FORMAT_FIXED_POINT,
    };
    struct agm_media_config tx_aif_media = {
        .rate = 48000u,
        /* This is a safe nonzero provisional value while the graph is opened.
         * The CODEC_DMA hardware Channel Map is zero until the stock handset
         * mic route is active, then its verified live count replaces this
         * value immediately before TX prepare. Keep the two-channel VCPM
         * parameter and session media below.
         *
         * @ref LLP 0157#17b-phone-call — Image 208 localized the fail-closed
         * TX prepare error to the hardware endpoint channel-map check. */
        .channels = 1u,
        .format = AGM_FORMAT_PCM_S16_LE,
        .data_format = AGM_DATA_FORMAT_FIXED_POINT,
    };
    struct agm_media_config session_media = {
        .rate = 48000u,
        .channels = 2u,
        .format = AGM_FORMAT_PCM_S16_LE,
        .data_format = AGM_DATA_FORMAT_INVALID,
    };
    struct agm_session_config rx_session_config;
    struct agm_session_config tx_session_config;
    /* The pinned public header permits NULL for a hostless buffer config, but
     * its session_obj_set_config implementation dereferences the pointer.
     * A zero config preserves hostless/no-I/O semantics without that crash. */
    struct agm_buffer_config hostless_buffer_config;
    struct expose_tag_snapshot rx_tags = {0};
    struct expose_tag_snapshot tx_tags = {0};
    uint8_t vsid_parameter[EXPOSE_AGM_VOICE_PARAMETER_MAX];
    uint8_t channel_parameter[EXPOSE_AGM_VOICE_PARAMETER_MAX];
    uint8_t calibration_parameter[EXPOSE_AGM_VOICE_PARAMETER_MAX];
    uint8_t mfc_parameter[EXPOSE_AGM_VOICE_PARAMETER_MAX];
    size_t vsid_parameter_length = 0;
    size_t channel_parameter_length = 0;
    size_t calibration_parameter_length = 0;
    size_t mfc_parameter_length = 0;
    struct mixer *mixer = NULL;
    size_t rx_physical_controls_applied = 0;
    size_t tx_physical_controls_applied = 0;
    struct expose_direction_observation rx_observation = {
        .direction = "rx",
        .route = EXPOSE_AGM_RX_ROUTE_NAME,
        .aif_name = EXPOSE_AGM_RX_AIF_NAME,
        .session_id = EXPOSE_AGM_RX_SESSION,
        .device_value = EXPOSE_AGM_RX_DEVICE_VALUE,
        .physical_controls = EXPOSE_AGM_RX_PHYSICAL_COUNT,
    };
    struct expose_direction_observation tx_observation = {
        .direction = "tx",
        .route = "handset-mic",
        .aif_name = EXPOSE_AGM_TX_AIF_NAME,
        .session_id = EXPOSE_AGM_TX_SESSION,
        .device_value = EXPOSE_AGM_TX_DEVICE_VALUE,
        .physical_controls = EXPOSE_AGM_TX_PHYSICAL_COUNT,
    };
    uint64_t rx_handle = 0;
    uint64_t tx_handle = 0;
    uint32_t rx_aif = 0;
    uint32_t tx_aif = 0;
    uint32_t tx_live_channels = 0;
    uint32_t tx_live_channel_mask = 0;
    uint32_t post_miid = 0;
    int agm_initialized = 0;
    int rx_stream_metadata_set = 0;
    int rx_device_metadata_set = 0;
    int rx_pair_metadata_set = 0;
    int tx_stream_metadata_set = 0;
    int tx_device_metadata_set = 0;
    int tx_pair_metadata_set = 0;
    int rx_connected = 0;
    int tx_connected = 0;
    int rx_open = 0;
    int tx_open = 0;
    int rx_started = 0;
    int tx_started = 0;
    int setup_ok = 0;
    int cleanup_failures = 0;
    int rc;

    (void)setvbuf(stdout, NULL, _IOLBF, 0);
#ifdef EXPOSE_RUNG17B_CALL_ENABLED
    {
        int target_result = expose_rung17b_validate_runtime_target();

        printf("rung17b_target component=agm runtime_result=%d manifest_exact=%d boot_serial_slot_exact=%d\n",
            target_result,
            target_result != EXPOSE_RUNG17B_TARGET_RUNTIME_MANIFEST,
            target_result == EXPOSE_RUNG17B_TARGET_RUNTIME_OK);
        if (target_result != EXPOSE_RUNG17B_TARGET_RUNTIME_OK) {
            expose_report_direction(&rx_observation);
            expose_report_direction(&tx_observation);
            return 1;
        }
    }
    printf("rung17b_target component=agm id=%s schema=%u manifest_sha256=%s\n",
        EXPOSE_RUNG17B_TARGET_ID, EXPOSE_RUNG17B_TARGET_SCHEMA,
        EXPOSE_RUNG17B_TARGET_MANIFEST_SHA256);
#else
    puts("rung17b_target component=agm status=diagnostic-default noncredit=1");
#endif
    printf("agm_call_audio_route mode=%s rx_started=%d\n",
        EXPOSE_AGM_CALL_ROUTE_NAME, EXPOSE_AGM_START_RX);
    printf("agm_call_audio_media direction=rx aif_rate=%u aif_channels=%u aif_format=%u session_rate=%u session_channels=%u session_format=%u\n",
        rx_aif_media.rate, rx_aif_media.channels, rx_aif_media.format,
        session_media.rate, session_media.channels, session_media.format);
    printf("agm_call_audio_media direction=tx aif_rate=%u aif_channels=%u aif_format=%u session_rate=%u session_channels=%u session_format=%u vcpm_channels=2\n",
        tx_aif_media.rate, tx_aif_media.channels, tx_aif_media.format,
        session_media.rate, session_media.channels, session_media.format);
    memset(&rx_session_config, 0, sizeof(rx_session_config));
    memset(&tx_session_config, 0, sizeof(tx_session_config));
    memset(&hostless_buffer_config, 0, sizeof(hostless_buffer_config));
    rx_session_config.dir = RX;
    rx_session_config.sess_mode = AGM_SESSION_NO_HOST;
    rx_session_config.data_mode = AGM_DATA_INVALID;
    tx_session_config.dir = TX;
    tx_session_config.sess_mode = AGM_SESSION_NO_HOST;
    tx_session_config.data_mode = AGM_DATA_INVALID;

    if (expose_install_signal_handlers() != 0 ||
            expose_preflight_runtime() != 0 ||
            expose_make_metadata(&rx_stream, expose_rx_stream_kv,
                sizeof(expose_rx_stream_kv) / sizeof(expose_rx_stream_kv[0]),
                NULL, 0, expose_stream_property, 1) != 0 ||
            expose_make_metadata(&tx_stream, expose_tx_stream_kv,
                sizeof(expose_tx_stream_kv) / sizeof(expose_tx_stream_kv[0]),
                NULL, 0, expose_stream_property, 1) != 0 ||
            expose_make_metadata(&rx_device, expose_rx_device_kv, 1,
                EXPOSE_AGM_RX_DEVICE_CAL,
                EXPOSE_AGM_RX_DEVICE_CAL_COUNT,
                expose_device_property, 2) != 0 ||
            expose_make_metadata(&tx_device, expose_tx_device_kv, 1,
                NULL, 0, expose_device_property, 2) != 0 ||
            expose_make_metadata(&rx_pair, expose_rx_pair_kv, 5,
                NULL, 0, expose_pair_property, 1) != 0 ||
            expose_make_metadata(&tx_pair, expose_tx_pair_kv, 5,
                NULL, 0, expose_pair_property, 1) != 0 ||
            expose_make_metadata(&empty_stream, NULL, 0, NULL, 0,
                expose_stream_property, 1) != 0 ||
            expose_make_metadata(&empty_device, NULL, 0, NULL, 0,
                expose_device_property, 2) != 0 ||
            expose_make_metadata(&empty_pair, NULL, 0, NULL, 0,
                expose_pair_property, 1) != 0 ||
            expose_agm_voice_pack_vsid(vsid_parameter,
                sizeof(vsid_parameter), EXPOSE_AGM_VOICE_VSID,
                &vsid_parameter_length) != 0 ||
            expose_agm_voice_pack_tx_channels(channel_parameter,
                sizeof(channel_parameter), EXPOSE_AGM_VOICE_VSID, 2u,
                &channel_parameter_length) != 0 ||
            expose_agm_voice_pack_calibration(calibration_parameter,
                sizeof(calibration_parameter), EXPOSE_AGM_VOICE_VSID,
                EXPOSE_AGM_VOICE_VOLUME_INDEX,
                &calibration_parameter_length) != 0) {
        expose_report_direction(&rx_observation);
        expose_report_direction(&tx_observation);
        puts("agm_call_audio_result setup=failed step=local-invariants");
        return 1;
    }

    /* agm_init can establish its core before a later optional ATS-thread
     * creation fails. Always pair the attempt with agm_deinit; the latter is
     * also safe when AGM rejected the attempt before its internal init bit. */
    agm_initialized = 1;
    rc = expose_agm_call("agm_init", agm_init());
    if (rc != 0) goto cleanup;
    if (expose_find_aif(&rx_aif, &tx_aif) != 0) goto cleanup;
    printf("agm_call_audio_aif_selected rx=%u tx=%u\n", rx_aif, tx_aif);

    if (expose_agm_call("tx_aif_media",
            agm_aif_set_media_config(tx_aif, &tx_aif_media)) != 0)
        goto cleanup;
    tx_observation.media_configured = 1;
    if (expose_agm_call("rx_aif_media",
            agm_aif_set_media_config(rx_aif, &rx_aif_media)) != 0)
        goto cleanup;
    rx_observation.media_configured = 1;

    if (expose_agm_call("tx_stream_metadata", agm_session_set_metadata(
            EXPOSE_AGM_TX_SESSION, (uint32_t)tx_stream.length,
            tx_stream.bytes)) != 0) goto cleanup;
    tx_stream_metadata_set = 1;
    if (expose_agm_call("tx_device_metadata", agm_aif_set_metadata(tx_aif,
            (uint32_t)tx_device.length, tx_device.bytes)) != 0) goto cleanup;
    tx_device_metadata_set = 1;
    if (expose_agm_call("tx_pair_metadata", agm_session_aif_set_metadata(
            EXPOSE_AGM_TX_SESSION, tx_aif, (uint32_t)tx_pair.length,
            tx_pair.bytes)) != 0) goto cleanup;
    tx_pair_metadata_set = 1;
    tx_observation.metadata_configured = 1;
    if (expose_agm_call("tx_connect", agm_session_aif_connect(
            EXPOSE_AGM_TX_SESSION, tx_aif, true)) != 0) goto cleanup;
    tx_connected = 1;
    tx_observation.connected = 1;

    if (expose_agm_call("rx_stream_metadata", agm_session_set_metadata(
            EXPOSE_AGM_RX_SESSION, (uint32_t)rx_stream.length,
            rx_stream.bytes)) != 0) goto cleanup;
    rx_stream_metadata_set = 1;
    if (expose_agm_call("rx_device_metadata", agm_aif_set_metadata(rx_aif,
            (uint32_t)rx_device.length, rx_device.bytes)) != 0) goto cleanup;
    rx_device_metadata_set = 1;
    if (expose_agm_call("rx_pair_metadata", agm_session_aif_set_metadata(
            EXPOSE_AGM_RX_SESSION, rx_aif, (uint32_t)rx_pair.length,
            rx_pair.bytes)) != 0) goto cleanup;
    rx_pair_metadata_set = 1;
    rx_observation.metadata_configured = 1;
    if (expose_agm_call("rx_connect", agm_session_aif_connect(
            EXPOSE_AGM_RX_SESSION, rx_aif, true)) != 0) goto cleanup;
    rx_connected = 1;
    rx_observation.connected = 1;

    if (expose_agm_call("rx_open", agm_session_open(EXPOSE_AGM_RX_SESSION,
                AGM_SESSION_NO_HOST, &rx_handle)) != 0)
        goto cleanup;
    rx_open = 1;
    rx_observation.opened = 1;
    if (expose_agm_call("tx_open", agm_session_open(EXPOSE_AGM_TX_SESSION,
                AGM_SESSION_NO_HOST, &tx_handle)) != 0)
        goto cleanup;
    tx_open = 1;
    tx_observation.opened = 1;
    if (expose_agm_call("rx_config", agm_session_set_config(rx_handle,
            &rx_session_config, &session_media,
            &hostless_buffer_config)) != 0)
        goto cleanup;
    rx_observation.session_configured = 1;
    if (expose_agm_call("tx_config", agm_session_set_config(tx_handle,
            &tx_session_config, &session_media,
            &hostless_buffer_config)) != 0)
        goto cleanup;
    tx_observation.session_configured = 1;

    /* These are the native equivalent of PAL's voice-start configuration.
     * Metadata and RUNNING hostless sessions alone do not bind modem voice.
     * Resolve every graph MIID from the instantiated graph; never hardcode an
     * ACDB-generated module instance identifier. */
    if (expose_fetch_tag_snapshot(EXPOSE_AGM_RX_SESSION, rx_aif, "rx-pre",
            &rx_tags) != 0)
        goto cleanup;
    rx_observation.pre_graph_observed = 1;
    if (expose_fetch_tag_snapshot(EXPOSE_AGM_TX_SESSION, tx_aif, "tx-pre",
            &tx_tags) != 0)
        goto cleanup;
    tx_observation.pre_graph_observed = 1;
    rc = expose_reject_protected_graph("rx-pre", &rx_tags);
    if (rc == 0) rx_observation.pre_guard_passed = 1;
    if (expose_reject_protected_graph("tx-pre", &tx_tags) == 0)
        tx_observation.pre_guard_passed = 1;
    else
        rc = -1;
    if (rc != 0) goto cleanup;

    if (expose_set_voice_parameter("rx_vcpm_vsid",
            EXPOSE_AGM_RX_SESSION, rx_aif, vsid_parameter,
            vsid_parameter_length) != 0)
        goto cleanup;
    if (expose_set_voice_parameter("tx_vcpm_channels",
            EXPOSE_AGM_TX_SESSION, tx_aif, channel_parameter,
            channel_parameter_length) != 0)
        goto cleanup;
    tx_observation.voice_parameters_set = 1;
    if (expose_append_mfc(mfc_parameter, sizeof(mfc_parameter),
            &mfc_parameter_length, &rx_tags,
            EXPOSE_AGM_VOICE_TAG_PSPD_MFC, "rx_pspd_mfc", 0) != 0 ||
            expose_append_mfc(mfc_parameter, sizeof(mfc_parameter),
            &mfc_parameter_length, &rx_tags,
            EXPOSE_AGM_VOICE_TAG_DEVICE_PP_MFC, "rx_device_pp_mfc", 1) != 0 ||
            expose_append_mfc(mfc_parameter, sizeof(mfc_parameter),
            &mfc_parameter_length, &tx_tags,
            EXPOSE_AGM_VOICE_TAG_SIDETONE_MFC, "tx_sidetone_mfc", 0) != 0 ||
            expose_set_voice_parameter("rx_mfc_bundle",
                EXPOSE_AGM_RX_SESSION, rx_aif, mfc_parameter,
                mfc_parameter_length) != 0 ||
            expose_set_voice_parameter("rx_vcpm_calibration",
                EXPOSE_AGM_RX_SESSION, rx_aif, calibration_parameter,
                calibration_parameter_length) != 0)
        goto cleanup;
    rx_observation.voice_parameters_set = 1;
    if (expose_agm_call("rx_prepare", agm_session_prepare(rx_handle)) != 0)
        goto cleanup;
    rx_observation.prepared = 1;
    expose_free_tag_snapshot(&rx_tags);
    if (expose_fetch_tag_snapshot(EXPOSE_AGM_RX_SESSION, rx_aif,
            "rx-prepared", &rx_tags) != 0)
        goto cleanup;
    rx_observation.prepared_graph_observed = 1;
    if (expose_reject_protected_graph("rx-prepared", &rx_tags) != 0)
        goto cleanup;
    rx_observation.prepared_guard_passed = 1;

    /* Qualcomm's open SessionAlsaVoice starts the RX hostless half before it
     * prepares/starts TX. VCPM rejects TX prepare with -EINVAL while the RX
     * control-plane half is merely PREPARED. Prime that shared voice state
     * here, while the receiver amp route is still untouched, then require the
     * TX prepared guard and a fresh RX guard before applying any physical
     * control. This preserves the fail-closed both-directions-before-route
     * invariant even though VCPM requires asymmetric session sequencing.
     *
     * @ref LLP 0157#17b-phone-call — voice RX must establish VCPM state for TX,
     * while receiver routing remains gated on both protected-graph checks. */
#if EXPOSE_AGM_START_RX
    if (expose_agm_call("rx_prime_start", agm_session_start(rx_handle)) != 0)
        goto cleanup;
    rx_started = 1;
    rx_observation.started = 1;
#endif

    /* The CODEC_DMA capture channel map is zero until the safe stock handset
     * microphone route is active. PAL establishes its input device before
     * SessionAlsaVoice prepares the TX graph. Mirror only that input-side
     * ordering after both instantiated graphs have already passed the
     * protected-speaker pre-guard. Receiver controls remain untouched until
     * both prepared guards pass.
     *
     * @ref LLP 0157#17b-phone-call — Images 208/209 localized TX prepare to
     * the live hardware channel-map admission check; input routing is safe and
     * independently reversible, while output routing remains fail-closed. */
    if (expose_apply_physical_route(&mixer, expose_tx_physical_route,
            EXPOSE_AGM_TX_PHYSICAL_COUNT,
            &tx_physical_controls_applied) != 0)
        goto cleanup;
    tx_observation.physical_route_applied = 1;
    if (expose_read_tx_channel_map(mixer, tx_aif, &tx_live_channels,
            &tx_live_channel_mask) != 0)
        goto cleanup;
    tx_aif_media.channels = tx_live_channels;
    if (expose_agm_call("tx_aif_media_live", agm_aif_set_media_config(
            tx_aif, &tx_aif_media)) != 0)
        goto cleanup;

    if (expose_agm_call("tx_prepare", agm_session_prepare(tx_handle)) != 0)
        goto cleanup;
    tx_observation.prepared = 1;
    expose_free_tag_snapshot(&tx_tags);
    if (expose_fetch_tag_snapshot(EXPOSE_AGM_TX_SESSION, tx_aif,
            "tx-prepared", &tx_tags) != 0)
        goto cleanup;
    tx_observation.prepared_graph_observed = 1;
    if (expose_reject_protected_graph("tx-prepared", &tx_tags) != 0)
        goto cleanup;
    tx_observation.prepared_guard_passed = 1;
    expose_free_tag_snapshot(&rx_tags);
    if (expose_fetch_tag_snapshot(EXPOSE_AGM_RX_SESSION, rx_aif,
            "rx-primed", &rx_tags) != 0 ||
            expose_reject_protected_graph("rx-primed", &rx_tags) != 0)
        goto cleanup;
#if EXPOSE_AGM_START_RX
    /* Apply the physical route only after both prepared graphs have passed the
     * fail-closed SP/VI/CPS inspection. */
    if (expose_apply_physical_route(&mixer, expose_rx_physical_route,
            EXPOSE_AGM_RX_PHYSICAL_COUNT,
            &rx_physical_controls_applied) != 0)
        goto cleanup;
    rx_observation.physical_route_applied = 1;
#endif
#if !EXPOSE_AGM_START_RX
    /* The RX graph remains prepared solely as the VCPM/VSID control-plane
     * half. No RX physical route is compiled and RX is never started, so no
     * output transducer can be energized. */
#endif
    if (expose_agm_call("tx_start", agm_session_start(tx_handle)) != 0)
        goto cleanup;
    tx_started = 1;
    tx_observation.started = 1;
    expose_free_tag_snapshot(&rx_tags);
    expose_free_tag_snapshot(&tx_tags);
    if (expose_fetch_tag_snapshot(EXPOSE_AGM_RX_SESSION, rx_aif, "rx-post",
            &rx_tags) != 0)
        goto cleanup;
    rx_observation.post_graph_observed = 1;
    if (expose_fetch_tag_snapshot(EXPOSE_AGM_TX_SESSION, tx_aif, "tx-post",
            &tx_tags) != 0)
        goto cleanup;
    tx_observation.post_graph_observed = 1;
    rc = expose_reject_protected_graph("rx-post", &rx_tags);
    if (rc == 0) rx_observation.post_guard_passed = 1;
    if (expose_reject_protected_graph("tx-post", &tx_tags) == 0)
        tx_observation.post_guard_passed = 1;
    else
        rc = -1;
    if (rc != 0 || expose_agm_voice_find_single_miid(rx_tags.payload,
            rx_tags.length, EXPOSE_AGM_VOICE_TAG_DEVICE_PP_MFC,
            &post_miid) != 0)
        goto cleanup;
    printf("agm_call_audio_postcheck device_pp_miid=0x%08x\n", post_miid);

    rx_observation.ready = EXPOSE_AGM_START_RX ? 1 : 0;
    tx_observation.ready = 1;
    setup_ok = 1;
    expose_report_direction(&rx_observation);
    expose_report_direction(&tx_observation);
    printf("agm_call_audio_ready native_open_userspace_required=1 route=%s rx_session=%u tx_session=%u rx_started=%d rx_physical_controls=%zu tx_physical_controls=%zu rx_ready=%d tx_ready=%d two_way_ready=%d\n",
        EXPOSE_AGM_CALL_ROUTE_NAME, EXPOSE_AGM_RX_SESSION,
        EXPOSE_AGM_TX_SESSION, EXPOSE_AGM_START_RX,
        rx_physical_controls_applied, tx_physical_controls_applied,
        rx_observation.ready, tx_observation.ready,
        rx_observation.ready && tx_observation.ready);
    while (!expose_stop_requested) {
        struct timespec delay = { .tv_sec = 0, .tv_nsec = 100000000L };

        while (nanosleep(&delay, &delay) != 0 && errno == EINTR &&
                !expose_stop_requested) {
        }
    }

cleanup:
    if (!setup_ok) {
        expose_report_direction(&rx_observation);
        expose_report_direction(&tx_observation);
    }
    expose_free_tag_snapshot(&tx_tags);
    expose_free_tag_snapshot(&rx_tags);
    if (rx_started && expose_agm_call("rx_stop",
            agm_session_stop(rx_handle)) != 0) cleanup_failures++;
    if (tx_started && expose_agm_call("tx_stop",
            agm_session_stop(tx_handle)) != 0) cleanup_failures++;
    /* Disconnect and clear graph metadata before closing the sessions. In
     * the pinned open AGM, session_close() frees each session-AIF object; a
     * later disconnect would create a fresh CLOSED object and fail EALREADY. */
    if (tx_connected && expose_agm_call("tx_disconnect",
            agm_session_aif_connect(EXPOSE_AGM_TX_SESSION, tx_aif,
                false)) != 0) cleanup_failures++;
    if (tx_stream_metadata_set) {
        if (expose_agm_call("tx_stream_clear", agm_session_set_metadata(
                EXPOSE_AGM_TX_SESSION, (uint32_t)empty_stream.length,
                empty_stream.bytes)) != 0) cleanup_failures++;
    }
    if (tx_pair_metadata_set) {
        if (expose_agm_call("tx_pair_clear", agm_session_aif_set_metadata(
                EXPOSE_AGM_TX_SESSION, tx_aif, (uint32_t)empty_pair.length,
                empty_pair.bytes)) != 0) cleanup_failures++;
    }
    if (rx_connected && expose_agm_call("rx_disconnect",
            agm_session_aif_connect(EXPOSE_AGM_RX_SESSION, rx_aif,
                false)) != 0) cleanup_failures++;
    if (rx_stream_metadata_set) {
        if (expose_agm_call("rx_stream_clear", agm_session_set_metadata(
                EXPOSE_AGM_RX_SESSION, (uint32_t)empty_stream.length,
                empty_stream.bytes)) != 0) cleanup_failures++;
    }
    if (rx_pair_metadata_set) {
        if (expose_agm_call("rx_pair_clear", agm_session_aif_set_metadata(
                EXPOSE_AGM_RX_SESSION, rx_aif, (uint32_t)empty_pair.length,
                empty_pair.bytes)) != 0) cleanup_failures++;
    }
    if (tx_device_metadata_set && expose_agm_call("tx_device_clear",
            agm_aif_set_metadata(tx_aif, (uint32_t)empty_device.length,
                empty_device.bytes)) != 0) cleanup_failures++;
    if (rx_device_metadata_set && expose_agm_call("rx_device_clear",
            agm_aif_set_metadata(rx_aif, (uint32_t)empty_device.length,
                empty_device.bytes)) != 0) cleanup_failures++;
    if (rx_open && expose_agm_call("rx_close",
            agm_session_close(rx_handle)) != 0) cleanup_failures++;
    if (tx_open && expose_agm_call("tx_close",
            agm_session_close(tx_handle)) != 0) cleanup_failures++;
    if (expose_restore_physical_route(mixer, rx_physical_controls_applied,
            tx_physical_controls_applied) != 0)
        cleanup_failures++;
    if (agm_initialized && expose_agm_call("agm_deinit", agm_deinit()) != 0)
        cleanup_failures++;
    printf("agm_call_audio_result setup=%s route=%s rx_ready=%d tx_ready=%d two_way_ready=%d cleanup_failures=%d\n",
        setup_ok ? "verified" : "failed", EXPOSE_AGM_CALL_ROUTE_NAME,
        rx_observation.ready, tx_observation.ready,
        rx_observation.ready && tx_observation.ready, cleanup_failures);
    return setup_ok && cleanup_failures == 0 ? 0 : 1;
}
