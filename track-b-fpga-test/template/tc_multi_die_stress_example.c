/*
 * Golden example #2: Multi-CH / CE / LUN(Die) non-blocking concurrency stress.
 *
 * Demonstrates an N-slot in-flight state machine so AI does NOT degenerate into
 * 1-in-flight serial polling when asked for multi-Die concurrency tests.
 */

#include "tc_contract.h"

#define STRESS_SLOTS       4u
#define TOTAL_OPS_PER_SLOT 8u
#define SLOT_TIMEOUT_MS    100u

#define MT_HAL_OK   0
#define MT_HAL_BUSY 2

/* Slot-aware wrapper APIs (adapt signatures to your real mt_hal concurrency API) */
extern int      mt_hal_slot_submit(uint32_t slot, uint8_t ch, uint8_t ce, uint8_t lun, uint32_t seed);
extern int      mt_hal_slot_poll(uint32_t slot, int *out_err, uint32_t *out_exp, uint32_t *out_act);
extern void     mt_hal_dump_state(char *regs_buf, uint32_t regs_len, char *trace_buf, uint32_t trace_len);
extern int      mt_hal_safe_reset(void);
extern uint32_t mt_hal_now_us(void);

typedef struct {
    uint8_t  ch;
    uint8_t  ce;
    uint8_t  lun;
    uint8_t  in_flight;
    uint32_t completed;
    uint32_t start_us;
    uint32_t seed;
} die_slot_t;

static die_slot_t s_slots[STRESS_SLOTS];
static uint32_t   s_suite_start_us;
static char       s_regs[96];
static char       s_trace[96];

static int tc_mdie_setup(const tc_param_t *p)
{
    uint32_t base_seed = (p && p->seed) ? p->seed : 0xCAFE1234u;
    s_suite_start_us = mt_hal_now_us();

    for (uint32_t i = 0; i < STRESS_SLOTS; i++) {
        s_slots[i].ch        = (uint8_t)(i & 0x1u);
        s_slots[i].ce        = 0u;
        s_slots[i].lun       = (uint8_t)((i >> 1) & 0x1u);
        s_slots[i].in_flight = 0u;
        s_slots[i].completed = 0u;
        s_slots[i].start_us  = s_suite_start_us;
        s_slots[i].seed      = base_seed ^ (i * 0x9E3779B9u);
    }
    TC_LOG_START("mdie_stress_4slot", 0, 0, 0, 0, base_seed);
    return 0;
}

static tc_status_t fail_slot(const die_slot_t *s, const char *stage,
                             int err, uint32_t exp, uint32_t act,
                             const char *status_str, tc_status_t ret_st)
{
    s_regs[0]  = '\0';
    s_trace[0] = '\0';
    mt_hal_dump_state(s_regs, sizeof(s_regs), s_trace, sizeof(s_trace));
    s_regs[sizeof(s_regs) - 1]   = '\0';
    s_trace[sizeof(s_trace) - 1] = '\0';

    TC_LOG_FAIL("mdie_stress_4slot", stage, err, exp, act, s->ch, s->ce, s->lun, 0);
    TC_LOG_DUMP_REGS("mdie_stress_4slot", s_regs);
    TC_LOG_DUMP_TRACE("mdie_stress_4slot", s_trace);
    TC_LOG_RESULT("mdie_stress_4slot", status_str, mt_hal_now_us() - s_suite_start_us);
    return ret_st;
}

static tc_status_t tc_mdie_step(const tc_param_t *p)
{
    (void)p;
    uint32_t done_slots = 0;
    uint32_t now = mt_hal_now_us();

    for (uint32_t i = 0; i < STRESS_SLOTS; i++) {
        die_slot_t *s = &s_slots[i];

        if (!s->in_flight) {
            if (s->completed >= TOTAL_OPS_PER_SLOT) {
                done_slots++;
                continue;
            }
            int rc = mt_hal_slot_submit(i, s->ch, s->ce, s->lun, s->seed + s->completed);
            if (rc == MT_HAL_BUSY) {
                continue; /* Queue saturated: other slots keep progressing */
            }
            if (rc != MT_HAL_OK) {
                return fail_slot(s, "submit", rc, 0, (uint32_t)rc, "FAIL", TC_ST_FAIL);
            }
            s->in_flight = 1u;
            s->start_us  = now;
            continue;
        }

        /* Slot is in flight: check per-Die timeout first */
        if ((uint64_t)(now - s->start_us) > ((uint64_t)SLOT_TIMEOUT_MS * 1000ULL)) {
            return fail_slot(s, "run", -1, 0, i, "TIMEOUT", TC_ST_TIMEOUT);
        }

        int err = 0;
        uint32_t exp = 0, act = 0;
        int rc = mt_hal_slot_poll(i, &err, &exp, &act);
        if (rc == 0) {
            continue; /* Still busy on this Die */
        }
        if (rc < 0) {
            return fail_slot(s, "run", err, exp, act, "FAIL", TC_ST_FAIL);
        }

        s->in_flight = 0u;
        s->completed++;
    }

    if (done_slots == STRESS_SLOTS) {
        TC_LOG_RESULT("mdie_stress_4slot", "PASS", now - s_suite_start_us);
        return TC_ST_PASS;
    }
    return TC_ST_RUNNING;
}

static int tc_mdie_teardown(void)
{
    return mt_hal_safe_reset();
}

const fpga_tc_t g_tc_mdie_stress = {
    .name               = "mdie_stress_4slot",
    .tags               = TC_TAG_MULTI_DIE_STRESS,
    .default_timeout_ms = 2000,
    .setup              = tc_mdie_setup,
    .step               = tc_mdie_step,
    .teardown           = tc_mdie_teardown,
};

TC_REGISTER(mdie_stress_4slot, g_tc_mdie_stress);
