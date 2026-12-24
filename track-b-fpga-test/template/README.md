# fpga-test-template/

面向 **FPGA 评估板 + 独立裸机测试镜像 + HAL 二次封装层** 的最小参考模板（纯 C 契约 + 黄金用例骨架 + 零依赖 Python 串口日志解析器）。

- `tc_contract.h`：自注册用例结构体、异步状态返回码、`[TC_*]` 结构化日志宏（请把占位 `tc_log_printf` 接到你们的 `uart_printf`）。
- `tc_golden_example.c`：展示 AI 应该遵守的标准写法——**只调封装层接口**、非阻塞 `step()`、无 `while(!done);`、带硬超时、失败打 `[TC_FAIL]/[TC_DUMP]`、无论成败必跑 `teardown()`。
- `parse_tc_log.py`：零依赖 Python 3 脚本，解析 `[TC_START]` / `[TC_FAIL]` / `[TC_DUMP]` / `[TC_RESULT]` 日志，输出汇总表并导出失败包供 AI 做根因分析。

> 说明：这只是**契约与风格参考模板**，不是要求你们推翻现有框架。请结合 [`../docs/01-fpga-hal-test-framework.md`](../docs/01-fpga-hal-test-framework.md) 对照微调现有框架即可。
