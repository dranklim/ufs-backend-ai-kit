#ifndef TC_CONTRACT_H
#define TC_CONTRACT_H

#include <stdint.h>

/* Test case tags for CLI / Python regression filtering */
#define TC_TAG_SMOKE            (1u << 0)
#define TC_TAG_BOUNDARY         (1u << 1)
#define TC_TAG_ERRATA           (1u << 2)
#define TC_TAG_MULTI_DIE_STRESS (1u << 3)

/* Non-blocking step() return values */
typedef enum {
    TC_ST_RUNNING = 0,
    TC_ST_PASS    = 1,
    TC_ST_FAIL    = 2,
    TC_ST_TIMEOUT = 3
} tc_status_t;

/* Parameterized matrix entry (customize fields to match your test wrapper layer) */
typedef struct {
    const char *case_name;
    uint8_t     ch;
    uint8_t     ce;
    uint8_t     lun;
    uint8_t     plane;
    uint32_t    mode_flags;   /* e.g. SLC / TLC / multi-plane / suspend */
    uint32_t    loop_cnt;
    uint32_t    seed;
    uint32_t    timeout_ms;
} tc_param_t;

/* Self-registered bare-metal test case descriptor */
typedef struct {
    const char *name;
    uint32_t    tags;
    uint32_t    default_timeout_ms;
    int       (*setup)(const tc_param_t *p);   /* 0 = ok, <0 = setup failed */
    int       (*step)(const tc_param_t *p);    /* returns tc_status_t (non-blocking) */
    void      (*teardown)(void);               /* ALWAYS called after PASS/FAIL/TIMEOUT */
} fpga_tc_t;

/* Map this to your board UART printf */
#ifndef tc_log_printf
extern int uart_printf(const char *fmt, ...);
#define tc_log_printf uart_printf
#endif

/* 4-line machine-parseable log protocol for Python regression + AI root-cause analysis */
#define TC_LOG_START(id, ch, ce, lun, plane, seed) \
    tc_log_printf("[TC_START] id=%s params=ch=%u,ce=%u,lun=%u,plane=%u seed=0x%08X\n", \
                  (id), (unsigned)(ch), (unsigned)(ce), (unsigned)(lun), \
                  (unsigned)(plane), (unsigned)(seed))

#define TC_LOG_FAIL(id, stage, err, exp, act, ch, ce, lun, plane) \
    tc_log_printf("[TC_FAIL] id=%s stage=%s line=%d err=%d exp=0x%08X act=0x%08X ch=%u ce=%u lun=%u plane=%u\n", \
                  (id), (stage), __LINE__, (int)(err), (unsigned)(exp), (unsigned)(act), \
                  (unsigned)(ch), (unsigned)(ce), (unsigned)(lun), (unsigned)(plane))

#define TC_LOG_DUMP(regs_str, trace_str) \
    tc_log_printf("[TC_DUMP] regs=%s trace=%s\n", (regs_str), (trace_str))

#define TC_LOG_RESULT(id, status_str, time_us) \
    tc_log_printf("[TC_RESULT] id=%s status=%s time_us=%u\n", \
                  (id), (status_str), (unsigned)(time_us))

/* Optional GCC linker-section auto-registration (adapt section name to your .ld file) */
#if defined(__GNUC__)
#define TC_REGISTER(sym_name, tc_def) \
    __attribute__((used, section(".tc_registry"))) \
    const fpga_tc_t *const _tc_reg_##sym_name = &(tc_def)
#else
#define TC_REGISTER(sym_name, tc_def)
#endif

#endif /* TC_CONTRACT_H */
