

---

## 2026-12-11 修正（依据 Proto.lua 内嵌的完整 proto3 schema）

> 依据：`proto/starfall.proto`（从 `资源/lua_logic/Proto.lua` 的长字符串常量中直接导出，1,086 条 message，带原厂中文注释）

### 1. 命令号与语义

| 号 | 常量名 | 消息 | 方向 |
|---|---|---|---|
| 1901 | `BATTLE_PREPARE_REQ` | `PrepareBattleReq` | C→S 准备战斗 |
| 101901 | `BATTLE_PREPARE_RSP` | `PrepareBattleRsp` | S→C 下发 `BattleInitData initData` + `string initMd5` |
| 1503 | `SCENE_CHALLENGE_STAGE_REQ` | `ChallengeStageReq` | C→S 上传结算：`BattleCompleteData battleData=5` + `string initMd5=9` |
| 101503 | `SCENE_CHALLENGE_STAGE_RSP` | `ChallengeStageRsp` | S→C 回包：`StageInfo info=4`、`itemDrops=7`、`battleData=8`、`extData=13` |

**此前 `battle_flow.md` 把 1503 当成「战斗初始化上传」是错的**：1503 是**结算上传**（battleData 内含 initData 的副本，所以看起来像布阵数据）；1901 才是准备战斗。

### 2. 校验机制（推翻社区版早先判断）

- `PrepareBattleReq` 的 **13 号字段是 `repeated BurstOrderSetting burstOrderSetting`（总攻技能释放顺序）**，不是校验块。
- 真正的绑定是 **initMd5**：`PrepareBattleRsp` 返回 `initData` + `initMd5`（服务端算好的 md5），客户端打完后在 `ChallengeStageReq` 里把**同一个 initMd5（9 号字段）**回传 → 服务端比对。
- 即流程为「**服务端下发初始化数据 + MD5 绑定 → 客户端作战 → 回传战斗数据 + MD5 回显**」。

### 3. 对假服务端的意义

1. 我们**可以自己生成 initData 并自己算 initMd5**（md5 的输入大概率就是 `BattleInitData` 序列化字节，待用真实包验证），于是不必依赖真实战斗服务器。
2. `BattleCompleteData` 的结构已完全已知（15 个字段：unitDamage/teamState/skillInfos/unitRecords/totalFrame/…/totalDamage），结算包可以构造。
3. `ChallengeStageRsp.info` 是 `StageInfo`，掉落是 `repeated ItemTuple`，可直接照 schema 编。
4. 剩余未知：initMd5 的**具体 md5 输入范围**（整包？仅 initData？含盐？）——用同一局真实抓包做一次碰撞即可确认。
