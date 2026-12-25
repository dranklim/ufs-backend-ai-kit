# 工具链、板级/桌面验证与静态分析（Toolchain & Verification）

> Metadata:
> - `Applies-To`: `<项目名>`
> - `Last-Verified`: `YYYY-MM-DD`

## 1. 固件编译与资源统计
- 正式固件编译命令：`<填写，如 make target=ufs_fw>`
- 静态 RAM / ROM / 栈深查看方式：`<填写，如 .map 文件路径、arm-none-eabi-size、-fstack-usage 统计脚本>`

## 2. FPGA 片上模块验证（主路径：真实芯片逻辑 + 真实颗粒）
- FPGA 测试镜像编译与烧录/运行命令：`<填写>`
- HAL 测试封装层规范位置：`<如 docs/test-api-spec.md（由 /distill-test-api 生成，禁止绕过封装层乱调底层 HAL）>`
- 上位机串口/JTAG 回归与日志解析命令：`<如 python3 track-b-fpga-test/template/parse_tc_log.py uart.log>`

## 3. 桌面纯 C 逻辑单测（可选：仅当仓库已有或验证纯算法/纯状态迁移时使用）
- 仓库是否已有 Host UT / 模拟器：`<无（勿让 AI 现造大型 Mock NAND 框架） / 有，编译命令为 ...>`
- 适用范围：`<例如：仅测位图分配、队列环形索引、纯状态转移表等与硬件时序无关的纯 C 逻辑>`

## 4. 静态分析与告警门禁
- 编译器告警选项：`<如 -Wall -Wextra -Werror -Wstack-usage=256>`
- 静态检查工具：`<如 clang-tidy / cppcheck / PC-lint / MISRA 检查命令>`
