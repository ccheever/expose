#include "snd-speaker-controls.h"

#include <stdio.h>
#include <stdlib.h>

static int failures;

static void expect_true(const char *what, int cond)
{
    if (!cond) {
        fprintf(stderr, "FAIL %s\n", what);
        failures++;
    }
}

static void expect_false(const char *what, int cond)
{
    if (cond) {
        fprintf(stderr, "FAIL %s (expected false)\n", what);
        failures++;
    }
}

int main(void)
{
    expect_true("aw882 volume",
        snd_mixer_ctl_should_raise_volume("INT", "AW882XX Playback Volume"));
    expect_true("aw882 gain",
        snd_mixer_ctl_should_raise_volume("INT", "aw882xx_smartpa Gain"));
    expect_true("speaker volume",
        snd_mixer_ctl_should_raise_volume("INT", "Speaker Playback Volume"));
    expect_false("bool is not volume",
        snd_mixer_ctl_should_raise_volume("BOOL", "AW882XX Playback Volume"));
    expect_false("rx mix is not speaker volume",
        snd_mixer_ctl_should_raise_volume("INT", "RX INT0 MIX1 INP0"));
    expect_true("aw882 switch",
        snd_mixer_ctl_should_enable_switch("BOOL", "AW882XX Playback Switch"));
    expect_true("speaker switch",
        snd_mixer_ctl_should_enable_switch("BOOL", "Speaker Enable"));
    expect_false("int is not switch",
        snd_mixer_ctl_should_enable_switch("INT", "Speaker Enable"));
    expect_false("unrelated bool",
        snd_mixer_ctl_should_enable_switch("BOOL", "ADC1 Switch"));
    expect_true("dac1 switch",
        snd_mixer_ctl_should_enable_switch("BOOL", "DAC1 Switch"));
    {
        char target[32];

        expect_true("rx0 mux",
            snd_mixer_ctl_speaker_enum_target("ENUM", "RX_MACRO RX0 MUX",
                target, sizeof(target)) &&
            strcmp(target, "AIF1_PB") == 0);
        expect_true("int0 mix",
            snd_mixer_ctl_speaker_enum_target("ENUM", "RX INT0_1 MIX1 INP0",
                target, sizeof(target)) &&
            strcmp(target, "RX0") == 0);
        expect_false("adc mux",
            snd_mixer_ctl_speaker_enum_target("ENUM", "ADC1 MUX",
                target, sizeof(target)));
    }

    if (failures != 0) {
        fprintf(stderr, "%d failures\n", failures);
        return 1;
    }
    puts("ok");
    return 0;
}
