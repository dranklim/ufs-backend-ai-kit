# 01. FPGA 片上 HAL 模块验证框架 AI 友好化改造指南

本指南针对以下已确认的真实研发形态：
- **硬件平台**：FPGA 评估板（真实芯片逻辑 + 真实颗粒）
- **工程形态**：独立编译的裸机测试镜像，链接正式固件的**异步非阻塞 HAL 层**
- **分层方式**：`正式固件 HAL` → **模块测试抽象封装层（Test API）** → `测试用例`
- **执行方式**：UART CLI 手动运行 + Python 上位机通过串口/JTAG 自动下发并判 PASS/FAIL
- **验证重点**：单模块功能与边界、硬件 Errata 复现与规避、多 CH/CE/LUN(Die) 并发压力

> 不要推翻现有框架，也不需要 Google Test 或 Mock。只需做以下 **4 项微创优化 + 1 个接口规范蒸馏步骤**，就能让 AI 稳定生成 C 测试用例、参数矩阵、Python 回归脚本和失败日志定位。

---

## 一、三层解耦原则（AI 生成用例不跑偏的核心）

```text
[正式固件 HAL 层]          hal_nfc_*.h/.c        （异步非阻塞、直接操寄存器）
        │
        ▼  ←── 仅由封装层调用（除非 Errata 专项用例明确放行）
[模块测试抽象封装层]        mt_hal_*.h/.c         （收口超时、校验、清理、并发槽位）
        │   ▲
        │   └── /distill-test-api 按子模块扫描提炼出《测试接口规范》（带 HAL-Git-SHA）
        ▼
[测试用例层]               tc_<mod>_<case>.c      （一用例一文件 + 参数矩阵表，只调封装层）
```

**为什么要让 AI 先分析封装层并生成《测试接口规范》？**
直接把几十个 `.c/.h` 甩给 AI 写用例，它极易：编造参数、漏掉异步配对的 `poll/cleanup`、把单槽位全局态接口当多 Die 可重入接口乱调、把 `ms` 当 `us`、或者绕过封装层直接调底层 HAL。  
先用 [`../skills/distill-test-api/SKILL.md`](../skills/distill-test-api/SKILL.md) 把封装层提炼成精简的 **`test-api-spec.md`**（顶部记录 `HAL-Git-SHA` 防正式固件 HAL 改版后静默过期），以后 AI 生成任何用例时只读这份规范 + 黄金样板即可。

---

## 二、在现有框架上的 4 个微创改造

### 改造 1：用例自注册 + 单文件隔离
- **一用例一文件**（`tc_<module>_<case>.c`），AI 新增用例时绝不修改公共分发代码。
- 统一生命周期契约（参考 [`../template/tc_contract.h`](../template/tc_contract.h) 与 [`../template/tc_runner_example.c`](../template/tc_runner_example.c)）：
  `setup()` → `step()`（非阻塞推进，返回 `RUNNING / PASS / FAIL / TIMEOUT / SKIP`）→ `teardown()`（无论成败必跑，若硬件复位失败返回 `<0` 立即熔断回归套件）。
- **链接器防裁剪注意**：若用 GCC 段注册（段名 `tc_registry` 不带前导点），务必在 `.ld` 链接脚本中加 `KEEP(*(SORT_BY_NAME(tc_registry)))`（写法见 `tc_runner_example.c` 顶部注释），防止 `--gc-sections` 把用例静默裁光。

### 改造 2：在“测试封装层”收口 4 个高危原语
1. **64 位防溢出硬超时 + `BUSY` 非阻塞退让**：严禁 `while (!done);` 死等，严禁 `timeout_ms * 1000u` 32 位乘法溢出，严禁在栈上分配大局部数组（Dump 缓冲一律 `static`）；
2. **标准数据 Pattern 与比对**：矩阵每行/每轮循环重新准备 Pattern（见 [`../template/tc_golden_example.c`](../template/tc_golden_example.c)）；
3. **多 CH/CE/LUN(Die) N 槽位并发调度骨架**：用槽位数组管理每 Die 独立 `in_flight` 与独立超时（见 [`../template/tc_multi_die_stress_example.c`](../template/tc_multi_die_stress_example.c)），防止 AI 退化成 1-in-flight 串行测试；
4. **失败现场快照 + 安全复位**：打印关键寄存器与命令 Trace，确保失败后板子能干净跑下一条回归。

### 改造 3：固化单行 `<192B` 的结构化串口日志协议（零假绿！）
统一输出以下前缀行（带 `id=` 防多 Die 交错串台，单行 `<192` 字节防裸机 `uart_printf` 截断，且**每个启动的子用例在 PASS/FAIL/TIMEOUT/SKIP 路径都必须输出 `[TC_RESULT]`**）：

```text
[TC_START]  id=<name> params=ch=<c>,ce=<e>,lun=<l>,plane=<p> seed=0x<hex>
[TC_FAIL]   id=<name> stage=<setup|submit|run|verify|watchdog> line=<N> err=<code> exp=0x<hex> act=0x<hex> ch=<c> ce=<e> lun=<l> plane=<p>
[TC_DUMP]   id=<name> kind=regs data=<...>
[TC_DUMP]   id=<name> kind=trace data=<...>
[TC_RESULT] id=<name> status=<PASS|FAIL|TIMEOUT|SKIP> time_us=<T>
```

配套零依赖解析器 [`../template/parse_tc_log.py`](../template/parse_tc_log.py)：支持剥离上位机时间戳与 ANSI 颜色、按 `id=` 聚合多 Die 交错日志，且遇到空日志、板子半路死机卡在 `[TC_START]` 或有 `[TC_FAIL]` 漏 `[TC_RESULT]` 时**一律返回非零退出码（杜绝 CI 假绿）**。

### 改造 4：用“参数矩阵表”替代复制粘贴的用例代码
对于 SLC/TLC 模式切换、跨 Plane/跨 Die 组合、边界对齐、Errata 触发条件，让 AI 生成 `const tc_param_t g_matrix[]` 配置表共用同一执行函数——省 FPGA 片上 ROM/RAM，也极易人工审查覆盖率。

---

## 三、回内网的 5 步落地顺序

1. **按子模块跑 `/distill-test-api`**：先挑 1 个核心封装子模块生成 `test-api-spec.md`，打上当前 `HAL-Git-SHA`。
2. **人工 5 分钟核验**：重点看异步配对、多 Die 槽位可重入性、DMA Cache 责任归属、超时单位（`ms` vs `us`）及 `[DOC-MISMATCH]`。
3. **挂进验证工程**：挑出 1~3 个最干净的老用例作黄金样板；查寄存器位域直接调本目录自带的 [`../scripts/query_reg.py`](../scripts/query_reg.py)（加 `--exact`）。
4. **让 AI 生成 1 条新用例 + 1 张参数矩阵**：要求“只调用 `test-api-spec.md` 中绿桶 `[OK]` 接口，遵守 `tc_contract.h` 全路径 `[TC_RESULT]` 与静态缓冲约束”。
5. **用 `parse_tc_log.py` 解析串口日志**：出现失败时把脚本提取的失败包连同 `test-api-spec.md` 与对应 Errata 丢给 AI 定位根因。

---

## 四、现有封装接口与老用例怎么处理？（不推翻重来）

### 1. 现有封装接口分“三桶”体检

| 分桶 | 特征 | 处理方式 |
| :--- | :--- | :--- |
| **绿桶 `[OK]`** | 语义清晰、边界明确、非阻塞或带硬超时、错误码清晰 | **一行不改**，直接作为 AI 生成新用例的合法白名单 |
| **黄桶 `[WARN]`** | 功能正常但易误用（`[DOC-MISMATCH]`、需成对调用、单槽位不可重入、`ms/us` 易混、对齐限制） | **不改老代码**，只在 `test-api-spec.md` 写清禁忌与合法调用序列 |
| **红桶 `[FORBIDDEN]`** | 无界 `while(!done);` 忙等、漏清理 FIFO/DMA/Die 锁、踩已知 Errata | 保留老接口不动；**要么**新增安全兄弟接口（如 `*_wait_timeout()`），**要么**在规范中禁止新用例调用 |

### 2. 已经写好的老测试用例
- **不要批量重构老用例**——已在 FPGA 验证通过的代码批量改只会引入新风险。
- 只挑 **1~3 个写得最干净的老用例**作为黄金样板；**老用例不动，新用例严格走新规范**。
