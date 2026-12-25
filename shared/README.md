# 硬件知识底座与 Spec 蒸馏包（`shared/` · 独立可分享版）

本目录是**完全独立、零外部依赖**的硬件/固件知识底座套件，**可直接单独打包分享给其他固件或验证同事**，不依赖本仓库其它目录。

适用于：**裸机 C / 存储控制器 / 嵌入式研发团队**，用来把 NAND Spec、控制器 TRM、硬件 Errata 和寄存器表整理成 **AI 可审计、可溯源、不编造** 的知识库（支持纯 Markdown + Git，也原生支持从已有 SQLite 版 LLM Wiki 单向导出只读镜像）。

---

## 一、目录结构

```text
shared/
├── README.md                                  # 本文件：独立使用与分享入口
├── AGENTS.template.md                         # 复制到内网代码仓根目录的 20 行硬规则模板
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
    ├── export_sqlite_to_wiki.py               # 零依赖 Python 3：SQLite → 只读 Markdown 镜像导出器
    ├── kb_lint.py                             # 零依赖 Python 3：检查断链、缺出处、占位符、INDEX 同步
    └── query_reg.py                           # 零依赖 Python 3：精确查询 CSV/JSON 寄存器表（含截断告警）
```

---

## 二、4 步快速落地（拿来即用）

1. **环境预检（1 分钟）**：确认 `python3 --version`（脚本兼容 Python 3.6+）；若寄存器表是 Excel `.xlsx` 或 IP-XACT `.xml`，先导出为 `.csv` 或 `.json`。
2. **导入知识库（二选一）**：
   - **已有 SQLite 版 LLM Wiki**：不要另建手写库！按 [`docs/01-existing-sqlite-wiki-integration.md`](docs/01-existing-sqlite-wiki-integration.md)，直接用 `python3 scripts/export_sqlite_to_wiki.py <wiki.db> --inspect` 查看表结构并单向导出只读镜像，或直接对接你的外部 `index`。
   - **从零新建**：把 `kb-template/` 复制到代码仓库并改名为 `docs/agent-kb/`，先填 `wiki/00-platform-invariants.md`（1 页以内）和 `INDEX.md`。
3. **安装 `/distill-spec` 分章节蒸馏文档**：一次投喂 10~25 页，生成带标准 `Applies-To / Source-Version / Last-Verified` 头部及 `[文档简称 版本 §章节 p.页码]` 出处的约束卡，人工抽检数字、十六进制码、极性/否定词和 Footnote 后再入库。
4. **用零依赖脚本兜底**：
   - 体检真实知识库：`python3 scripts/kb_lint.py <path-to-agent-kb>`（检查空白模板可加 `--allow-placeholders`）
   - 精确查寄存器：`python3 scripts/query_reg.py <regs.csv> <keyword> --exact`（绝不靠 RAG 或模型记忆猜地址）

---

## 三、自包含校验

- 本目录下所有 Python 脚本仅使用 **Python 3.6+ 标准库**，离线/隔离内网直接运行。
- 本目录内所有相对链接均只指向本目录内部文件，可直接 `zip` 或 `cp -r shared/` 单独分享。
