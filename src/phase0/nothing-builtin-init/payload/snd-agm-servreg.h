#ifndef EXPOSE_SND_AGM_SERVREG_H
#define EXPOSE_SND_AGM_SERVREG_H

/* gsl_servreg_setup queries ar_osal_servreg_get_domainlist("avs/audio").
 * First call (domain_list=NULL) must return AR_ENOMEMORY with n>0.
 * libpdmapper talks QMI/CCI to a servloc daemon; linux-msm pd-mapper
 * publishes over libqrtr and often is not visible, so the preload
 * synthesizes the ADSP audio_pd domain from adspua.jsn.
 *
 * @ref LLP 0157#11-sound */

#define SND_AGM_AR_EOK 0
#define SND_AGM_AR_EFAILED 1
#define SND_AGM_AR_EBADPARAM 2
#define SND_AGM_AR_ENOMEMORY 18
#define SND_AGM_SERVREG_NAME_MAX 65
#define SND_AGM_SERVREG_INSTANCE_OFF 68
#define SND_AGM_SERVREG_ENTRY_SIZE 72
#define SND_AGM_SERVREG_AUDIO_PD "msm/adsp/audio_pd"
#define SND_AGM_SERVREG_AUDIO_SERVICE "avs/audio"
#define SND_AGM_SERVREG_QMI_INSTANCE 74
/* Stage0 cannot hyp-assign dma-buf pages into the ADSP. gsl_init
 * then fails APM_CMD_SHARED_MEM_MAP_REGIONS with AR_EFAILED.
 * Force GPR to report shared memory unsupported so later steps
 * stay in-band. */
#define SND_AGM_FORCE_SHMEM_UNSUPPORTED 1
#define SND_AGM_PLUGIN_OPEN_LOG_PATH "/tmp/expose-control/plugin-open.txt"
#define SND_AGM_PLUGIN_STEP_PATH "/tmp/expose-control/plugin-step.txt"
/* Linux aarch64 eventfd2. Used if libc eventfd is missing from
 * RTLD_NEXT after LD_PRELOAD. */
#define SND_AGM_EVENTFD2_NR 19
#define SND_AGM_EFD_SEMAPHORE 1

/* amp_get_group_be_info treats any non-zero rc as fatal even when
 * the group list is empty. Map that to success + n=0. */
static int snd_agm_group_aif_should_empty(int real_rc)
{
    return real_rc != 0;
}

/* Image 230: mixer open reached get_num_node then SIGSEGV at 0x10.
 * get_int/get_str walk the child list at node+0x38. A next-pointer
 * in the NULL page (0 or 0x10) is that crash. Mixer event cbs are
 * not required for a bounded play. */
#define SND_AGM_PARSER_NODE_CHILD_OFF 0x38
#define SND_AGM_PARSER_NODE_MIN_ADDR 4096UL

static int snd_agm_parser_node_usable(const void *node)
{
    const unsigned char *bytes;
    unsigned long next;
    int i;

    if (node == 0) {
        return 0;
    }
    if ((unsigned long)node < SND_AGM_PARSER_NODE_MIN_ADDR) {
        return 0;
    }
    bytes = (const unsigned char *)node + SND_AGM_PARSER_NODE_CHILD_OFF;
    next = 0;
    for (i = 0; i < 8; i++) {
        next |= (unsigned long)bytes[i] << (8 * i);
    }
    if (next < SND_AGM_PARSER_NODE_MIN_ADDR) {
        return 0;
    }
    return 1;
}

static int snd_agm_session_register_cb_should_stub(void)
{
    return 1;
}

/* Vendor mixer_plugin: +0x08 is the plugin ops table. tinyalsa
 * read_event does ops->read_event at +0x10. A zero slot is the
 * post-open SIGSEGV at fault addr 0x10. amp_open stores GOT
 * 0x102a0 there; if that GOT stays 0, fill amp_ops. */
#define SND_AGM_PLUGIN_OPS_OFF 8
#define SND_AGM_PLUGIN_CONTROLS_OFF 0x28
#define SND_AGM_PLUGIN_NUM_OFF 0x30
#define SND_AGM_CONTROL_SIZE 0x40
#define SND_AGM_CONTROL_NAME_OFF 8
#define SND_AGM_CONTROL_TYPE_OFF 0x10
#define SND_AGM_CONTROL_VALUE_OFF 0x18
#define SND_AGM_CONTROL_GET_OFF 0x20
#define SND_AGM_CONTROL_PUT_OFF 0x28
#define SND_AGM_CTL_TYPE_ENUMERATED 3
#define SND_AGM_CTL_TYPE_BYTES 4
#define SND_AGM_ENUM_ITEMS_OFF 0
#define SND_AGM_ENUM_TEXTS_OFF 8
#define SND_AGM_ENUM_TEXT_CAP 64
#define SND_AGM_BYTES_TLV_GET_OFF 8
#define SND_AGM_BYTES_TLV_PUT_OFF 0x10
#define SND_AGM_PLUGIN_OPS_SO "libagm_mixer_plugin.so"
#define SND_AGM_PLUGIN_OPS_SYM "amp_ops"
/* Vendor libtinyalsa pcm_open (BuildID 0e2044c7…) loads ops
 * tables from .got at 0xc338 (type==1) and 0xc340 (else).
 * Those GLOB_DAT slots stay 0 under the stage0 bootstrap
 * linker (packed .rela.dyn is skipped). ldr from 0 is the
 * post-mixer fault addr 0x0. plug_ops[0] is pcm_plug_open.
 * @ref LLP 0157#11-sound */
#define SND_AGM_TINYALSA_SO "libtinyalsa.so"
#define SND_AGM_TINYALSA_PCM_OPEN_SYM "pcm_open"
#define SND_AGM_TINYALSA_PCM_OPEN_OFF 0x7618
#define SND_AGM_TINYALSA_PACIASP 0xd503233fu
#define SND_AGM_TINYALSA_GOT_TYPE1_OFF 0xc338
#define SND_AGM_TINYALSA_GOT_TYPE0_OFF 0xc340
#define SND_AGM_TINYALSA_HW_OPS_OFF 0x10150
#define SND_AGM_TINYALSA_PLUG_OPS_OFF 0x10180
#define SND_AGM_TINYALSA_HW_OPS_SYM "hw_ops"
#define SND_AGM_TINYALSA_PLUG_OPS_SYM "plug_ops"
/* Image 243: dummy get/put stopped the 0x0 in set_array but
 * skipped the real AGM write. set_agm builds
 * "<intf> rate ch fmt" and set_array of 4 words; plugin
 * put calls agm_aif_set_media_config. Call that ourselves
 * and fill mixer-plugin JUMP_SLOT slots the bootstrap
 * linker may have left 0.
 * @ref LLP 0157#11-sound */
#define SND_AGM_DEFAULT_INTF "CODEC_DMA-LPAIF_RXTX-RX-0"
#define SND_AGM_AIF_NAME_MAX 64
#define SND_AGM_AIF_INFO_SIZE 68
#define SND_AGM_AIF_LIST_MAX 48
#define SND_AGM_PCM_CFG_RATE_OFF 0x50
#define SND_AGM_PCM_CFG_CH_OFF 0x54
#define SND_AGM_PCM_CFG_BIT_OFF 0x58
#define SND_AGM_PCM_CFG_FMT_OFF 0x5c
#define SND_AGM_RELA_ENT 24
#define SND_AGM_RELA_OFFSET_OFF 0
#define SND_AGM_RELA_INFO_OFF 8
#define SND_AGM_DYNSYM_ENT 24
#define SND_AGM_DYNSYM_NAME_OFF 0
#define SND_AGM_MIXER_PLUGIN_SO "libagm_mixer_plugin.so"
#define SND_AGM_MIXER_PLUGIN_AMP_OPS_SYM "amp_ops"
#define SND_AGM_MIXER_PLUGIN_AMP_OPS_OFF 0x14000
#define SND_AGM_MIXER_PLUGIN_RELA_PLT 0x1d80
#define SND_AGM_MIXER_PLUGIN_RELA_N 58
#define SND_AGM_MIXER_PLUGIN_DYNSYM 0x338
#define SND_AGM_MIXER_PLUGIN_DYNSYM_N 107
#define SND_AGM_MIXER_PLUGIN_DYNSTR 0x1000
#define SND_AGM_MIXER_PLUGIN_DYNSTR_LEN 0xd2b
/* Image 245: LD_PRELOAD missed the handler — each DSO has its
 * own __ubsan_handle_mul_overflow_minimal_abort (pcm plugin
 * 0x45f4, libagm 0x145f4). Patch the first insn to RET.
 * @ref LLP 0157#11-sound */
#define SND_AGM_UBSAN_MUL_ABORT_SYM \
    "__ubsan_handle_mul_overflow_minimal_abort"
#define SND_AGM_UBSAN_MUL_SYM "__ubsan_handle_mul_overflow_minimal"
#define SND_AGM_PCM_PLUGIN_SO "libagm_pcm_plugin.so"
#define SND_AGM_LIBAGM_SO "libagm.so"
#define SND_AGM_LIBAGMCLIENT_SO "libagmclient.so"
#define SND_AGM_AARCH64_RET 0xd65f03c0u
#define SND_AGM_AARCH64_PACIASP 0xd503233fu
#define SND_AGM_AARCH64_BTI_C 0xd503245fu
#define SND_AGM_SESS_POOL_SYM "sess_pool"
#define SND_AGM_SESS_POOL_OFF 0x34368
#define SND_AGM_SESS_GOT_OFF 0x30448
#define SND_AGM_SESS_SENTINEL_SIZE 0x38
#define SND_AGM_SESS_INIT_SYM "session_obj_init"
#define SND_AGM_SESS_INIT_OFF 0x239d4
#define SND_AGM_SESS_INIT_THUNK_OFF 0x2cc68
#define SND_AGM_AGM_INIT_THUNK_OFF 0x2cc40
#define SND_AGM_SESS_NEXT_OFF 0
#define SND_AGM_SESS_PREV_OFF 8
#define SND_AGM_SESS_NODE_MUTEX_OFF 0x10
#define SND_AGM_SESS_POOL_MUTEX_OFF 0x104
#define SND_AGM_PCM_PLUGIN_UBSAN_MUL_ABORT_OFF 0x45f4
#define SND_AGM_PCM_PLUGIN_UBSAN_MUL_OFF 0x4584
#define SND_AGM_LIBAGM_UBSAN_MUL_ABORT_OFF 0x145f4
#define SND_AGM_LIBAGM_UBSAN_MUL_OFF 0x14584

struct snd_agm_media_config {
    unsigned int rate;
    unsigned int channels;
    unsigned int bit_width;
    unsigned int format;
};

static int snd_agm_plugin_ops_missing(const void *plugin)
{
    const unsigned char *bytes;
    unsigned long slot;
    int i;

    if (plugin == 0) {
        return 0;
    }
    if ((unsigned long)plugin < SND_AGM_PARSER_NODE_MIN_ADDR) {
        return 0;
    }
    bytes = (const unsigned char *)plugin + SND_AGM_PLUGIN_OPS_OFF;
    slot = 0;
    for (i = 0; i < 8; i++) {
        slot |= (unsigned long)bytes[i] << (8 * i);
    }
    return slot == 0;
}

/* tinyalsa ELEM_LIST does strncpy(dst, ctl->name). A NULL name
 * is fault addr 0x0 after mixer open returns. */
static const char *snd_agm_nonnull_str(const char *s)
{
    if (s == 0) {
        return "";
    }
    return s;
}

/* tinyalsa mixer_plugin_open success: "%s: card = %d\n" */
static int snd_agm_is_card_printf(const char *fmt)
{
    int i;

    if (fmt == 0) {
        return 0;
    }
    for (i = 0; fmt[i] != 0; i++) {
        if (fmt[i] == 'c' && fmt[i + 1] == 'a' && fmt[i + 2] == 'r' &&
                fmt[i + 3] == 'd' && fmt[i + 4] == ' ' && fmt[i + 5] == '=') {
            return 1;
        }
    }
    return 0;
}

static void snd_agm_store_ptr(void *base, int off, const void *value)
{
    unsigned char *bytes;
    unsigned long slot;
    int i;

    if (base == 0) {
        return;
    }
    slot = (unsigned long)value;
    bytes = (unsigned char *)base + off;
    for (i = 0; i < 8; i++) {
        bytes[i] = (unsigned char)((slot >> (8 * i)) & 0xffu);
    }
}

static void *snd_agm_load_ptr(const void *base, int off)
{
    const unsigned char *bytes;
    unsigned long slot;
    int i;

    if (base == 0) {
        return 0;
    }
    bytes = (const unsigned char *)base + off;
    slot = 0;
    for (i = 0; i < 8; i++) {
        slot |= (unsigned long)bytes[i] << (8 * i);
    }
    return (void *)slot;
}

static void *snd_agm_tinyalsa_base(const void *pcm_open_fn)
{
    const unsigned char *fn;
    unsigned int insn;
    int i;

    if (pcm_open_fn == 0) {
        return 0;
    }
    if ((unsigned long)pcm_open_fn < SND_AGM_PARSER_NODE_MIN_ADDR) {
        return 0;
    }
    fn = (const unsigned char *)pcm_open_fn;
    insn = 0;
    for (i = 0; i < 4; i++) {
        insn |= (unsigned int)fn[i] << (8 * i);
    }
    if (insn != SND_AGM_TINYALSA_PACIASP) {
        return 0;
    }
    return (void *)(fn - SND_AGM_TINYALSA_PCM_OPEN_OFF);
}

/* LD_PRELOAD interposes pcm_open, so dlsym(pcm_open) can return
 * our own symbol (image 239 got=0). hw_ops is not interposed. */
static void *snd_agm_tinyalsa_base_from_hw(const void *hw_ops)
{
    if (hw_ops == 0) {
        return 0;
    }
    if ((unsigned long)hw_ops < SND_AGM_PARSER_NODE_MIN_ADDR) {
        return 0;
    }
    return (void *)((const unsigned char *)hw_ops -
        SND_AGM_TINYALSA_HW_OPS_OFF);
}

static int snd_agm_tinyalsa_got_needs_ops(const void *base, int off)
{
    if (base == 0) {
        return 0;
    }
    return snd_agm_load_ptr(base, off) == 0;
}

static int snd_agm_tinyalsa_install_pcm_ops(void *base, const void *hw_ops,
        const void *plug_ops)
{
    int n;

    if (base == 0 || plug_ops == 0) {
        return 0;
    }
    n = 0;
    if (snd_agm_tinyalsa_got_needs_ops(base, SND_AGM_TINYALSA_GOT_TYPE0_OFF)) {
        snd_agm_store_ptr(base, SND_AGM_TINYALSA_GOT_TYPE0_OFF, plug_ops);
        n = n + 1;
    }
    if (snd_agm_tinyalsa_got_needs_ops(base, SND_AGM_TINYALSA_GOT_TYPE1_OFF)) {
        snd_agm_store_ptr(base, SND_AGM_TINYALSA_GOT_TYPE1_OFF,
            hw_ops != 0 ? hw_ops : plug_ops);
        n = n + 1;
    }
    return n;
}

static unsigned int snd_agm_load_u32(const void *base, int off)
{
    const unsigned char *bytes;
    unsigned int value;
    int i;

    if (base == 0) {
        return 0;
    }
    bytes = (const unsigned char *)base + off;
    value = 0;
    for (i = 0; i < 4; i++) {
        value |= (unsigned int)bytes[i] << (8 * i);
    }
    return value;
}

static void snd_agm_store_u32(void *base, int off, unsigned int value)
{
    unsigned char *bytes;
    int i;

    if (base == 0) {
        return;
    }
    bytes = (unsigned char *)base + off;
    for (i = 0; i < 4; i++) {
        bytes[i] = (unsigned char)((value >> (8 * i)) & 0xffu);
    }
}

static int snd_agm_ptr_usable(const void *p)
{
    if (p == 0) {
        return 0;
    }
    if ((unsigned long)p < SND_AGM_PARSER_NODE_MIN_ADDR) {
        return 0;
    }
    return 1;
}

/* Image 236: names/values already set (fix=0), still SIGSEGV at 0x0.
 * Vendor tinyalsa ELEM_INFO type==3 (ENUM) does
 * texts = *(char***)(value+8); strncpy(..., texts[item]). A NULL
 * texts pointer is a load at 0x0 after mixer_plugin_open returns.
 * @ref LLP 0157#11-sound */
static int snd_agm_sanitize_enum_texts(void *value,
        const char *dummy_name, const char **dummy_texts)
{
    void *texts;
    unsigned int items;
    unsigned int i;
    int fixed;

    if (!snd_agm_ptr_usable(value) || dummy_name == 0) {
        return 0;
    }
    fixed = 0;
    texts = snd_agm_load_ptr(value, SND_AGM_ENUM_TEXTS_OFF);
    items = snd_agm_load_u32(value, SND_AGM_ENUM_ITEMS_OFF);
    if (!snd_agm_ptr_usable(texts)) {
        if (dummy_texts == 0) {
            return 0;
        }
        /* dummy_texts has one slot. Force items=1 so ELEM_INFO
         * cannot index off the end. */
        snd_agm_store_ptr(value, SND_AGM_ENUM_TEXTS_OFF, dummy_texts);
        snd_agm_store_u32(value, SND_AGM_ENUM_ITEMS_OFF, 1);
        return 1;
    }
    if (items == 0 || items > SND_AGM_ENUM_TEXT_CAP) {
        items = 1;
        snd_agm_store_u32(value, SND_AGM_ENUM_ITEMS_OFF, 1);
        fixed = fixed + 1;
    }
    for (i = 0; i < items; i++) {
        if (snd_agm_load_ptr(texts, (int)(i * 8u)) == 0) {
            snd_agm_store_ptr(texts, (int)(i * 8u), dummy_name);
            fixed = fixed + 1;
        }
    }
    return fixed;
}

/* Image 241: set_array entered (step=A bn=1 tv=0) then SIGSEGV
 * at 0x0. TLV slots were already non-NULL; the vendor put body
 * still loads 0. Always install dummy TLV get/put on BYTES.
 * @ref LLP 0157#11-sound */
static int snd_agm_sanitize_bytes_tlv(void *value, void *dummy_get,
        void *dummy_put)
{
    int fixed;

    if (!snd_agm_ptr_usable(value)) {
        return 0;
    }
    fixed = 0;
    if (dummy_get != 0 &&
            snd_agm_load_ptr(value, SND_AGM_BYTES_TLV_GET_OFF) !=
                dummy_get) {
        snd_agm_store_ptr(value, SND_AGM_BYTES_TLV_GET_OFF, dummy_get);
        fixed = fixed + 1;
    }
    if (dummy_put != 0 &&
            snd_agm_load_ptr(value, SND_AGM_BYTES_TLV_PUT_OFF) !=
                dummy_put) {
        snd_agm_store_ptr(value, SND_AGM_BYTES_TLV_PUT_OFF, dummy_put);
        fixed = fixed + 1;
    }
    return fixed;
}

/* Image 235: mixer_plugin_open reached printf (step=P evfd=1)
 * then SIGSEGV at 0x0. Fill NULL name/value/get/put, ENUM
 * texts, and BYTES TLV get/put so ELEM_INFO/TLV cannot load 0. */
static int snd_agm_sanitize_plugin_controls(void *plugin,
        const char *dummy_name, void *dummy_value,
        void *dummy_get, void *dummy_put, const char **dummy_texts)
{
    void *controls;
    void *value;
    unsigned char *ctl;
    unsigned int n;
    unsigned int i;
    unsigned int type;
    int fixed;

    if (plugin == 0 || dummy_name == 0 || dummy_value == 0) {
        return 0;
    }
    if ((unsigned long)plugin < SND_AGM_PARSER_NODE_MIN_ADDR) {
        return 0;
    }
    n = snd_agm_load_u32(plugin, SND_AGM_PLUGIN_NUM_OFF);
    controls = snd_agm_load_ptr(plugin, SND_AGM_PLUGIN_CONTROLS_OFF);
    if (controls == 0 || n == 0 || n > 4096u) {
        return 0;
    }
    if ((unsigned long)controls < SND_AGM_PARSER_NODE_MIN_ADDR) {
        return 0;
    }
    fixed = 0;
    for (i = 0; i < n; i++) {
        ctl = (unsigned char *)controls +
            (unsigned long)i * SND_AGM_CONTROL_SIZE;
        if (snd_agm_load_ptr(ctl, SND_AGM_CONTROL_NAME_OFF) == 0) {
            snd_agm_store_ptr(ctl, SND_AGM_CONTROL_NAME_OFF, dummy_name);
            fixed = fixed + 1;
        }
        if (snd_agm_load_ptr(ctl, SND_AGM_CONTROL_VALUE_OFF) == 0) {
            snd_agm_store_ptr(ctl, SND_AGM_CONTROL_VALUE_OFF, dummy_value);
            fixed = fixed + 1;
        }
        /* Image 242: tv=4 still step=A SIGSEGV 0x0. Vendor
         * get/put bodies load 0. Always install dummy. */
        if (dummy_get != 0 &&
                snd_agm_load_ptr(ctl, SND_AGM_CONTROL_GET_OFF) !=
                    dummy_get) {
            snd_agm_store_ptr(ctl, SND_AGM_CONTROL_GET_OFF, dummy_get);
            fixed = fixed + 1;
        }
        if (dummy_put != 0 &&
                snd_agm_load_ptr(ctl, SND_AGM_CONTROL_PUT_OFF) !=
                    dummy_put) {
            snd_agm_store_ptr(ctl, SND_AGM_CONTROL_PUT_OFF, dummy_put);
            fixed = fixed + 1;
        }
        type = snd_agm_load_u32(ctl, SND_AGM_CONTROL_TYPE_OFF);
        if (type == SND_AGM_CTL_TYPE_ENUMERATED) {
            value = snd_agm_load_ptr(ctl, SND_AGM_CONTROL_VALUE_OFF);
            fixed = fixed + snd_agm_sanitize_enum_texts(value,
                dummy_name, dummy_texts);
        }
        if (type == SND_AGM_CTL_TYPE_BYTES) {
            value = snd_agm_load_ptr(ctl, SND_AGM_CONTROL_VALUE_OFF);
            fixed = fixed + snd_agm_sanitize_bytes_tlv(value,
                dummy_get, dummy_put);
        }
    }
    return fixed;
}

static void snd_agm_plugin_ops_install(void *plugin, const void *ops)
{
    unsigned char *bytes;
    unsigned long slot;
    int i;

    if (plugin == 0 || ops == 0) {
        return;
    }
    slot = (unsigned long)ops;
    bytes = (unsigned char *)plugin + SND_AGM_PLUGIN_OPS_OFF;
    for (i = 0; i < 8; i++) {
        bytes[i] = (unsigned char)((slot >> (8 * i)) & 0xffu);
    }
}

static int snd_agm_force_shmem_unsupported(void)
{
    return SND_AGM_FORCE_SHMEM_UNSUPPORTED;
}

/* bool_t is unsigned char in ar_osal_types.h. */
static void snd_agm_set_bool_false(void *flag)
{
    if (flag != 0) {
        ((unsigned char *)flag)[0] = 0;
    }
}

/* First-call convention: size query succeeded only if ENOMEMORY and n>0. */
static int snd_agm_servreg_need_stub(int real_rc, unsigned int num_domains)
{
    return !(real_rc == SND_AGM_AR_ENOMEMORY && num_domains > 0);
}

static int snd_agm_servreg_fill_audio_pd(void *entry)
{
    unsigned char *bytes;
    const char *name;
    unsigned int inst;
    int i;

    if (entry == 0) {
        return -1;
    }
    bytes = (unsigned char *)entry;
    for (i = 0; i < SND_AGM_SERVREG_ENTRY_SIZE; i++) {
        bytes[i] = 0;
    }
    name = SND_AGM_SERVREG_AUDIO_PD;
    i = 0;
    while (name[i] != 0 && i + 1 < SND_AGM_SERVREG_NAME_MAX) {
        bytes[i] = (unsigned char)name[i];
        i++;
    }
    inst = SND_AGM_SERVREG_QMI_INSTANCE;
    bytes[SND_AGM_SERVREG_INSTANCE_OFF + 0] = (unsigned char)(inst & 0xffu);
    bytes[SND_AGM_SERVREG_INSTANCE_OFF + 1] =
        (unsigned char)((inst >> 8) & 0xffu);
    bytes[SND_AGM_SERVREG_INSTANCE_OFF + 2] =
        (unsigned char)((inst >> 16) & 0xffu);
    bytes[SND_AGM_SERVREG_INSTANCE_OFF + 3] =
        (unsigned char)((inst >> 24) & 0xffu);
    return 0;
}

static int snd_agm_aif_name_eq(const char *name, const char *want)
{
    int i;

    if (name == 0 || want == 0) {
        return 0;
    }
    for (i = 0; i < SND_AGM_AIF_NAME_MAX; i++) {
        if (name[i] != want[i]) {
            return 0;
        }
        if (want[i] == 0) {
            return 1;
        }
    }
    return 0;
}

static int snd_agm_find_aif_id(const void *list, int n, int stride,
        const char *want)
{
    int i;

    if (list == 0 || want == 0 || n <= 0 || n > SND_AGM_AIF_LIST_MAX) {
        return -1;
    }
    if (stride < 8 || stride > 128) {
        return -1;
    }
    for (i = 0; i < n; i++) {
        if (snd_agm_aif_name_eq((const char *)list +
                (unsigned long)i * (unsigned long)stride, want)) {
            return i;
        }
    }
    return -1;
}

static int snd_agm_find_aif_id_any(const void *list, int n, const char *want)
{
    int id;
    static const int strides[4] = { 68, 64, 40, 36 };
    int i;

    for (i = 0; i < 4; i++) {
        id = snd_agm_find_aif_id(list, n, strides[i], want);
        if (id >= 0) {
            return id;
        }
    }
    return -1;
}

static int snd_agm_media_from_pcm_cfg(const void *cfg,
        struct snd_agm_media_config *out)
{
    if (cfg == 0 || out == 0) {
        return 0;
    }
    if ((unsigned long)cfg < SND_AGM_PARSER_NODE_MIN_ADDR) {
        return 0;
    }
    out->rate = snd_agm_load_u32(cfg, SND_AGM_PCM_CFG_RATE_OFF);
    out->channels = snd_agm_load_u32(cfg, SND_AGM_PCM_CFG_CH_OFF);
    out->bit_width = snd_agm_load_u32(cfg, SND_AGM_PCM_CFG_BIT_OFF);
    out->format = snd_agm_load_u32(cfg, SND_AGM_PCM_CFG_FMT_OFF);
    if (out->format == 0xffffffffu) {
        out->format = 2;
    }
    if (out->bit_width == 0) {
        out->bit_width = 16;
    }
    return out->rate != 0;
}

static int snd_agm_media_from_array(const void *array, unsigned int count,
        struct snd_agm_media_config *out)
{
    const unsigned int *words;

    if (array == 0 || out == 0 || count < 3) {
        return 0;
    }
    words = (const unsigned int *)array;
    /* set_agm ushll-widens two u32s to u64s, then stores fmt/1 as
     * u64s. count stays 4. Detect the padded layout. */
    if (count >= 4 && words[1] == 0 && words[3] == 0 &&
            words[0] > 1000u) {
        out->rate = words[0];
        out->channels = words[2];
        out->bit_width = count >= 6 ? words[4] : 16;
        out->format = count >= 8 ? words[6] : 2;
    } else {
        out->rate = words[0];
        out->channels = words[1];
        out->bit_width = words[2];
        out->format = count >= 4 ? words[3] : 2;
    }
    if (out->format == 0xffffffffu) {
        out->format = 2;
    }
    if (out->bit_width == 0) {
        out->bit_width = 16;
    }
    return out->rate != 0;
}

static int snd_agm_fill_one_plt(void *base, const void *rela_ent,
        const void *dynsym, int nsym, const char *dynstr, int dynstr_len,
        void *(*lookup)(const char *))
{
    unsigned long off;
    unsigned long info;
    unsigned long idx;
    unsigned int name_off;
    const char *name;
    void *slot;
    void *fn;

    if (base == 0 || rela_ent == 0 || dynsym == 0 || dynstr == 0 ||
            lookup == 0) {
        return 0;
    }
    off = (unsigned long)snd_agm_load_ptr(rela_ent, SND_AGM_RELA_OFFSET_OFF);
    info = (unsigned long)snd_agm_load_ptr(rela_ent, SND_AGM_RELA_INFO_OFF);
    idx = info >> 32;
    if (idx == 0 || idx >= (unsigned long)nsym) {
        return 0;
    }
    name_off = snd_agm_load_u32((const unsigned char *)dynsym +
        idx * SND_AGM_DYNSYM_ENT, SND_AGM_DYNSYM_NAME_OFF);
    if (name_off >= (unsigned int)dynstr_len) {
        return 0;
    }
    name = dynstr + name_off;
    if (name[0] == 0) {
        return 0;
    }
    slot = (unsigned char *)base + off;
    if (snd_agm_load_ptr(slot, 0) != 0) {
        return 0;
    }
    fn = lookup(name);
    if (fn == 0) {
        return 0;
    }
    snd_agm_store_ptr(slot, 0, fn);
    return 1;
}

static int snd_agm_fill_rela_plt(void *base, const void *rela, int nrela,
        const void *dynsym, int nsym, const char *dynstr, int dynstr_len,
        void *(*lookup)(const char *))
{
    int i;
    int n;

    if (base == 0 || rela == 0 || nrela <= 0 || nrela > 256) {
        return 0;
    }
    n = 0;
    for (i = 0; i < nrela; i++) {
        n = n + snd_agm_fill_one_plt(base,
            (const unsigned char *)rela +
                (unsigned long)i * SND_AGM_RELA_ENT,
            dynsym, nsym, dynstr, dynstr_len, lookup);
    }
    return n;
}

static int snd_agm_insn_is_ret(unsigned int insn)
{
    return insn == SND_AGM_AARCH64_RET;
}

static unsigned int snd_agm_load_insn(const void *fn)
{
    return snd_agm_load_u32(fn, 0);
}

static void snd_agm_store_ret_insn(void *fn)
{
    /* PLT uses `br`; a bare RET is not a BTI landing (image 252
     * SIGILL ILL_ILLOPC). BTI C then RET. */
    snd_agm_store_u32(fn, 0, SND_AGM_AARCH64_BTI_C);
    snd_agm_store_u32(fn, 4, SND_AGM_AARCH64_RET);
}

static int snd_agm_ubsan_fn_is_bti_ret(const void *fn)
{
    return snd_agm_load_insn(fn) == SND_AGM_AARCH64_BTI_C &&
        snd_agm_load_u32(fn, 4) == SND_AGM_AARCH64_RET;
}

static int snd_agm_ubsan_fn_needs_ret(const void *fn)
{
    if (!snd_agm_ptr_usable(fn)) {
        return 0;
    }
    if (snd_agm_ubsan_fn_is_bti_ret(fn)) {
        return 0;
    }
    return 1;
}

/* Image 253: session_open SIGSEGV 0x111. get_from_pool does
 * lock(*sess_pool + 0x10). A first-page head (e.g. 0x101) is
 * 0x111. libagm loads sess_pool through GOT 0x30448; that
 * GLOB_DAT stays 0 if packed RELR is skipped.
 * @ref LLP 0157#11-sound */
static int snd_agm_ptr_first_page(const void *p)
{
    return p != 0 && (unsigned long)p < SND_AGM_PARSER_NODE_MIN_ADDR;
}

static void *snd_agm_libagm_base_from_pool(const void *pool)
{
    if (!snd_agm_ptr_usable(pool)) {
        return 0;
    }
    return (void *)((const unsigned char *)pool - SND_AGM_SESS_POOL_OFF);
}

static int snd_agm_sess_got_needs_pool(const void *base, const void *pool)
{
    if (base == 0 || pool == 0) {
        return 0;
    }
    return snd_agm_load_ptr((void *)base, SND_AGM_SESS_GOT_OFF) != pool;
}

static int snd_agm_sess_got_install(void *base, const void *pool)
{
    if (!snd_agm_sess_got_needs_pool(base, pool)) {
        return 0;
    }
    snd_agm_store_ptr(base, SND_AGM_SESS_GOT_OFF, pool);
    return 1;
}

static int snd_agm_sess_sentinel_usable(const void *pool)
{
    void *sent;
    void *next;

    if (!snd_agm_ptr_usable(pool)) {
        return 0;
    }
    sent = snd_agm_load_ptr(pool, 0);
    if (!snd_agm_ptr_usable(sent)) {
        return 0;
    }
    next = snd_agm_load_ptr(sent, 0);
    if (!snd_agm_ptr_usable(next)) {
        return 0;
    }
    return 1;
}

static void *snd_agm_sess_head(const void *pool)
{
    if (!snd_agm_ptr_usable(pool)) {
        return 0;
    }
    return snd_agm_load_ptr(pool, 0);
}

static int snd_agm_sess_head_needs_init(const void *pool)
{
    return !snd_agm_sess_sentinel_usable(pool);
}

static int snd_agm_sess_clear_bad_head(void *pool)
{
    void *head;

    if (!snd_agm_ptr_usable(pool)) {
        return 0;
    }
    head = snd_agm_load_ptr(pool, 0);
    if (!snd_agm_ptr_first_page(head)) {
        return 0;
    }
    snd_agm_store_ptr(pool, 0, 0);
    return 1;
}

static int snd_agm_sess_install_sentinel(void *pool, void *sent)
{
    if (!snd_agm_ptr_usable(pool) || !snd_agm_ptr_usable(sent)) {
        return 0;
    }
    snd_agm_store_ptr(sent, SND_AGM_SESS_NEXT_OFF, sent);
    snd_agm_store_ptr(sent, SND_AGM_SESS_PREV_OFF, sent);
    snd_agm_store_ptr(pool, 0, sent);
    return 1;
}

static int snd_agm_sess_should_refuse_open(const void *pool)
{
    void *head;

    if (!snd_agm_ptr_usable(pool)) {
        return 1;
    }
    head = snd_agm_load_ptr(pool, 0);
    if (head == 0 || snd_agm_ptr_first_page(head)) {
        return 1;
    }
    return 0;
}

static void *snd_agm_sess_init_from_base(const void *base)
{
    const unsigned char *fn;

    if (base == 0) {
        return 0;
    }
    fn = (const unsigned char *)base + SND_AGM_SESS_INIT_OFF;
    if (!snd_agm_ptr_usable(fn)) {
        return 0;
    }
    if (snd_agm_load_insn(fn) != SND_AGM_AARCH64_PACIASP) {
        return 0;
    }
    return (void *)fn;
}

/* Image 254: dlsym(sess_pool) is not the runtime BSS under the
 * bootstrap linker (po=0, still fault 0x111). CFI thunks for
 * session_obj_init / agm_init start with BTI C at known offs.
 * @ref LLP 0157#11-sound */
static void *snd_agm_libagm_base_from_sym(const void *fn,
        unsigned long off)
{
    if (!snd_agm_ptr_usable(fn) || off == 0) {
        return 0;
    }
    if ((unsigned long)fn < off) {
        return 0;
    }
    if (snd_agm_load_insn(fn) != SND_AGM_AARCH64_BTI_C) {
        return 0;
    }
    return (void *)((const unsigned char *)fn - off);
}

static void *snd_agm_libagm_base_from_init_thunk(const void *fn)
{
    return snd_agm_libagm_base_from_sym(fn, SND_AGM_SESS_INIT_THUNK_OFF);
}

static void *snd_agm_libagm_base_from_agm_init(const void *fn)
{
    return snd_agm_libagm_base_from_sym(fn, SND_AGM_AGM_INIT_THUNK_OFF);
}

static void *snd_agm_sess_pool_from_base(const void *base)
{
    if (base == 0) {
        return 0;
    }
    return (void *)((const unsigned char *)base + SND_AGM_SESS_POOL_OFF);
}

#endif
