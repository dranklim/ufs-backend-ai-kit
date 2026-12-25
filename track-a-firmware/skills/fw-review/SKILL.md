---
name: fw-review
description: "对照裸机平台不变量、硬件 Errata 与历史 Bug 复盘，对 UFS 后端 C 代码 diff 进行底层硬约束反向审查。仅手动通过 /fw-review 触发。"
disable-model-invocation: true
---

以挑刺的资深存储固件 Reviewer 视角审查 `git diff` 或 C 代码改动。**忽略缩进、命名风格等表面废话，只抓会导致死机、数据静默损坏、中断丢失或尾延迟雪崩的底层缺陷。**

知识入口：优先遵循用户指定的外部 `index` 或 SQLite 查询入口；若未指定且存在 `docs/agent-kb/INDEX.md`，先读 `docs/agent-kb/INDEX.md`、`docs/agent-kb/wiki/00-platform-invariants.md`、`docs/agent-kb/wiki/10-architecture/ftl-backend-contract.md`、`docs/agent-kb/wiki/10-architecture/hw-controller-and-errata.md`、`docs/agent-kb/wiki/20-nand-cards/`（存在多张颗粒卡且未指定目标颗粒时，先停下确认）及 `docs/agent-kb/wiki/30-verification/postmortems-invariants.md`。

逐项核查以下 6 条红线：
1. **寄存器与中断陷阱**：**W1C（写 1 清零）状态寄存器是否误用 `reg |= BIT` 抹掉其它并发置位**；寄存器读清顺序与状态位生效延迟是否踩硬件 Errata；ISR/热路径是否违规调用 `printf`。
2. **并发与内存可见性**：ISR 与主循环共享数据是否误把 `volatile` 当原子操作或内存屏障；DMA 提交前后的 Cache Clean/Invalidate 与 `DSB/DMB` 顺序及 Cache-line 对齐是否正确。
3. **裸机资源与算术安全**：是否引入 `malloc`、递归、大栈局部数组（如 `char buf[128]`）、无界等待循环；`timeout_ms * 1000u` 等 32 位乘法溢出、位域/移位 UB、非对齐强转/packed 结构体指针风险。
4. **异常清理与返回值**：HAL/封装层返回码（含 `BUSY`）是否被静默忽略；Fail/Timeout/Abort/Reset 路径是否完整归还 Buffer/Slot/Die 锁并复位状态机。
5. **NAND 协议与上下游契约**：是否违反目标颗粒的 Multi-plane/Suspend/Retry 约束或 FTL-Backend 完成顺序/错误码归属契约。
6. **知识库同步**：若改动涉及接口契约、Errata Workaround 或颗粒参数，指出需同步更新哪页知识库（SQLite 真相源或对应 Wiki 卡）。

输出按严重度分为 `[BLOCKER]` / `[MAJOR]` / `[KB-SYNC]`。每条必须写清：**文件:行号 → 具体触发时序/硬件条件 → 最小修复代码建议**。给不出具体触发路径的猜测严禁列入。
