/*
 * Reference bare-metal runner & GNU ld section snippet.
 *
 * Add the following inside your FPGA test image linker script (.ld) within
 * a read-only Flash/SRAM output section so --gc-sections never strips registered cases:
 *
 *   .rodata.tc_registry : ALIGN(8) {
 *       PROVIDE(__start_tc_registry = .);
 *       KEEP(*(SORT_BY_NAME(tc_registry)))
 *       PROVIDE(__stop_tc_registry = .);
 *   } > ROM_OR_SRAM
 */

#include "tc_contract.h"

extern const fpga_tc_t *const __start_tc_registry[];
extern const fpga_tc_t *const __stop_tc_registry[];
extern uint32_t mt_hal_now_us(void);
extern void     mt_hal_kick_watchdog(void);

int tc_run_all(uint32_t tag_mask)
{
    int failed_cases = 0;

    for (const fpga_tc_t *const *it = __start_tc_registry; it < __stop_tc_registry; ++it) {
        const fpga_tc_t *tc = *it;
        if (!tc || ((tc->tags & tag_mask) == 0u)) {
            continue;
        }

        uint32_t start_us = mt_hal_now_us();
        int setup_rc = tc->setup ? tc->setup((const tc_param_t *)0) : 0;

        if (setup_rc > 0) {
            TC_LOG_START(tc->name, 0, 0, 0, 0, 0);
            TC_LOG_RESULT(tc->name, "SKIP", 0);
            continue;
        }
        if (setup_rc < 0) {
            TC_LOG_START(tc->name, 0, 0, 0, 0, 0);
            TC_LOG_FAIL(tc->name, "setup", setup_rc, 0, (uint32_t)setup_rc, 0, 0, 0, 0);
            TC_LOG_RESULT(tc->name, "FAIL", mt_hal_now_us() - start_us);
            failed_cases++;
            if (tc->teardown && tc->teardown() < 0) {
                tc_log_printf("[TC_ABORT] reason=teardown_wedged case=%s\n", tc->name);
                return -1;
            }
            continue;
        }

        tc_status_t st = TC_ST_RUNNING;
        while (st == TC_ST_RUNNING) {
            mt_hal_kick_watchdog();
            st = tc->step((const tc_param_t *)0);

            /* Outer safety watchdog in case a buggy step() forgot its own timeout */
            uint32_t elapsed_us = mt_hal_now_us() - start_us;
            if (st == TC_ST_RUNNING && tc->default_timeout_ms > 0u &&
                (uint64_t)elapsed_us > ((uint64_t)tc->default_timeout_ms * 1000ULL)) {
                TC_LOG_FAIL(tc->name, "watchdog", -1, 0, 0, 0, 0, 0, 0);
                TC_LOG_RESULT(tc->name, "TIMEOUT", elapsed_us);
                st = TC_ST_TIMEOUT;
            }
        }

        if (st != TC_ST_PASS && st != TC_ST_SKIP) {
            failed_cases++;
        }

        if (tc->teardown && tc->teardown() < 0) {
            tc_log_printf("[TC_ABORT] reason=teardown_wedged case=%s\n", tc->name);
            return -1; /* Stop suite: controller reset failed, subsequent results invalid */
        }
    }
    return failed_cases;
}
