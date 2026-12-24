# 06. FPGA 片上 HAL 模块验证框架 AI 友好化改造指南

本指南针对以下已确认的真实研发形态：
- **硬件平台**：FPGA 评估板（真实芯片逻辑 + 真实颗粒）
- **工程形态**：独立编译的裸机测试镜像，链接正式固件的**异步非阻塞 HAL 层**
- **分层方式**：`正式固件 HAL` → **模块测试抽象封装层（Test API）** → `测试用例`
- **执行方式**：UART CLI 手动运行 + Python 上位机通过串口/JTAG 自动下发并判 PASS/FAIL
- **验证重点**：单模块功能与边界、硬件 Errata 复现与规避、多 CH/CE/LUN/Die 并发压力

> 不要推翻现有框架，也不需要 Google Test 或 Mock。只需做以下 **4 项微创优化 + 1 个接口规范蒸馏步骤**，就能让 AI 稳定生成 C 测试用例、参数矩阵、Python 回归脚本和失败日志定位。

---

## 一、三层解耦原则（AI 生成用例不跑偏的核心）

```text
[正式固件 HAL 层]          hal_nfc_*.h/.c        （异步非阻塞、直接操寄存器）
        │
        ▼  ←── 仅由封装层调用（除非 Errata 专项用例明确放行）
[模块测试抽象封装层]        mt_hal_*.h/.c         （收口超时、校验、清理、并发槽位）
        │   ▲
        │   └── /distill-test-api 自动扫描提炼出《测试接口规范》
        ▼
[测试用例层]               tc_<mod>_<case>.c      （一用例一文件 + 参数矩阵表，只调封装层）
```

**为什么要让 AI 先分析封装层并生成《测试接口规范》？**
直接把几十个 `.c/.h` 甩给 AI 写用例，它极易：编造参数、漏掉异步配对的 `poll/cleanup`、把 `ms` 当 `us`、或者绕过封装层直接调底层 HAL。  
先用 [`../skills/distill-test-api/SKILL.md`](../skills/distill-test-api/SKILL.md) 把封装层提炼成一份精简的 **`test-api-spec.md`**（放进你们现有 SQLite Wiki 或外部 `index` 里），以后 AI 生成任何用例时只读这份规范 + 1 份黄金样板即可。

---

## 二、在现有框架上的 4 个微创改造

### 改造 1：用例自注册 + 单文件隔离
- **一用例一文件**（`tc_<module>_<case>.c`），AI 新增用例时绝不修改公共分发代码。
- 统一生命周期契约（参考 [`../template/tc_contract.h`](../template/tc_contract.h)）：
  `setup()` → `step()`（非阻塞推进，返回 `RUNNING / PASS / FAIL / TIMEOUT`）→ `teardown()`（无论成败必跑：清 FIFO/DMA/恢复默认态）。
- 注册方式优先用 GCC 链接器段（`__attribute__((section(".tc_registry")))`）或独立清单 `tc_registry.inc`。

### 改造 2：在“测试封装层”收口 4 个高危原语
确保封装层（或配合 `tc_helpers`）把以下 4 件事包死，不让 AI 每次自己重写：
1. **带硬超时的异步推进**：严禁出现无界 `while (!done);` 把 FPGA 挂死；
2. **标准数据 Pattern 与比对**：全 0/全 1/`0x55AA`/PRBS/地址相关 Pattern + 逐 Byte/CRC 比对；
3. **多 CH/CE/LUN/Die 并发槽位调度骨架**：AI 只填操作类型、地址策略、并发深度、终止条件；
4. **失败现场快照 + 安全复位**：打印关键寄存器、最近 N 条命令 Trace，并确保失败后板子能继续跑下一条回归。

### 改造 3：固化 4 行结构化串口日志协议
统一使用以下 4 类前缀行（人眼可读，Python 零成本解析，AI 定位直接摘取 `[TC_FAIL]` + `[TC_DUMP]`）：

```text
[TC_START]  id=<name> params=<k=v,...> seed=<hex>
[TC_FAIL]   id=<name> stage=<setup|run|verify> line=<N> err=<code> exp=<hex> act=<hex> ch=<c> ce=<e> lun=<l> plane=<p>
[TC_DUMP]   regs=<...> trace=<...>
[TC_RESULT] id=<name> status=<PASS|FAIL|TIMEOUT> time_us=<T>
```

配套零依赖解析脚本：[`../template/parse_tc_log.py`](../template/parse_tc_log.py)。

### 改造 4：用“参数矩阵表”替代复制粘贴的用例代码
对于 SLC/TLC 模式切换、跨 Plane/跨 Die 组合、边界对齐、Errata 触发条件，让 AI 生成一张 `const tc_cfg_t g_matrix[]` 配置表，共用一个经审核的执行函数——省 FPGA 片上 ROM/RAM，也极方便人工 Review 覆盖度。

---

## 三、明天回内网的落地顺序（配合已有 SQLite Wiki + 外部 `index`）

1. **跑一次 `/distill-test-api`**：指向你们模块测试的 HAL 封装层目录，生成 `test-api-spec.md`。
2. **人工花 3~5 分钟核验**：重点看异步发起/完成配对、超时单位（`ms` vs `us`）、错误码、对齐要求以及它标出的 `[DOC-MISMATCH]` 和 `[RISK]`。
3. **挂进你们验证工程的目录或外部 `index`**：并挑出 1~3 个最标准的现有用例作为“黄金样板”（单模块、Errata、多 Die 并发各 1 个）；需要查寄存器位域时，直接调用本目录自带的 [`../scripts/query_reg.py`](../scripts/query_reg.py)。
4. **开始让 AI 按规范生成 1 条新用例 + 1 张参数矩阵**：要求“只调用《测试接口规范》里的封装接口，按黄金样板和 `[TC_*]` 日志格式写”。
5. **用 `parse_tc_log.py` 跑回归日志**：遇到 `FAIL/TIMEOUT`，直接把脚本吐出的 `[TC_FAIL] + [TC_DUMP]` 失败包丢给 AI，配合 `test-api-spec.md` 与对应 Errata/手册定位根因。

---

## 四、现有封装接口与老用例怎么处理？（不推翻重来）

### 1. 现有封装接口分“三桶”体检
跑完 `/distill-test-api` 后，人工花 5 分钟把所有接口分三桶拍板：

| 分桶 | 特征 | 处理方式 |
| :--- | :--- | :--- |
| **绿桶 `[OK]`** | 语义清晰、边界明确、不死等、错误码清晰 | **一行不改**，直接作为 AI 生成新用例的合法白名单 |
| **黄桶 `[WARN]`** | 功能正常但易误用（注释与 `.c` 不符、需成对调用、`ms/us` 易混、对齐限制） | **不改老代码**，只在 `test-api-spec.md` 写清 `[DOC-MISMATCH]` 和合法调用序列 |
| **红桶 `[FORBIDDEN]`** | 无界 `while(!done);` 忙等、漏清理 FIFO/DMA/Die 锁、踩已知 Errata | 保留老接口不动；**要么**新增安全兄弟接口（如 `*_wait_timeout()`），**要么**在规范中标为禁止新用例调用 |

### 2. 已经写好的老测试用例
- **不要批量重构老用例**——已在 FPGA 验证通过的代码批量改只会引入新风险。
- 只挑 **1~3 个写得最干净的老用例**（单模块功能、Errata、多 Die 并发各 1 个）作为 AI 的**黄金样板**。
- 采用渐进策略：**老用例不动，新用例严格走新规范**（白名单封装接口 + 硬超时 + `[TC_*]` 日志 + `teardown()`）。
