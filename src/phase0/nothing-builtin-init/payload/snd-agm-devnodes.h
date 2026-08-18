#ifndef EXPOSE_SND_AGM_DEVNODES_H
#define EXPOSE_SND_AGM_DEVNODES_H

#include <string.h>

/* Stock QCOM audio_pkt / ion register their own classes
 * (/sys/class/aud_pasthru_adsp, /sys/class/msm_audio_ion), not misc.
 * /dev/gpr_channel is optional; stock uses /dev/aud_pasthru_adsp. */

static int snd_audio_misc_node_should_create(const char *name)
{
    if (name == 0 || name[0] == '\0') {
        return 0;
    }
    if (strcmp(name, "gpr_channel") == 0 ||
            strcmp(name, "aud_pasthru_adsp") == 0 ||
            strcmp(name, "aud_pasthru_modem") == 0 ||
            strcmp(name, "msm_audio_ion") == 0 ||
            strcmp(name, "msm_audio_ion_cma") == 0 ||
            strcmp(name, "audio_pkt") == 0) {
        return 1;
    }
    return 0;
}

/* Walk /sys/class: dedicated audio classes plus filtered misc. */
static int snd_audio_char_class_should_scan(const char *name)
{
    if (name == 0 || name[0] == '\0') {
        return 0;
    }
    if (strcmp(name, "misc") == 0) {
        return 1;
    }
    return snd_audio_misc_node_should_create(name);
}

#endif
