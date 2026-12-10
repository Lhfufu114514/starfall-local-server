# 已知问题 / 口径修正（2026-12-11）

本文件记录在多方交叉验证中**发现并修正**的口径问题。查到新证据就往下追加，不要删旧条目——旧结论错在哪，本身是资料。

## 1. 帧结构：帧体外面还有一层信封（重要）

**旧说法**：`[u32 长度][u32 命令号][protobuf message]`，帧体就是 message。

**实测（2.0.5，2026-12-07 一局完整战斗）**：

```
帧体 = { 1: { 1: cmd, 3: seq }, 2: <真正的 message> }
```

即 `1` 号字段是 7 字节左右的小包（`08 <cmd varint> 18 <seq varint>`），`2` 号字段才是业务消息。

例：`101901_s2c.bin` 2477 B → 信封 `1:(7B) 2:(2465B)`；`001503_c2s.bin` 4115 B → 信封 `2:(4104B) 1:(6B)`（顺序可变）。

解析时**必须先剥信封**，否则会把 `1/3/seq` 误当成业务字段。`captures/battle_sample_20261207/` 里放的就是完整帧体，可直接验证。

## 2. initMd5：schema 里有，2.0.5 真实包里是空的

`proto/starfall.proto` 确实定义了：

```protobuf
message PrepareBattleRsp { BattleInitData initData = 1; string initMd5 = 2; }
message ChallengeStageReq { ... string initMd5 = 9; }
```

但**实测抓包里这两个字段都不存在**（proto3 空字符串不序列化）：

| 帧 | 帧体 | 信封内 message 的顶层字段 |
|---|---|---|
| `101901_s2c.bin` | 2477 B | 只有 `f1 = BattleInitData(2462B)`，**无 f2** |
| `001503_c2s.bin` | 4115 B | `f1 seqId / f2 stageId=50130105 / f3 sceneType=11 / f4 win=1 / f5 battleData(4050B) / f7 costTime=8 / f8 clientVersion`，**无 f9** |

**结论**：2.0.5 客户端在这局里既不收到 initMd5、也不回传 initMd5。离线实现**可以直接省略该字段**，不需要复刻任何 MD5。若后续在 2.0.4（B 服）样本里发现它非空，再按 2.0.4 单独处理。

## 3. 1145 与 1420 共用同一个 message（不是两个同名消息）

- `1145 = ACTOR_ACTIVATE_HAND_BOOK_GROW_REQ`（角色手账成长）
- `1420 = CARD_ACTIVATE_HAND_BOOK_GROW_REQ`（卡牌手账成长）
- 两者在 `Proto.lua` 里的 CamelCase 注释**都写作 `ActivateHandBookGrowReq`**，但 `proto/starfall.proto` 里 **`message ActivateHandBookGrowReq` 只定义了一次**（仅 1 个字段 `int32 handBookGrowId = 1`）。

→ 这是**两条命令共用一种载荷**，不是重名定义冲突。假服务端对 1145 和 1420 都应回 `ActivateHandBookGrowRsp { ActorInfo info = 1; }` 结构的包。

**工程含义**：命令表的主键必须用 `UPPER_SNAKE`（如 `ACTOR_..._REQ` / `CARD_..._REQ`），**不能用 CamelCase**——按 CamelCase 去重会吞掉 1420。

## 4. Proto.lua 是字节码，不是明文源码

**旧说法（我此前的判断）**：`Proto.lua` 是明文 Lua 源码，直接正则就能提取。

**修正**：`Proto.lua` 本身是 Lua 字节码；我们能用正则在里面读到 `LOGIN_AUTH_TOKEN_REQ = 1001; //AuthTokenReq` 这类片段，是因为它们是**字节码常量池里的明文常量**。真正的协议定义来自**常量池里的长字符串常量**（tag `0x14`）——即内嵌的 343 KB proto3 源文本（1,086 条 message，带中文注释）。

→ 结论对干活没影响（照样能全量提取），但描述要准确：**"内嵌 schema 明文" ≠ "整个文件是明文源码"**。

## 5. 小口径：schema 字符数

- 实测（LF 换行，UTF-8）：**343,377 字节 / 298,856 字符 / 1,086 个 message**
- 交付文档里写的 `308,178 字符` 与实测不符，可能统计口径不同（含前缀/CRLF），以本文件为准
- 注意 `302,178`/`298,856` 这类差 1 万级数字容易混，引用时标注来源

## 6. 待补的 6 条应答（去重导致）

此前提到的"40 行缺失"里，33 条是服务端内部命令（DB 13 / SYS 13 / GM 7），客户端只有 1420 一条；其余 6 条是**因 CamelCase 去重漏配的应答**，需在 `docs/proto_command_map_full.csv` 里按 UPPER_SNAKE 再核一遍。
