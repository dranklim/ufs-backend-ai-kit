# 硬件控制器能力边界与已知 Errata

> Metadata:
> - `Applies-To`: `<控制器 IP / 芯片 Rev>`
> - `Source-Version`: `<TRM / Errata 版本>`
> - `Last-Verified`: `YYYY-MM-DD`

## 1. HW Sequencer / DMA 能力边界
- 硬件自动完成的操作：`<例如：CMD/ADDR/DATA 序列、ECC、状态轮询>` `[TRM §章节]`
- 必须由固件软件接管的异常/边界：`<例如：Suspend/Resume 嵌套、Retry 表切换、超时强杀>` `[TRM §章节]`
- 寄存器/命令提交对齐与互斥限制：`<填写>` `[TRM §章节]`

## 2. 已知硬件坑（Errata）
> 格式：`[ERRATA-ID]` 现象 → 触发条件 → 固件规避方案（Workaround） → 出处 `[Errata 版本 §章节]`

- `[ERRATA-示例]` `<请替换为真实条目>` → `<触发条件>` → `<规避写法>` `[Errata v1.0 §2.1 p.4]`

## 3. 已废弃条款
- `[DEPRECATED]` `<若有旧版规避在 Rev B 修复，写明替代关系，勿直接删除导致混淆>`
