# UFS 后端裸机固件 AI 工程套件 (`ufs-backend-ai-kit`)

面向 **UFS 存储控制器 NAND 后端（Backend / NFC）裸机 C 固件工程师** 的离线/内网 AI 辅助工程套件。

仓库已拆为 **3 个清晰分区**，其中 **`shared/`** 和 **`track-b-fpga-test/`** 均为**完全独立、零外部依赖、可单独打包分享**的套件：

```text
ufs-backend-ai-kit/
├── shared/                # 【独立可分享 · 知识底座】SQLite Wiki 接入、KB 模板、distill-spec、脚本
├── track-a-firmware/      # 【A 线】正式固件后端开发（裸机 C 状态机，搭配 shared/ 使用）
└── track-b-fpga-test/     # 【独立可分享 · B 线】FPGA 片上模块验证（零外部依赖，可单独分享）
```

---

## 一、明天怎么拿？（一眼看懂）

| 你要拿去干什么？ | 只需要拿哪些目录 | 先读哪个入口 |
| :--- | :--- | :--- |
| **只分享/部署硬件知识底座（Wiki + Spec 蒸馏 + 查表）** | **只需 `shared/`**（完全独立，可直接分享） | [`shared/README.md`](shared/README.md) |
| **正式固件后端工程（A 线）** | `shared/` + `track-a-firmware/` | [`track-a-firmware/README.md`](track-a-firmware/README.md) |
| **FPGA 模块验证工程（B 线）** | **只需 `track-b-fpga-test/`**（完全独立，可直接分享） | [`track-b-fpga-test/README.md`](track-b-fpga-test/README.md) |

> 建议节奏：**不要同一天两条线同时大改**。先跑通你这周最急的那一条线，顺手后再开另一条。

---

## 二、6 个 Skill 速查口诀

| 归属 | 你遇到什么情况 | 喊哪个 Skill |
| :--- | :--- | :--- |
| **共用** | 拿到新芯片文档 / 新 NAND Spec / 新 Errata | **`/distill-spec`**（`shared/skills/distill-spec/`） |
| **A 线** | 想法模糊 / 遇诡异现象说不清叫啥 | **`/reframe`**（`track-a-firmware/skills/reframe/`） |
| **A 线** | 需求清楚，动手改代码前 | **`/sharpen`**（`track-a-firmware/skills/sharpen/`） |
| **A 线** | 写完/改完复杂裸机状态机 | **`/fsm-audit`**（`track-a-firmware/skills/fsm-audit/`） |
| **A 线** | 提测 / 合入 `git diff` 前 | **`/fw-review`**（`track-a-firmware/skills/fw-review/`） |
| **B 线** | 扫描现有 HAL 测试封装层，出规范 + 绿/黄/红分桶 | **`/distill-test-api`**（`track-b-fpga-test/skills/distill-test-api/`） |

---

## 三、共用底座 (`shared/`) 含什么

- `shared/AGENTS.template.md`：复制到内网仓库根目录的 20 行硬规则模板（兼容 `.cursorrules`）
- `shared/docs/01-existing-sqlite-wiki-integration.md`：接入已有 SQLite 版 LLM Wiki 与外部 `index` 的指南
- `shared/kb-template/`：LLM Wiki 三层目录模板（`INDEX.md` + `raw/` 只读 + `wiki/`）
- `shared/skills/distill-spec/`：离线蒸馏 NAND Spec / TRM / Errata 约束卡
- `shared/scripts/export_sqlite_to_wiki.py`：零依赖 Python 3 SQLite → 只读 Markdown 镜像单向导出器（带 `--inspect`）
- `shared/scripts/kb_lint.py`：零依赖 Python 3 Wiki 体检脚本
- `shared/scripts/query_reg.py`：零依赖 Python 3 寄存器 CSV/JSON 精确查表脚本（带 `--exact` 与截断告警）

---

## 四、致谢

- `reframe` 与 `sharpen` 方法论原型来自开源项目 [`backnotprop/pstack`](https://github.com/backnotprop/pstack)（MIT License）。
- 本仓库所有脚本仅依赖 Python 3 标准库，无任何外部网络或第三方依赖，可直接用于隔离内网。
