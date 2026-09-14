#include "snd-agmplay.h"
#include "snd-agm-servreg.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int failures;

static void *test_lookup_foo(const char *name)
{
    if (name != 0 && name[0] == 'f' && name[1] == 'o' && name[2] == 'o' &&
            name[3] == 0) {
        return (void *)0xabc;
    }
    return 0;
}

static void expect_true(const char *what, int cond)
{
    if (!cond) {
        fprintf(stderr, "FAIL %s\n", what);
        failures++;
    }
}

int main(void)
{
    char *argv[11];
    char program[] = SND_AGMPLAY_PATH;
    char wav[] = "/expose-sine.wav";
    char card[] = SND_AGMPLAY_DEFAULT_CARD;
    char device[] = SND_AGMPLAY_DEFAULT_DEVICE;
    char intf[] = SND_AGMPLAY_DEFAULT_INTF;
    int argc;

    expect_true("default intf is kera rx0",
        strcmp(SND_AGMPLAY_DEFAULT_INTF, "CODEC_DMA-LPAIF_RXTX-RX-0") == 0);
    expect_true("virtual card 100",
        strcmp(SND_AGMPLAY_DEFAULT_CARD, "100") == 0 &&
        strcmp(SND_AGMPLAY_DEFAULT_DEVICE, "100") == 0);
    expect_true("dash becomes default",
        strcmp(snd_agmplay_intf_or_default("-"),
            SND_AGMPLAY_DEFAULT_INTF) == 0);
    expect_true("empty card becomes 100",
        strcmp(snd_agmplay_card_or_default(""),
            SND_AGMPLAY_DEFAULT_CARD) == 0);
    expect_true("dash device becomes 100",
        strcmp(snd_agmplay_device_or_default("-"),
            SND_AGMPLAY_DEFAULT_DEVICE) == 0);
    expect_true("empty becomes default",
        strcmp(snd_agmplay_intf_or_default(""),
            SND_AGMPLAY_DEFAULT_INTF) == 0);
    expect_true("explicit kept",
        strcmp(snd_agmplay_intf_or_default("USB_AUDIO-RX"),
            "USB_AUDIO-RX") == 0);
    expect_true("card_state path",
        strcmp(SND_AGM_CARD_STATE_PATH,
            "/sys/kernel/snd_card/card_state") == 0);
    expect_true("online token is 1",
        strcmp(SND_AGM_CARD_STATE_ONLINE, "1") == 0);
    expect_true("parse 1", snd_agm_card_state_is_online("1\n"));
    expect_true("parse padded 1", snd_agm_card_state_is_online(" 1"));
    expect_true("parse 0 offline", !snd_agm_card_state_is_online("0\n"));
    expect_true("parse empty offline", !snd_agm_card_state_is_online(""));
    expect_true("preload path",
        strcmp(SND_AGM_INIT_SO, "/vendor/lib64/libexpose-agm-init.so") == 0);
    expect_true("init log path",
        strcmp(SND_AGM_INIT_LOG_PATH, "/tmp/expose-control/agm-init.txt") == 0);
    expect_true("aif wait tries", SND_AGM_AIF_WAIT_TRIES == 25);
    expect_true("aif wait ms", SND_AGM_AIF_WAIT_MS == 100);
    expect_true("aif ready", snd_agm_aif_list_ready(0, 4));
    expect_true("aif empty not ready", !snd_agm_aif_list_ready(0, 0));
    expect_true("aif error not ready", !snd_agm_aif_list_ready(-12, 3));
    expect_true("acdb dir is top-level",
        strcmp(SND_AGM_ACDB_DIR, "/vendor/etc/acdbdata") == 0);
    expect_true("acdb prefix has slash",
        strcmp(SND_AGM_ACDB_PATH_PREFIX, "/vendor/etc/acdbdata/") == 0);
    expect_true("delta dir",
        strcmp(SND_AGM_DELTA_DIR, "/data/vendor/audio/acdbdata/delta") == 0);
    expect_true("gsl log dir",
        strcmp(SND_AGM_GSL_LOG_DIR, "/data/vendor/etc/audio") == 0);
    {
        char joined[80];

        expect_true("join kera_qrd",
            snd_agm_join_acdb_path(joined, 80, "kera_qrd") ==
                (int)strlen("/vendor/etc/acdbdata/kera_qrd") &&
            strcmp(joined, "/vendor/etc/acdbdata/kera_qrd") == 0);
        expect_true("join strips leading slash",
            snd_agm_join_acdb_path(joined, 80, "/kera_qrd") > 0 &&
            strcmp(joined, "/vendor/etc/acdbdata/kera_qrd") == 0);
        expect_true("join empty is prefix",
            snd_agm_join_acdb_path(joined, 80, "") > 0 &&
            strcmp(joined, "/vendor/etc/acdbdata/") == 0);
        expect_true("join null is prefix",
            snd_agm_join_acdb_path(joined, 80, 0) > 0 &&
            strcmp(joined, "/vendor/etc/acdbdata/") == 0);
        expect_true("join tiny cap rejected",
            snd_agm_join_acdb_path(joined, 1, "kera_qrd") == 0);
    }
    {
        const char *cards =
            " 0 [keraqrdsndcard ]: kera-qrd-snd-ca - kera-qrd-snd-card\n"
            "                      kera-qrd-snd-card\n";
        char long_name[80];
        char short_id[80];
        char stripped[80];
        char suffixes[SND_AGM_ACDB_SUFFIX_CAP][SND_AGM_ACDB_SUFFIX_LEN];
        int n;
        int i;
        int saw_kera_qrd = 0;
        int saw_long = 0;
        int saw_short = 0;
        int saw_hyphen = 0;

        expect_true("long name",
            snd_agm_asound_long_name(cards, long_name, 80) > 0 &&
            strcmp(long_name, "kera-qrd-snd-card") == 0);
        expect_true("short id",
            snd_agm_asound_short_id(cards, short_id, 80) > 0 &&
            strcmp(short_id, "keraqrdsndcard") == 0);
        expect_true("empty cards rejected",
            snd_agm_asound_long_name("", long_name, 80) == 0);
        expect_true("null cards rejected",
            snd_agm_asound_long_name(0, long_name, 80) == 0);
        strcpy(stripped, "kera-qrd-snd-card");
        expect_true("strip snd-card",
            snd_agm_strip_snd_card_suffix(stripped) == 1 &&
            strcmp(stripped, "kera-qrd") == 0);
        snd_agm_hyphens_to_underscores(stripped);
        expect_true("hyphen to underscore",
            strcmp(stripped, "kera_qrd") == 0);
        n = snd_agm_fill_acdb_suffixes(cards, suffixes,
            SND_AGM_ACDB_SUFFIX_CAP);
        expect_true("suffix count", n >= 4);
        for (i = 0; i < n; i++) {
            if (strcmp(suffixes[i], "kera_qrd") == 0) {
                saw_kera_qrd = 1;
            }
            if (strcmp(suffixes[i], "kera-qrd-snd-card") == 0) {
                saw_long = 1;
            }
            if (strcmp(suffixes[i], "keraqrdsndcard") == 0) {
                saw_short = 1;
            }
            if (strcmp(suffixes[i], "kera-qrd") == 0) {
                saw_hyphen = 1;
            }
        }
        expect_true("suffix kera_qrd", saw_kera_qrd);
        expect_true("suffix long name", saw_long);
        expect_true("suffix short id", saw_short);
        expect_true("suffix hyphen stripped", saw_hyphen);
        expect_true("no suffixes from empty",
            snd_agm_fill_acdb_suffixes("", suffixes,
                SND_AGM_ACDB_SUFFIX_CAP) == 0);
    }
    {
        char sub[80];

        expect_true("fw dir constant",
            strcmp(SND_AGM_FIRMWARE_DIR, "/lib/firmware") == 0);
        expect_true("bare mdt has no subdir",
            snd_agm_firmware_subdir("adsp.mdt\n", sub, 80) == 0 &&
            sub[0] == '\0');
        expect_true("qcom subdir",
            snd_agm_firmware_subdir("qcom/kera/adsp.mdt", sub, 80) > 0 &&
            strcmp(sub, "qcom/kera") == 0);
        expect_true("single dir",
            snd_agm_firmware_subdir("qcom/adsp.mdt\n", sub, 80) > 0 &&
            strcmp(sub, "qcom") == 0);
        expect_true("null firmware rejected",
            snd_agm_firmware_subdir(0, sub, 80) == 0);
    }
    expect_true("acdb file not under sku subdir",
        strchr(SND_AGM_ACDB_FILE, '/') == 0 &&
        strstr(SND_AGM_ACDB_FILE, ".acdb") != 0);
    expect_true("qwsp file not under sku subdir",
        strchr(SND_AGM_QWSP_FILE, '/') == 0 &&
        strstr(SND_AGM_QWSP_FILE, ".qwsp") != 0);

    expect_true("servreg entry is 72",
        SND_AGM_SERVREG_ENTRY_SIZE == 72);
    expect_true("servreg instance at 68",
        SND_AGM_SERVREG_INSTANCE_OFF == 68);
    expect_true("AR_ENOMEMORY is 18",
        SND_AGM_AR_ENOMEMORY == 18);
    expect_true("service is avs/audio",
        strcmp(SND_AGM_SERVREG_AUDIO_SERVICE, "avs/audio") == 0);
    expect_true("stub when locator fails",
        snd_agm_servreg_need_stub(SND_AGM_AR_EFAILED, 0) == 1);
    expect_true("stub when n is 0",
        snd_agm_servreg_need_stub(SND_AGM_AR_ENOMEMORY, 0) == 1);
    expect_true("no stub when locator sized",
        snd_agm_servreg_need_stub(SND_AGM_AR_ENOMEMORY, 1) == 0);
    {
        unsigned char entry[SND_AGM_SERVREG_ENTRY_SIZE];
        unsigned int inst = 0;

        expect_true("fill audio_pd",
            snd_agm_servreg_fill_audio_pd(entry) == 0);
        expect_true("audio_pd name",
            strcmp((const char *)entry, SND_AGM_SERVREG_AUDIO_PD) == 0);
        inst = (unsigned int)entry[SND_AGM_SERVREG_INSTANCE_OFF] |
            ((unsigned int)entry[SND_AGM_SERVREG_INSTANCE_OFF + 1] << 8) |
            ((unsigned int)entry[SND_AGM_SERVREG_INSTANCE_OFF + 2] << 16) |
            ((unsigned int)entry[SND_AGM_SERVREG_INSTANCE_OFF + 3] << 24);
        expect_true("qmi instance 74", inst == SND_AGM_SERVREG_QMI_INSTANCE);
        expect_true("null fill rejected",
            snd_agm_servreg_fill_audio_pd(0) != 0);
    }
    expect_true("force shmem unsupported",
        snd_agm_force_shmem_unsupported() == 1);
    expect_true("plugin open log path",
        strcmp(SND_AGM_PLUGIN_OPEN_LOG_PATH,
            "/tmp/expose-control/plugin-open.txt") == 0);
    expect_true("group aif empty on error",
        snd_agm_group_aif_should_empty(-22) == 1);
    expect_true("group aif keep success",
        snd_agm_group_aif_should_empty(0) == 0);
    expect_true("null parser node unusable",
        snd_agm_parser_node_usable(0) == 0);
    {
        unsigned char node[80];
        int i;

        for (i = 0; i < (int)sizeof(node); i++) {
            node[i] = 0;
        }
        expect_true("zero child-next unusable",
            snd_agm_parser_node_usable(node) == 0);
        node[SND_AGM_PARSER_NODE_CHILD_OFF] = 0x10;
        expect_true("0x10 child-next unusable",
            snd_agm_parser_node_usable(node) == 0);
        {
            unsigned long self = (unsigned long)(node +
                SND_AGM_PARSER_NODE_CHILD_OFF);

            for (i = 0; i < 8; i++) {
                node[SND_AGM_PARSER_NODE_CHILD_OFF + i] =
                    (unsigned char)((self >> (8 * i)) & 0xffu);
            }
        }
        expect_true("empty child list usable",
            snd_agm_parser_node_usable(node) == 1);
    }
    expect_true("session register_cb stubbed",
        snd_agm_session_register_cb_should_stub() == 1);
    expect_true("null plugin ops not missing",
        snd_agm_plugin_ops_missing(0) == 0);
    {
        unsigned char plugin[24];
        unsigned char ops[24];
        int i;

        for (i = 0; i < (int)sizeof(plugin); i++) {
            plugin[i] = 0;
        }
        expect_true("zero ops slot missing",
            snd_agm_plugin_ops_missing(plugin) == 1);
        snd_agm_plugin_ops_install(plugin, ops);
        expect_true("ops slot filled",
            snd_agm_plugin_ops_missing(plugin) == 0);
        expect_true("ops pointer stored",
            *(void **)(plugin + SND_AGM_PLUGIN_OPS_OFF) == (void *)ops);
        expect_true("null str becomes empty",
            snd_agm_nonnull_str(0)[0] == '\0');
        expect_true("nonnull str kept",
            snd_agm_nonnull_str("pcm")[0] == 'p');
        expect_true("ops so-name",
            strcmp(SND_AGM_PLUGIN_OPS_SO, "libagm_mixer_plugin.so") == 0);
        expect_true("ops symbol",
            strcmp(SND_AGM_PLUGIN_OPS_SYM, "amp_ops") == 0);
        expect_true("step path",
            strcmp(SND_AGM_PLUGIN_STEP_PATH,
                "/tmp/expose-control/plugin-step.txt") == 0);
        expect_true("eventfd2 nr 19", SND_AGM_EVENTFD2_NR == 19);
        expect_true("efd semaphore 1", SND_AGM_EFD_SEMAPHORE == 1);
        expect_true("card printf detected",
            snd_agm_is_card_printf("%s: card = %d\n") == 1);
        expect_true("other printf rejected",
            snd_agm_is_card_printf("hello") == 0);
        expect_true("null printf rejected",
            snd_agm_is_card_printf(0) == 0);
        {
            unsigned char plug[64];
            unsigned char ctl[SND_AGM_CONTROL_SIZE];
            char dummy_name[4];
            unsigned int dummy_value[4];
            int i;

            for (i = 0; i < (int)sizeof(plug); i++) {
                plug[i] = 0;
            }
            for (i = 0; i < (int)sizeof(ctl); i++) {
                ctl[i] = 0;
            }
            dummy_name[0] = 'e';
            dummy_name[1] = 0;
            dummy_value[0] = 0;
            snd_agm_store_ptr(plug, SND_AGM_PLUGIN_CONTROLS_OFF, ctl);
            plug[SND_AGM_PLUGIN_NUM_OFF] = 1;
            expect_true("sanitize fills null name/value",
                snd_agm_sanitize_plugin_controls(plug, dummy_name,
                    dummy_value, 0, 0, 0) == 2);
            expect_true("name filled",
                snd_agm_load_ptr(ctl, SND_AGM_CONTROL_NAME_OFF) ==
                    dummy_name);
            expect_true("value filled",
                snd_agm_load_ptr(ctl, SND_AGM_CONTROL_VALUE_OFF) ==
                    dummy_value);
            expect_true("null plugin sanitize 0",
                snd_agm_sanitize_plugin_controls(0, dummy_name,
                    dummy_value, 0, 0, 0) == 0);
        }
        {
            unsigned char plug[64];
            unsigned char ctl[SND_AGM_CONTROL_SIZE];
            unsigned char enum_value[16];
            const char *texts[2];
            const char *dummy_texts[1];
            char dummy_name[4];
            unsigned int dummy_value[4];
            int i;

            for (i = 0; i < (int)sizeof(plug); i++) {
                plug[i] = 0;
            }
            for (i = 0; i < (int)sizeof(ctl); i++) {
                ctl[i] = 0;
            }
            for (i = 0; i < (int)sizeof(enum_value); i++) {
                enum_value[i] = 0;
            }
            dummy_name[0] = 'e';
            dummy_name[1] = 0;
            dummy_value[0] = 0;
            dummy_texts[0] = dummy_name;
            texts[0] = 0;
            texts[1] = 0;
            snd_agm_store_ptr(plug, SND_AGM_PLUGIN_CONTROLS_OFF, ctl);
            plug[SND_AGM_PLUGIN_NUM_OFF] = 1;
            snd_agm_store_u32(ctl, SND_AGM_CONTROL_TYPE_OFF,
                SND_AGM_CTL_TYPE_ENUMERATED);
            snd_agm_store_ptr(ctl, SND_AGM_CONTROL_NAME_OFF, dummy_name);
            snd_agm_store_ptr(ctl, SND_AGM_CONTROL_VALUE_OFF, enum_value);
            snd_agm_store_u32(enum_value, SND_AGM_ENUM_ITEMS_OFF, 2);
            expect_true("enum texts null is unusable",
                snd_agm_ptr_usable(0) == 0);
            expect_true("sanitize fills null enum texts",
                snd_agm_sanitize_plugin_controls(plug, dummy_name,
                    dummy_value, 0, 0, dummy_texts) == 1);
            expect_true("enum texts pointer filled",
                snd_agm_load_ptr(enum_value, SND_AGM_ENUM_TEXTS_OFF) ==
                    (void *)dummy_texts);
            expect_true("null texts forces items=1",
                snd_agm_load_u32(enum_value, SND_AGM_ENUM_ITEMS_OFF) == 1);
            snd_agm_store_ptr(enum_value, SND_AGM_ENUM_TEXTS_OFF, texts);
            snd_agm_store_u32(enum_value, SND_AGM_ENUM_ITEMS_OFF, 2);
            expect_true("sanitize fills null text slots",
                snd_agm_sanitize_enum_texts(enum_value, dummy_name,
                    dummy_texts) == 2);
            expect_true("texts[0] filled", texts[0] == dummy_name);
            expect_true("texts[1] filled", texts[1] == dummy_name);
            expect_true("store_u32 roundtrip",
                snd_agm_load_u32(enum_value, SND_AGM_ENUM_ITEMS_OFF) == 2);
        }
        {
            unsigned char plug[64];
            unsigned char ctl[SND_AGM_CONTROL_SIZE];
            unsigned char bytes_value[24];
            char dummy_name[4];
            unsigned int dummy_value[4];
            const char *dummy_texts[1];
            int dummy_get = 1;
            int dummy_put = 2;
            int i;

            for (i = 0; i < (int)sizeof(plug); i++) {
                plug[i] = 0;
            }
            for (i = 0; i < (int)sizeof(ctl); i++) {
                ctl[i] = 0;
            }
            for (i = 0; i < (int)sizeof(bytes_value); i++) {
                bytes_value[i] = 0;
            }
            dummy_name[0] = 'e';
            dummy_name[1] = 0;
            dummy_value[0] = 0;
            dummy_texts[0] = dummy_name;
            snd_agm_store_ptr(plug, SND_AGM_PLUGIN_CONTROLS_OFF, ctl);
            plug[SND_AGM_PLUGIN_NUM_OFF] = 1;
            snd_agm_store_u32(ctl, SND_AGM_CONTROL_TYPE_OFF,
                SND_AGM_CTL_TYPE_BYTES);
            snd_agm_store_ptr(ctl, SND_AGM_CONTROL_NAME_OFF, dummy_name);
            snd_agm_store_ptr(ctl, SND_AGM_CONTROL_VALUE_OFF, bytes_value);
            snd_agm_store_ptr(ctl, SND_AGM_CONTROL_GET_OFF, &dummy_get);
            snd_agm_store_ptr(ctl, SND_AGM_CONTROL_PUT_OFF, &dummy_put);
            expect_true("bytes type is 4", SND_AGM_CTL_TYPE_BYTES == 4);
            expect_true("sanitize fills null tlv get/put",
                snd_agm_sanitize_plugin_controls(plug, dummy_name,
                    dummy_value, &dummy_get, &dummy_put, dummy_texts) == 2);
            expect_true("tlv get filled",
                snd_agm_load_ptr(bytes_value, SND_AGM_BYTES_TLV_GET_OFF) ==
                    (void *)&dummy_get);
            expect_true("tlv put filled",
                snd_agm_load_ptr(bytes_value, SND_AGM_BYTES_TLV_PUT_OFF) ==
                    (void *)&dummy_put);
            expect_true("second tlv sanitize idempotent",
                snd_agm_sanitize_bytes_tlv(bytes_value, &dummy_get,
                    &dummy_put) == 0);
        }
        {
            unsigned char image[SND_AGM_TINYALSA_GOT_TYPE0_OFF + 16];
            unsigned char paciasp[4];
            unsigned int insn = SND_AGM_TINYALSA_PACIASP;
            const char *hw = "hw";
            const char *plug = "pl";
            int i;

            for (i = 0; i < (int)sizeof(image); i++) {
                image[i] = 0;
            }
            paciasp[0] = (unsigned char)(insn & 0xffu);
            paciasp[1] = (unsigned char)((insn >> 8) & 0xffu);
            paciasp[2] = (unsigned char)((insn >> 16) & 0xffu);
            paciasp[3] = (unsigned char)((insn >> 24) & 0xffu);
            expect_true("pcm_open offset 0x7618",
                SND_AGM_TINYALSA_PCM_OPEN_OFF == 0x7618);
            expect_true("type0 got is 0xc340",
                SND_AGM_TINYALSA_GOT_TYPE0_OFF == 0xc340);
            expect_true("type1 got is 0xc338",
                SND_AGM_TINYALSA_GOT_TYPE1_OFF == 0xc338);
            expect_true("bad insn rejects base",
                snd_agm_tinyalsa_base("xxxx") == 0);
            expect_true("paciasp fn yields base",
                snd_agm_tinyalsa_base(paciasp) ==
                    (void *)(paciasp - SND_AGM_TINYALSA_PCM_OPEN_OFF));
            expect_true("empty got needs ops",
                snd_agm_tinyalsa_got_needs_ops(image,
                    SND_AGM_TINYALSA_GOT_TYPE0_OFF) == 1);
            expect_true("install fills both empty slots",
                snd_agm_tinyalsa_install_pcm_ops(image, hw, plug) == 2);
            expect_true("type0 is plug_ops",
                snd_agm_load_ptr(image, SND_AGM_TINYALSA_GOT_TYPE0_OFF) ==
                    (void *)plug);
            expect_true("type1 is hw_ops",
                snd_agm_load_ptr(image, SND_AGM_TINYALSA_GOT_TYPE1_OFF) ==
                    (void *)hw);
            expect_true("second install is idempotent",
                snd_agm_tinyalsa_install_pcm_ops(image, hw, plug) == 0);
            expect_true("hw_ops off 0x10150",
                SND_AGM_TINYALSA_HW_OPS_OFF == 0x10150);
            expect_true("base from hw_ops",
                snd_agm_tinyalsa_base_from_hw((void *)(0x2000UL +
                    SND_AGM_TINYALSA_HW_OPS_OFF)) == (void *)0x2000UL);
            expect_true("null hw rejects base",
                snd_agm_tinyalsa_base_from_hw(0) == 0);
        }
    }
    {
        unsigned char flag = 1;

        snd_agm_set_bool_false(&flag);
        expect_true("bool_t cleared", flag == 0);
        snd_agm_set_bool_false(0);
    }
    {
        unsigned char list[136];
        int i;

        for (i = 0; i < (int)sizeof(list); i++) {
            list[i] = 0;
        }
        memcpy(list, "USB_AUDIO-RX", 13);
        memcpy(list + 68, "CODEC_DMA-LPAIF_RXTX-RX-0", 26);
        expect_true("default intf constant",
            strcmp(SND_AGM_DEFAULT_INTF, "CODEC_DMA-LPAIF_RXTX-RX-0") == 0);
        expect_true("name eq",
            snd_agm_aif_name_eq("CODEC_DMA-LPAIF_RXTX-RX-0",
                SND_AGM_DEFAULT_INTF) == 1);
        expect_true("name ne",
            snd_agm_aif_name_eq("USB_AUDIO-RX", SND_AGM_DEFAULT_INTF) == 0);
        expect_true("find stride 68",
            snd_agm_find_aif_id(list, 2, 68, SND_AGM_DEFAULT_INTF) == 1);
        expect_true("find any",
            snd_agm_find_aif_id_any(list, 2, SND_AGM_DEFAULT_INTF) == 1);
        expect_true("missing aif is -1",
            snd_agm_find_aif_id_any(list, 2, "NO-SUCH") == -1);
        expect_true("null list rejected",
            snd_agm_find_aif_id(0, 2, 68, SND_AGM_DEFAULT_INTF) == -1);
    }
    {
        unsigned char cfg[0x60];
        unsigned int packed[4];
        unsigned int sparse[8];
        struct snd_agm_media_config mc;
        int i;

        for (i = 0; i < (int)sizeof(cfg); i++) {
            cfg[i] = 0;
        }
        snd_agm_store_u32(cfg, SND_AGM_PCM_CFG_RATE_OFF, 48000);
        snd_agm_store_u32(cfg, SND_AGM_PCM_CFG_CH_OFF, 1);
        snd_agm_store_u32(cfg, SND_AGM_PCM_CFG_BIT_OFF, 16);
        snd_agm_store_u32(cfg, SND_AGM_PCM_CFG_FMT_OFF, 0xffffffffu);
        expect_true("pcm cfg parsed",
            snd_agm_media_from_pcm_cfg(cfg, &mc) == 1);
        expect_true("pcm cfg rate", mc.rate == 48000);
        expect_true("pcm cfg ch", mc.channels == 1);
        expect_true("pcm cfg bits", mc.bit_width == 16);
        expect_true("invalid fmt becomes 2", mc.format == 2);
        expect_true("null cfg rejected",
            snd_agm_media_from_pcm_cfg(0, &mc) == 0);
        packed[0] = 48000;
        packed[1] = 2;
        packed[2] = 16;
        packed[3] = 1;
        expect_true("packed array",
            snd_agm_media_from_array(packed, 4, &mc) == 1 &&
            mc.rate == 48000 && mc.channels == 2 &&
            mc.bit_width == 16 && mc.format == 1);
        for (i = 0; i < 8; i++) {
            sparse[i] = 0;
        }
        sparse[0] = 48000;
        sparse[2] = 1;
        sparse[4] = 16;
        sparse[6] = 2;
        expect_true("sparse u64 array",
            snd_agm_media_from_array(sparse, 4, &mc) == 1 &&
            mc.rate == 48000 && mc.channels == 1);
        expect_true("short array rejected",
            snd_agm_media_from_array(packed, 2, &mc) == 0);
    }
    {
        unsigned char image[0x120];
        unsigned char rela[SND_AGM_RELA_ENT];
        unsigned char dynsym[SND_AGM_DYNSYM_ENT * 2];
        char dynstr[] = "\0foo";
        int i;

        for (i = 0; i < (int)sizeof(image); i++) {
            image[i] = 0;
        }
        for (i = 0; i < (int)sizeof(rela); i++) {
            rela[i] = 0;
        }
        for (i = 0; i < (int)sizeof(dynsym); i++) {
            dynsym[i] = 0;
        }
        snd_agm_store_ptr(rela, SND_AGM_RELA_OFFSET_OFF, (void *)0x100);
        snd_agm_store_ptr(rela, SND_AGM_RELA_INFO_OFF, (void *)(1UL << 32));
        snd_agm_store_u32(dynsym + SND_AGM_DYNSYM_ENT, SND_AGM_DYNSYM_NAME_OFF,
            1);
        expect_true("mixer plugin rela n",
            SND_AGM_MIXER_PLUGIN_RELA_N == 58);
        expect_true("amp_ops off",
            SND_AGM_MIXER_PLUGIN_AMP_OPS_OFF == 0x14000);
        expect_true("fill one empty plt",
            snd_agm_fill_rela_plt(image, rela, 1, dynsym, 2, dynstr,
                (int)sizeof(dynstr), test_lookup_foo) == 1);
        expect_true("plt slot filled",
            snd_agm_load_ptr(image + 0x100, 0) == (void *)0xabc);
        expect_true("second fill idempotent",
            snd_agm_fill_rela_plt(image, rela, 1, dynsym, 2, dynstr,
                (int)sizeof(dynstr), test_lookup_foo) == 0);
        expect_true("null rela rejected",
            snd_agm_fill_rela_plt(image, 0, 1, dynsym, 2, dynstr,
                (int)sizeof(dynstr), test_lookup_foo) == 0);
    }
    {
        unsigned char fn[8];
        unsigned int paciasp = SND_AGM_AARCH64_PACIASP;
        int i;

        expect_true("ret insn",
            snd_agm_insn_is_ret(SND_AGM_AARCH64_RET) == 1);
        expect_true("paciasp is not ret",
            snd_agm_insn_is_ret(SND_AGM_AARCH64_PACIASP) == 0);
        expect_true("null fn no patch",
            snd_agm_ubsan_fn_needs_ret(0) == 0);
        for (i = 0; i < 8; i++) {
            fn[i] = 0;
        }
        snd_agm_store_u32(fn, 0, paciasp);
        expect_true("paciasp needs ret",
            snd_agm_ubsan_fn_needs_ret(fn) == 1);
        snd_agm_store_ret_insn(fn);
        expect_true("stored bti",
            snd_agm_load_insn(fn) == SND_AGM_AARCH64_BTI_C);
        expect_true("stored ret after bti",
            snd_agm_load_u32(fn, 4) == SND_AGM_AARCH64_RET);
        expect_true("bti ret is idempotent",
            snd_agm_ubsan_fn_needs_ret(fn) == 0);
        expect_true("abort sym name",
            strcmp(SND_AGM_UBSAN_MUL_ABORT_SYM,
                "__ubsan_handle_mul_overflow_minimal_abort") == 0);
        expect_true("pcm plugin so",
            strcmp(SND_AGM_PCM_PLUGIN_SO, "libagm_pcm_plugin.so") == 0);
        expect_true("pcm abort off",
            SND_AGM_PCM_PLUGIN_UBSAN_MUL_ABORT_OFF == 0x45f4);
        expect_true("libagm abort off",
            SND_AGM_LIBAGM_UBSAN_MUL_ABORT_OFF == 0x145f4);
        expect_true("pcm mul off",
            SND_AGM_PCM_PLUGIN_UBSAN_MUL_OFF == 0x4584);
    }
    {
        unsigned char image[SND_AGM_SESS_GOT_OFF + 16];
        unsigned char pool[SND_AGM_SESS_SENTINEL_SIZE + 16];
        unsigned char sent[SND_AGM_SESS_SENTINEL_SIZE];
        unsigned char *init_image;
        unsigned int paciasp = SND_AGM_AARCH64_PACIASP;
        const void *pool_addr = (const void *)(0x20000UL +
            SND_AGM_SESS_POOL_OFF);
        void *base;
        int i;

        expect_true("sess pool off", SND_AGM_SESS_POOL_OFF == 0x34368);
        expect_true("sess got off", SND_AGM_SESS_GOT_OFF == 0x30448);
        expect_true("sess sentinel size",
            SND_AGM_SESS_SENTINEL_SIZE == 0x38);
        expect_true("sess init off", SND_AGM_SESS_INIT_OFF == 0x239d4);
        expect_true("first page 0x101",
            snd_agm_ptr_first_page((void *)0x101UL) == 1);
        expect_true("first page 0x111",
            snd_agm_ptr_first_page((void *)0x111UL) == 1);
        expect_true("null not first page",
            snd_agm_ptr_first_page(0) == 0);
        expect_true("heap not first page",
            snd_agm_ptr_first_page((void *)0x20000UL) == 0);
        expect_true("null pool no base",
            snd_agm_libagm_base_from_pool(0) == 0);
        expect_true("first-page pool no base",
            snd_agm_libagm_base_from_pool((void *)0x101UL) == 0);
        base = snd_agm_libagm_base_from_pool(pool_addr);
        expect_true("base from pool", base == (void *)0x20000UL);
        for (i = 0; i < (int)sizeof(image); i++) {
            image[i] = 0;
        }
        expect_true("empty got needs pool",
            snd_agm_sess_got_needs_pool(image, pool_addr) == 1);
        expect_true("install writes got",
            snd_agm_sess_got_install(image, pool_addr) == 1);
        expect_true("got holds pool",
            snd_agm_load_ptr(image, SND_AGM_SESS_GOT_OFF) ==
                (void *)pool_addr);
        expect_true("second got install idempotent",
            snd_agm_sess_got_install(image, pool_addr) == 0);
        for (i = 0; i < (int)sizeof(pool); i++) {
            pool[i] = 0;
        }
        expect_true("zero pool not usable",
            snd_agm_sess_sentinel_usable(pool) == 0);
        expect_true("zero pool needs init",
            snd_agm_sess_head_needs_init(pool) == 1);
        expect_true("zero pool refuse",
            snd_agm_sess_should_refuse_open(pool) == 1);
        expect_true("null pool refuse",
            snd_agm_sess_should_refuse_open(0) == 1);
        snd_agm_store_ptr(pool, 0, (void *)0x101UL);
        expect_true("0x101 head needs init",
            snd_agm_sess_head_needs_init(pool) == 1);
        expect_true("0x101 head refuse",
            snd_agm_sess_should_refuse_open(pool) == 1);
        expect_true("clear 0x101 head",
            snd_agm_sess_clear_bad_head(pool) == 1);
        expect_true("cleared head is 0",
            snd_agm_sess_head(pool) == 0);
        expect_true("second clear is noop",
            snd_agm_sess_clear_bad_head(pool) == 0);
        for (i = 0; i < (int)sizeof(sent); i++) {
            sent[i] = 0;
        }
        expect_true("install sentinel",
            snd_agm_sess_install_sentinel(pool, sent) == 1);
        expect_true("head is sentinel",
            snd_agm_sess_head(pool) == (void *)sent);
        expect_true("next is self",
            snd_agm_load_ptr(sent, SND_AGM_SESS_NEXT_OFF) == (void *)sent);
        expect_true("prev is self",
            snd_agm_load_ptr(sent, SND_AGM_SESS_PREV_OFF) == (void *)sent);
        expect_true("installed sentinel usable",
            snd_agm_sess_sentinel_usable(pool) == 1);
        expect_true("installed does not refuse",
            snd_agm_sess_should_refuse_open(pool) == 0);
        expect_true("installed needs no init",
            snd_agm_sess_head_needs_init(pool) == 0);
        expect_true("null install rejected",
            snd_agm_sess_install_sentinel(pool, 0) == 0);
        expect_true("null base no init fn",
            snd_agm_sess_init_from_base(0) == 0);
        init_image = calloc(1, SND_AGM_SESS_INIT_OFF + 8);
        expect_true("init image alloc", init_image != 0);
        if (init_image != 0) {
            expect_true("zero at init off rejected",
                snd_agm_sess_init_from_base(init_image) == 0);
            snd_agm_store_u32(init_image, SND_AGM_SESS_INIT_OFF,
                paciasp);
            expect_true("paciasp at init off",
                snd_agm_sess_init_from_base(init_image) ==
                    (void *)(init_image + SND_AGM_SESS_INIT_OFF));
            free(init_image);
        }
        expect_true("pool sym name",
            strcmp(SND_AGM_SESS_POOL_SYM, "sess_pool") == 0);
        expect_true("init sym name",
            strcmp(SND_AGM_SESS_INIT_SYM, "session_obj_init") == 0);
    }

    expect_true("too small cap rejected",
        snd_agmplay_fill_argv(argv, 10, program, wav, card, device, intf) == 0);
    expect_true("empty wav rejected",
        snd_agmplay_fill_argv(argv, 11, program, "", card, device, intf) == 0);

    argc = snd_agmplay_fill_argv(argv, 11, program, wav, card, device, intf);
    expect_true("argc 10", argc == 10);
    expect_true("program", strcmp(argv[0], SND_AGMPLAY_PATH) == 0);
    expect_true("wav", strcmp(argv[1], "/expose-sine.wav") == 0);
    expect_true("-D", strcmp(argv[2], "-D") == 0 && strcmp(argv[3], "100") == 0);
    expect_true("-d", strcmp(argv[4], "-d") == 0 && strcmp(argv[5], "100") == 0);
    expect_true("num_intf", strcmp(argv[6], "-num_intf") == 0 &&
        strcmp(argv[7], "1") == 0);
    expect_true("intf", strcmp(argv[8], "-i") == 0 &&
        strcmp(argv[9], SND_AGMPLAY_DEFAULT_INTF) == 0);
    expect_true("terminated", argv[10] == 0);

    if (failures != 0) {
        fprintf(stderr, "%d failures\n", failures);
        return 1;
    }
    puts("ok");
    return 0;
}
