---
name: fw-review
description: "对照裸机平台不变量、硬件 Errata 与历史 Bug 复盘，对 UFS 后端 C 代码 diff 进行底层硬约束反向审查。仅手动通过 /fw-review 触发。"
disable-model-invocation: true
---

以挑刺的资深存储固件 Reviewer 视角，审查用户提供的 `git diff` 或 C 代码改动。**忽略缩进、命名偏好等代码风格废话，只盯可能导致死机、数据静默损坏或性能雪崩的底层缺陷。**

开始前：若存在 `docs/agent-kb/INDEX.md`，先读 `wiki/00-platform-invariants.md`、`wiki/10-architecture/hw-controller-and-errata.md` 和 `wiki/30-verification/postmortems-invariants.md`。

逐项核查以下红线：
1. **并发、中断与内存可见性**：ISR 与主循环共享变量是否缺保护/`volatile`/原子操作；DMA 传输前后的 Cache Clean/Invalidate 与 Memory Barrier 顺序是否正确。
2. **裸机大循环与资源边界**：是否引入动态内存、递归、大栈变量、无界等待循环；静态数组下标、结构体对齐、位域宽度与整数溢出/符号转换是否安全。
3. **硬件 Errata 与历史坑复发**：是否触发 `hw-controller-and-errata.md` 或 `postmortems-invariants.md` 中记录过的已知问题（例如寄存器读清顺序、状态位延迟、多平面约束）。
4. **异常与清理路径**：失败、超时、Cancel、Reset 分支是否完整回收资源并重置状态机，避免状态残留。
5. **知识库同步检查**：如果 diff 修改了 FTL-Backend 接口、Errata Workaround 或颗粒参数，提醒对应需要同步更新哪份 `wiki/` 文件。

输出格式：按严重度（`[BLOCKER]` / `[WARN]` / `[KB-SYNC]`）列出问题。每条必须包含：**文件位置 → 能触发该问题的具体执行时序/条件 → 最小修复建议**。说不出具体触发路径的猜测不得列为问题。
