# 历史 Bug 复盘与状态机不变量清单

> Metadata:
> - `Applies-To`: `<项目名>`
> - `Last-Verified`: `YYYY-MM-DD`
>
> 每修完一个难缠的后端 Bug，花 3 分钟追加 4 行。积累 15~20 条后，`/reframe`、`/sharpen`、`/fw-review` 的准确率会显著提升。

## 记录模板
```markdown
### [PM-XXX] 简短标题（模块 / 日期）
- **症状**：<表面现象>
- **根因**：<真正原因，含触发时序>
- **不变量**：<永远必须成立的条件>
- **检查点**：`<以后改代码、跑 /fw-review 或写 FPGA 模块验证用例时怎么防复发>`
```

---

### [PM-000] （示例，填写真实记录后可删除）
- **症状**：连续高密度读时，挂起中的写请求偶发超时卡死。
- **根因**：Suspend 计数未在“达上限前强推 Resume”分支清零，且跨 Plane 读错误路径漏了 Resume 触发。
- **不变量**：任意进入 Suspended 状态的 Die，在有限次读或超时后必回到 Active/Idle；达最大 Suspend 次数时禁止再次 Suspend。
- **检查点**：FPGA 模块验证（或状态机测试）必须覆盖“连续读洪峰 + 达最大 Suspend 次数 + Suspend 期间读错 + Reset”。
