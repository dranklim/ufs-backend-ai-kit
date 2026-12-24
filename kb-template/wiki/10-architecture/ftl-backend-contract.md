# FTL ↔ Backend 接口契约

> Metadata:
> - `Applies-To`: `<项目名>`
> - `Source-Version`: `<设计文档版本>`
> - `Last-Verified`: `YYYY-MM-DD`

## 1. 请求与完成路径
- 请求描述符结构与生命周期：`<头文件/结构体名 + 谁分配谁回收>` `[文档 §章节]`
- 完成回调/完成队列顺序保证：`<保序 / 可乱序完成>` `[文档 §章节]`

## 2. 流控与背压（Backpressure）
- Queue / Token / Credit 上限与满队列行为：`<返回 BUSY / 阻塞在 FTL / 丢弃不允许>` `[文档 §章节]`

## 3. 错误码与责任归属
- 哪些错误由 Backend 内部吞掉并重试（如 Read Retry、Transient Timeout）？`<填写>` `[文档 §章节]`
- 哪些错误必须透传给 FTL（如 Uncorrectable ECC、Program/Erase Fail、Fatal HW Error）？`<填写>` `[文档 §章节]`
- 透传错误时 Buffer / Tag 的归还责任方：`<填写>` `[文档 §章节]`
