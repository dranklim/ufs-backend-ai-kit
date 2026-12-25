#ifndef TC_CONTRACT_H
#define TC_CONTRACT_H

#include <stdint.h>
#include <inttypes.h>

/* Test case tags for UART CLI / Python regression filtering */
#define TC_TAG_SMOKE            (1u << 0)
#define TC_TAG_BOUNDARY         (1u << 1)
#define TC_TAG_ERRATA           (1u << 2)
#define TC_TAG_MULTI_DIE_STRESS (1u << 3)

/* Non-blocking step() return values */
typedef enum {
    TC_ST_RUNNING = 0,
    TC_ST_PASS    = 1,
    TC_ST_FAIL    = 2,
    TC_ST_TIMEOUT = 3,
    TC_ST_SKIP    = 4
} tc_status_t;

/*
 * Parameterized matrix entry (customize fields to match your test wrapper layer).
 * Note: 'lun' denotes the target LUN / Die index within (ch, ce).
 */
typedef struct {
    const char *case_name;     /* Must NOT contain whitespace (used as log id=) */
    uint8_t     ch;
    uint8_t     ce;
    uint8_t     lun;
    uint8_t     plane;
    uint32_t    mode_flags;    /* e.g. SLC / TLC / multi-plane / suspend */
    uint32_t    loop_cnt;      /* Number of iterations for this matrix row (>=1) */
    uint32_t    seed;
    uint32_t    timeout_ms;    /* Per-operation or per-row timeout in ms */
} tc_param_t;

/* Self-registered bare-metal test case descriptor */
typedef struct {
    const char   *name;                /* Suite/case identifier (no spaces) */
    uint32_t      tags;
    uint32_t      default_timeout_ms;  /* Outer watchdog fallback in ms */
    int         (*setup)(const tc_param_t *p); /* 0 = ok, >0 = skip, <0 = fail */
    tc_status_t (*step)(const tc_param_t *p);  /* Strictly non-blocking */
    int         (*teardown)(void);             /* ALWAYS called; <0 = HW reset wedged */
} fpga_tc_t;

/* Map this to your board UART printf */
#ifndef tc_log_printf
#if defined(__GNUC__)
extern int uart_printf(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
#else
extern int uart_printf(const char *fmt, ...);
#endif
#define tc_log_printf uart_printf
#endif

/*
 * Structured UART log protocol (keep each line < 192 chars to avoid truncation
 * in 256-byte bare-metal UART printf buffers; never embed '\n' in dump strings).
 * Every started sub-case MUST emit exactly one [TC_RESULT] on PASS/FAIL/TIMEOUT/SKIP.
 */
#define TC_LOG_START(id, ch, ce, lun, plane, seed) \
    tc_log_printf("[TC_START] id=%s params=ch=%u,ce=%u,lun=%u,plane=%u seed=0x%08" PRIX32 "\n", \
                  (id), (unsigned)(ch), (unsigned)(ce), (unsigned)(lun), \
                  (unsigned)(plane), (uint32_t)(seed))

#define TC_LOG_FAIL(id, stage, err, exp, act, ch, ce, lun, plane) \
    tc_log_printf("[TC_FAIL] id=%s stage=%s line=%d err=%d exp=0x%08" PRIX32 " act=0x%08" PRIX32 " ch=%u ce=%u lun=%u plane=%u\n", \
                  (id), (stage), __LINE__, (int)(err), (uint32_t)(exp), (uint32_t)(act), \
                  (unsigned)(ch), (unsigned)(ce), (unsigned)(lun), (unsigned)(plane))

/* Split regs and trace into short tagged lines keyed by id= (safe for small UART buffers & multi-Die interleaving) */
#define TC_LOG_DUMP_REGS(id, regs_str) \
    tc_log_printf("[TC_DUMP] id=%s kind=regs data=%s\n", (id), (regs_str))

#define TC_LOG_DUMP_TRACE(id, trace_str) \
    tc_log_printf("[TC_DUMP] id=%s kind=trace data=%s\n", (id), (trace_str))

#define TC_LOG_RESULT(id, status_str, time_us) \
    tc_log_printf("[TC_RESULT] id=%s status=%s time_us=%" PRIu32 "\n", \
                  (id), (status_str), (uint32_t)(time_us))

/*
 * Linker-section auto-registration:
 * - Section name "tc_registry" has NO leading dot so GNU ld synthesizes
 *   __start_tc_registry / __stop_tc_registry automatically; STILL add
 *   KEEP(*(SORT_BY_NAME(tc_registry))) in your .ld script if using --gc-sections
 *   (see tc_linker_snippet.ld).
 * - Define TC_MANUAL_REGISTRY if your toolchain registers cases via an explicit table.
 */
#if defined(TC_MANUAL_REGISTRY)
#define TC_REGISTER(sym_name, tc_def)
#elif defined(__GNUC__)
#define TC_REGISTER(sym_name, tc_def) \
    static const fpga_tc_t *const _tc_reg_##sym_name \
    __attribute__((used, section("tc_registry"), aligned(sizeof(void *)))) = &(tc_def)
#else
#error "Unsupported compiler for section auto-registration: define TC_REGISTER for your toolchain or define TC_MANUAL_REGISTRY."
#endif

#endif /* TC_CONTRACT_H */
