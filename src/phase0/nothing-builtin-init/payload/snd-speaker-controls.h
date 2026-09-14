#ifndef EXPOSE_SND_SPEAKER_CONTROLS_H
#define EXPOSE_SND_SPEAKER_CONTROLS_H

#include <ctype.h>
#include <stdio.h>
#include <string.h>

/* Match tinymix contents rows to speaker-path controls we should touch.
 * Qualcomm/Awinic names vary; keep this conservative: only INT volumes and
 * BOOL switches whose names mention the speaker amp or a speaker widget. */

static int snd_name_has(const char *name, const char *needle)
{
    size_t nlen;
    size_t i;

    if (name == 0 || needle == 0) {
        return 0;
    }
    nlen = strlen(needle);
    if (nlen == 0) {
        return 0;
    }
    for (i = 0; name[i] != '\0'; i++) {
        size_t j;

        for (j = 0; j < nlen; j++) {
            char a = name[i + j];
            char b = needle[j];

            if (a == '\0') {
                return 0;
            }
            if (tolower((unsigned char)a) != tolower((unsigned char)b)) {
                break;
            }
        }
        if (j == nlen) {
            return 1;
        }
    }
    return 0;
}

static int snd_name_is_speaker_path(const char *name)
{
    if (name == 0 || name[0] == '\0') {
        return 0;
    }
    if (snd_name_has(name, "aw882")) {
        return 1;
    }
    if (snd_name_has(name, "speaker")) {
        return 1;
    }
    if (snd_name_has(name, "smartpa")) {
        return 1;
    }
    return 0;
}

static int snd_mixer_ctl_should_raise_volume(const char *type, const char *name)
{
    if (type == 0 || strcmp(type, "INT") != 0) {
        return 0;
    }
    if (!snd_name_is_speaker_path(name)) {
        return 0;
    }
    return snd_name_has(name, "volume") || snd_name_has(name, "gain");
}

static int snd_mixer_ctl_should_enable_switch(const char *type, const char *name)
{
    if (type == 0 || strcmp(type, "BOOL") != 0) {
        return 0;
    }
    if (snd_name_is_speaker_path(name)) {
        return 1;
    }
    /* Analog widgets that can sit in front of the AW882xx i2c amp. */
    if (snd_name_has(name, "DAC1 Switch") ||
            snd_name_has(name, "DAC2 Switch") ||
            snd_name_has(name, "AUX_MIXER Switch")) {
        return 1;
    }
    return 0;
}

/* Returns 1 and writes the tinymix ENUM value if this control must be
 * taken off ZERO for a CODEC_DMA playback path. */
static int snd_mixer_ctl_speaker_enum_target(const char *type, const char *name,
        char *out, size_t out_size)
{
    if (type == 0 || strcmp(type, "ENUM") != 0 || name == 0 ||
            out == 0 || out_size == 0) {
        return 0;
    }
    if (snd_name_has(name, "RX_MACRO RX0 MUX") ||
            snd_name_has(name, "RX_MACRO RX1 MUX")) {
        snprintf(out, out_size, "AIF1_PB");
        return 1;
    }
    if (snd_name_has(name, "RX INT0_1 MIX1 INP0") ||
            snd_name_has(name, "RX INT0_2 MUX") ||
            snd_name_has(name, "RX INT1_1 MIX1 INP0") ||
            snd_name_has(name, "RX INT1_2 MUX")) {
        snprintf(out, out_size, "RX0");
        return 1;
    }
    return 0;
}

#endif
