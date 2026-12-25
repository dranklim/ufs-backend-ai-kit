---
name: fsm-audit
description: "对裸机大循环 C 状态机进行二维完备性审计，排查死锁、活锁、资源泄漏、异常分支遗漏与单步耗时风险。仅手动通过 /fsm-audit 触发。"
disable-model-invocation: true
---

对用户指定的裸机 C 后端状态机代码进行**机械化完备性审计**（一次只审一个独立状态机或明确子状态机）。

知识入口：优先遵循用户指定的外部 `index` 或 SQLite 查询入口；若未指定且存在 `docs/agent-kb/INDEX.md`，先读 `docs/agent-kb/INDEX.md`、`docs/agent-kb/wiki/00-platform-invariants.md`、`docs/agent-kb/wiki/10-architecture/hw-controller-and-errata.md` 及对应 `docs/agent-kb/wiki/20-nand-cards/`（存在多张颗粒卡且未指定目标颗粒时，先停下确认）。

必须完成以下 4 步：
1. **提取真实状态与资源集合**：列出源码全部状态枚举、持有资源（Buffer / DMA / HW Queue Slot / Die 锁 / Credit Token）、状态变量是否被 ISR 并发读写，以及未同步到 C 变量的隐式硬件/颗粒物理状态。
2. **输出完整二维迁移矩阵**：行 = 全部状态 + `default:` 非法枚举兜底（**严禁用 `...` 省略任何状态行**）；列 = 关键事件与异常（正常完成、Queue 满/背压 BUSY、硬件超时与计时器回绕、UECC/Read Retry、P/E Fail、Suspend 抢占与达上限、FTL Cancel/Abort、Reset/掉电、迟到/重复完成或伪中断）。每格标明目标状态与动作，或标 `未处理 / 静默吞错 / 非法`。
3. **定位 4 类致命缺陷**（必须给出代码行号与具体触发事件序列，无真实触发路径不准凑数）：
   - **死锁 / 活锁**：卡死无法退出或无限重试饿死其它状态机；
   - **资源泄漏 / 双重释放**：超时、失败、Abort、Reset 分支漏还或重复归还 Buffer/Slot/Die 锁；
   - **NAND / 控制器序列违例**：对比约束卡与 Errata，在非法时机发命令；
   - **大循环 WCET 违例**：handler 内存在无界 `while` 忙等或高耗时阻塞。
4. **最小修复与复现路径**：给出最小代码改动方案，以及可在 **FPGA 模块验证封装层**（或最小纯逻辑 C 桩）直接复现该缺陷的事件序列。
