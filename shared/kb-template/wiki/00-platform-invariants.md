# L0 平台与裸机架构不变量（Platform Invariants）

> Metadata:
> - `Applies-To`: `<填写芯片代际 / 项目名>`
> - `Last-Verified`: `YYYY-MM-DD`
> - 约束：**保持在 1 页以内**，只写“绝对不能违背的硬事实”。

## 1. CPU 与运行模型
- 架构：`<例如：单核 Cortex-R / RISC-V / 小端 / 带 D-Cache>`
- 调度模型：裸机大循环（Super-loop）轮转调用各模块 `poll()` 状态机，**无 RTOS、无线程/信号量**。
- 耗时红线：单次状态机 `poll()` 函数严禁无界 `while` 或忙等物理时间；WCET 目标 `<例如：<= XX us>`。

## 2. 内存与编码禁令
- **严禁动态内存分配**（`malloc`/`calloc`/`free`）。
- **严禁递归调用**。
- 栈深上限：`<例如：主栈 <= X KB，中断栈 <= Y KB>`。
- 静态缓冲与 DMA Buffer 对齐要求：`<例如：Cache line 32B / 64B 对齐>`。

## 3. 硬件拓扑规模
- Channel 数：`<N>`
- CE / LUN / Die / Plane 拓扑：`<例如：2 CH × 2 CE × 2 LUN × 4 Plane>`
- 协议模式：`<ONFI x.x / Toggle x.x>`
- HW Queue / Sequencer 深度：`<填写>`

## 4. 中断与 Cache 一致性
- 会修改后端共享状态的 ISR 列表：`<列出 ISR 名称及共享标志/环形队列>`。
- 共享变量约束：`<例如：单生产者单消费者无锁队列 / 临界区关中断 / volatile + memory barrier>`。
- DMA 一致性：`<例如：CPU 写完描述符后 clean D-Cache + DSB；读 DMA 数据前 invalidate D-Cache>`。
