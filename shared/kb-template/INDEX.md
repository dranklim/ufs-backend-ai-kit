# Agent 知识库路由总索引（INDEX.md）

> 维护规则：保持在 **40 行以内**。只写“文件路径 | 何时读取它”，不要在这里堆正文。

| 文件路径 | 何时读取（Skill / 场景） |
| :--- | :--- |
| [wiki/00-platform-invariants.md](wiki/00-platform-invariants.md) | **所有 Skill 必读**：MCU/大循环架构、内存禁令、拓扑规模、ISR/Cache 边界 |
| [wiki/10-architecture/glossary-mapping.md](wiki/10-architecture/glossary-mapping.md) | `/reframe`：团队黑话、FTL、控制器、NAND 标准术语对齐与源码位置 |
| [wiki/10-architecture/ftl-backend-contract.md](wiki/10-architecture/ftl-backend-contract.md) | `/reframe`、`/sharpen`、`/fw-review`：FTL-Backend 描述符、背压与错误码契约 |
| [wiki/10-architecture/hw-controller-and-errata.md](wiki/10-architecture/hw-controller-and-errata.md) | 所有涉及硬件行为的任务：HW Sequencer/DMA 能力边界与已知芯片 Errata |
| [wiki/20-nand-cards/common-command-rules.md](wiki/20-nand-cards/common-command-rules.md) | `/reframe`、`/fsm-audit`：通用合法/非法 NAND 命令序列与并发规则 |
| [wiki/20-nand-cards/vendor-card-template.md](wiki/20-nand-cards/vendor-card-template.md) | 复制此模板生成 `vendor-<厂商>-<代际>.md`；提问时显式指定目标颗粒 |
| [wiki/30-verification/toolchain-and-ut.md](wiki/30-verification/toolchain-and-ut.md) | `/sharpen`：FPGA 片上验证/可选桌面单测、静态分析、ROM/RAM/栈深检查命令 |
| [wiki/30-verification/board-probes.md](wiki/30-verification/board-probes.md) | `/sharpen`：上板测量真实时序/功耗/ECC 的打点规范 |
| [wiki/30-verification/postmortems-invariants.md](wiki/30-verification/postmortems-invariants.md) | `/reframe`、`/sharpen`、`/fw-review`：历史经典 Bug 与必须死守的不变量 |
| `raw/` | **只读真相源**：原始 PDF/TRM、寄存器 CSV/JSON（寄存器查询走 `shared/scripts/query_reg.py`） |
