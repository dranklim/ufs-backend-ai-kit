# 工具链、Host 验证与静态分析（Toolchain & UT）

> Metadata:
> - `Applies-To`: `<项目名>`
> - `Last-Verified`: `YYYY-MM-DD`

## 1. 固件编译与资源统计
- 固件编译命令：`<填写，如 make target=xxx>`
- 静态 RAM / ROM / 栈深查看方式：`<填写，如 .map 文件路径或 size/stack 分析脚本>`

## 2. Host 端模拟器 / 单元测试
- Host UT 编译与运行命令：`<填写>`
- 现有 Mock NAND / 故障注入能力：`<支持哪些异常注入：Timeout / ECC Fail / P/E Fail / Reset / 乱序完成>`
- 新增最小 Host 测试应放在哪个目录：`<填写>`

## 3. 静态分析与告警门禁
- 编译器告警选项：`<如 -Wall -Wextra -Werror>`
- 静态检查工具：`<如 clang-tidy / cppcheck / PC-lint / MISRA 检查命令>`
