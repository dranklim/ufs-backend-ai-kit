# 通用 NAND 命令序列与并发规则

> Metadata:
> - `Applies-To`: `通用（厂商特例见同目录 vendor-*.md）`
> - `Last-Verified`: `YYYY-MM-DD`

## 1. 并发粒度与互斥
- Channel / CE / LUN / Die / Plane 各自允许并行或必须串行的操作：`<按实际协议填写>` `[Spec §章节]`

## 2. Suspend / Resume 通用状态约束
- Program Suspend 期间允许/禁止的命令子集：`<填写>` `[Spec §章节]`
- Erase Suspend 期间允许/禁止的命令子集：`<填写>` `[Spec §章节]`
- 是否允许嵌套 Suspend：`<通常否，请按 Spec 确认>` `[Spec §章节]`

## 3. Multi-plane / Cache 通用约束
- Multi-plane 操作地址一致性与失败语义：`<填写>` `[Spec §章节]`
- Cache Read/Program 期间对状态轮询与异常退出的要求：`<填写>` `[Spec §章节]`
