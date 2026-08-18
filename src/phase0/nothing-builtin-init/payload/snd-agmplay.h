#ifndef EXPOSE_SND_AGMPLAY_H
#define EXPOSE_SND_AGMPLAY_H

#include <string.h>

/* Stock AudioReach agmplay authors the playback graph through libagmmixer
 * (ALSA mixer metadata + /vendor/etc/backend_conf.xml) and then pcm_write.
 * The speaker RX backend on kera_qrd is CODEC_DMA-LPAIF_RXTX-RX-0. */

#define SND_AGMPLAY_PATH "/vendor/bin/agmplay"
#define SND_AGMPLAY_BACKEND_CONF "/vendor/etc/backend_conf.xml"
#define SND_AGMPLAY_CARD_DEFS "/vendor/etc/card-defs.xml"
#define SND_AGMPLAY_DEFAULT_INTF "CODEC_DMA-LPAIF_RXTX-RX-0"
/* card-defs.xml registers the AGM mixer/PCM plugins on virtual card 100
 * (sunvirtualsndcard), not on kera-qrd-snd-card (ALSA card 0). */
#define SND_AGMPLAY_DEFAULT_CARD "100"
#define SND_AGMPLAY_DEFAULT_DEVICE "100"
/* libagm wait_for_snd_card_to_online reads this sysfs. machine_dlkm
 * exposes a writable card_state; 0 is offline and makes
 * agm_get_aif_info_list fail. mixer_plugin_open remaps every open
 * failure (AIF list, card-defs, calloc) to -ENOMEM. */
#define SND_AGM_CARD_STATE_PATH "/sys/kernel/snd_card/card_state"
#define SND_AGM_CARD_STATE_ONLINE "1"
#define SND_AGM_INIT_SO "/vendor/lib64/libexpose-agm-init.so"
#define SND_AGM_INIT_LOG_PATH "/tmp/expose-control/agm-init.txt"
#define SND_AGM_ACDB_DIR "/vendor/etc/acdbdata"
#define SND_AGM_ACDB_PATH_PREFIX "/vendor/etc/acdbdata/"
#define SND_AGM_ACDB_FILE "QRD_kera_acdb_cal.acdb"
#define SND_AGM_QWSP_FILE "QRD_kera_workspaceFileXml.qwsp"
#define SND_AGM_DELTA_DIR "/data/vendor/audio/acdbdata/delta"
#define SND_AGM_GSL_LOG_DIR "/data/vendor/etc/audio"
#define SND_AGM_FIRMWARE_DIR "/lib/firmware"
#define SND_AGM_RPROC_CLASS "/sys/class/remoteproc"
/* Plugin maps any agm_get_aif_info_list failure or num==0 to -ENOMEM.
 * agm_init can return before ATS/GSL populate the AIF list. */
#define SND_AGM_AIF_WAIT_TRIES 25
#define SND_AGM_AIF_WAIT_MS 100

static inline int snd_agm_card_state_is_online(const char *text)
{
    if (text == 0) {
        return 0;
    }
    while (*text == ' ' || *text == '\t' || *text == '\n' || *text == '\r') {
        text++;
    }
    return text[0] == '1' &&
        (text[1] == '\0' || text[1] == '\n' || text[1] == '\r' ||
            text[1] == ' ');
}

static inline int snd_agm_aif_list_ready(int aif_rc, unsigned int aif_n)
{
    return aif_rc == 0 && aif_n > 0;
}

/* graph_init does snprintf(acdb_path, ..., "%s%s", ACDB_PATH, extn).
 * ACDB_PATH already has a trailing slash. Skip a leading slash on extn. */
static int snd_agm_join_acdb_path(char *buf, int cap, const char *extn)
{
    const char *prefix = SND_AGM_ACDB_PATH_PREFIX;
    int pos = 0;

    if (buf == 0 || cap < 2) {
        return 0;
    }
    while (prefix[0] != '\0' && pos + 1 < cap) {
        buf[pos++] = prefix[0];
        prefix++;
    }
    if (extn != 0) {
        if (extn[0] == '/') {
            extn++;
        }
        while (extn[0] != '\0' && pos + 1 < cap) {
            buf[pos++] = extn[0];
            extn++;
        }
    }
    buf[pos] = '\0';
    return pos;
}

#define SND_AGM_ACDB_SUFFIX_CAP 6
#define SND_AGM_ACDB_SUFFIX_LEN 80

static int snd_agm_copy_text(char *dst, int cap, const char *src)
{
    int n = 0;

    if (dst == 0 || cap < 2 || src == 0) {
        return 0;
    }
    while (src[0] != '\0' && n + 1 < cap) {
        dst[n++] = src[0];
        src++;
    }
    dst[n] = '\0';
    return n;
}

static int snd_agm_copy_span(char *dst, int cap, const char *start,
        const char *end)
{
    if (start == 0 || end == 0 || end < start) {
        return 0;
    }
    while (start < end && (*start == ' ' || *start == '\t')) {
        start++;
    }
    while (end > start && (end[-1] == ' ' || end[-1] == '\t' ||
            end[-1] == '\n' || end[-1] == '\r')) {
        end--;
    }
    if (end <= start || dst == 0 || cap < 2) {
        return 0;
    }
    {
        int n = 0;

        while (start < end && n + 1 < cap) {
            dst[n++] = *start++;
        }
        dst[n] = '\0';
        return n;
    }
}

/* /proc/asound/cards: " 0 [id]: driver - longname" */
static int snd_agm_asound_long_name(const char *text, char *dst, int cap)
{
    const char *brack;
    const char *dash;
    const char *eol;

    if (text == 0 || dst == 0) {
        return 0;
    }
    brack = strstr(text, "]:");
    if (brack == 0) {
        return 0;
    }
    dash = strstr(brack, " - ");
    if (dash == 0) {
        return 0;
    }
    dash += 3;
    eol = dash;
    while (eol[0] != '\0' && eol[0] != '\n') {
        eol++;
    }
    return snd_agm_copy_span(dst, cap, dash, eol);
}

static int snd_agm_asound_short_id(const char *text, char *dst, int cap)
{
    const char *open;
    const char *close;

    if (text == 0 || dst == 0) {
        return 0;
    }
    open = strchr(text, '[');
    if (open == 0) {
        return 0;
    }
    close = strchr(open, ']');
    if (close == 0 || close <= open + 1) {
        return 0;
    }
    return snd_agm_copy_span(dst, cap, open + 1, close);
}

static int snd_agm_strip_snd_card_suffix(char *name)
{
    size_t n;

    if (name == 0) {
        return 0;
    }
    n = strlen(name);
    if (n > 9 && strcmp(name + n - 9, "-snd-card") == 0) {
        name[n - 9] = '\0';
        return 1;
    }
    if (n > 9 && strcmp(name + n - 9, "_snd_card") == 0) {
        name[n - 9] = '\0';
        return 1;
    }
    return 0;
}

static void snd_agm_hyphens_to_underscores(char *s)
{
    if (s == 0) {
        return;
    }
    while (s[0] != '\0') {
        if (s[0] == '-') {
            s[0] = '_';
        }
        s++;
    }
}

static int snd_agm_suffix_add(char suffixes[][SND_AGM_ACDB_SUFFIX_LEN],
        int count, int cap, const char *s)
{
    int i;

    if (s == 0 || s[0] == '\0' || suffixes == 0 || count >= cap) {
        return count;
    }
    for (i = 0; i < count; i++) {
        if (strcmp(suffixes[i], s) == 0) {
            return count;
        }
    }
    if (snd_agm_copy_text(suffixes[count], SND_AGM_ACDB_SUFFIX_LEN, s) == 0) {
        return count;
    }
    return count + 1;
}

/* graph_init concatenates ACDB_PATH + get_file_path_extn(). That
 * suffix is one of: the /proc/asound/cards long name, the short id,
 * the name with -snd-card stripped, or hyphens folded to underscores. */
static int snd_agm_fill_acdb_suffixes(const char *asound_cards,
        char suffixes[][SND_AGM_ACDB_SUFFIX_LEN], int cap)
{
    char long_name[SND_AGM_ACDB_SUFFIX_LEN];
    char short_id[SND_AGM_ACDB_SUFFIX_LEN];
    char tmp[SND_AGM_ACDB_SUFFIX_LEN];
    int n = 0;

    if (suffixes == 0 || cap < 1) {
        return 0;
    }
    long_name[0] = '\0';
    short_id[0] = '\0';
    (void)snd_agm_asound_long_name(asound_cards, long_name,
        (int)sizeof(long_name));
    (void)snd_agm_asound_short_id(asound_cards, short_id,
        (int)sizeof(short_id));
    n = snd_agm_suffix_add(suffixes, n, cap, long_name);
    n = snd_agm_suffix_add(suffixes, n, cap, short_id);
    if (snd_agm_copy_text(tmp, (int)sizeof(tmp), long_name) > 0) {
        (void)snd_agm_strip_snd_card_suffix(tmp);
        n = snd_agm_suffix_add(suffixes, n, cap, tmp);
        snd_agm_hyphens_to_underscores(tmp);
        n = snd_agm_suffix_add(suffixes, n, cap, tmp);
    }
    if (snd_agm_copy_text(tmp, (int)sizeof(tmp), long_name) > 0) {
        snd_agm_hyphens_to_underscores(tmp);
        n = snd_agm_suffix_add(suffixes, n, cap, tmp);
    }
    return n;
}

/* remoteproc firmware attr is "adsp.mdt" or "qcom/foo/adsp.mdt".
 * pd-mapper opendir_firmware concatenates /lib/firmware/ + dirname. */
static int snd_agm_firmware_subdir(const char *firmware_attr, char *dst,
        int cap)
{
    const char *end;
    const char *slash;

    if (dst == 0 || cap < 2) {
        return 0;
    }
    dst[0] = '\0';
    if (firmware_attr == 0) {
        return 0;
    }
    while (firmware_attr[0] == ' ' || firmware_attr[0] == '\t') {
        firmware_attr++;
    }
    end = firmware_attr;
    while (end[0] != '\0' && end[0] != '\n' && end[0] != '\r') {
        end++;
    }
    slash = 0;
    {
        const char *p = firmware_attr;

        while (p < end) {
            if (p[0] == '/') {
                slash = p;
            }
            p++;
        }
    }
    if (slash == 0) {
        return 0;
    }
    return snd_agm_copy_span(dst, cap, firmware_attr, slash);
}

/* argv layout: program wav -D card -d device -num_intf 1 -i intf NULL
 * Returns the number of set slots excluding the terminator, or 0. */
static int snd_agmplay_fill_argv(char **argv, int argv_cap, char *program,
        char *wav, char *card, char *device, char *intf)
{
    if (argv == 0 || argv_cap < 11 || program == 0 || wav == 0 ||
            card == 0 || device == 0 || intf == 0 || program[0] == '\0' ||
            wav[0] == '\0' || card[0] == '\0' || device[0] == '\0' ||
            intf[0] == '\0') {
        return 0;
    }
    argv[0] = program;
    argv[1] = wav;
    argv[2] = (char *)"-D";
    argv[3] = card;
    argv[4] = (char *)"-d";
    argv[5] = device;
    argv[6] = (char *)"-num_intf";
    argv[7] = (char *)"1";
    argv[8] = (char *)"-i";
    argv[9] = intf;
    argv[10] = 0;
    return 10;
}

static const char *snd_agmplay_or_default(const char *value,
        const char *fallback)
{
    if (value == 0 || value[0] == '\0' || strcmp(value, "-") == 0) {
        return fallback;
    }
    return value;
}

static const char *snd_agmplay_intf_or_default(const char *intf)
{
    return snd_agmplay_or_default(intf, SND_AGMPLAY_DEFAULT_INTF);
}

static const char *snd_agmplay_card_or_default(const char *card)
{
    return snd_agmplay_or_default(card, SND_AGMPLAY_DEFAULT_CARD);
}

static const char *snd_agmplay_device_or_default(const char *device)
{
    return snd_agmplay_or_default(device, SND_AGMPLAY_DEFAULT_DEVICE);
}

#endif
