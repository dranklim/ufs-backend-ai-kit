# Track B：FPGA 片上模块验证（HAL 二次封装层，无 Mock）

本目录只服务于 **FPGA 评估板片上模块验证工程**（独立测试镜像，链接正式固件异步非阻塞 HAL，并在上面做了二次抽象封装；与 A 线正式固件开发分开挂载）。  
使用时底层硬件约束（TRM / Errata / NAND 卡 / 寄存器 CSV）共用 **`../shared/`**。

## 目录内容

- `docs/`
  - [`01-fpga-hal-test-framework.md`](docs/01-fpga-hal-test-framework.md)：三层解耦原则、4 项微创改造、现有封装接口“绿/黄/红”三桶体检与老用例渐进策略
- `skills/`（手动触发）
  - `distill-test-api/`：扫描现有 HAL 测试封装层源码，自动提炼《测试接口规范》（`test-api-spec.md`）并完成绿/黄/红分桶
- `template/`（最小参考契约与工具，不要求推翻现有框架）
  - `tc_contract.h`：自注册用例契约（`setup / step / teardown`）+ `[TC_*]` 4 行结构化日志宏
  - `tc_golden_example.c`：只调封装层接口的非阻塞异步用例 + 参数矩阵黄金样板
  - `parse_tc_log.py`：零依赖 Python 3 串口日志解析器（统计 PASS/FAIL/TIMEOUT 并导出失败包供 AI 根因分析）

## 明天 B 线最小落地顺序

1. 跑一次 **`/distill-test-api`**，指向你们现有的 HAL 测试封装层源码目录，生成 `test-api-spec.md`。
2. 人工花 5 分钟把结果里的接口按 **绿 `[OK]` / 黄 `[WARN]` / 红 `[FORBIDDEN]`** 确认一遍（重点看 `[DOC-MISMATCH]`、`[RISK]`、异步配对、超时单位 `ms/us`）。
3. **不要批量重构老用例**：只挑 1~3 个最干净的老用例（单模块、Errata、多 Die 并发各 1 个）作为 AI 的黄金样板。
4. 把 `test-api-spec.md` 挂进你现有的外部 `index` / SQLite Wiki，开始让 AI 按白名单接口生成 **1 条新用例 + 1 张参数矩阵**。
5. 跑完 FPGA 回归后，用 `python3 template/parse_tc_log.py <uart_log.txt>` 提取失败包丢给 AI 定位根因。
