---
name: reframe
description: "为裸机 C / UFS NAND 后端固件问题建立准确的存储与底层系统术语、借用同构硬件/调度领域概念、补齐实时与硬件约束，并重写需求。仅手动通过 /reframe 触发。"
disable-model-invocation: true
---

教用户用存储控制器、NAND 协议与底层系统专家术语，准确界定当前后端固件问题。

知识入口：优先遵循用户指定的外部 `index` 或 SQLite 查询入口；若未指定且仓库存在 `docs/agent-kb/INDEX.md`，先读 `docs/agent-kb/INDEX.md` 与 `docs/agent-kb/wiki/00-platform-invariants.md`，再按索引读 `10-architecture/`、`20-nand-cards/`（存在多张颗粒卡且未指定目标颗粒时，先停下确认）及 `30-verification/postmortems-invariants.md`。必须从用户提供的真实 C 源码、头文件、Trace/波形或规格摘录出发，不靠二手摘要。

若描述可能指向多个底层根因（如硬件时序违例 vs 状态机死锁/活锁 vs 资源竞争饿死 vs 上下游背压失配），先列 2~3 个候选问题（标准术语 + 代码/波形/Trace 区分特征），再选最可能的一个深入并说明理由。

1. 给 6~10 个核心术语，按对状态机、NAND 序列或资源调度的改变程度排序。每项含：一句大白话含义；对应原话或代码位置；出处（注明知识库卡片及原始规范 `[文档 版本 §章节 p.页码]`，查不到的一律标 `【待人工核对 Spec】`，**严禁编造章节号、寄存器名或无法核验的外部链接**）；有了该词后能向 Agent 提出什么精确要求。
2. 挑 2~3 个同构底层邻近领域（CPU 记分牌/乱序调度、NIC/DMA 队列整形、实时嵌入式调度、通信协议状态机与纠错，勿套上层 Web/云架构）：说明可迁移机制、**在裸机单核大循环 + 静态内存 + NAND 物理约束下类比在哪里失效**、带回哪些术语。
3. 补出漏掉的硬约束：非阻塞与单步 poll WCET、静态内存/栈上限；CH/CE/LUN/Die/Plane/Buffer/DMA/HW Queue 互斥、对齐与死锁；ISR 竞态、`volatile`/内存屏障/DMA Cache 一致性；P/E Fail、Read Retry/UECC、超时、Suspend/Resume 嵌套、Abort/Reset/掉电清理。
4. 用新术语与硬约束重写需求。克制精炼，绝不推荐引入 RTOS 或动态内存。
