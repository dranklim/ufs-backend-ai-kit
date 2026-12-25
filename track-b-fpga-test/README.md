# FPGA 片上模块验证 AI 工程包（独立可分享版）

本目录是**完全独立、零外部依赖**的 FPGA 片上模块验证套件，**可直接单独打包分享给同事或挂载到验证工程中使用**，不依赖本仓库其它目录。

适用场景：**FPGA 评估板 + 独立裸机测试镜像（调用正式固件异步非阻塞 HAL，并在其上做了一层测试封装）+ UART/Python 自动化回归**。

---

## 一、目录结构

```text
track-b-fpga-test/
├── README.md                                # 本文件：独立使用与分享入口
├── docs/
│   └── 01-fpga-hal-test-framework.md        # 三层解耦原则、4 项微创改造、三桶体检与老用例策略
├── skills/
│   └── distill-test-api/                    # 扫描现有 HAL 测试封装层，生成规范并做绿/黄/红分桶
│       ├── SKILL.md
│       └── agents/openai.yaml
├── template/                                # 最小参考契约与工具（不要求推翻现有框架）
│   ├── README.md
│   ├── tc_contract.h                        # 自注册用例契约（setup/step/teardown）+ [TC_*] 日志宏
│   ├── tc_golden_example.c                  # 黄金样板 #1：单/多 Plane 参数矩阵非阻塞用例
│   ├── tc_multi_die_stress_example.c        # 黄金样板 #2：多 CH/CE/LUN(Die) N 槽位并发压力用例
│   ├── tc_runner_example.c                  # 参考裸机调度 Runner + GNU ld KEEP 链接段写法
│   └── parse_tc_log.py                      # 零依赖 Python 3.6+ 串口日志解析与零假绿校验器
└── scripts/
    └── query_reg.py                         # 零依赖 Python 3.6+ 寄存器 CSV/JSON 精确查表脚本
```

---

## 二、5 步快速落地（拿来即用）

1. **环境预检与导入 Skill**：确认 `python3 --version`（兼容 3.6+）；把 `skills/distill-test-api/` 放进你们的 Agent Skills 目录（或把 `SKILL.md` 正文贴给内网 AI）。
2. **按子模块扫描现有 HAL 封装层**：运行 `/distill-test-api`，**先指向 1 个核心封装子模块**（不要一次性塞入整个仓库），产出带 `HAL-Git-SHA` 版本戳的 `test-api-spec.md`。
3. **人工 5 分钟“三桶”确认**：
   - **绿桶 `[OK]`**：直接进白名单，一行不改；
   - **黄桶 `[WARN]`**：不动老代码，只在规范里写清禁忌、单/多槽位可重入性、配对顺序、Cache 责任和超时单位（`ms/us`）；
   - **红桶 `[FORBIDDEN]`**：无界忙等/漏清理/踩 Errata，补安全兄弟接口或禁止 AI 在新用例中调用。
4. **选 1~3 个黄金样板（不重构老用例）**：从已有且在 FPGA 上跑通的老用例里，按“单模块功能、Errata、多 Die 并发”各挑 1 个（或参考 `template/tc_golden_example.c` 与 `tc_multi_die_stress_example.c`）。
5. **闭环生成与回归定位**：
   - 写新用例：只准调用 `test-api-spec.md` 里的绿桶 `[OK]` 接口 + 遵守 `template/tc_contract.h`（每个开始的子用例在 PASS/FAIL/TIMEOUT 路径都必须输出 `[TC_RESULT]`）；
   - 查寄存器：用 `python3 scripts/query_reg.py <regs.csv> <keyword> --exact` 精确查，禁止 AI 靠记忆猜；
   - 看失败日志：用 `python3 template/parse_tc_log.py <uart_log.txt>`（支持带时间戳/ANSI 颜色、多 Die 交错日志，板子卡死/漏结果一律非零报错）提取失败包喂给 AI 定位根因。

---

## 三、自包含校验

- 本目录下所有 Python 脚本仅使用 **Python 3.6+ 标准库**，离线/隔离内网直接运行。
- 本目录内所有相对链接均只指向本目录内部文件，可直接 `zip` 或 `cp -r track-b-fpga-test/` 单独分享。
