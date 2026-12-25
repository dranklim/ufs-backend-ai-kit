---
name: sharpen
description: "把 UFS 后端裸机固件任务做深而不是做大，补齐一手硬件/代码依据、确定性验证手段与决策边界，然后重写 Prompt。仅手动通过 /sharpen 触发。"
disable-model-invocation: true
---

让这个固件任务更**深**而非更**大**（严禁扩大需求范围，严禁引入动态内存、RTOS、多余抽象层或临时捏造大型 Mock NAND 框架；若用户已有外部 `index` 执行计划，不另起竞争性计划框架，只补深度、不变量与验证边界）。

知识入口：优先遵循用户指定的外部 `index` 或 SQLite 查询入口；若未指定且存在 `docs/agent-kb/INDEX.md`，先读 `docs/agent-kb/INDEX.md`、`docs/agent-kb/wiki/00-platform-invariants.md` 与 `docs/agent-kb/wiki/30-verification/`，严格复用仓库实际验证工具链。

重写 Prompt 前先回答四件事：
1. **资深存储固件架构师会额外盯什么**：状态机完备性、非法枚举/超时/Abort 兜底、NAND 并发与尾延迟、W1C/ISR/Cache 陷阱、异常恢复、确定性 RAM/栈/WCET 开销。
2. **最原始的一手输入**：应直接读取哪些 `.c/.h`、FTL-Backend 描述符、控制器/NAND 约束卡、Trace/波形（寄存器位域与命令码必须走 `query_reg.py` 精确查表，禁凭记忆猜）。
3. **具体工程方法与工具**：优先对接仓库已有 **FPGA 片上模块验证封装层（`mt_hal` / `test-api-spec.md`）** 或已有桌面单测、完整状态迁移与资源矩阵、编译器 `-Wall -Wextra -Werror`/静态分析、`.map`/栈深检查；仅对纯算法或纯状态转移逻辑才可写几十行最小桌面 C 验证。
4. **外部客观验收证据**：FPGA 板级回归 `[TC_RESULT]` 通过记录、关键 poll 路径零忙等死循环、NAND 命令序列 Trace 符合 Die/Plane 与 Suspend 约束、静态检查零告警、RAM/栈增量在预算内。

随后重写 Prompt，并严格划分三类决策边界：
- **代码/桌面或现有 FPGA 用例可直接实证的技术选择**：要求 Agent 动手验证并凭实测数据推荐；
- **依赖特定芯片/颗粒物理表现的未知项**（真实 tR/tPROG 分布、ECC/Retry 触发率、极限时序/功耗）：禁拍脑袋猜，输出最小 FPGA/板级打点或测试用例方案（Cycle Counter / GPIO / `[TC_*]` 日志）交我实测；
- **系统权衡与接口契约**（读尾延迟 vs 写吞吐、SRAM vs 并发深度、跨颗粒策略、FTL 接口变更）：列清选项与代价留给我拍板。
