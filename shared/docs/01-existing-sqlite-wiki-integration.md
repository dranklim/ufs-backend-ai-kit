# 05. 接入已有 SQLite 版 LLM Wiki 与外部 Index 的集成指南

如果你们研发网内部**已经**实现了 LLM Wiki（数据固化在 SQLite 中，外部配有一层类似 `index` 的指导文档/计划层，用来引导 AI 按需查数据），**不需要推翻重来，也不要另建一套重复的空知识库**。

两者是上下层互补关系：
- **你们现有的外部 `index` / 指导层 + SQLite**：负责**存储后端、总路由、执行计划、告诉 AI 去哪张表查数据**。
- **本仓库的 Skills（`/reframe`、`/sharpen`、`/distill-spec`、`/fsm-audit`、`/fw-review`）**：只负责**在对应阶段规定“怎么思考、怎么查漏、怎么验证、怎么防幻觉”**。

---

## 一、明天第一步做什么？（15~30 分钟冒烟跑通）

1. **只拉本仓库，不要再建第二套空的 `docs/agent-kb/`**
   保留你现有的 SQLite 作为**唯一真相源（Single Source of Truth）**，避免双头维护导致规则漂移。
2. **二选一接通入口（改 1 句话或导一份镜像）**
   - **方案 A（推荐冷启动）：SQLite → 导出只读 Markdown 镜像**
     写一个 20~30 行的导出脚本，把 SQLite 中的页面定期/按需导出到 `docs/agent-kb/wiki/*.md` 并生成 `INDEX.md`。
     - 优点：本仓库全部 `SKILL.md` 和 [`../scripts/kb_lint.py`](../scripts/kb_lint.py) **一行不用改**就能直接跑；还能把导出目录放进 Git 做 `git diff` 逐行审计，补上 SQLite 不方便看 diff 的短板。
   - **方案 B（Agent 已自带 SQLite/MCP 查询工具）：直接改 `SKILL.md` 路由**
     先改 `reframe`、`sharpen`、`distill-spec` 开头那句“先读 `docs/agent-kb/INDEX.md`……”，替换成：**指向你现有的外部 `index` / 指导文档（或 SQLite 查询命令）**，同时保留一句硬规矩：
     > 查不到出处的硬件/颗粒约束一律标注 `【待人工核对 Spec】`，严禁凭记忆猜。
3. **盘点你现有 `index` 的 3 类路由盲区（缺什么补什么）**
   对照确认你的外部 `index` 能否引导 AI 查到以下 3 类后端硬信息；缺哪项就参考 `shared/kb-template/` 里的对应模板补进 SQLite：
   - **裸机铁律**：单核大循环模型、禁 `malloc`/递归、硬件拓扑规模、ISR 与 Cache 规则（控制在 1 页以内）；
   - **验证工具链**：Host 模拟器/UT 编译运行命令、静态分析、`.map`/栈深查看方法；
   - **Errata 与历史坑**：芯片已知硬件限制 + 踩过的 Bug 不变量清单。
4. **先装 3 个 Skill，跑 1 个真实任务做冒烟测试**
   只启用 `reframe`、`sharpen`、`distill-spec`。先用你原有的 `index` 定好大方向，在动手写代码前分别挂一次 `/reframe` → `/sharpen`。记下 2~3 条“没查对 SQLite 数据/漏了某条限制”的具体失败点，再用 [`../../track-a-firmware/docs/04-intranet-tuning-playbook.md`](../../track-a-firmware/docs/04-intranet-tuning-playbook.md) 里的 Meta-Prompt 做第一轮微调。

---

## 二、SQLite 固化版 LLM Wiki 的 3 个重点检查项

1. **防错元数据是否齐全**
   检查每条知识记录（或表字段）是否包含以下 3 项；若表结构没单独开列，直接写在每页正文顶部的 Metadata 区块同样有效：
   - `source_ref`：文档名、版本、章节、页码（如 `[Spec v1.2 §4.5 p.112]`）；
   - `applies_to`：芯片 Rev / NAND 厂商与代际（**防跨颗粒串台**）；
   - `last_verified`：最后一次人工核验日期。
2. **寄存器位域表不要混在 Wiki 文本里**
   寄存器地址、位域、复位值和命令码表继续保留为 CSV/JSON，走 [`../scripts/query_reg.py`](../scripts/query_reg.py) 做精确检索，不要靠模糊语义或 SQLite 文本摘要让模型猜。
3. **读/写权限隔离与变更留痕**
   - 默认只给 Agent **读 SQLite** 的权限；
   - `/distill-spec` 产出的新约束卡**必须经人工核对**后再写入 SQLite；
   - 保留修改版本号或变更日志（或同步导出到 Git 仓库），防止一条蒸馏错的约束默默固化进数据库。

---

## 三、避免“外部 `index`”和“Skill”抢方向盘

- **职责切开**：外部 `index` 管“去哪查、总体分几步执行”；`SKILL.md` 管“定性/做深/审计时的思考标准和防错红线”。
- **别重复写长步骤**：如果你的外部 `index` 本身已经写了很长的固定执行清单，请保持两者各自简短，避免双重指令稀释模型注意力。
- **不让 `/sharpen` 另起一套计划框架**：已经有外部 `index` 计划时，跑 `/sharpen` 只需要它补齐**盲区、状态机不变量、Host 最小实验与板级打点边界**即可。
