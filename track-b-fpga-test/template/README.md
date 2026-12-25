# track-b-fpga-test/template/

面向 **FPGA 评估板 + 独立裸机测试镜像 + HAL 二次封装层** 的最小参考模板（纯 C 契约 + 两个黄金用例骨架 + 参考 Runner/链接段 + 零依赖 Python 串口日志解析器）。

- `tc_contract.h`：自注册用例结构体（无前导点 `tc_registry` 段 + 指针自然对齐）、异步状态返回码、`<192B` 短行 `[TC_*]` 日志宏。
- `tc_golden_example.c`：黄金样板 #1——单/多 Plane 参数矩阵非阻塞用例（逐行准备 Pattern、支持 `loop_cnt`、`BUSY` 退让、静态 Dump 缓冲防爆栈、64 位防溢出超时、全路径输出 `[TC_RESULT]`）。
- `tc_multi_die_stress_example.c`：黄金样板 #2——多 CH/CE/LUN(Die) 4 槽位并发 in-flight 压力用例。
- `tc_runner_example.c`：参考裸机调度 Runner（含外层看门狗、`setup<0` 处理、`teardown<0` 硬件卡死熔断）及 GNU `ld` `KEEP(*(SORT_BY_NAME(tc_registry)))` 链接脚本片段。
- `parse_tc_log.py`：零依赖 Python 3.6+ 脚本，容忍时间戳/ANSI 颜色前缀、按 `id=` 聚合多 Die 交错日志、对漏结果/板子半路死机/空日志严格返回非零退出码（零假绿）。

> 说明：这只是**契约与风格参考模板**，不要求推翻现有框架。请结合 [`../docs/01-fpga-hal-test-framework.md`](../docs/01-fpga-hal-test-framework.md) 对照微调现有框架。
