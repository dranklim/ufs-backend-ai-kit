# NAND 颗粒约束卡模板：`vendor-<厂商>-<代际>.md`

> Metadata:
> - `Vendor-Gen`: `<厂商 / 颗粒型号 / 容量 / Die 代际>`
> - `Source-Version`: `<Spec 文件名 + 版本号>`
> - `Protocol`: `<ONFI x.x / Toggle x.x>`
> - `Last-Verified`: `YYYY-MM-DD`
>
> **每条硬约束结尾必须附 `[文档简称 版本 §章节 p.页码]`，查不到标 `【待人工核对 Spec】`。**

## 1. 合法 / 非法命令序列（与通用规则的差异）
- `<规则>` `[Spec vX.X §X.X p.XX]`

## 2. 并发、Multi-plane 与地址对齐限制
- `<规则>` `[Spec vX.X §X.X p.XX]`

## 3. 硬阈值与计数上限
- 最大 Program Suspend 次数：`<数值>` `[Spec vX.X §X.X p.XX]`
- 最大 Erase Suspend 次数：`<数值>` `[Spec vX.X §X.X p.XX]`
- Read Retry 步数与退出/恢复要求：`<数值与流程>` `[Spec vX.X §X.X p.XX]`

## 4. Footnote / Note / Caution 例外条款（高危！）
- **推翻/收窄的规则**：`<说明>` → **例外内容**：`<原文核心语义>` `[Spec vX.X §X.X p.XX Note X]`

## 5. 人工快速核验清单
- [ ] 核对本卡所有十六进制命令码与十进制上限
- [ ] 核对所有“禁止 / 不得 / 仅限”否定词与前置模式（SLC/TLC/QLC）
- [ ] 核对第 4 节 Footnote 是否完整
