/*
 * Golden example #1: Data-driven parameter matrix test case (single/multi-plane).
 *
 * Rules demonstrated for AI code generation:
 * 1. Calls ONLY the module-test HAL wrapper layer (mt_hal_*), NOT raw HAL directly.
 * 2. Strictly non-blocking step() — handles transient BUSY without while(!done) loops.
 * 3. Prepares pattern per matrix row & loop iteration; zero large stack buffers.
 * 4. Overflow-safe 64-bit timeout check; emits [TC_RESULT] on EVERY exit path.
 * 5. Mandatory hardware cleanup in teardown() returning reset health status.
 */

#include "tc_contract.h"

/* Placeholder wrapper return codes & APIs (replace with #include "mt_hal.h") */
#define MT_HAL_OK    0
#define MT_HAL_DONE  1
#define MT_HAL_BUSY  2

extern int      mt_hal_prepare_pattern(uint32_t seed, uint32_t flags);
extern int      mt_hal_submit_op(uint8_t ch, uint8_t ce, uint8_t lun, uint8_t plane, uint32_t flags);
extern int      mt_hal_poll_op(int *out_err, uint32_t *out_exp, uint32_t *out_act); /* 0=busy, 1=done, <0=err */
extern int      mt_hal_verify_data(uint32_t seed, uint32_t *out_exp, uint32_t *out_act);
extern void     mt_hal_dump_state(char *regs_buf, uint32_t regs_len, char *trace_buf, uint32_t trace_len);
extern int      mt_hal_safe_reset(void); /* 0=clean, <0=controller wedged */
extern uint32_t mt_hal_now_us(void);     /* 32-bit free-running us timer */

static const tc_param_t g_example_matrix[] = {
    { "ex_single_plane", 0, 0, 0, 0, 0x0u, 2, 0x12345678u, 50  },
    { "ex_multi_plane",  0, 0, 1, 3, 0x1u, 1, 0xA5A55A5Au, 100 },
};

#define MATRIX_COUNT ((uint32_t)(sizeof(g_example_matrix) / sizeof(g_example_matrix[0])))

typedef enum {
    ROW_PH_PREPARE = 0,
    ROW_PH_SUBMIT  = 1,
    ROW_PH_POLL    = 2
} row_phase_t;

/* Static dump buffers prevent bare-metal stack bloat (keep off stack!) */
static char s_regs_buf[96];
static char s_trace_buf[96];

static struct {
    uint32_t    idx;
    uint32_t    loop_iter;
    uint32_t    row_start_us;
    row_phase_t phase;
} g_ctx;

static void emit_failure_and_result(const tc_param_t *cfg, const char *stage,
                                    int err, uint32_t exp, uint32_t act,
                                    const char *result_status, uint32_t elapsed_us)
{
    s_regs_buf[0]  = '\0';
    s_trace_buf[0] = '\0';
    mt_hal_dump_state(s_regs_buf, sizeof(s_regs_buf), s_trace_buf, sizeof(s_trace_buf));
    s_regs_buf[sizeof(s_regs_buf) - 1]   = '\0';
    s_trace_buf[sizeof(s_trace_buf) - 1] = '\0';

    TC_LOG_FAIL(cfg->case_name, stage, err, exp, act, cfg->ch, cfg->ce, cfg->lun, cfg->plane);
    TC_LOG_DUMP_REGS(cfg->case_name, s_regs_buf);
    TC_LOG_DUMP_TRACE(cfg->case_name, s_trace_buf);
    TC_LOG_RESULT(cfg->case_name, result_status, elapsed_us);
}

static int tc_example_setup(const tc_param_t *p)
{
    (void)p;
    g_ctx.idx          = 0;
    g_ctx.loop_iter    = 0;
    g_ctx.phase        = ROW_PH_PREPARE;
    g_ctx.row_start_us = mt_hal_now_us();
    return 0;
}

static tc_status_t tc_example_step(const tc_param_t *p)
{
    (void)p;
    const tc_param_t *cfg = &g_example_matrix[g_ctx.idx];
    uint32_t elapsed_us = mt_hal_now_us() - g_ctx.row_start_us;
    uint32_t iter_seed  = cfg->seed ^ g_ctx.loop_iter;
    int err = 0;
    uint32_t exp = 0, act = 0;

    /* 64-bit multiplication prevents overflow when timeout_ms >= 4294968 */
    if ((uint64_t)elapsed_us > ((uint64_t)cfg->timeout_ms * 1000ULL)) {
        emit_failure_and_result(cfg, (g_ctx.phase == ROW_PH_SUBMIT) ? "submit" : "run",
                                -1, 0, 0, "TIMEOUT", elapsed_us);
        return TC_ST_TIMEOUT;
    }

    if (g_ctx.phase == ROW_PH_PREPARE) {
        if (g_ctx.loop_iter == 0) {
            TC_LOG_START(cfg->case_name, cfg->ch, cfg->ce, cfg->lun, cfg->plane, cfg->seed);
        }
        int rc = mt_hal_prepare_pattern(iter_seed, cfg->mode_flags);
        if (rc != MT_HAL_OK) {
            emit_failure_and_result(cfg, "setup", rc, 0, 0, "FAIL", elapsed_us);
            return TC_ST_FAIL;
        }
        g_ctx.phase = ROW_PH_SUBMIT;
    }

    if (g_ctx.phase == ROW_PH_SUBMIT) {
        int rc = mt_hal_submit_op(cfg->ch, cfg->ce, cfg->lun, cfg->plane, cfg->mode_flags);
        if (rc == MT_HAL_BUSY) {
            return TC_ST_RUNNING; /* Queue full/busy: yield without spinning */
        }
        if (rc != MT_HAL_OK) {
            emit_failure_and_result(cfg, "submit", rc, 0, (uint32_t)rc, "FAIL", elapsed_us);
            return TC_ST_FAIL;
        }
        g_ctx.phase = ROW_PH_POLL;
        return TC_ST_RUNNING;
    }

    /* ROW_PH_POLL */
    int rc = mt_hal_poll_op(&err, &exp, &act);
    if (rc == 0) {
        return TC_ST_RUNNING;
    }
    if (rc < 0) {
        emit_failure_and_result(cfg, "run", err, exp, act, "FAIL", elapsed_us);
        return TC_ST_FAIL;
    }

    rc = mt_hal_verify_data(iter_seed, &exp, &act);
    if (rc != MT_HAL_OK) {
        emit_failure_and_result(cfg, "verify", rc, exp, act, "FAIL", elapsed_us);
        return TC_ST_FAIL;
    }

    /* Completed one iteration of current matrix row */
    g_ctx.loop_iter++;
    if (g_ctx.loop_iter < (cfg->loop_cnt ? cfg->loop_cnt : 1u)) {
        g_ctx.phase = ROW_PH_PREPARE;
        return TC_ST_RUNNING;
    }

    TC_LOG_RESULT(cfg->case_name, "PASS", elapsed_us);

    /* Advance to next matrix row */
    g_ctx.idx++;
    if (g_ctx.idx >= MATRIX_COUNT) {
        return TC_ST_PASS;
    }
    g_ctx.loop_iter    = 0;
    g_ctx.phase        = ROW_PH_PREPARE;
    g_ctx.row_start_us = mt_hal_now_us();
    return TC_ST_RUNNING;
}

static int tc_example_teardown(void)
{
    return mt_hal_safe_reset();
}

const fpga_tc_t g_tc_example = {
    .name               = "example_matrix",
    .tags               = TC_TAG_SMOKE | TC_TAG_BOUNDARY,
    .default_timeout_ms = 500,
    .setup              = tc_example_setup,
    .step               = tc_example_step,
    .teardown           = tc_example_teardown,
};

TC_REGISTER(example_matrix, g_tc_example);
