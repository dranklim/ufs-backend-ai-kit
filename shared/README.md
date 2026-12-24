# 硬件知识底座与 Spec 蒸馏包（`shared/` · 独立可分享版）

本目录是**完全独立、零外部依赖**的硬件/固件知识底座套件，**可直接单独打包分享给其他固件或验证同事**，不依赖本仓库其它目录。

适用于：**裸机 C / 存储控制器 / 嵌入式研发团队**，用来把 NAND Spec、控制器 TRM、硬件 Errata 和寄存器表整理成 **AI 可审计、可溯源、不编造** 的知识库（支持纯 Markdown + Git，也支持接入已有 SQLite 版 LLM Wiki）。

---

## 一、目录结构

```text
shared/
├── README.md                                  # 本文件：独立使用与分享入口
├── docs/
│   └── 01-existing-sqlite-wiki-integration.md # 接入已有 SQLite 版 LLM Wiki 与外部 index 的指南
├── kb-template/                               # LLM Wiki 三层目录模板（可复制为 docs/agent-kb/）
│   ├── INDEX.md                               # 路由总索引（<40 行）
│   ├── raw/                                   # 只读原始资料区（PDF / TRM / 寄存器 CSV）
│   └── wiki/                                  # AI 编译 + 人工把关层（L0~L3）
├── skills/
│   └── distill-spec/                          # 将 NAND Spec / TRM / Errata 蒸馏为带出处约束卡
│       ├── SKILL.md
│       └── agents/openai.yaml
└── scripts/
    ├── kb_lint.py                             # 零依赖 Python 3：检查断链、缺出处、INDEX 同步
    └── query_reg.py                           # 零依赖 Python 3：精确查询 CSV/JSON 寄存器表
```

---

## 二、4 步快速落地（拿来即用）

1. **导入知识库（二选一）**：
   - **从零新建**：把 `kb-template/` 复制到你的代码仓库并改名为 `docs/agent-kb/`，先填 `wiki/00-platform-invariants.md`（1 页以内）和 `INDEX.md`。
   - **已有 SQLite 版 LLM Wiki**：不要另建空库，直接看 [`docs/01-existing-sqlite-wiki-integration.md`](docs/01-existing-sqlite-wiki-integration.md) 接通入口。
2. **安装 `/distill-spec` Skill**：把 `skills/distill-spec/` 放进你们的 Agent Skills 目录（或把 `SKILL.md` 正文贴给内网 AI）。
3. **分章节蒸馏原始文档**：一次投喂 10~25 页，生成带 `[文档简称 版本 §章节 p.页码]` 的约束卡，人工抽检数字、十六进制码、否定词和 Footnote 后再入库。
4. **用两个零依赖脚本兜底**：
   - 知识库体检：`python3 scripts/kb_lint.py <path-to-agent-kb>`
   - 寄存器精确查表：`python3 scripts/query_reg.py <regs.csv> <keyword>`（绝不靠 RAG 或模型记忆猜地址）

---

## 三、自包含校验

- 本目录下所有 Python 脚本仅使用 **Python 3 标准库**，离线/隔离内网直接运行。
- 本目录内所有相对链接均只指向本目录内部文件，可直接 `zip` 或 `cp -r shared/` 单独分享。
