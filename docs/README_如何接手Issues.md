# 如何接手 Issues（给统筹的 5 分钟说明）

> 仓库：https://github.com/Lhfufu114514/starfall-local-server
> 所有任务都在 Issues 里，**不建 issue 就不算任务**。

---

## 一、现在库里有什么

| 内容 | 位置 | 说明 |
|---|---|---|
| 任务台账 | [issues_ledger.md](issues_ledger.md) | 19 条任务 + 3 个里程碑 + 状态列 |
| 19 个 issue | Issues 页 | 每条都含「背景 / 输入 / 输出 / 验收 / 截止 / 关联」 |
| 3 个里程碑 | Milestones | M1 流程落地 · M2 假服务端可登录 · M3 战斗闭环 |
| 标签 | Labels | `P0/P1/P2`、`关键路径`、`协议/服务端/资源/文档/协作`、`待认领/待验收` |
| 建单模板 | `.github/ISSUE_TEMPLATE/task.md` | 新建 issue 自动带五项必填 |
| 命名规范 | [产物命名规范.md](产物命名规范.md) | `{类型}_{模块}_{描述}_{版本}.{ext}` |
| Prompt 模板 | [prompt模板库.md](prompt模板库.md) | 协议/服务端/资源/文档 四类，直接复制用 |
| 产物目录 | `artifacts/{scripts,assets,docs,reports}/` | 所有产物只放这里 |

---

## 二、接手四步（网页就能做完，不需要装工具）

**第 1 步 · 认领**
Issues 列表 → 打开一条 → 右侧 `Assignees` 选自己 → 去掉 `待认领` 标签 → 状态变「进行中」。

**第 2 步 · 执行**
按 issue 里的「输入」准备材料，按「输出」产出；不同模型统一套 [prompt模板库.md](prompt模板库.md) 的模板，保证格式一致。

**第 3 步 · 交产物**
产物放进 `artifacts/` 对应子目录（命名见规范），commit 信息写 `#issue号 做了什么`；
然后在 issue 下评论一行：`产物：<路径>，完成度 xx%，剩余 <计划>`，并加 `待验收` 标签。

**第 4 步 · 验收**
主控按 issue 的「验收标准」逐条打勾 → 通过则关闭 issue；不通过则评论原因打回，执行人改完再加 `待验收`。

> 半成品也要交：只要按规范入库 + 写清完成度，允许别人接力。

---

## 三、状态只有一个来源

| 状态 | 怎么表示 |
|---|---|
| 待办 | 有 `待认领` 标签，无 assignee |
| 进行中 | 有 assignee，无 `待验收` |
| 待验收 | 有 `待验收` 标签 |
| 已完成 | issue 已关闭 |
| 已驳回 | 评论里写明原因，退回到「进行中」 |

台账 [issues_ledger.md](issues_ledger.md) 每日更新一次即可，不必实时。

---

## 四、三条硬规则（来自协作方案）

1. **责任唯一**：一条 issue 只有一个 assignee、一个验收人。
2. **口头派活无效**：任何人让你做的事，先在 Issues 里能找到对应条目，否则不认。
3. **到期熔断**：issue 的「截止」到了没完成 → 主控介入，二选一：加人或降级交付；不许静默延期。

另外：`关键路径` 标签的 6 条任务优先级最高，资源先给它们。

---

## 五、当前的关键路径（谁先做谁后做）

```
#5 补抓 1001 ─┐
#8 重录 40 条 ─┴─→ #11 登录链 ─→ #19 M2 验收
#12 战斗闭环（不依赖登录链，可并行开工）
```

其余任务（#6/#7 补抓、#9 修 patch_seq、#10 推送改应答、#13 命令骨架、#14 .dsp 登录、#15 发布包、#16 wiki 图、#17 日服包、#18 口径修正）互不阻塞，可随时插入。

---

## 六、明天第一次站会建议只定三件事

1. 谁来当**主控**（拆活 + 验收 + 熔断决策）
2. 6 条关键路径任务分别给谁（`#5 #8 #11 #12 #19` + `#19` 的验收人）
3. 每天站会时间（10 分钟，三句话：昨天完成 / 今天计划 / 阻塞）

定完把 assignee 一改、`待认领` 去掉，流程就转起来了。

---

## 七、常用命令（可选，网页操作可跳过）

```bash
# 看全部任务
gh issue list --repo Lhfufu114514/starfall-local-server --limit 30

# 只看关键路径
gh issue list --repo Lhfufu114514/starfall-local-server --label 关键路径

# 认领（把 5 换成 issue 号，@me 换成你的账号）
gh issue edit 5 --repo Lhfufu114514/starfall-local-server --add-assignee @me --remove-label 待认领

# 交产物
gh issue comment 5 --repo Lhfufu114514/starfall-local-server --body "产物：artifacts/scripts/xxx_v1.py，完成度 80%，剩余：补 101001 字段树"
gh issue edit 5 --repo Lhfufu114514/starfall-local-server --add-label 待验收
```

---

## 八、需要提前知道的边界

- **资源不进 git**：`D:\星落资源` 3.7 GB，已打成 6 个 zip + 39 个 100 MB 分卷单独分发（见 #15）。
- **账号数据不含真实 uid**：仓库里所有抓包已脱敏（uid/昵称/JWT 都删了），要真实账号请各自本地抓。
- **协议口径以 `docs/known_issues.md` 为准**：社区版文档有 5 处错（帧信封层、initMd5 为空、1420 共用 message 等），已在 #18 登记修正。

---

*本文件为接手说明，机制原文见 [协作优化方案.md](协作优化方案.md)。*
