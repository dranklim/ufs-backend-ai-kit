# AGENTS.md（UFS 裸机固件 / FPGA 验证仓库最小规则模板）

> 复制到你的内网固件或验证仓库根目录（若用 Cursor 可同步存为 `.cursorrules`），控制在 25 行以内。

1. **运行环境铁律**：裸机 C（Super-loop 轮转非阻塞状态机），**严禁动态内存（`malloc`/`free`）、严禁递归、严禁大栈局部数组（如 `char buf[128]`）、严禁在 `poll/step` 内写无界 `while(!done)` 忙等**。
2. **知识与真相源**：
   - 架构、接口契约、硬件 Errata 与颗粒约束：先查 `<填你的外部 index 路径 或 docs/agent-kb/INDEX.md>`；
   - 若 `docs/agent-kb/wiki/` 顶部标有 `AUTO-GENERATED READ-ONLY MIRROR FROM SQLITE`，**严禁直接修改导出的 `.md`**（必须改 SQLite 真相源）；
   - `raw/` 原始文档区绝对只读，严禁修改。
3. **寄存器与命令码零容忍**：严禁凭记忆猜寄存器地址、位域（尤其 W1C 位）或 NAND 命令码；必须调用 `python3 <路径>/query_reg.py <regs.csv|json> <关键字> --exact` 查实，查不到标 `【待人工核对 Spec】`。
4. **模块验证分层（仅 FPGA 验证工程适用）**：新增测试用例必须一用例一文件、只准调用 `test-api-spec.md` 中绿桶 `[OK]` 封装接口，必须包含 64 位防溢出超时、`[TC_START/FAIL/DUMP/RESULT]` 全路径日志及 `teardown()` 安全复位。
5. **编译门禁**：任何 C 代码改动完成后，必须跑通仓库编译与 `-Wall -Wextra -Werror` 静态检查。
