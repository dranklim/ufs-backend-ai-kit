# 01. 完整部署与实施指南

本指南面向完全离线/内网的 UFS 后端裸机 C 固件研发环境，分为 4 个阶段，强调 **“最小可用 → 边用边长”**，避免一上来陷入庞大文档工程。

> [!TIP]
> 若你们内网**已经**把 LLM Wiki 固化在 SQLite 中并配有外部 `index` 指导层，请跳过“从零建库”步骤，直接按 [`../../shared/docs/01-existing-sqlite-wiki-integration.md`](../../shared/docs/01-existing-sqlite-wiki-integration.md) 接入。

---

## Phase 0：准备与导入（约 30 分钟）

### 要做什么
1. 将本仓库完整拷贝/解压到研发内网环境。
2. 确认内网 AI 工具形态：
   - **形态 A（推荐）：支持读写本地文件的 Coding Agent**（Claude Code、Cursor、Codex、OpenCode、自研 CLI Agent 等）。
   - **形态 B：内网 Web 聊天框 + 知识库上传平台**（无法直接读代码仓库）。
3. 确认 Python 3 可用（用于运行 `scripts/kb_lint.py` 和 `scripts/query_reg.py`，仅用标准库）。

### 目录挂载
- 在你的固件主仓库（或旁路个人目录）创建 `docs/agent-kb/`，将本套件 `kb-template/` 下全部内容复制进去。
- **形态 A**：把 `skills/` 下的目录复制到 Agent 对应的 Skills 目录（例如 `~/.claude/skills/`、`.codex/skills/`、`.cursor/skills/` 或项目级 `.skills/`）。
- **形态 B**：在 Web 助手平台上分别建立“系统指令”（粘贴对应 `SKILL.md` 正文）和“知识库”（**只上传 `wiki/` 蒸馏后的 Markdown，不要把几百页原始 PDF 混传进去**）。

> [!IMPORTANT]
> 所有 Skill 默认都带有 `disable-model-invocation: true`（以及 `agents/openai.yaml` 中的 `allow_implicit_invocation: false`），平时**零上下文占用**，必须手动输入 `/reframe`、`/sharpen` 等触发。如果内网自研 Agent 不识别该字段，请关闭自动加载，改为手动 `@` 引用或斜杠命令。

---

## Phase 1：最小可用知识库冷启动（约 2 小时）

### 要做什么（只填这 4 样，别贪多）
1. **填写 `wiki/00-platform-invariants.md`（L0 宪法层，控制在 1 页以内）**
   - MCU/CPU 架构（单核/多核、是否带 Cache/TCM、小端/大端）。
   - 裸机大循环机制（各状态机如何轮转、单次 poll 耗时红线）。
   - 严禁项（如禁用 `malloc`、禁用递归、禁止在 poll 函数里忙等物理时序）。
   - 硬件拓扑规模（Channel / CE / LUN / Plane 数量、HW Queue 深度）。
   - 并发与中断边界（哪些 ISR 会修改共享状态、是否需要 Memory Barrier / Cache 操作）。
2. **填写 `wiki/30-verification/toolchain-and-ut.md`（验证层）**
   - Host 端单元测试/模拟器怎么编译运行（精确命令）。
   - 静态分析/编译告警命令（如 `-Wall -Wextra -Werror`、MISRA/PC-lint/clang-tidy）。
   - 如何查看 ROM/SRAM/栈深占用（如 `.map` 文件路径、脚本命令）。
3. **填写 `wiki/10-architecture/glossary-mapping.md`（词典层，先写最常改的 1 个模块）**
   - 列出 10~20 个你们团队内部简称、FTL 术语、控制器模块名与 NAND 规范术语的对应关系，并注明对应 `.c`/`.h` 文件路径。
4. **更新 `INDEX.md`**
   - 确保 `INDEX.md` 不超过 40 行，每行只写：`文件路径 | 何时查阅`。

### 完成检查
运行一次零依赖体检脚本：
```bash
python3 scripts/kb_lint.py docs/agent-kb
```
确保零断链、零缺失出处报错。

---

## Phase 2：用 `/distill-spec` 消化首批核心资料（第 1 周）

### 要做什么
1. 把原始资料放进 `docs/agent-kb/raw/`（**只读，禁止 AI 修改**）：
   - 芯片 TRM / 后端软硬件设计说明
   - 正在使用的 NAND Spec PDF
   - 寄存器位域表（CSV / JSON / XML）
   - 芯片 Errata 文档
2. **寄存器表不进 Wiki**：确保 CSV/JSON 表格式干净，直接用 `scripts/query_reg.py` 按关键词精确查询。
3. **分章节调用 `/distill-spec`**（切忌一次性塞进 300 页 PDF）：
   - 优先蒸馏 3 块最易出 Bug 的内容：
     1. 控制器能力边界与已知 Errata → `wiki/10-architecture/hw-controller-and-errata.md`
     2. FTL-Backend 接口契约、Queue/Token 与错误码 → `wiki/10-architecture/ftl-backend-contract.md`
     3. 当前 NAND 颗粒的 **合法/非法命令序列、Suspend/Resume 规则、Multi-plane 限制、Read Retry 参数、所有 Footnote/Caution 例外** → `wiki/20-nand-cards/vendor-xxx.md`
4. **人工抽检（必做）**：每次蒸馏完新卡片，花 2~5 分钟核对每条硬约束后面的 `[文档名 §章节 p.页码]`，确认没有数字抄错或漏看脚注，再 `git commit`。

---

## Phase 3：日常工作流固化与迭代（第 2 周起）

### 标准开发闭环
```text
[新芯片/新颗粒/新文档]
    └── /distill-spec  ──(人工核对)──► commit 进 wiki/

[遇到模糊需求 / 诡异性能抖动 / 跨颗粒适配]
    └── /reframe  ──(人工删减无用术语)──► /sharpen  ──► 动手编码 + Host 原型/故障注入

[需求已非常清晰，直接动手前]
    └── /sharpen  ──► 确认验证不变量与边界  ──► 动手编码

[复杂状态机写完 / 提 PR 前]
    └── /fsm-audit（状态机矩阵查漏） + /fw-review（diff 底层硬约束反向审查）

[修完难缠 Bug 后]
    └── 手动或让 AI 追加 4 行记录进 wiki/30-verification/postmortems-invariants.md
```

### 按月维护（10 分钟）
1. 运行 `python3 scripts/kb_lint.py docs/agent-kb`，清理断链、过期卡片或缺失溯源的条目。
2. 用 `eval-template/benchmark-cases.md` 里积累的 3~5 个真实考题，按 [`04-intranet-tuning-playbook.md`](04-intranet-tuning-playbook.md) 微调一次 `SKILL.md`。
3. 检查 `SKILL.md` 是否变胖：任何单个 Skill 超过 ~350~400 词（英文）或 ~600 字（中文）时，立刻把里面夹带的“硬件事实”剥离回 `wiki/`。
