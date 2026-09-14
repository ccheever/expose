/* Bionic-loaded constructor. agmplay's mixer plugin never calls agm_init.
 *
 * Image 253: BTI C+RET skipped UBSAN; session_open SIGSEGV 0x111
 * because get_from_pool lock(*sess_pool+0x10) saw head 0x101.
 * Fill GOT 0x30448 and install a usable sentinel before vendor open.
 *
 * @ref LLP 0157#11-sound - Phase 45: sess_pool GOT + sentinel. */

#include "snd-agm-servreg.h"

#include <stdarg.h>

#if defined(__linux__) && defined(__aarch64__)
#define EXPOSE_AT_FDCWD (-100)
#define EXPOSE_O_WRONLY 1
#define EXPOSE_O_CREAT 64
#define EXPOSE_O_TRUNC 512
#define EXPOSE_NR_OPENAT 56
#define EXPOSE_NR_CLOSE 57
#define EXPOSE_NR_WRITE 64
#define EXPOSE_NR_NANOSLEEP 101
#define EXPOSE_NR_MPROTECT 226
#define EXPOSE_PROT_READ 1
#define EXPOSE_PROT_WRITE 2
#define EXPOSE_PROT_EXEC 4
#define EXPOSE_PAGE 16384UL
#define EXPOSE_AIF_WAIT_TRIES 25
#define EXPOSE_AIF_WAIT_NS 100000000L
#define EXPOSE_RTLD_NEXT ((void *)-1L)
#define EXPOSE_RTLD_NOW 2
#endif

#define EXPOSE_AGM_INIT_LOG_PATH "/tmp/expose-control/agm-init.txt"

int agm_init(void);
int agm_get_aif_info_list(void *aif_list, unsigned long *num_aif_info);
int device_init(void);
int gpr_init(void);
void *dlsym(void *handle, const char *symbol);
void *dlopen(const char *file, int mode);
int agm_session_register_cb(unsigned int session_id, void *cb,
        unsigned int evt_type, void *client_data);
char *strncpy(char *dst, const char *src, unsigned long n);
char *__strncpy_chk2(char *dst, const char *src, unsigned long n,
        unsigned long dest_len, unsigned long src_len);
int eventfd(unsigned int initval, int flags);
int pthread_mutex_init(void *mutex, const void *attr);
int printf(const char *fmt, ...);
void *pcm_open(unsigned int card, unsigned int device, unsigned int flags,
        void *config);
void *snd_card_def_get_node(void *card_node, int id, int type);
int agm_session_open(unsigned int session_id, unsigned int mode,
        void **handle);
void *mixer_open(unsigned int card);
int set_agm_device_media_config(void *mixer, const char *intf, void *cfg);
int agm_mixer_get_miid(void *mixer, unsigned int device, const char *intf,
        unsigned int tag, unsigned int *miid);
void *mixer_get_ctl_by_name(void *mixer, const char *name);
int mixer_ctl_set_array(void *ctl, const void *array, unsigned int count);
int agm_aif_set_media_config(unsigned int aif_id, void *cfg);
int agm_session_aif_connect(unsigned int session_id, unsigned int aif_id,
        unsigned int state);
void __ubsan_handle_mul_overflow(void *data, void *lhs, void *rhs);
void __ubsan_handle_mul_overflow_abort(void *data, void *lhs, void *rhs);
void __ubsan_handle_mul_overflow_minimal_abort(void *data, void *lhs,
        void *rhs);

#if defined(__linux__) && defined(__aarch64__)
static int expose_acdb_rc = -999;
static int expose_serv_init_rc = -999;
static int expose_serv_real_rc = -999;
static int expose_serv_fill_rc = -999;
static int expose_serv_n = -1;
static int expose_serv_stub = 0;
static int expose_serv_reg = -1;
static int expose_errd_rc = -999;
static int expose_shm_rc = -999;
static int expose_sha_rc = -999;
static int expose_smem_real = -1;
static int expose_gsl_rc = -999;
static int expose_plug_card = -1;
static int expose_plug_node = -1;
static int expose_plug_aif_rc = -999;
static int expose_plug_aif_n = -1;
static int expose_plug_grp_rc = -999;
static int expose_plug_grp_n = -1;
static int expose_plug_grp_stub = 0;
static int expose_plug_pcm_n = -1;
static int expose_plug_compr_n = -1;
static int expose_plug_nodes_rc = -999;
static int expose_plug_int_n = 0;
static int expose_plug_int_skip = 0;
static int expose_plug_play_n = 0;
static int expose_plug_reg = 0;
static int expose_plug_ops_fix = 0;
static int expose_plug_nullsrc = 0;
static int expose_plug_step = 0;
static int expose_plug_mtx = 0;
static int expose_plug_evfd = 0;
static int expose_plug_pr = 0;
static int expose_plug_fixctl = 0;
static int expose_plug_fixenum = 0;
static int expose_plug_got = 0;
static int expose_plug_pcm = 0;
static int expose_plug_sess = -999;
static int expose_plug_fixtlv = 0;
static int expose_plug_byname = 0;
static int expose_plug_plt = 0;
static int expose_plug_mc = -999;
static int expose_plug_cn = -999;
static int expose_saved_aif = -1;
static int expose_plug_ubsan = 0;
static int expose_plug_pool = 0;
static unsigned char expose_sess_sentinel[SND_AGM_SESS_SENTINEL_SIZE];
static char expose_saved_intf[SND_AGM_AIF_NAME_MAX];
static void *expose_saved_plugin;
static char expose_dummy_ctl_name[4];
static unsigned int expose_dummy_ctl_value[8];
static const char *expose_dummy_enum_texts[1];

static int expose_dummy_ctl_cb(void *plugin, void *ctl, void *ev)
{
    (void)plugin;
    (void)ctl;
    (void)ev;
    return 0;
}

static long expose_svc4(long nr, long a0, long a1, long a2, long a3)
{
    register long x8 __asm__("x8") = nr;
    register long x0 __asm__("x0") = a0;
    register long x1 __asm__("x1") = a1;
    register long x2 __asm__("x2") = a2;
    register long x3 __asm__("x3") = a3;

    __asm__ volatile("svc #0"
        : "+r"(x0)
        : "r"(x8), "r"(x1), "r"(x2), "r"(x3)
        : "memory");
    return x0;
}

static int expose_append_str(char *buf, int cap, int pos, const char *s)
{
    while (s[0] != 0 && pos + 1 < cap) {
        buf[pos++] = s[0];
        s++;
    }
    return pos;
}

static int expose_append_int(char *buf, int cap, int pos, long value)
{
    char digits[24];
    int n = 0;
    unsigned long u;

    if (value < 0) {
        if (pos + 1 < cap) {
            buf[pos++] = '-';
        }
        u = (unsigned long)(-(value + 1)) + 1UL;
    } else {
        u = (unsigned long)value;
    }
    do {
        digits[n++] = (char)('0' + (u % 10UL));
        u /= 10UL;
    } while (u != 0UL && n < (int)sizeof(digits));
    while (n > 0 && pos + 1 < cap) {
        buf[pos++] = digits[--n];
    }
    return pos;
}

static void expose_sleep_100ms(void)
{
    struct {
        long tv_sec;
        long tv_nsec;
    } ts;

    ts.tv_sec = 0;
    ts.tv_nsec = EXPOSE_AIF_WAIT_NS;
    (void)expose_svc4(EXPOSE_NR_NANOSLEEP, (long)&ts, 0, 0, 0);
}

/* Pass-through: gsl_init calls acdb_init in another .so through the GOT. */
int acdb_init(void *a0, void *a1, void *a2, void *a3)
{
    int (*real)(void *, void *, void *, void *);
    int rc;

    real = (int (*)(void *, void *, void *, void *))
        dlsym(EXPOSE_RTLD_NEXT, "acdb_init");
    if (real == 0) {
        expose_acdb_rc = -998;
        return -998;
    }
    rc = real(a0, a1, a2, a3);
    expose_acdb_rc = rc;
    return rc;
}

int ar_osal_servreg_init(void)
{
    int (*real)(void);
    int rc;

    real = (int (*)(void))dlsym(EXPOSE_RTLD_NEXT, "ar_osal_servreg_init");
    if (real == 0) {
        expose_serv_init_rc = -998;
        return SND_AGM_AR_EOK;
    }
    rc = real();
    expose_serv_init_rc = rc;
    return rc;
}

int ar_osal_servreg_get_domainlist(void *service, void *domain_list,
        unsigned int *num_domains)
{
    int (*real)(void *, void *, unsigned int *);
    int rc;

    if (service == 0 || num_domains == 0) {
        return SND_AGM_AR_EBADPARAM;
    }

    real = (int (*)(void *, void *, unsigned int *))
        dlsym(EXPOSE_RTLD_NEXT, "ar_osal_servreg_get_domainlist");
    if (expose_serv_stub == 0 && real != 0) {
        rc = real(service, domain_list, num_domains);
        if (domain_list == 0) {
            expose_serv_real_rc = rc;
            expose_serv_n = (int)(*num_domains);
            if (!snd_agm_servreg_need_stub(rc, *num_domains)) {
                return rc;
            }
            expose_serv_stub = 1;
        } else if (rc == SND_AGM_AR_EOK) {
            expose_serv_fill_rc = rc;
            return rc;
        } else {
            expose_serv_fill_rc = rc;
            expose_serv_stub = 1;
        }
    } else if (expose_serv_stub == 0 && real == 0) {
        expose_serv_real_rc = -998;
        expose_serv_stub = 1;
    }

    if (domain_list == 0) {
        *num_domains = 1;
        expose_serv_stub = 1;
        if (expose_serv_n < 0) {
            expose_serv_n = 1;
        }
        return SND_AGM_AR_ENOMEMORY;
    }
    if (snd_agm_servreg_fill_audio_pd(domain_list) != 0) {
        return SND_AGM_AR_EBADPARAM;
    }
    expose_serv_stub = 1;
    return SND_AGM_AR_EOK;
}

void *ar_osal_servreg_register(int client_type, void *cb, void *ctx,
        void *domain, void *service)
{
    void *(*real)(int, void *, void *, void *, void *);
    void *handle;

    real = (void *(*)(int, void *, void *, void *, void *))
        dlsym(EXPOSE_RTLD_NEXT, "ar_osal_servreg_register");
    if (real == 0) {
        expose_serv_reg = -998;
        return 0;
    }
    handle = real(client_type, cb, ctx, domain, service);
    expose_serv_reg = handle != 0 ? 1 : 0;
    return handle;
}

int ar_err_det_init_ctxt(unsigned int proc, void *client_data)
{
    int (*real)(unsigned int, void *);
    int rc;

    real = (int (*)(unsigned int, void *))
        dlsym(EXPOSE_RTLD_NEXT, "ar_err_det_init_ctxt");
    if (real == 0) {
        expose_errd_rc = -998;
        return SND_AGM_AR_EOK;
    }
    rc = real(proc, client_data);
    expose_errd_rc = rc;
    return rc;
}

int ar_shmem_init(void)
{
    int (*real)(void);
    int rc;

    real = (int (*)(void))dlsym(EXPOSE_RTLD_NEXT, "ar_shmem_init");
    if (real == 0) {
        expose_shm_rc = -998;
        return SND_AGM_AR_EOK;
    }
    rc = real();
    expose_shm_rc = rc;
    return rc;
}

int ar_shmem_alloc(void *info)
{
    int (*real)(void *);
    int rc;

    real = (int (*)(void *))dlsym(EXPOSE_RTLD_NEXT, "ar_shmem_alloc");
    if (real == 0) {
        expose_sha_rc = -998;
        return -998;
    }
    rc = real(info);
    expose_sha_rc = rc;
    return rc;
}

unsigned int __gpr_cmd_is_shared_mem_supported(unsigned int dest_domain,
        void *supports)
{
    unsigned int (*real)(unsigned int, void *);
    unsigned int rc;
    unsigned char seen = 0;

    (void)dest_domain;
    real = (unsigned int (*)(unsigned int, void *))
        dlsym(EXPOSE_RTLD_NEXT, "__gpr_cmd_is_shared_mem_supported");
    if (real != 0) {
        rc = real(dest_domain, supports);
        if (supports != 0) {
            seen = ((unsigned char *)supports)[0];
        }
        expose_smem_real = (int)seen;
        if (snd_agm_force_shmem_unsupported()) {
            snd_agm_set_bool_false(supports);
        }
        return rc;
    }
    expose_smem_real = -998;
    snd_agm_set_bool_false(supports);
    return SND_AGM_AR_EOK;
}

static void expose_write_plugin_log(void)
{
    char buf[384];
    int pos = 0;
    long fd;

    /* ACM first chunk is 120 chars. Keep the post-open counters first
     * so overflow cannot hide whether sanitize ran. */
    pos = expose_append_str(buf, (int)sizeof(buf), pos, "s=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_step);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " m=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_mtx);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " e=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_evfd);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " p=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_pr);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " f=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_fixctl);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " en=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_fixenum);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " tv=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_fixtlv);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " got=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_got);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " bn=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_byname);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " pcm=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_pcm);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " so=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_sess);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " plt=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_plt);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " mc=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_mc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " cn=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_cn);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " aif=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_saved_aif);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " ub=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_ubsan);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " po=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_pool);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " card=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_card);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " node=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_node);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " aif_rc=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_aif_rc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " aif_n=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_aif_n);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " grp_rc=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_grp_rc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " grp_n=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_grp_n);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " grp_stub=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_grp_stub);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " pcm_n=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_pcm_n);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " compr_n=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_compr_n);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " nodes_rc=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_nodes_rc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " int_n=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_int_n);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " play_n=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_play_n);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " reg=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_reg);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " skip=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_int_skip);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " ops=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_ops_fix);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " nsrc=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, expose_plug_nullsrc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, "\n");

    fd = expose_svc4(EXPOSE_NR_OPENAT, EXPOSE_AT_FDCWD,
        (long)SND_AGM_PLUGIN_OPEN_LOG_PATH,
        EXPOSE_O_WRONLY | EXPOSE_O_CREAT | EXPOSE_O_TRUNC, 0644);
    if (fd < 0) {
        return;
    }
    (void)expose_svc4(EXPOSE_NR_WRITE, fd, (long)buf, pos, 0);
    (void)expose_svc4(EXPOSE_NR_CLOSE, fd, 0, 0, 0);
}

static void *expose_lookup_sym(const char *name)
{
    return dlsym((void *)0, name);
}

static void expose_save_intf(const char *intf)
{
    int i;

    if (intf == 0) {
        return;
    }
    for (i = 0; i + 1 < (int)sizeof(expose_saved_intf) && intf[i] != 0; i++) {
        expose_saved_intf[i] = intf[i];
    }
    expose_saved_intf[i] = 0;
}

static void expose_fill_mixer_plugin_plt(void)
{
    void *so;
    void *ops;
    void *base;

    so = dlopen(SND_AGM_MIXER_PLUGIN_SO, EXPOSE_RTLD_NOW);
    ops = so != 0 ? dlsym(so, SND_AGM_MIXER_PLUGIN_AMP_OPS_SYM) : 0;
    if (ops == 0) {
        return;
    }
    if ((unsigned long)ops < SND_AGM_MIXER_PLUGIN_AMP_OPS_OFF) {
        return;
    }
    base = (unsigned char *)ops - SND_AGM_MIXER_PLUGIN_AMP_OPS_OFF;
    expose_plug_plt = expose_plug_plt +
        snd_agm_fill_rela_plt(base,
            (unsigned char *)base + SND_AGM_MIXER_PLUGIN_RELA_PLT,
            SND_AGM_MIXER_PLUGIN_RELA_N,
            (unsigned char *)base + SND_AGM_MIXER_PLUGIN_DYNSYM,
            SND_AGM_MIXER_PLUGIN_DYNSYM_N,
            (const char *)base + SND_AGM_MIXER_PLUGIN_DYNSTR,
            SND_AGM_MIXER_PLUGIN_DYNSTR_LEN,
            expose_lookup_sym);
}

static int expose_patch_fn_ret(void *fn)
{
    unsigned long page;
    long rc;
    unsigned char *p;

    if (!snd_agm_ubsan_fn_needs_ret(fn)) {
        return 0;
    }
    page = (unsigned long)fn & ~(EXPOSE_PAGE - 1UL);
    rc = expose_svc4(EXPOSE_NR_MPROTECT, (long)page, (long)EXPOSE_PAGE,
        EXPOSE_PROT_READ | EXPOSE_PROT_WRITE | EXPOSE_PROT_EXEC, 0);
    if (rc < 0) {
        return 0;
    }
    snd_agm_store_ret_insn(fn);
    p = (unsigned char *)fn;
    {
        unsigned long addr = (unsigned long)p & ~63UL;

        __asm__ volatile("dc cvau, %0" : : "r"(addr) : "memory");
        __asm__ volatile("dc cvau, %0" : : "r"(addr + 4) : "memory");
        __asm__ volatile("dsb ish" : : : "memory");
        __asm__ volatile("ic ivau, %0" : : "r"(addr) : "memory");
        __asm__ volatile("ic ivau, %0" : : "r"(addr + 4) : "memory");
        __asm__ volatile("dsb ish" : : : "memory");
        __asm__ volatile("isb" : : : "memory");
    }
    (void)expose_svc4(EXPOSE_NR_MPROTECT, (long)page, (long)EXPOSE_PAGE,
        EXPOSE_PROT_READ | EXPOSE_PROT_EXEC, 0);
    if (!snd_agm_ubsan_fn_is_bti_ret(fn)) {
        return 0;
    }
    return 1;
}

static int expose_patch_so_ubsan(const char *so)
{
    void *handle;
    int n;

    if (so == 0) {
        return 0;
    }
    handle = dlopen(so, EXPOSE_RTLD_NOW);
    if (handle == 0) {
        return 0;
    }
    n = 0;
    n = n + expose_patch_fn_ret(dlsym(handle, SND_AGM_UBSAN_MUL_ABORT_SYM));
    n = n + expose_patch_fn_ret(dlsym(handle, SND_AGM_UBSAN_MUL_SYM));
    return n;
}

static void expose_patch_ubsan_handlers(void)
{
    expose_plug_ubsan = expose_plug_ubsan +
        expose_patch_so_ubsan(SND_AGM_LIBAGM_SO);
    expose_plug_ubsan = expose_plug_ubsan +
        expose_patch_so_ubsan(SND_AGM_LIBAGMCLIENT_SO);
    expose_plug_ubsan = expose_plug_ubsan +
        expose_patch_so_ubsan(SND_AGM_PCM_PLUGIN_SO);
}

static int expose_lookup_aif(const char *intf)
{
    unsigned char list[4096];
    unsigned long n = 0;
    int rc;
    const char *want;

    want = intf != 0 && intf[0] != 0 ? intf : SND_AGM_DEFAULT_INTF;
    rc = agm_get_aif_info_list(0, &n);
    (void)rc;
    if (n == 0 || n > SND_AGM_AIF_LIST_MAX) {
        return -1;
    }
    if (n * (unsigned long)SND_AGM_AIF_INFO_SIZE > sizeof(list)) {
        return -1;
    }
    rc = agm_get_aif_info_list(list, &n);
    if (rc != 0) {
        return -1;
    }
    return snd_agm_find_aif_id_any(list, (int)n, want);
}

static void expose_ubsan_mul(void)
{
    expose_plug_ubsan = expose_plug_ubsan + 1;
    expose_write_plugin_log();
}

void __ubsan_handle_mul_overflow(void *data, void *lhs, void *rhs)
{
    (void)data;
    (void)lhs;
    (void)rhs;
    expose_ubsan_mul();
}

void __ubsan_handle_mul_overflow_abort(void *data, void *lhs, void *rhs)
{
    (void)data;
    (void)lhs;
    (void)rhs;
    expose_ubsan_mul();
}

void __ubsan_handle_mul_overflow_minimal_abort(void *data, void *lhs,
        void *rhs)
{
    (void)data;
    (void)lhs;
    (void)rhs;
    expose_ubsan_mul();
}

static int expose_apply_media(const struct snd_agm_media_config *mc)
{
    if (mc == 0 || mc->rate == 0) {
        return -22;
    }
    if (expose_saved_aif < 0) {
        expose_saved_aif = expose_lookup_aif(expose_saved_intf);
    }
    if (expose_saved_aif < 0) {
        return -2;
    }
    return agm_aif_set_media_config((unsigned int)expose_saved_aif,
        (void *)mc);
}

static void expose_write_step(int ch)
{
    char buf[2];
    long fd;

    expose_plug_step = ch;
    buf[0] = (char)ch;
    buf[1] = '\n';
    fd = expose_svc4(EXPOSE_NR_OPENAT, EXPOSE_AT_FDCWD,
        (long)SND_AGM_PLUGIN_STEP_PATH,
        EXPOSE_O_WRONLY | EXPOSE_O_CREAT | EXPOSE_O_TRUNC, 0644);
    if (fd < 0) {
        return;
    }
    (void)expose_svc4(EXPOSE_NR_WRITE, fd, (long)buf, 2, 0);
    (void)expose_svc4(EXPOSE_NR_CLOSE, fd, 0, 0, 0);
}

static void *expose_parser_so(void)
{
    return dlopen("libsndcardparser.so", EXPOSE_RTLD_NOW);
}

static int expose_rw_page(void *p)
{
    unsigned long page;
    long rc;

    if (!snd_agm_ptr_usable(p)) {
        return 0;
    }
    page = (unsigned long)p & ~(EXPOSE_PAGE - 1UL);
    rc = expose_svc4(EXPOSE_NR_MPROTECT, (long)page, (long)EXPOSE_PAGE,
        EXPOSE_PROT_READ | EXPOSE_PROT_WRITE, 0);
    return rc < 0 ? 0 : 1;
}

static void expose_fill_sess_pool(void)
{
    void *so;
    void *pool;
    void *base;
    void *init_fn;
    int i;

    so = dlopen(SND_AGM_LIBAGM_SO, EXPOSE_RTLD_NOW);
    pool = so != 0 ? dlsym(so, SND_AGM_SESS_POOL_SYM) : 0;
    if (pool == 0) {
        so = dlopen(SND_AGM_LIBAGMCLIENT_SO, EXPOSE_RTLD_NOW);
        pool = so != 0 ? dlsym(so, SND_AGM_SESS_POOL_SYM) : 0;
    }
    base = snd_agm_libagm_base_from_pool(pool);
    if (base != 0 && snd_agm_sess_got_needs_pool(base, pool)) {
        if (expose_rw_page((unsigned char *)base + SND_AGM_SESS_GOT_OFF)) {
            expose_plug_pool = expose_plug_pool +
                snd_agm_sess_got_install(base, pool);
        }
    }
    expose_plug_pool = expose_plug_pool +
        snd_agm_sess_clear_bad_head(pool);
    if (snd_agm_sess_head_needs_init(pool)) {
        init_fn = so != 0 ? dlsym(so, SND_AGM_SESS_INIT_SYM) : 0;
        if (init_fn == 0) {
            init_fn = snd_agm_sess_init_from_base(base);
        }
        if (init_fn != 0) {
            ((void (*)(void))init_fn)();
            expose_plug_pool = expose_plug_pool + 1;
        }
    }
    if (snd_agm_sess_head_needs_init(pool)) {
        for (i = 0; i < (int)sizeof(expose_sess_sentinel); i++) {
            expose_sess_sentinel[i] = 0;
        }
        if (snd_agm_sess_install_sentinel(pool, expose_sess_sentinel)) {
            (void)pthread_mutex_init(
                expose_sess_sentinel + SND_AGM_SESS_NODE_MUTEX_OFF, 0);
            if (snd_agm_ptr_usable(pool)) {
                (void)pthread_mutex_init(
                    (unsigned char *)pool + SND_AGM_SESS_POOL_MUTEX_OFF, 0);
            }
            expose_plug_pool = expose_plug_pool + 1;
        }
    }
}

static void expose_fill_tinyalsa_pcm_got(void)
{
    void *so;
    void *open_fn;
    void *base;
    void *hw;
    void *plug;

    so = dlopen(SND_AGM_TINYALSA_SO, EXPOSE_RTLD_NOW);
    open_fn = so != 0
        ? dlsym(so, SND_AGM_TINYALSA_PCM_OPEN_SYM)
        : 0;
    hw = so != 0 ? dlsym(so, SND_AGM_TINYALSA_HW_OPS_SYM) : 0;
    plug = so != 0 ? dlsym(so, SND_AGM_TINYALSA_PLUG_OPS_SYM) : 0;
    base = snd_agm_tinyalsa_base_from_hw(hw);
    if (base == 0) {
        base = snd_agm_tinyalsa_base(open_fn);
    }
    expose_plug_got = expose_plug_got +
        snd_agm_tinyalsa_install_pcm_ops(base, hw, plug);
}

void *mixer_open(unsigned int card)
{
    void *(*real)(unsigned int);
    void *mixer;

    expose_write_step((int)'O');
    expose_write_plugin_log();
    real = (void *(*)(unsigned int))dlsym(EXPOSE_RTLD_NEXT, "mixer_open");
    if (real == 0) {
        return 0;
    }
    mixer = real(card);
    expose_write_step((int)'R');
    expose_write_plugin_log();
    return mixer;
}

int set_agm_device_media_config(void *mixer, const char *intf, void *cfg)
{
    int (*real)(void *, const char *, void *);
    int rc;
    struct snd_agm_media_config mc;

    expose_fill_mixer_plugin_plt();
    expose_patch_ubsan_handlers();
    expose_save_intf(intf);
    expose_dummy_enum_texts[0] = expose_dummy_ctl_name;
    expose_plug_fixtlv = expose_plug_fixtlv +
        snd_agm_sanitize_plugin_controls(expose_saved_plugin,
            expose_dummy_ctl_name, expose_dummy_ctl_value,
            (void *)expose_dummy_ctl_cb, (void *)expose_dummy_ctl_cb,
            expose_dummy_enum_texts);
    if (snd_agm_media_from_pcm_cfg(cfg, &mc)) {
        expose_plug_mc = expose_apply_media(&mc);
    }
    expose_write_step((int)'D');
    expose_write_plugin_log();
    real = (int (*)(void *, const char *, void *))
        dlsym(EXPOSE_RTLD_NEXT, "set_agm_device_media_config");
    if (real == 0) {
        return -998;
    }
    rc = real(mixer, intf, cfg);
    expose_write_step((int)'d');
    expose_write_plugin_log();
    return rc;
}

void *mixer_get_ctl_by_name(void *mixer, const char *name)
{
    void *(*real)(void *, const char *);

    expose_plug_byname = expose_plug_byname + 1;
    expose_write_step((int)'G');
    expose_write_plugin_log();
    real = (void *(*)(void *, const char *))
        dlsym(EXPOSE_RTLD_NEXT, "mixer_get_ctl_by_name");
    if (real == 0) {
        return 0;
    }
    return real(mixer, name);
}

int mixer_ctl_set_array(void *ctl, const void *array, unsigned int count)
{
    struct snd_agm_media_config mc;
    int applied;

    expose_write_step((int)'A');
    applied = 0;
    if (snd_agm_media_from_array(array, count, &mc)) {
        expose_plug_mc = expose_apply_media(&mc);
        applied = 1;
    }
    expose_write_plugin_log();
    expose_write_step((int)'a');
    /* Dummy ctl put made vendor set_array a no-op (image 243).
     * Do not call it: the 0x0 is inside vendor put. */
    (void)ctl;
    return applied ? expose_plug_mc : 0;
}

int agm_mixer_get_miid(void *mixer, unsigned int device, const char *intf,
        unsigned int tag, unsigned int *miid)
{
    int (*real)(void *, unsigned int, const char *, unsigned int,
        unsigned int *);
    int rc;

    expose_write_step((int)'I');
    expose_write_plugin_log();
    real = (int (*)(void *, unsigned int, const char *, unsigned int,
        unsigned int *))dlsym(EXPOSE_RTLD_NEXT, "agm_mixer_get_miid");
    if (real == 0) {
        return -998;
    }
    rc = real(mixer, device, intf, tag, miid);
    expose_write_plugin_log();
    return rc;
}

void *pcm_open(unsigned int card, unsigned int device, unsigned int flags,
        void *config)
{
    void *(*real)(unsigned int, unsigned int, unsigned int, void *);

    expose_fill_tinyalsa_pcm_got();
    expose_fill_mixer_plugin_plt();
    expose_patch_ubsan_handlers();
    if (expose_saved_aif < 0) {
        expose_saved_aif = expose_lookup_aif(expose_saved_intf);
    }
    if (expose_saved_aif >= 0) {
        expose_plug_cn = agm_session_aif_connect(device,
            (unsigned int)expose_saved_aif, 1);
    }
    expose_plug_pcm = expose_plug_pcm + 1;
    expose_write_step((int)'C');
    expose_write_plugin_log();
    real = (void *(*)(unsigned int, unsigned int, unsigned int, void *))
        dlsym(EXPOSE_RTLD_NEXT, SND_AGM_TINYALSA_PCM_OPEN_SYM);
    if (real == 0) {
        return 0;
    }
    return real(card, device, flags, config);
}

void *snd_card_def_get_node(void *card_node, int id, int type)
{
    void *parser;
    void *(*real)(void *, int, int);

    parser = expose_parser_so();
    real = parser != 0
        ? (void *(*)(void *, int, int))
            dlsym(parser, "snd_card_def_get_node")
        : 0;
    if (real == 0) {
        return 0;
    }
    return real(card_node, id, type);
}

int agm_session_open(unsigned int session_id, unsigned int mode,
        void **handle)
{
    int (*real)(unsigned int, unsigned int, void **);
    int rc;
    void *so;
    void *pool;

    expose_write_step((int)'S');
    expose_fill_sess_pool();
    so = dlopen(SND_AGM_LIBAGM_SO, EXPOSE_RTLD_NOW);
    pool = so != 0 ? dlsym(so, SND_AGM_SESS_POOL_SYM) : 0;
    if (pool == 0) {
        so = dlopen(SND_AGM_LIBAGMCLIENT_SO, EXPOSE_RTLD_NOW);
        pool = so != 0 ? dlsym(so, SND_AGM_SESS_POOL_SYM) : 0;
    }
    if (snd_agm_sess_should_refuse_open(pool)) {
        expose_plug_sess = -12;
        expose_write_plugin_log();
        return -12;
    }
    real = (int (*)(unsigned int, unsigned int, void **))
        dlsym(EXPOSE_RTLD_NEXT, "agm_session_open");
    if (real == 0) {
        expose_plug_sess = -998;
        expose_write_plugin_log();
        return -998;
    }
    rc = real(session_id, mode, handle);
    expose_plug_sess = rc;
    expose_write_plugin_log();
    return rc;
}

void *snd_card_def_get_card(unsigned int card)
{
    void *parser;
    void *(*real)(unsigned int);
    void *node;

    /* tinyalsa dlsyms this from an explicit dlopen handle, which
     * bypasses LD_PRELOAD. The plugin binds via GOT to us. RTLD_NEXT
     * returned NULL here (image 229 node=0). Use the same handle
     * tinyalsa uses. */
    parser = expose_parser_so();
    real = parser != 0
        ? (void *(*)(unsigned int))dlsym(parser, "snd_card_def_get_card")
        : 0;
    node = real != 0 ? real(card) : 0;
    expose_plug_card = (int)card;
    expose_plug_node = node != 0 ? 1 : 0;
    expose_write_plugin_log();
    return node;
}

int snd_card_def_get_num_node(void *card_node, int type)
{
    void *parser;
    int (*real)(void *, int);
    int n;

    parser = expose_parser_so();
    real = parser != 0
        ? (int (*)(void *, int))dlsym(parser, "snd_card_def_get_num_node")
        : 0;
    n = real != 0 ? real(card_node, type) : 0;
    if (type == 0) {
        expose_plug_pcm_n = n;
    } else if (type == 2) {
        expose_plug_compr_n = n;
    }
    expose_write_plugin_log();
    return n;
}

int snd_card_def_get_nodes_for_type(void *card_node, int type, void **nodes,
        int count)
{
    void *parser;
    int (*real)(void *, int, void **, int);
    int rc;

    parser = expose_parser_so();
    real = parser != 0
        ? (int (*)(void *, int, void **, int))
            dlsym(parser, "snd_card_def_get_nodes_for_type")
        : 0;
    rc = real != 0 ? real(card_node, type, nodes, count) : -22;
    expose_plug_nodes_rc = rc;
    expose_write_plugin_log();
    return rc;
}

int snd_card_def_get_int(void *node, const char *prop, int *val)
{
    void *parser;
    int (*real)(void *, const char *, int *);
    int rc;

    if (!snd_agm_parser_node_usable(node)) {
        expose_plug_int_skip = expose_plug_int_skip + 1;
        if (val != 0) {
            *val = 0;
        }
        expose_write_plugin_log();
        return -22;
    }
    parser = expose_parser_so();
    real = parser != 0
        ? (int (*)(void *, const char *, int *))
            dlsym(parser, "snd_card_def_get_int")
        : 0;
    if (real == 0) {
        expose_plug_int_skip = expose_plug_int_skip + 1;
        if (val != 0) {
            *val = 0;
        }
        expose_write_plugin_log();
        return -22;
    }
    rc = real(node, prop, val);
    expose_plug_int_n = expose_plug_int_n + 1;
    if (rc == 0 && val != 0 && *val == 1 && prop != 0 &&
            prop[0] == 'p' && prop[1] == 'l') {
        expose_plug_play_n = expose_plug_play_n + 1;
    }
    expose_write_plugin_log();
    return rc;
}

int snd_card_def_get_str(void *node, const char *prop, char **val)
{
    void *parser;
    int (*real)(void *, const char *, char **);

    if (!snd_agm_parser_node_usable(node)) {
        expose_plug_int_skip = expose_plug_int_skip + 1;
        if (val != 0) {
            *val = 0;
        }
        expose_write_plugin_log();
        return -22;
    }
    parser = expose_parser_so();
    real = parser != 0
        ? (int (*)(void *, const char *, char **))
            dlsym(parser, "snd_card_def_get_str")
        : 0;
    if (real == 0) {
        if (val != 0) {
            *val = 0;
        }
        return -22;
    }
    return real(node, prop, val);
}

int agm_session_register_cb(unsigned int session_id, void *cb,
        unsigned int evt_type, void *client_data)
{
    int (*real)(unsigned int, void *, unsigned int, void *);
    void *plugin_so;
    void *ops;

    (void)cb;
    (void)evt_type;
    expose_saved_plugin = client_data;
    expose_plug_reg = expose_plug_reg + 1;
    expose_fill_mixer_plugin_plt();
    if (snd_agm_plugin_ops_missing(client_data)) {
        plugin_so = dlopen(SND_AGM_PLUGIN_OPS_SO, EXPOSE_RTLD_NOW);
        ops = plugin_so != 0
            ? dlsym(plugin_so, SND_AGM_PLUGIN_OPS_SYM)
            : 0;
        snd_agm_plugin_ops_install(client_data, ops);
        if (ops != 0) {
            expose_plug_ops_fix = expose_plug_ops_fix + 1;
        }
    }
    expose_write_plugin_log();
    if (snd_agm_session_register_cb_should_stub()) {
        return 0;
    }
    real = (int (*)(unsigned int, void *, unsigned int, void *))
        dlsym(EXPOSE_RTLD_NEXT, "agm_session_register_cb");
    if (real == 0) {
        return 0;
    }
    return real(session_id, cb, evt_type, client_data);
}

char *strncpy(char *dst, const char *src, unsigned long n)
{
    char *(*real)(char *, const char *, unsigned long);

    if (src == 0) {
        expose_plug_nullsrc = expose_plug_nullsrc + 1;
        expose_write_plugin_log();
        src = snd_agm_nonnull_str(0);
    }
    real = (char *(*)(char *, const char *, unsigned long))
        dlsym(EXPOSE_RTLD_NEXT, "strncpy");
    if (real == 0) {
        return dst;
    }
    return real(dst, src, n);
}

char *__strncpy_chk2(char *dst, const char *src, unsigned long n,
        unsigned long dest_len, unsigned long src_len)
{
    char *(*real)(char *, const char *, unsigned long, unsigned long,
        unsigned long);

    if (src == 0) {
        expose_plug_nullsrc = expose_plug_nullsrc + 1;
        expose_write_plugin_log();
        src = snd_agm_nonnull_str(0);
        src_len = 0;
    }
    real = (char *(*)(char *, const char *, unsigned long, unsigned long,
        unsigned long))dlsym(EXPOSE_RTLD_NEXT, "__strncpy_chk2");
    if (real == 0) {
        return strncpy(dst, src, n);
    }
    return real(dst, src, n, dest_len, src_len);
}

int pthread_mutex_init(void *mutex, const void *attr)
{
    int (*real)(void *, const void *);
    unsigned char *bytes;
    int i;

    expose_plug_mtx = expose_plug_mtx + 1;
    expose_write_step((int)'M');
    expose_write_plugin_log();
    real = (int (*)(void *, const void *))
        dlsym(EXPOSE_RTLD_NEXT, "pthread_mutex_init");
    if (real != 0) {
        return real(mutex, attr);
    }
    if (mutex != 0) {
        bytes = (unsigned char *)mutex;
        for (i = 0; i < 40; i++) {
            bytes[i] = 0;
        }
    }
    return 0;
}

int eventfd(unsigned int initval, int flags)
{
    int (*real)(unsigned int, int);
    long fd;

    expose_plug_evfd = expose_plug_evfd + 1;
    expose_write_step((int)'E');
    if (expose_dummy_ctl_name[0] == 0) {
        expose_dummy_ctl_name[0] = 'e';
        expose_dummy_ctl_name[1] = 'x';
        expose_dummy_ctl_name[2] = 0;
    }
    expose_dummy_enum_texts[0] = expose_dummy_ctl_name;
    expose_plug_fixctl = expose_plug_fixctl +
        snd_agm_sanitize_plugin_controls(expose_saved_plugin,
            expose_dummy_ctl_name, expose_dummy_ctl_value,
            (void *)expose_dummy_ctl_cb, (void *)expose_dummy_ctl_cb,
            expose_dummy_enum_texts);
    expose_write_plugin_log();
    real = (int (*)(unsigned int, int))dlsym(EXPOSE_RTLD_NEXT, "eventfd");
    if (real != 0) {
        return real(initval, flags);
    }
    fd = expose_svc4(SND_AGM_EVENTFD2_NR, (long)initval, (long)flags, 0, 0);
    if (fd < 0) {
        return -1;
    }
    return (int)fd;
}

int printf(const char *fmt, ...)
{
    int (*realv)(const char *, va_list);
    va_list ap;
    int n;

    expose_plug_pr = expose_plug_pr + 1;
    if (snd_agm_is_card_printf(fmt)) {
        expose_dummy_enum_texts[0] = expose_dummy_ctl_name;
        expose_plug_fixenum = expose_plug_fixenum +
            snd_agm_sanitize_plugin_controls(expose_saved_plugin,
                expose_dummy_ctl_name, expose_dummy_ctl_value,
                (void *)expose_dummy_ctl_cb, (void *)expose_dummy_ctl_cb,
                expose_dummy_enum_texts);
        expose_write_step((int)'P');
        expose_write_plugin_log();
    }
    realv = (int (*)(const char *, va_list))dlsym(EXPOSE_RTLD_NEXT, "vprintf");
    if (realv == 0) {
        return 0;
    }
    va_start(ap, fmt);
    n = realv(fmt, ap);
    va_end(ap);
    return n;
}

int agm_get_aif_info_list(void *aif_list, unsigned long *num_aif_info)
{
    int (*real)(void *, unsigned long *);
    int rc;

    real = (int (*)(void *, unsigned long *))
        dlsym(EXPOSE_RTLD_NEXT, "agm_get_aif_info_list");
    if (real == 0) {
        expose_plug_aif_rc = -998;
        if (num_aif_info != 0) {
            *num_aif_info = 0;
        }
        expose_write_plugin_log();
        return -998;
    }
    rc = real(aif_list, num_aif_info);
    expose_plug_aif_rc = rc;
    expose_plug_aif_n = num_aif_info != 0 ? (int)(*num_aif_info) : -1;
    expose_write_plugin_log();
    return rc;
}

int agm_get_group_aif_info_list(void *aif_list, unsigned long *num_aif_info)
{
    int (*real)(void *, unsigned long *);
    int rc;

    real = (int (*)(void *, unsigned long *))
        dlsym(EXPOSE_RTLD_NEXT, "agm_get_group_aif_info_list");
    if (real == 0) {
        expose_plug_grp_rc = -998;
        expose_plug_grp_stub = 1;
        if (num_aif_info != 0) {
            *num_aif_info = 0;
        }
        expose_write_plugin_log();
        return 0;
    }
    rc = real(aif_list, num_aif_info);
    expose_plug_grp_rc = rc;
    expose_plug_grp_n = num_aif_info != 0 ? (int)(*num_aif_info) : -1;
    if (snd_agm_group_aif_should_empty(rc)) {
        expose_plug_grp_stub = 1;
        if (num_aif_info != 0) {
            *num_aif_info = 0;
        }
        expose_write_plugin_log();
        return 0;
    }
    expose_write_plugin_log();
    return rc;
}

int gsl_init(void *init_data)
{
    int (*real)(void *);
    int rc;

    real = (int (*)(void *))dlsym(EXPOSE_RTLD_NEXT, "gsl_init");
    if (real == 0) {
        expose_gsl_rc = -998;
        return -998;
    }
    rc = real(init_data);
    expose_gsl_rc = rc;
    return rc;
}

static void expose_write_init_log(int dev_rc, int gpr_rc, int gpr_waits,
        int serv_init_rc, int serv_real_rc, int serv_n, int stub,
        int serv_fill_rc, int serv_reg, int errd_rc, int shm_rc,
        int sha_rc, int smem_real, int acdb_rc, int gsl_rc, int init_rc,
        int aif_rc, unsigned long aif_n, int waits)
{
    char buf[320];
    int pos = 0;
    long fd;

    pos = expose_append_str(buf, (int)sizeof(buf), pos, "dev=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, dev_rc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " gpr=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, gpr_rc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " gpr_w=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, gpr_waits);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " serv_i=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, serv_init_rc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " serv_r=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, serv_real_rc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " serv_n=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, serv_n);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " stub=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, stub);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " serv_f=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, serv_fill_rc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " reg=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, serv_reg);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " errd=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, errd_rc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " shm=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, shm_rc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " sha=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, sha_rc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " smem=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, smem_real);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " acdb=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, acdb_rc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " gsl=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, gsl_rc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " agm_init=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, init_rc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " aif_rc=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, aif_rc);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " aif_n=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, (long)aif_n);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, " waits=");
    pos = expose_append_int(buf, (int)sizeof(buf), pos, waits);
    pos = expose_append_str(buf, (int)sizeof(buf), pos, "\n");

    fd = expose_svc4(EXPOSE_NR_OPENAT, EXPOSE_AT_FDCWD,
        (long)EXPOSE_AGM_INIT_LOG_PATH,
        EXPOSE_O_WRONLY | EXPOSE_O_CREAT | EXPOSE_O_TRUNC, 0644);
    if (fd < 0) {
        return;
    }
    (void)expose_svc4(EXPOSE_NR_WRITE, fd, (long)buf, pos, 0);
    (void)expose_svc4(EXPOSE_NR_CLOSE, fd, 0, 0, 0);
}
#endif

void expose_agm_init_ctor(void) __attribute__((constructor));

void expose_agm_init_ctor(void)
{
    int dev_rc = -1;
    int gpr_rc = -1;
    int gpr_waits = 0;
    int init_rc;
    unsigned long aif_n = 0;
    int aif_rc = -1;
    int waits = 0;
    int i;

#if defined(__linux__) && defined(__aarch64__)
    expose_fill_tinyalsa_pcm_got();
    expose_fill_mixer_plugin_plt();
    expose_patch_ubsan_handlers();
    expose_write_plugin_log();
    dev_rc = device_init();
    for (i = 0; i < EXPOSE_AIF_WAIT_TRIES; i++) {
        gpr_rc = gpr_init();
        gpr_waits = i;
        if (gpr_rc == 0) {
            break;
        }
        if (i + 1 < EXPOSE_AIF_WAIT_TRIES) {
            expose_sleep_100ms();
        }
    }
#endif
    init_rc = agm_init();
#if defined(__linux__) && defined(__aarch64__)
    for (i = 0; i < EXPOSE_AIF_WAIT_TRIES; i++) {
        aif_n = 0;
        aif_rc = agm_get_aif_info_list(0, &aif_n);
        waits = i;
        if (aif_rc == 0 && aif_n > 0) {
            break;
        }
        if (i + 1 < EXPOSE_AIF_WAIT_TRIES) {
            expose_sleep_100ms();
        }
    }
    expose_write_init_log(dev_rc, gpr_rc, gpr_waits, expose_serv_init_rc,
        expose_serv_real_rc, expose_serv_n, expose_serv_stub,
        expose_serv_fill_rc, expose_serv_reg, expose_errd_rc, expose_shm_rc,
        expose_sha_rc, expose_smem_real, expose_acdb_rc, expose_gsl_rc,
        init_rc, aif_rc, aif_n, waits);
#else
    (void)device_init();
    gpr_rc = gpr_init();
    (void)dlsym((void *)0, "acdb_init");
    (void)dlsym((void *)0, "ar_osal_servreg_init");
    (void)dlsym((void *)0, "ar_osal_servreg_get_domainlist");
    (void)dlsym((void *)0, "ar_osal_servreg_register");
    (void)dlsym((void *)0, "ar_err_det_init_ctxt");
    (void)dlsym((void *)0, "ar_shmem_init");
    (void)dlsym((void *)0, "ar_shmem_alloc");
    (void)dlsym((void *)0, "__gpr_cmd_is_shared_mem_supported");
    (void)dlsym((void *)0, "gsl_init");
    (void)dlopen((const char *)0, 0);
    (void)dlsym((void *)0, "snd_card_def_get_card");
    (void)dlsym((void *)0, "snd_card_def_get_num_node");
    (void)dlsym((void *)0, "snd_card_def_get_nodes_for_type");
    (void)dlsym((void *)0, "snd_card_def_get_int");
    (void)dlsym((void *)0, "snd_card_def_get_str");
    (void)dlsym((void *)0, "agm_session_register_cb");
    (void)dlsym((void *)0, "agm_get_group_aif_info_list");
    (void)snd_agm_parser_node_usable(0);
    (void)snd_agm_session_register_cb_should_stub();
    (void)snd_agm_plugin_ops_missing(0);
    snd_agm_plugin_ops_install(0, 0);
    (void)snd_agm_nonnull_str(0);
    (void)dlsym((void *)0, "strncpy");
    (void)dlsym((void *)0, "__strncpy_chk2");
    (void)dlsym((void *)0, "eventfd");
    (void)dlsym((void *)0, "pthread_mutex_init");
    (void)dlsym((void *)0, "printf");
    (void)dlsym((void *)0, "vprintf");
    (void)snd_agm_is_card_printf("%s: card = %d\n");
    (void)SND_AGM_EVENTFD2_NR;
    (void)SND_AGM_EFD_SEMAPHORE;
    (void)snd_agm_sanitize_plugin_controls(0, "x", (void *)1, 0, 0, 0);
    (void)snd_agm_sanitize_enum_texts(0, "x", 0);
    (void)snd_agm_ptr_usable(0);
    (void)snd_agm_load_ptr(0, 0);
    (void)snd_agm_load_u32(0, 0);
    snd_agm_store_ptr(0, 0, 0);
    snd_agm_store_u32(0, 0, 0);
    (void)snd_agm_tinyalsa_base(0);
    (void)snd_agm_tinyalsa_got_needs_ops(0, 0);
    (void)snd_agm_tinyalsa_install_pcm_ops(0, 0, 0);
    (void)snd_agm_tinyalsa_base_from_hw(0);
    (void)snd_agm_sanitize_bytes_tlv(0, 0, 0);
    (void)snd_agm_aif_name_eq(0, 0);
    (void)snd_agm_find_aif_id(0, 0, 0, 0);
    (void)snd_agm_find_aif_id_any(0, 0, 0);
    (void)snd_agm_media_from_pcm_cfg(0, 0);
    (void)snd_agm_media_from_array(0, 0, 0);
    (void)snd_agm_fill_one_plt(0, 0, 0, 0, 0, 0, 0);
    (void)snd_agm_fill_rela_plt(0, 0, 0, 0, 0, 0, 0, 0);
    (void)SND_AGM_DEFAULT_INTF;
    (void)SND_AGM_MIXER_PLUGIN_AMP_OPS_OFF;
    (void)SND_AGM_MIXER_PLUGIN_RELA_N;
    (void)dlsym((void *)0, "mixer_get_ctl_by_name");
    (void)dlsym((void *)0, "mixer_ctl_set_array");
    (void)dlsym((void *)0, "agm_aif_set_media_config");
    (void)dlsym((void *)0, "agm_session_aif_connect");
    (void)dlsym((void *)0, "__ubsan_handle_mul_overflow");
    (void)dlsym((void *)0, "__ubsan_handle_mul_overflow_abort");
    (void)dlsym((void *)0, "__ubsan_handle_mul_overflow_minimal_abort");
    (void)snd_agm_insn_is_ret(SND_AGM_AARCH64_RET);
    (void)snd_agm_load_insn(0);
    snd_agm_store_ret_insn(0);
    (void)snd_agm_ubsan_fn_is_bti_ret(0);
    (void)snd_agm_ubsan_fn_needs_ret(0);
    (void)snd_agm_ptr_first_page(0);
    (void)snd_agm_libagm_base_from_pool(0);
    (void)snd_agm_sess_got_needs_pool(0, 0);
    (void)snd_agm_sess_got_install(0, 0);
    (void)snd_agm_sess_sentinel_usable(0);
    (void)snd_agm_sess_head(0);
    (void)snd_agm_sess_head_needs_init(0);
    (void)snd_agm_sess_clear_bad_head(0);
    (void)snd_agm_sess_install_sentinel(0, 0);
    (void)snd_agm_sess_should_refuse_open(0);
    (void)snd_agm_sess_init_from_base(0);
    (void)SND_AGM_SESS_POOL_SYM;
    (void)SND_AGM_SESS_INIT_SYM;
    (void)SND_AGM_SESS_POOL_OFF;
    (void)SND_AGM_SESS_GOT_OFF;
    (void)SND_AGM_SESS_SENTINEL_SIZE;
    (void)SND_AGM_SESS_INIT_OFF;
    (void)SND_AGM_SESS_NEXT_OFF;
    (void)SND_AGM_SESS_PREV_OFF;
    (void)SND_AGM_SESS_NODE_MUTEX_OFF;
    (void)SND_AGM_SESS_POOL_MUTEX_OFF;
    (void)SND_AGM_AARCH64_BTI_C;
    (void)SND_AGM_PCM_PLUGIN_SO;
    (void)SND_AGM_LIBAGM_SO;
    (void)SND_AGM_AARCH64_PACIASP;
    (void)dlsym((void *)0, SND_AGM_TINYALSA_PCM_OPEN_SYM);
    (void)dlsym((void *)0, "mixer_open");
    (void)dlsym((void *)0, "set_agm_device_media_config");
    (void)dlsym((void *)0, "agm_mixer_get_miid");
    (void)dlsym((void *)0, "snd_card_def_get_node");
    (void)dlsym((void *)0, "agm_session_open");
    (void)SND_AGM_TINYALSA_PCM_OPEN_OFF;
    (void)SND_AGM_TINYALSA_PACIASP;
    (void)snd_agm_servreg_need_stub(SND_AGM_AR_ENOMEMORY, 1);
    (void)snd_agm_servreg_fill_audio_pd(0);
    (void)snd_agm_force_shmem_unsupported();
    (void)snd_agm_group_aif_should_empty(-22);
    snd_agm_set_bool_false(0);
    aif_n = 0;
    aif_rc = agm_get_aif_info_list(0, &aif_n);
    (void)dev_rc;
    (void)gpr_rc;
    (void)gpr_waits;
    (void)init_rc;
    (void)aif_rc;
    (void)aif_n;
    (void)waits;
    (void)i;
#endif
}
