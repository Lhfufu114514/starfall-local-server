# 协作与 agent 规则（本仓库版）

对照 `luckyking232/starfall-local-server` 的 AGENTS.md 写的；**不同的地方明写在最后一节**，不要假装一致。

- 先读 `STATE.md` 和 `docs/RESUME`（`notes/RESUME.md`）再动手。
- 本仓库主线是**外置服务端**：不改客户端 APK / AB / Lua / native，不注入进程。
- 抓包与实测优先：任何结论要么有帧证据、要么标「未确认」。
- 一个共享文件只有一个负责人；并行改动先对齐契约（帧格式、命令表、字段路径）。
- 阶段证据分级：**抓到包 ≠ 服务端跑通 ≠ 客户端认账 ≠ 真机可玩**，报告时写清是哪一级。
- 更新 `STATE.md` 与 `notes/RESUME.md` 时写实际结果和链接，不写「大概完成」。
- 不擅自拆里程碑、改范围、改 assignee；划分与分配由统筹决定。
- 未经用户授权，不邀请他人进仓库、不发群消息。

## 与他人仓库的已知偏离

- 本仓库**提交了真实抓包**（`captures/`）与 CDN 清单（`data/cdn_meta*`）。对方仓库禁止提交抓包。
  在合并或对外发布前，按 `docs/对齐报告_luckyking232.md` §4.1 处理（Release 附件或 evidence 分支）。
- 本仓库以 `proto/starfall.proto` 为 schema 唯一源，`data/schema_full.py` 由 `tools/export_schema_for_core.py` 生成；对方 `protocol/schema.py` 是手写切片。
- 本仓库的 `bank.json` 有 40/105 条应答被截断在 400 字节（工具 bug 已修、数据未重录，issue #8），对外提供数据前必须重录。
