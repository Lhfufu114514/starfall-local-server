# 战斗样本（2026-12-07 真实抓包，com.haoplay.elpis 2.0.5）

一局「货币试炼 V」的完整战斗链路，二进制为**帧体**（不含 4 字节帧头；帧头 = `[u32 长度][u32 命令号]`，长度为帧体长度）。

| 顺序 | 文件 | 命令 | 方向 | 帧体长度 | 含义 |
|---|---|---|---|---|---|
| 1 | 001501_c2s.bin | 1501 | C→S | 12 B | 进入场景 |
| 2 | 101501_s2c.bin | 101501 | S→C | 131 B | 场景信息（含 wave 列表） |
| 3 | 001502_c2s.bin | 1502 | C→S | 32 B | 选择关卡 |
| 4 | 101502_s2c.bin | 101502 | S→C | 118 B | 关卡信息 |
| 5 | 001901_c2s.bin | 1901 | C→S | 223 B | `PrepareBattleReq`：布阵 + burstOrderSetting |
| 6 | **101901_s2c.bin** | 101901 | S→C | **2477 B** | `PrepareBattleRsp`：**initData + initMd5** |
| 7 | **001503_c2s.bin** | 1503 | C→S | **4115 B** | `ChallengeStageReq`：battleData + 回传 initMd5 |
| 8 | **101503_s2c.bin** | 101503 | S→C | **4053 B** | `ChallengeStageRsp`：info / 掉落 / battleData |
| 9 | 001902_c2s.bin | 1902 | C→S | 20 B | 领奖确认 |
| 10 | 101902_s2c.bin | 101902 | S→C | 232 B | 领奖结果 |

## 怎么用

1. **解 101901**：按 `proto/starfall.proto` 的 `PrepareBattleRsp` 解，`initData` 是 `BattleInitData`，`initMd5` 是字符串。这一帧就是"假服务端要生成的东西"的完整样例。
2. **解 1503**：`ChallengeStageReq`，重点看 `battleData`（BattleCompleteData）里 15 个字段的真实取值，以及 `initMd5` 是否与 101901 里那条**逐字符相同**（用于确认"盲回传"）。
3. **对照 101503**：`StageInfo info` + `itemDrops` 决定 UI 显示的掉落，可直接照抄结构生成。
4. `frames.json` 记录文件与命令号对应；`rpc_catalog.json` 里有全部帧的**已解码字段树**（含 1901/1503 的完整 protobuf 树），可直接查字段值。

## 注意

- 采集时间 2026-12-07，客户端 2.0.5(129)，线上版本 A162.D415.O170.V6
- 该局为「物资补给 → 货币试炼 V」，`sceneType`/`stageId` 见字段树；主线关卡结构相同、参数不同
- `randomSeeds` 在 `initData.4`，敌方由 `BattleActorData.actorRight.monsterGroupId` 指向配置表
