# UFS 后端裸机固件 AI 工程套件 (`ufs-backend-ai-kit`)

一套专为 **UFS 存储控制器 NAND 后端（Backend / NFC）裸机 C 固件工程师** 打造的离线/内网 AI 辅助工程套件。

它基于开源工程工作流套件 [`backnotprop/pstack`](https://github.com/backnotprop/pstack) 的 `/reframe` 和 `/sharpen` 改造而来，并配套了面向硬件规格书与裸机大循环架构的 **LLM Wiki 知识库模板**、**辅助校验脚本** 与 **内网调优手册**。

> 核心原则：**Skill 只存“思考流程、硬约束和查表路由”，LLM Wiki 知识库才存“硬件事实、协议细节和历史经验”。**

---

## 一、核心架构（为什么不是纯 RAG？）

对于 UFS 后端裸机固件，推荐采用 **“三件套”混合架构**：

1. **LLM Wiki（主干，纯 Markdown + Git）**：把 NAND Spec、控制器 TRM、Errata、接口契约和历史 Bug 提前蒸馏成结构化互链卡片。可 `git diff` 审计、可强制溯源页码章节、不会切碎表格和脚注。
2. **精确脚本检索（[`scripts/query_reg.py`](scripts/query_reg.py)）**：寄存器位域表、命令码表、精确时序 CSV/JSON 用确定性脚本查，绝不用向量检索猜地址。
3. **可选轻量 RAG（仅兜底）**：仅当你有几千个历史 Bug 单或海量冷门原始 PDF 条款需要“找线索”时才外挂使用，且不得直接凭 RAG 摘要改状态机代码。

---

## 二、目录结构

```text
ufs-backend-ai-kit/
├── README.md                                  # 本文件：总览与快速开始
├── docs/
│   ├── 01-deployment-guide.md                 # 完整步骤：从 0 到 1 在内网部署
│   ├── 02-pitfalls-and-troubleshooting.md     # 常见问题处理 + 架构漏洞与防范
│   ├── 03-skill-limitations.md                # 每个 Skill 自身缺陷与规避策略
│   ├── 04-intranet-tuning-playbook.md         # 内网用 AI 微调 Skill 的 4 步法 + Meta-Prompt
│   ├── 05-existing-sqlite-wiki-integration.md # 接入已有 SQLite 版 LLM Wiki 与外部 index 的方法
│   └── 06-fpga-hal-test-framework.md          # FPGA 真硬件 HAL 二次封装测试框架 AI 友好化指南
├── skills/                                    # 全部设为手动触发，不污染日常上下文
│   ├── reframe/                               # 写前定性：鉴别诊断 + 专业术语 + 底层边界
│   ├── sharpen/                               # 写前做深：一手依据 + 实验/板级打点 + 验收
│   ├── distill-spec/                          # 离线建库：把 NAND Spec/TRM 蒸馏成防错卡片
│   ├── distill-test-api/                      # 接口规范：扫描 HAL 测试封装层生成 AI 可用 API 规范
│   ├── fsm-audit/                             # 写后审计：裸机状态机二维矩阵完备性检查
│   └── fw-review/                             # 合入审查：硬约束、竞态、Cache/Errata 反向挑刺
├── fpga-test-template/                        # FPGA 片上真硬件验证参考模板（无 Mock）
│   ├── tc_contract.h                          # 自注册用例契约与 [TC_*] 日志协议宏
│   ├── tc_golden_example.c                    # 只调封装层的异步用例 + 参数矩阵黄金样板
│   └── parse_tc_log.py                        # 零依赖 Python 串口日志解析与失败包提取器
├── kb-template/                               # 复制到你们固件仓库的 docs/agent-kb/ 使用
│   ├── INDEX.md                               # 知识库路由总索引（<40 行）
│   ├── raw/                                   # 只读原始层（PDF/TRM/寄存器 CSV）
│   └── wiki/                                  # AI 编译 + 人工把关层（L0~L3）
├── eval-template/
│   └── benchmark-cases.md                     # 内网优化 Skill 用的微型考题集模板
└── scripts/
    ├── kb_lint.py                             # 零依赖 Python：检查断链、缺出处、INDEX 同步
    └── query_reg.py                           # 零依赖 Python：精确查询 CSV/JSON 寄存器表
```

---

## 三、明天带进内网怎么快速开始？（2 小时冷启动）

> [!TIP]
> 如果你内网**已经有 SQLite 版 LLM Wiki 和外部 `index` 指导层**，不要另建第二套空库，直接先看 [`docs/05-existing-sqlite-wiki-integration.md`](docs/05-existing-sqlite-wiki-integration.md)（15~30 分钟即可接通）。

1. **复制知识库模板**：把 `kb-template/` 复制到你的固件代码仓库，改名为 `docs/agent-kb/`（或建独立内部文档仓）。
2. **安装 Skills**：
   - 推荐先装前 3 个：`skills/reframe`、`skills/sharpen`、`skills/distill-spec`。
   - 根据你们内网用的 Agent 放到对应目录（如 `.claude/skills/`、`.codex/skills/`、`.cursor/skills/` 或直接贴入内网助手提示词）。
   - 跑顺 1~2 周后再按需启用 `fsm-audit` 和 `fw-review`。
3. **填好最小 3 个文件**（不要一上来写满）：
   - `wiki/00-platform-invariants.md`（1 页：CPU/大循环/禁用动态内存/拓扑规模）
   - `wiki/30-verification/toolchain-and-ut.md`（怎么编 Host UT、怎么跑静态检查）
   - `INDEX.md`（列出目前填好的文件路由）
4. **用 `/distill-spec` 蒸馏 1 份最常用的材料**（比如当前项目的 NAND 颗粒 Suspend/Retry 章节或芯片 Errata），人工核对一遍后提交 Git。
5. **找 1 个真实任务串联试跑**：
   ```text
   /reframe <贴源码路径和你的大白话需求>
   → 人工扫一眼删掉不需要的术语/候选方向
   → /sharpen <确认后的需求>
   → 按产出的 Prompt（Host 原型/验证不变量）开始实现
   ```
6. **详细步骤、避坑、缺陷与调优方法**，按顺序阅读 `docs/` 下 4 份文档即可。

---

## 四、致谢与来源

- `reframe` 与 `sharpen` 的方法论原型来自开源项目 [`backnotprop/pstack`](https://github.com/backnotprop/pstack)（上游 `cursor/plugins/pstack`，MIT License）。
- 知识库三层架构借鉴了 LLM Wiki（`raw/` → `wiki/` → `INDEX`）的预编译互链知识库范式。
- 本仓库所有脚本仅依赖 Python 3 标准库，无任何外部网络或第三方包依赖，可直接用于完全隔离的内网研发环境。
