# Track A：正式固件后端开发（UFS 裸机 C 状态机）

本目录只服务于**正式固件 Backend 开发**（与 B 线 FPGA 模块验证分开挂载）。  
使用时配合仓库根目录下的 **`../shared/`** 共用底座。

## 目录内容

- `docs/`
  - [`01-deployment-guide.md`](docs/01-deployment-guide.md)：完整部署与实施步骤（Phase 0 ~ Phase 3）
  - [`02-pitfalls-and-troubleshooting.md`](docs/02-pitfalls-and-troubleshooting.md)：常见问题处理 + 6 大架构漏洞与防范
  - [`03-skill-limitations.md`](docs/03-skill-limitations.md)：各 Skill 自身缺陷与规避策略
  - [`04-intranet-tuning-playbook.md`](docs/04-intranet-tuning-playbook.md)：内网用 AI 微调 Skill 的 4 步法 + Meta-Prompt
- `skills/`（全部手动触发，零日常上下文占用）
  - `reframe/`：写前定性（鉴别诊断 + 专业术语 + 底层硬约束）
  - `sharpen/`：写前做深（一手依据 + 验证不变量 + 决策边界）
  - `fsm-audit/`：写后审计（裸机状态机二维完备性矩阵）
  - `fw-review/`：合入前审查（并发/ISR/Cache/Errata 反向挑刺）
  - *（别忘了同时挂 `../shared/skills/distill-spec/`）*
- `eval-template/benchmark-cases.md`：内网调优 Skill 用的 3~5 题考题集模板

## 明天 A 线最小落地顺序

1. 若你内网已有 **SQLite 版 LLM Wiki + 外部 `index`**：先看 [`../shared/docs/01-existing-sqlite-wiki-integration.md`](../shared/docs/01-existing-sqlite-wiki-integration.md)，**不要再另建第二套空库**。
2. 在正式固件工程里先挂 **`reframe` + `sharpen` + `distill-spec`** 这 3 个 Skill，把开头路由接到你的外部 `index`（或从 SQLite 导出的只读 `wiki/`）。
3. 拿 1 个真实后端需求试跑：`/reframe → 人工删减 → /sharpen`。
4. 跑顺 1~2 周后，再按需加上 `fsm-audit` 和 `fw-review`。
