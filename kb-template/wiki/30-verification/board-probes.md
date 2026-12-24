# 板级测量与打点规范（Board Probes）

> Metadata:
> - `Applies-To`: `<FPGA / ASIC 评估板>`
> - `Last-Verified`: `YYYY-MM-DD`

当某个参数依赖真实芯片/NAND 物理表现、无法靠 Host 模拟定夺时，AI 应按以下方式给出**最小上板测量方案**：

- 耗时测量：`<如 DWT/PMU Cycle Counter、硬件 Timer，换算公式与开销>`
- 波形关联：`<可用 GPIO 打点引脚说明 + 逻辑分析仪/示波器抓取点>`
- 固件 Tracepoint：`<环形 Trace Buffer 宏、事件 ID 命名规范、导出方式>`
- 常见物理必测项：真实 `tR`/`tPROG`/`tERS` 分布、Read P99/P99.9 尾延迟、ECC/Retry 触发率、总线利用率。
