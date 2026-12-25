# raw/ 只读原始资料区

这里存放未加工的原始真相源文档（**AI 只能读取，严禁修改**）：

- 芯片 TRM / 后端软硬件设计说明 PDF
- 各厂商 NAND Spec PDF
- 寄存器位域表 CSV / JSON（若原始为 Excel `.xlsx` 或 IP-XACT `.xml`，请先导出为 `.csv`/`.json`，再配合 `shared/scripts/query_reg.py` 精确查询，不要全表塞进 Wiki 或 RAG）
- 历史 Bug 分析原稿 / 波形截图说明

> 防误改提示：**不要**在 Git 工作区直接跑 `chmod -R a-w raw/`（会导致 `git checkout` / 切分支失败）。推荐在 `AGENTS.md` 中声明只读、在容器/沙箱中以 `:ro` 只读挂载，或加一条 3 行的 Git `pre-commit` 钩子拦截对 `raw/` 的修改。
> 保密提示：仓库 `.gitignore` 已默认屏蔽 `**/raw/*` 下的所有规格与数据文件，严禁向公网提交任何机密文档。
