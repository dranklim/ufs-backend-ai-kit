# 01. 接入已有 SQLite 版 LLM Wiki 与外部 Index 的集成指南

如果你们研发网内部**已经**实现了 LLM Wiki（数据固化在 SQLite 中，外部配有一层类似 `index` 的指导文档/计划层，用来引导 AI 按需查数据），**不需要推翻重来，也严禁另建一套手写双维护的 `docs/agent-kb/`**。

两者是上下层互补关系：
- **你们现有的外部 `index` / 指导层 + SQLite**：负责**唯一可写真相源、总路由、执行计划、告诉 AI 去哪查数据**。
- **配套的 Skills（如 `/distill-spec`、`/reframe`、`/sharpen` 等）**：只负责**在对应阶段规定“怎么思考、怎么查漏、怎么验证、怎么防幻觉”**。

---

## 一、第一步做什么？（15~30 分钟冒烟跑通）

1. **严守单一可写真相源（防反向覆盖陷阱！）**
   保留你现有的 SQLite 作为**唯一可写入口**。绝不允许一边改 SQLite、一边手动编辑导出的 Markdown 文件（否则下次导出会静默覆盖手改内容）。
2. **二选一接通入口**
   - **方案 A（推荐冷启动）：用现成脚本单向导出只读 Markdown 镜像**
     本目录已内置零依赖导出脚本 [`../scripts/export_sqlite_to_wiki.py`](../scripts/export_sqlite_to_wiki.py)（默认以只读 URI `mode=ro` 打开 SQLite，绝不改动原库）：
     ```bash
     # 1) 先用 --inspect 5 秒看清你现有 SQLite 的表名和列名
     python3 shared/scripts/export_sqlite_to_wiki.py /path/to/wiki.db --inspect

     # 2) 按你的真实表名/列名导出只读镜像（自动注入 READ-ONLY 警告头与标准 Metadata）
     python3 shared/scripts/export_sqlite_to_wiki.py /path/to/wiki.db --out docs/agent-kb \
         --table <表名> --path-col <路径列> --body-col <正文列> \
         --source-col <出处列> --applies-col <适用型号列> --verified-col <核验日期列>
     ```
     - 优点：全部 `SKILL.md` 和 [`../scripts/kb_lint.py`](../scripts/kb_lint.py) **一行不用改**就能跑；还能用 `git diff` 审计每次 SQLite 更新了哪些条款。
   - **方案 B（Agent 已自带 SQLite/MCP 查询工具）：直接走你的外部 `index`**
     本套所有 `SKILL.md` 顶部均已内置规则：“**优先遵循用户指定的外部 `index` 或 SQLite 查询入口**”。你只需在仓库根目录放一份 20 行的 `AGENTS.md`（参考 [`../AGENTS.template.md`](../AGENTS.template.md)）指明你的外部 `index` 路径与查询命令即可。
3. **盘点你现有 `index` 的 3 类路由盲区（缺什么补进 SQLite）**
   对照 [`../kb-template/INDEX.md`](../kb-template/INDEX.md) 检查你的外部 `index` 能否引导 AI 查到以下 3 类后端硬信息：
   - **裸机铁律**：单核大循环模型、禁 `malloc`/递归/大栈局部数组、硬件拓扑规模、ISR 与 Cache 规则（控制在 1 页以内）；
   - **验证工具链**：FPGA 片上模块验证命令与封装层规范（及可选桌面纯 C 验证）、静态分析、`.map`/栈深查看方法；
   - **Errata 与历史坑**：芯片已知硬件限制 + 踩过的 Bug 不变量清单。
4. **跑 1 个真实任务做冒烟测试**
   先用你原有的 `index` 定好大方向，再挂 Skill 试跑。记下 2~3 条“没查对 SQLite 数据/漏了某条限制”的具体失败点，做微创调优。

---

## 二、SQLite 固化版 LLM Wiki 的 3 个重点检查项

1. **防错元数据键名统一**
   建议每条记录维护以下 3 项（导出脚本会自动映射为 `kb_lint.py` 识别的标准头部）：
   - `Applies-To`（SQLite 列示例：`applies_to`）：芯片 Rev / NAND 厂商与代际（**防跨颗粒串台**）；
   - `Source-Version`（SQLite 列示例：`source_ref`）：文档名、版本、章节、页码（如 `[Spec v1.2 §4.5 p.112]`）；
   - `Last-Verified`（SQLite 列示例：`last_verified`）：`YYYY-MM-DD` 真实人工核验日期。
2. **寄存器位域表不要混在 Wiki 文本里**
   寄存器地址、位域（尤其 W1C 位）、复位值和命令码表保留为 CSV/JSON（若原始为 Excel/XML 先导出一次 CSV），走 [`../scripts/query_reg.py`](../scripts/query_reg.py)（建议加 `--exact`）精确检索。
3. **读/写权限隔离**
   - 默认只给 Agent **读 SQLite** 的权限；
   - `/distill-spec` 产出的新约束卡**必须经人工核对**后再写入 SQLite。

---

## 三、避免“外部 `index`”和“Skill”抢方向盘

- **职责切开**：外部 `index` 管“去哪查、总体分几步执行”；`SKILL.md` 管“定性/做深/审计时的思考标准和防错红线”。
- **别重复写长步骤**：保持外部 `index` 与 `SKILL.md` 各自简短，避免双重长指令稀释模型注意力。
- **`/sharpen` 自动退让外部计划**：`/sharpen` 已明确规定若已有外部 `index` 执行计划，绝不另起第二套计划框架，只补盲区、不变量与验证边界。
