# 与 luckyking232/starfall-local-server 的对齐报告

对照对象：`luckyking232/starfall-local-server` 分支 `archive/legacy-offline-20261211`（head `b7c957c4`，723 文件 / 11.59 MB）。
我方：`Lhfufu114514/starfall-local-server`（本仓库）。

## 0. 三句话结论

1. **协议层完全兼容**：帧格式、`Msg/Head` 结构、`应答号 = 请求号 + 100000`、1 MiB 上限、分片与一次多帧——两边独立得出，逐条对得上；`Head` 的 14 个字段名和编号**全等**。
2. **能力互补**：他们有工程质量（包结构、CI、59 项测试、Android 宿主、SQLite、STATE/CORRECTIONS 制度），我们有实测广度（717 条命令映射、1,086 个 message、3,549 帧真实抓包、战斗/抽卡/商店全链路样本）。
3. **两处必须先处理**：①我们仓库里 `server/bank.json` 有 **40/105 条应答被截断在 400 字节**（早期抓包工具 bug，已修但未重录）；②他们把「禁止提交抓包/资源」写进 `AGENTS.md`，我们仓库有 `captures/` 真实二进制 —— 需要给证据定一个不出现在主干目录的存放方式。

## 1. 已对齐（含证据）

| 项 | 他们（docs/protocol.md + protocol/*.py） | 我们（docs/PROTOCOL.md + 抓包） | 状态 |
| --- | --- | --- | --- |
| 帧头 | `_HEADER = Struct(">II")`：(payload 长度, command) | 写作 `u16 0 \| u16 len \| u16 0 \| u16 cmd` | **同一字节序列**（见 §1.1） |
| 消息体 | `Msg{1: head, 2: body}`，`Head.cmd` 必须存在且等于帧命令 | `msg = {1:{1:cmd,3:seq}, 2:body}` | 一致 |
| 应答号 | 请求号 + 100000（`_FIRST_RESPONSE_ID`） | `resp_cmd = cmd + 100000`，且客户端循环读帧直到匹配 | 一致 |
| 未注册应答 | ≥100000 且 `retCode != 0` 且空体 → 允许空体 | 实测 1005/1023 等空体应答 | 一致 |
| 上限 | 帧体与 protobuf 各 1 MiB；超限 `FrameDecodeError` | 实测最大应答 4,053 B，未触限 | 一致（不冲突） |
| 分片/多帧 | `FrameDecoder.feed()` 支持分片与一次多帧 | 代理按 `recv` 边界重组，实测一次读多帧 | 一致 |
| `Head` 字段 | 14 个（cmd/uin/sequence/retCode/openId/gtwId/gameId/dbId/reply/serviceId/trace/platform/errMsg/resend） | 我方 `proto/starfall.proto` 的 `Head` **14/14 同名同号** | 一致（已脚本校验） |
| 溯源 | 对 `Proto.lua`（SHA-256 `5129771e…75a4`）核过 64 个字段声明 / 13 个 message / 8 条命令 | 对 3,549 帧真实流量核过帧与信封 | 互为独立证据 |

### 1.1 帧格式两种写法是等价的

```
>II            = (len, cmd)              两个 32 位大端
>HHHH          = (0, len, 0, cmd)        两个 16 位零 + 两个 16 位
```
只要 `len < 65536` 且 `cmd < 65536`，两者产生**完全相同的 8 字节**。星落实测 `len ≤ 4053`、`cmd ≤ 10504`，所以两种描述一直都对。

**建议统一写 `>II`**（更一般、也能容纳未来 >64 KiB 的包），我们已把 `docs/PROTOCOL.md` 的表述标注为等价形式。

## 2. 我方独有（可直接并入他们的 core）

| 资产 | 规模 | 对应他们现在的位置 |
| --- | --- | --- |
| `proto/starfall.proto` | 1,086 message / 3,134 字段 | `protocol/schema.py`（现仅 8 条命令的手写切片） |
| `docs/message_map.csv` | 717 条命令 ↔ message 名 | `protocol/schema.py::COMMANDS`（现 8 条） |
| `docs/proto_command_map_full.csv` | 714 条命令（社区表 + 我们的对照） | 新增 |
| `docs/todo_commands.csv` | 220 条待抓命令（P0 29 / P1 53 / P2 138） | 新增（路线图输入） |
| `docs/API.md` + `notes/API文档.md` | 211 条命令的方向/长度/字段路径 | `docs/protocol.md` 扩写素材 |
| `docs/battle_flow.md` + `captures/battle_sample_20261207/` | 1501→1502→1901→1503→1902 真实二进制 | `rules/synthetic_v1.py` 的真实样本对照 |
| `tools/export_schema_for_core.py` + `data/schema_full.py` | 从 proto 生成他们 `Field/Schema/SCHEMAS/COMMANDS` 结构 | **本次新增，可直接替换 schema.py** |

已跑通：`python tools/export_schema_for_core.py` → `data/schema_full.py`（256,937 B，1,086 message / 3,134 字段 / 717 命令），`SCHEMAS`/`COMMANDS`/`Field` 三个符号与他们同名同构，`Head` 字段 14/14 校验通过。

## 3. 他们更规范、我方应对齐的部分

| 项 | 他们的做法 | 我方现状 | 动作 |
| --- | --- | --- | --- |
| 协作规则 | `AGENTS.md`（11 条硬规则） | 无 | 本仓库已补 `AGENTS.md`，并显式写清**偏离项**（我们提交抓包与资源） |
| 状态台账 | `STATE.md`（14 KB，逐条带证据与链接） | `notes/RESUME.md`（22 KB，流水账） | 已补 `STATE.md`，RESUME 保留为详细日志 |
| 纠错记录 | `CORRECTIONS.md`（一条一条认错） | 散落在 RESUME | 已补 `CORRECTIONS.md` |
| Issue/PR 模板 | `ISSUE_TEMPLATE/{bug,feature}.yml` + `pull_request_template.md` + `CODEOWNERS` | 只有 `task.md` | 已补齐 |
| CI | `workflows/ci.yml`（Python 3.11/3.13 + APK 构建） | 无 | 待办（等 M2 有可测代码再接） |
| 证据分级 | 「handler 通过 / 单测通过 / APK 构建 / 模拟器结果 / 原版游戏验收」互不等价 | 我们常把「抓到包」当「已验证」 | 已在 `AGENTS.md` 里立规则 |

## 4. 冲突与待决策（4 条，需要统筹拍板）

1. **抓包入库**：他们 `AGENTS.md` 明令「Never commit captures…」，我们仓库有 `captures/`（战斗样本）与 `data/cdn_meta*`（CDN 清单）。建议：主干只留 `schema` 与合成样本，真实二进制放 **Release 附件** 或单独 `evidence` 分支；否则两边规则无法合并。
2. **`bank.json` 截断**：`server/bank.json` 105 条里 **40 条 body 被截到 400 字节**（1002 登录、10502 抽卡、1503 战斗回传都在内）。在他们用之前必须重录，已列为 issue #8（P0）。
3. **schema 权威来源**：他们 `schema.py` 是手写切片 + `Proto.lua` 校验；我们是 proto 全量生成。建议**以 proto 为唯一源**、`schema.py` 由生成器产出（即本次 `export_schema_for_core.py`），避免双维护。
4. **Issue 编号体系**：两边各有一套 issue（我们 #1–#19，他们 #1–#3 含 ACCESS-01）。建议以我们仓库为主台账，他们仓库 issue 只留「需要他们动手」的（如 ACCESS-01），跨仓用链接而不复制。

## 5. 目录映射（若要合并）

```
他们                                  我们
core/starfall_server/protocol/   <--  proto/starfall.proto + data/schema_full.py（生成）
core/starfall_server/gateway.py  <--  tools/proxy8801.py + server/fake.py（帧收发与 seq 修补）
core/starfall_server/rules/      <--  server/bank.json + docs/API.md（静态应答 → 领域规则）
core/starfall_server/persistence.py <-- tools/wallet.py（.dsp 存档读写）
tests/                           <--  docs 里的验收脚本（需改成 pytest）
docs/STATE.md / evidence/        <--  notes/RESUME.md + docs/对接文档_进度交接.md
```

## 6. 本次落地动作

- [x] `tools/export_schema_for_core.py`（生成器）+ `data/schema_full.py`（产物，256,937 B）
- [x] `Head` 14 字段脚本校验（与对方 `schema.py` 逐号比对）
- [x] `AGENTS.md` / `CORRECTIONS.md` / `STATE.md`
- [x] `.github/ISSUE_TEMPLATE/{bug,feature}.yml` / `pull_request_template.md` / `CODEOWNERS`
- [ ] 待他们确认：抓包存放方式（Release 附件 vs evidence 分支）
- [ ] 待我们执行：issue #8 重录 40 条被截断应答
