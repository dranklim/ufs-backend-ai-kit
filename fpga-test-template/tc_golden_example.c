/*
 * Golden example template for AI-generated FPGA on-target test cases.
 *
 * Rules demonstrated:
 * 1. Calls ONLY the module-test HAL wrapper layer (mt_hal_*), NOT raw HAL directly.
 * 2. One file = one test case (or one parameterized matrix sharing one runner).
 * 3. Strictly non-blocking step() — NO busy while(!done); loops.
 * 4. Always prints structured [TC_*] logs on failure and resets hardware in teardown().
 *
 * Replace mt_hal_* declarations below with your real wrapper header (#include "mt_hal.h").
 */

#include "tc_contract.h"

/* --- Placeholder wrapper APIs (replace with #include "mt_hal.h") --- */
extern int  mt_hal_prepare_pattern(uint32_t seed, uint32_t flags);
extern int  mt_hal_submit_op(uint8_t ch, uint8_t ce, uint8_t lun, uint8_t plane, uint32_t flags);
extern int  mt_hal_poll_op(uint32_t *out_err, uint32_t *out_exp, uint32_t *out_act); /* 0=busy, 1=done, <0=err */
extern int  mt_hal_verify_data(uint32_t seed, uint32_t *out_exp, uint32_t *out_act);
extern void mt_hal_dump_state(char *regs_buf, uint32_t regs_len, char *trace_buf, uint32_t trace_len);
extern void mt_hal_safe_reset(void);
extern uint32_t mt_hal_now_us(void);

/* --- Data-driven parameter matrix example --- */
static const tc_param_t g_example_matrix[] = {
    { "ex_single_plane", 0, 0, 0, 0, 0x0u, 1, 0x12345678u, 50 },
    { "ex_multi_plane",  0, 0, 1, 3, 0x1u, 1, 0xA5A55A5Au, 100 },
};

static struct {
    uint32_t idx;
    uint32_t issued;
    uint32_t start_us;
} g_ctx;

static int tc_example_setup(const tc_param_t *p)
{
    (void)p;
    g_ctx.idx      = 0;
    g_ctx.issued   = 0;
    g_ctx.start_us = mt_hal_now_us();
    return mt_hal_prepare_pattern(g_example_matrix[0].seed, g_example_matrix[0].mode_flags);
}

static int tc_example_step(const tc_param_t *p)
{
    (void)p;
    const tc_param_t *cfg = &g_example_matrix[g_ctx.idx];
    uint32_t err = 0, exp = 0, act = 0;

    /* Timeout guard (replace with real wrap-safe delta check) */
    if ((mt_hal_now_us() - g_ctx.start_us) > (cfg->timeout_ms * 1000u)) {
        char regs[128], trace[128];
        mt_hal_dump_state(regs, sizeof(regs), trace, sizeof(trace));
        TC_LOG_FAIL(cfg->case_name, "run", -1, 0, 0, cfg->ch, cfg->ce, cfg->lun, cfg->plane);
        TC_LOG_DUMP(regs, trace);
        return TC_ST_TIMEOUT;
    }

    if (!g_ctx.issued) {
        TC_LOG_START(cfg->case_name, cfg->ch, cfg->ce, cfg->lun, cfg->plane, cfg->seed);
        if (mt_hal_submit_op(cfg->ch, cfg->ce, cfg->lun, cfg->plane, cfg->mode_flags) != 0) {
            TC_LOG_FAIL(cfg->case_name, "submit", -2, 0, 1, cfg->ch, cfg->ce, cfg->lun, cfg->plane);
            return TC_ST_FAIL;
        }
        g_ctx.issued = 1;
        return TC_ST_RUNNING;
    }

    int rc = mt_hal_poll_op(&err, &exp, &act);
    if (rc == 0) {
        return TC_ST_RUNNING; /* Still busy, yield to super-loop */
    }
    if (rc < 0) {
        char regs[128], trace[128];
        mt_hal_dump_state(regs, sizeof(regs), trace, sizeof(trace));
        TC_LOG_FAIL(cfg->case_name, "run", (int)err, exp, act, cfg->ch, cfg->ce, cfg->lun, cfg->plane);
        TC_LOG_DUMP(regs, trace);
        return TC_ST_FAIL;
    }

    if (mt_hal_verify_data(cfg->seed, &exp, &act) != 0) {
        char regs[128], trace[128];
        mt_hal_dump_state(regs, sizeof(regs), trace, sizeof(trace));
        TC_LOG_FAIL(cfg->case_name, "verify", -3, exp, act, cfg->ch, cfg->ce, cfg->lun, cfg->plane);
        TC_LOG_DUMP(regs, trace);
        return TC_ST_FAIL;
    }

    TC_LOG_RESULT(cfg->case_name, "PASS", mt_hal_now_us() - g_ctx.start_us);

    /* Advance to next matrix entry */
    g_ctx.idx++;
    g_ctx.issued   = 0;
    g_ctx.start_us = mt_hal_now_us();
    if (g_ctx.idx >= (uint32_t)(sizeof(g_example_matrix) / sizeof(g_example_matrix[0]))) {
        return TC_ST_PASS;
    }
    return TC_ST_RUNNING;
}

static void tc_example_teardown(void)
{
    /* Mandatory cleanup so failed cases never poison the next regression case */
    mt_hal_safe_reset();
}

const fpga_tc_t g_tc_example = {
    .name               = "example_matrix",
    .tags               = TC_TAG_SMOKE | TC_TAG_BOUNDARY,
    .default_timeout_ms = 200,
    .setup              = tc_example_setup,
    .step               = tc_example_step,
    .teardown           = tc_example_teardown,
};

TC_REGISTER(example_matrix, g_tc_example);
