---
name: distill-spec
description: "将 NAND Spec、控制器 TRM 或硬件 Errata 章节离线蒸馏为带出处的 LLM Wiki 约束卡片。仅手动通过 /distill-spec 触发。"
disable-model-invocation: true
---

将用户提供的原始硬件/协议文档片段（NAND Spec、控制器 TRM、软硬件设计书或 Errata），蒸馏为面向 UFS 后端裸机固件的**高密度 LLM Wiki 约束卡片**。

严格规则：
- **绝不修改 `raw/` 下的任何原始文件**；若用户同时维护多款颗粒/芯片版本，必须先确认本次蒸馏归属的具体型号代际，严禁跨型号混写。
- **绝不总结整本寄存器位域总表或长时序表**（应导出为 CSV/JSON 供 `query_reg.py` 精确查询）。
- 一次只蒸馏一个清晰主题或章节（建议 10~25 页）；输入过长或跨页表格疑似错位时，先提示分段提供。
- **每条硬约束、数值阈值、命令码和禁止项必须在行尾附原文出处** `[文档简称 版本 §章节 p.页码]`；原文未写明的一律标注 `【待人工核对 Spec】`，严禁凭通用记忆补全。
- 注意硬件表述陷阱：显式标明位编号方向（LSB-0 还是 MSB-0）、低有效信号极性（`_n` / `#`）、模式前置条件（仅 SLC 还是含 TLC/QLC）；若新规则废除旧规避，标 `[DEPRECATED]` 说明替代关系。

输出精简 Markdown 卡片（可直接写入 SQLite 真相源，或未使用 SQLite 时存入 `docs/agent-kb/wiki/`），固定包含：
1. **标准 Metadata 头部**（使用精确键名以通过 `kb_lint.py`）：
   - `Applies-To`: `<芯片 Rev / 颗粒厂商与代际>`
   - `Source-Version`: `<原始文档名 + 版本号>`
   - `Last-Verified`: `<YYYY-MM-DD 真实核验日期>`
2. **合法/非法命令序列与状态转移**（尤其 Suspend、Busy、Retry、Reset 期间的允许/禁止子集）。
3. **并发、资源与对齐限制**（CH/CE/LUN/Die/Plane 并发粒度、Multi-plane 一致性、DMA/Buffer 对齐）。
4. **硬阈值与计数上限**（最大 Suspend 次数、超时/重试上限、Read Retry 步数与退出恢复要求）。
5. **Footnote / Note / Caution 例外条款**（单独成节，指明它推翻或收窄了哪条主规则）。

结尾附 3~5 条 **「人工快速核验清单」**（重点列出十六进制码、十进制上限、位域极性/否定词与脚注），提醒核对无误后再入库。
