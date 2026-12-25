# 01. 完整部署与实施指南（Track A 正式固件）

本指南面向完全离线/内网的 UFS 后端裸机 C 固件研发环境，分为 4 个阶段，强调 **“最小可用 → 边用边长”**，避免一上来陷入庞大文档工程。

> [!TIP]
> 若你们内网**已经**把 LLM Wiki 固化在 SQLite 中并配有外部 `index` 指导层，**严禁再建第二套手写 `docs/agent-kb/`**！请跳过 Phase 1 的手建目录步骤，直接按 [`../../shared/docs/01-existing-sqlite-wiki-integration.md`](../../shared/docs/01-existing-sqlite-wiki-integration.md) 用 `export_sqlite_to_wiki.py` 单向导出只读镜像或直接走你的外部 `index`。

---

## Phase 0：5 分钟环境预检与准备

### 要做什么
1. 将本仓库完整拷贝/解压到研发内网环境。
2. **跑 3 项环境摸底**：
   - `python3 --version`：本套件全部脚本已兼容 **Python 3.6+**（含 RHEL/CentOS 7 老研发机），零第三方依赖。
   - **确认寄存器表格式**：若原始寄存器表是 Excel `.xlsx` 或 IP-XACT `.xml`，先导出为 `.csv` 或 `.json` 供 `shared/scripts/query_reg.py` 精确检索。
   - **确认内网 AI 工具形态**：
     - **形态 A（推荐）：支持读写本地文件的 Coding Agent**（Claude Code、Cursor、Codex、OpenCode、自研 CLI Agent）。
     - **形态 B：内网 Web 聊天框 + 知识库上传平台**（无法直接读代码仓库）。

### 目录挂载（首次只装 3 个核心 Skill！）
- 若无现成 SQLite Wiki：将 `shared/kb-template/` 复制到固件仓库的 `docs/agent-kb/`。
- 将 [`../../shared/AGENTS.template.md`](../../shared/AGENTS.template.md) 复制为固件仓库根目录的 `AGENTS.md`（或 `.cursorrules`）并填入你的路径。
- **形态 A**：**首批只复制 3 个核心 Skill** 到 Agent 的 Skills 目录（`track-a-firmware/skills/reframe`、`track-a-firmware/skills/sharpen`、`shared/skills/distill-spec`）；跑顺 1~2 周后再加入 `fsm-audit` 和 `fw-review`。
- **形态 B**：在 Web 助手平台上分别建立“系统指令”（粘贴对应 `SKILL.md` 正文）和“知识库”（**只上传蒸馏后的 `wiki/` Markdown，不要混传几百页原始 PDF**）；查寄存器时在本地终端跑 `query_reg.py` 把输出贴进对话。

> [!IMPORTANT]
> 所有 Skill 默认都带有 `disable-model-invocation: true`（及 `agents/openai.yaml` 的 `allow_implicit_invocation: false`），平时**零上下文占用**。若内网旧版 IDE/自研 Agent 不识别该字段，请勿放入自动全局加载目录，改为手动 `@` 引用文件或自定义斜杠命令。

---

## Phase 1：最小可用知识库冷启动（约 2 小时，仅无 SQLite Wiki 时执行）

### 要做什么（只填这 4 样，别贪多）
1. **填写 `wiki/00-platform-invariants.md`（L0 宪法层，控制在 1 页以内）**
   - MCU/CPU 架构、裸机大循环机制、单次 `poll()` WCET 红线；
   - 严禁项（禁 `malloc`、禁递归、禁大栈局部数组、禁 `poll` 内忙等）；
   - 硬件拓扑规模（CH / CE / LUN / Plane、HW Queue 深度）；
   - 中断与 DMA Cache 一致性边界。
2. **填写 `wiki/30-verification/toolchain-and-ut.md`（验证工具链层）**
   - 正式固件编译、`-Wall -Wextra -Werror` 静态检查与 `.map`/栈深统计命令；
   - 现有 **FPGA 片上模块验证** 编译运行方式与封装层规范路径（若仓库无 Host 模拟器，明确写“无，勿现造大型 Mock NAND”）。
3. **填写 `wiki/10-architecture/glossary-mapping.md`（词典层，先写最常改的 1 个模块）**
   - 列出 10~20 个内部简称 ↔ FTL ↔ 控制器 ↔ NAND 标准词及 `.c/.h` 路径。
4. **更新 `INDEX.md`**（保持 ≤ 40 行，把所有 `YYYY-MM-DD` 填成真实核验日期）。

### 完成检查
```bash
python3 shared/scripts/kb_lint.py docs/agent-kb
```
确保零断链、零未填占位符警告。

---

## Phase 2：用 `/distill-spec` 消化首批核心资料（第 1 周）

1. 把原始 PDF/TRM/寄存器 CSV 放进 `raw/`（只读；**切勿执行 `chmod -R a-w raw/`** 以免破坏 `git checkout`，改用 `AGENTS.md` 约束、只读挂载或 Git `pre-commit` 钩子）。
2. **寄存器表不进 Wiki**：直接用 `python3 shared/scripts/query_reg.py <regs.csv> <关键字> --exact` 精确查询。
3. **分章节调用 `/distill-spec`**（一次 10~25 页），优先蒸馏：
   - 控制器能力边界与已知 Errata → `hw-controller-and-errata.md`
   - FTL-Backend 接口契约与错误码归属 → `ftl-backend-contract.md`
   - 当前 NAND 颗粒命令序列、Suspend/Retry 上限与 **Footnote/Caution 例外** → `vendor-<厂商>-<代际>.md`
4. **人工抽检（必做）**：核对十六进制命令码、十进制上限、位编号/极性与脚注出处无误后，写入 SQLite 真相源（或 `git commit`）。

---

## Phase 3：日常工作流固化与按月维护（第 2 周起）

```text
[新芯片/新颗粒/新文档]  ──► /distill-spec ──(人工核对)──► 写入真相源
[模糊需求 / 诡异症状]   ──► /reframe ──(人工删减)──► /sharpen ──► 编码 + FPGA/静态验证
[需求已非常清晰]        ──► /sharpen ──► 确认不变量与验收边界 ──► 编码 + 验证
[复杂状态机 / 提 PR 前] ──► /fsm-audit（状态机矩阵） + /fw-review（W1C/并发/Cache/Errata 挑刺）
[修完难缠 Bug 后]       ──► 追加 4 行不变量记录进 postmortems-invariants
```

### 按月维护（10 分钟）
1. 运行 `python3 shared/scripts/kb_lint.py docs/agent-kb` 清理断链与过期卡片。
2. 用 [`../eval-template/benchmark-cases.md`](../eval-template/benchmark-cases.md) 的 3~5 道真实考题，按 [`04-intranet-tuning-playbook.md`](04-intranet-tuning-playbook.md) 微创调优 `SKILL.md`。
3. 严控单份 `SKILL.md` 篇幅（正文建议 ≤ 800 中文字符），任何具体硬件参数一律剥离回知识库。
