# 项目状态

Updated: 2026-12-11 (Asia/Shanghai)。对照 `luckyking232/starfall-local-server` 的 STATE.md 格式。

## 阶段

M1（协作流程）已完成；M2（假服务端可登录）进行中；M3（战斗闭环）未开始。
原始目标不变：**停服后仍能用本地服务端进入《星落》**，不是把游戏改成另一个游戏。

## 冻结证据

- 实测抓包：3,549 帧 / 105 条命令（其中 40 条应答截断，待重录）。
- `proto/starfall.proto`：1,086 message / 3,134 字段；`docs/message_map.csv` 717 条命令映射。
- 真实样本：`captures/battle_sample_20261207/`（1501→1502→1901→1503→1902 全链路，二进制）。
- 抽卡：`10502` 十连真实应答（14 字节请求 / 1,821 字节应答），含 pity 计数与货币扣减。
- 存档：`tools/wallet.py` 可从 `.dsp` 提取 103 角色 / 983 物品 / 42 种货币。

## 当前工作

- `tools/export_schema_for_core.py` → `data/schema_full.py`：把 proto 生成为与对方同构的 `Field/Schema/SCHEMAS/COMMANDS`，`Head` 14/14 校验通过。
- 假服务端 `server/fake.py`：静态应答 + seq 修补，可在宿主回放 65 条完整命令。
- 已与 `luckyking232` 仓库对齐：帧格式、信封、应答号、上限、分片——逐条核对记录在 `docs/对齐报告_luckyking232.md`。

## 未完成（按优先级）

1. **issue #8**：重录 40 条被截断应答（1002 登录、10502 抽卡、1503 战斗回传在内）—— M2 的前置。
2. **issue #11**：登录链端到端（1002 → 101301 → 101401 → 101701 → 1105 心跳）。
3. **issue #12**：战斗闭环（1501/1502 → 1901/101901 → 1503/101503 → 1902/101902），战斗是服务端种子驱动，可确定性复现。
4. 抓包存放方式待定（Release 附件 vs evidence 分支）。

## 与外部仓库的关系

`luckyking232/starfall-local-server` 的对齐结论见 `docs/对齐报告_luckyking232.md`；两仓冲突点 4 条，其中「抓包不入主干」与「schema 单一源」需要统筹决定。
