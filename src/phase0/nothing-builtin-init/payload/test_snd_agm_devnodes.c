#include "snd-agm-devnodes.h"

#include <stdio.h>

static int failures;

static void expect_true(const char *what, int cond)
{
    if (!cond) {
        fprintf(stderr, "FAIL %s\n", what);
        failures++;
    }
}

int main(void)
{
    expect_true("gpr", snd_audio_misc_node_should_create("gpr_channel"));
    expect_true("pasthru adsp",
        snd_audio_misc_node_should_create("aud_pasthru_adsp"));
    expect_true("ion", snd_audio_misc_node_should_create("msm_audio_ion"));
    expect_true("reject null", !snd_audio_misc_node_should_create(0));
    expect_true("reject other misc",
        !snd_audio_misc_node_should_create("cpu_dma_latency"));
    expect_true("reject substring",
        !snd_audio_misc_node_should_create("not_gpr_channel"));
    expect_true("scan dedicated pasthru class",
        snd_audio_char_class_should_scan("aud_pasthru_adsp"));
    expect_true("scan dedicated ion class",
        snd_audio_char_class_should_scan("msm_audio_ion"));
    expect_true("scan misc class",
        snd_audio_char_class_should_scan("misc"));
    expect_true("do not scan haptic class",
        !snd_audio_char_class_should_scan("aw882xx_smartpa"));
    expect_true("do not scan null class",
        !snd_audio_char_class_should_scan(0));

    if (failures != 0) {
        fprintf(stderr, "%d failures\n", failures);
        return 1;
    }
    puts("ok");
    return 0;
}
