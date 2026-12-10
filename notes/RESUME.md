# RESUME — 星落抢救计划 断点续跑手册

最后更新：2026-12-05 21:35

## 0. 当前状态（一句话）

星落客户端**已在雷电模拟器跑通到登录界面**（右上角 `VER:2.0.5(129)_A162.D415.O170.V6`，说明已自动热更到线上最新），卡在「短信登录」需要手机号+验证码。
CDN 全量资源同步正在后台跑（`_work\tools\sync_cdn.py`，11,418 个 bundle）。

## 1. 环境

- 模拟器：`<OTHER_PROJECT> / Android 14 x86_64 + houdini，`ldconsole` index 0）
- adb：`<OTHER_PROJECT>
- 已装：`cn.haoplay.game.and.elpis`（星落 2.0.5）、`com.bilibili.gcg2.bili`（双生视界 arm32 版）
- Python：`<USERPROFILE>
- 目录联接：`<PROJECT> → `<OTHER_PROJECT> il2cppdumper/Ghidra/JDK21）

### 常用命令
```powershell
$adb="<OTHER_PROJECT>"
& $adb shell "am start -n cn.haoplay.game.and.elpis/com.pn.sdk.activitys.PnAppStartUpActivity"
& $adb shell screencap -p /sdcard/x.png ; & $adb pull /sdcard/x.png "$env:TEMP\x.png"
# 注意：adb pull 到中文路径会报 cannot create file/directory，必须先 pull 到 $env:TEMP 再 Copy-Item
```

## 2. 已完成的破解（关键，别重做）

| 项 | 结论 | 产物 |
|---|---|---|
| 资源加密 | **没有加密**，只是每个 `.bundle` 前 32 字节是 xasset 自定义头，`data[32:]` 就是标准 UnityFS | `资源\bundles\*.bundle` |
| metadata | **整体 XOR 0x66**（前 8 字节为自定义头），还原后 magic=AF1BB1FA、version=29、31 个 section 连续到 EOF，完全合法 | `_work\il2cpp\global-metadata.v29.dat` |
| libil2cpp | arm64 48.5MB / armv7 44.2MB，均已抽出 | `_work\il2cpp\libil2cpp_arm64.so` / `_armv7.so` |
| CDN | `https://elpis.17995cdn.com/Android/Bundles/<key>.bundle`；清单 `Bundle/versions_v*.json`；分组清单 `arts_<hash>.json`（本身是 UnityFS，无 32 字节头） | `资源\cdn_meta\` |
| 线上版本 | Arts 162 / Data 415 / Other 170 / Video 6（APK 内置 137/342/142/6） | — |

## 3. 卡点与下一步

### 卡点 A：metadata 转 dump 失败
`Il2CppDumper.exe libil2cpp_arm64.so global-metadata.v29.dat out` → `System.IndexOutOfRangeException at Metadata..ctor`（v27/v29/v31 都一样）。
- 已确认 metadata 本身合法（section 全连续、末尾精确等于文件长度）。
- 待试：Cpp2IL（`Tools\Cpp2IL`）、Il2CppInspector、或按 v29 头结构自写解析（section 表已验证）。

### 卡点 B：登录
需要手机号 + 短信验证码。用户回家后可协助；届时第一件事是**抓包**。

### 抓包预案（已备好思路，未实施）
1. 模拟器已 root（`ldconsole modify --index 0 --root 1`），可装系统 CA（`mount --bind /data/local/tmp/dssj/cacerts /apex/com.android.conscrypt/cacerts`，双生视界那套现成的）。
2. `res/xml/network_security_config.xml` **没有 `<pin-set>`** → 无声明式证书固定。
3. 先试全局代理 `settings put global http_proxy 192.168.1.10:8080`（Unity/OkHttp 通常认）；不行就 hosts 重定向。
4. 风险：libsecsdk / libthemis / libr9t 有反 hook 探测（dex 里有 xposed/frida 字符串）。

## 4. 正在跑的任务

- 后台 job：`sync_cdn.py`（全量下载 11,418 个 bundle 到 `资源\bundles\`，日志 `_work\tools\sync_progress.log`，断点续传，重跑即续）。
- 若中断，重启命令：
  ```powershell
  & "<USERPROFILE>" -X utf8 "<PROJECT>"
  ```

## 5. 坑（已踩）

- `adb pull` 目标路径含中文 → 失败，先 pull 到 `$env:TEMP` 再 Copy-Item。
- 模拟器**没有 `monkey`**，用 `am start -n <pkg>/<activity>`；查 activity：`cmd package resolve-activity --brief <pkg>`。
- PowerShell 给 python 传 JSON 会吃掉双引号 → 用文件传递。
- `Start-Process` 在有大小写重复环境变量（`no_proxy`/`NO_PROXY`）时会抛「已添加项」→ 用 Python 的 `subprocess` + `DETACHED_PROCESS` 起常驻进程。
- 该模拟器上 Unity 2018.4 的 arm64 会活锁（houdini），arm32 正常；星落是 Unity 2021（arm64 正常跑）。

## 12. 日服（JP）素材与 UnityCN 解密（2026-12-05 21:40 新增）

### UnityCN（Unity 中国版 AssetBundle 加密）已破解
- 16 字节 key：`yunguihaowan1234`（ASCII）= `79756e67756968616f77616e31323334`
- 来源：`UnityPy.helpers.ArchiveStorageManager.brute_force_key(fp, key_sig, data_sig)` 在**解密后的** `global-metadata.dat` 里命中（`key_sig=b"?y8:Hyh?1KJX|`[S"`、`data_sig=b"jN\xa0\x18{\xf5\xa4'\x95\xc9\x1b\x96\xc2\x0e\xea\x1e"`）
- 用法：`UnityPy.set_assetbundle_decrypt_key(b"yunguihaowan1234")` 之后再 `UnityPy.load(...)`，国服与日服的清单包都能解开
- 依赖：`pip install UnityPy pycryptodome`

### 日服 CDN（与国服完全独立）
- 主机 **`elpis-jp.17996cdn.net`**（国服是 `elpis.17995cdn.com`）
- 清单：`https://elpis-jp.17996cdn.net/Android/UpdateInfo/updateinfo.json`
  → `versions_vA68.D175.O102.V2_134405846114360777.json`（Art 68 / Data 175 / Other 102 / Video 2）
- 分组清单同样在 `Bundles/` 目录、命中规则同国服：`arts_<hash>.json` / `data_<hash>.json` / `other_<hash>.json` / `video_<hash>.json`
- 日服 APK（`jp.haoplay.game.and.elpis`，50.8MB，仅 Play/QooApp）**不需要**：拿到 key 后可直接从 CDN 清单取全量 hash

### 清单包结构（重要，别再瞎猜）
- 每个分组清单本身是个 AssetBundle（`assets/<group>.asset`），里面是 **MonoBehaviour**（MonoScript `xasset.Manifest`，assembly `xasset.dll`），**不是 TextAsset、不是 JSON**
- 包内同时含：`裸 ASCII 的 bundle 名列表`（`[...].bundle`）和 `32 位小写 hex 的下载 key 列表`，两者**数量相同且顺序一一对应** → 用 `zip(names, hashes)` 即可建立「名字→下载 key」映射
- 下载 key **不是** md5(bundle 名)（试过 6 种变换全 0 命中），只能从清单里取

### 日服独有内容（已全下，89.3 MB / 170 个）
- 目录：`<PROJECT> = `<hash>.bundle`，保留原始 32 字节 xasset 头）
- 映射表：`资源\cdn_meta_jp\jp_only.json`（名字→hash）、`jp_pairs.json`（全量 12,448 条）
- 差异对比：国服 13,058 个名字 vs 日服 12,448 个 → **日服独有 170 个**
- 独有内容特征（高度疑似联动角色）：
  - 新角色编号 **10099 / 10100**：`battlespine_prefab_battlespine_10099(_1)_prefab`、`cardspine_prefab_cardspine_10099_1/2/3/5`、`cardspine_prefab_cardspine_10100_1/2/3`
  - 技能特效：`effects_prefab_10099_fx_10099_skill1_1/1_2/2/3...`、`effects_prefab_10100_fx_10100_skill1_1...`（各含 bullet/hit/prepare/target 变体）
  - NPC：`models_npcspine_npcspine_90110048/90110049`、`npcspine_prefab_npcspine_90110048/49_prefab`
  - 活动封面：`ui_spine_prefab_eventcovers_eventcovers_0101_prefab`
  - 主角 UI 特效：`fx_maincs_levelup_eff_sanjiao/yuan`、`fx_maincs_reflash_eff`、`fx_spskin_button`
- 结论：**日服分支（Art 68）比国服（Art 162）老，但仍保有国服没有的联动角色 10099/10100** —— 这就是用户说的"日服多一次联动"

### 国服全量同步（进行中）
- 脚本：`_work\tools\sync_cn.py`（清单驱动，16 线程，断点续传，`SYNC_WORKERS` 可调）
- 目标：`资源\bundles\`，13,058 个（线上 A162 版本，比 APK 内置 137 版新）
- 日志：`_work\tools\sync_cn.log`；映射表：`资源\cdn_meta\cn_pairs.json`
- 速率参考：约 300 个/50 秒 起步（后续受大文件影响），预计 30~60 分钟，总量约 3.2 GB

## 13. 日服联动的作品身份（用户确认，2026-12-05 23:30）

- 日服那次联动 = **《异世界魔王与召唤少女的奴隶魔术》**（異世界魔王と召喚少女の奴隷魔術 / How NOT to Summon a Demon Lord）。
- 因此日服独有的 **10099 / 10100** 两个角色编号 = 联动角色（对应作品侧的迪亚布罗、雪拉、蕾姆等；10099/10100 两套 battlespine + cardspine_1/2/3/5 + 全套 skill 特效 + NPC 90110048/49 + 活动封面 eventcovers_0101）。
- 用户补充的关键设定：**日服除这次联动外，整体版本都比国服慢**。→ 抢救取舍定案：
  - **内容完整度以国服 A162（13,016 包 / 3.40 GB）为准**；
  - **日服只作为"国服没有的联动内容"补充源**（170 包 / 89.3 MB），不要用日服覆盖国服；
  - 日服分支另有一层价值：它是国服后来删改内容的对照（diff 工具：`资源\cdn_meta\cn_pairs.json` vs `资源\cdn_meta_jp\jp_pairs.json`）。
- 归档结论：`资源\bundles\`（国服全量）+ `资源\jp_bundles\`（日服独有）合起来即为「当前可获取的最大内容集」，共约 3.49 GB / 13,186 个 bundle，且全部带原始 32 字节 xasset 头可回放。

### 提取管线的已知坑（下一步要解）
- xasset 包：`raw[32:]` 才是 `UnityFS`；直接用 `UnityPy.load(原始文件)` 会得到 0 个对象。
- UnityPy 在同一进程里连续 `load()` 多个包时，`env.objects` 可能返回空（实测同文件单独跑能拿到 19 个对象，循环里拿到 0 个）→ 导出时**每个包起独立子进程**，或先 `env.files` 再取 `env.objects` 并做兜底重试。
- 卡面 spine 的图是分层的 atlas，不是整张立绘；要出"卡面预览"须把 spine 的 skeleton + atlas + 各层贴图一起渲染（或有 `card_<id>_prefab` 这类整图 bundle，需在国服全量里再查一次命名）。

## 14. 全量导出（进行中，2026-12-05 23:39 启动）

### 命令
```powershell
$env:EXPORT_WORKERS="8"; $env:EXPORT_LIMIT="0"
<USERPROFILE> -X utf8 "<PROJECT>"
```
- 断点续跑：已完成 key 记在 `_work\tools\export_done.txt`，重跑自动跳过；进度日志 `_work\tools\export_all.log`
- 单个包由 `_work\tools\export_one.py` 处理（**每个包一个独立进程**，规避 UnityPy 同进程二次 load 返回空对象的坑）
- 中途不想导出日服：`$env:EXPORT_ONLY="cn"`

### 关键 bug（务必记住）
- xasset 头是 **32 字节**，判据必须 `raw[32:39] == b"UnityFS"` —— `b"UnityFS"` 是 **7** 个字符，写成 `raw[32:36]` 或 `raw[32:40]` 都会判假，导致整包当成原始数据喂给 UnityPy → **0 个对象、静默无输出**。这个坑浪费了三轮排查。

### 输出结构
```
<PROJECT>
  tex\<key前2位>\<key>\<资源名>.png      # Texture2D 全量
  text\<key前2位>\<key>\<资源名>.<ext>   # TextAsset（.skel/.atlas/.json/.bytes/.txt…）
  audio\<key前2位>\<key>\<资源名>.wav    # AudioClip（若包内为 Fmod 事件则无）
  mesh\<key前2位>\<key>\<资源名>.obj     # Mesh
  index.jsonl                            # 每行一条：key/src/bundle/type/name/file/w/h/size
```
### 预估
- 13,174 个包（13,016 国服 + 170 日服 + 历史已完成），8 线程约 **3.6 包/秒 → 60 分钟**
- 首分钟实测：文件 350 个、161 MB → 全量预计 **8~15 GB**（D 盘当时剩余 62 GB）

## 15. 全量导出完成（2026-12-06 00:42）

- 结果：**13,229 个 bundle 全部导完，0 失败**，产出 **31,648 个文件 / 约 6.9 GB**，耗时 62.6 分钟（8 线程，3.5 包/秒）
- 补下载：国服先前失败 43 个已全部重试成功（`资源\bundles` 现 13,059 个），并补导增量
- 产物分布：
  | 类型 | 数量 | 体积 | 说明 |
  |---|---|---|---|
  | `.lua` | 14,600 | 92.2 MB | 游戏逻辑脚本（可直接 grep 玩法/数值） |
  | `.png` | 11,929 | 5,610.6 MB | 贴图（含 543 张卡面 atlas） |
  | `.bytes` | 1,831 | 1,058.6 MB | **其中 1,553 个是 RIFF/WAV 音频**（语音/音效可直接播放），191 个 Fgui UI 配置，35+ JSON 文本表 |
  | `.atlas` | 1,270 | 2.8 MB | spine 图集描述 |
  | `.skel` | 1,246 | 164.8 MB | spine 骨骼 |
  | `.obj` | 457 | 13.9 MB | 网格 |
- 附加产物：
  - `导出\卡面索引.html`：543 张卡面 / 107 个角色编号，浏览器直接开，懒加载缩略图
  - `导出\_联动_魔王与召唤少女\`：日服独有的联动素材归集，183 个文件 / 220.8 MB（144 png + 18 skel + 18 atlas + 3 bytes）
- 磁盘：D 盘剩余 55.5 GB
- 音频抽取提示：把 `导出\text\**\*.bytes` 里 `RIFF` 开头的直接改名 `.wav` 即可播放（或用 `ffprobe` 批量校验）

## 16. spine 立绘渲染（2026-12-06 01:45 完成）

**结论：全部角色立绘已渲染落盘。** `导出\卡面渲染\` 478 张（cardspine，去重后；480 个任务里有 2 个同名覆盖）、`导出\立绘渲染\` 327 张（battlespine 战斗 Q 版），合计 805 张 / 775 MB，浏览入口 `导出\渲染总览.html`。

### 渲染栈
- `@esotericsoftware/spine-canvas@4.0.31`（匹配 skel 版本 4.0.55）+ `@napi-rs/canvas`；
- 4.0.31 的 dist 是无扩展名的 ESM（Node 24 报 `ERR_MODULE_NOT_FOUND ... dist/AssetManager`），用 **esbuild 打成 CJS** → `_work\spine\spine-bundle.cjs`；
- 渲染器 `_work\spine\render.js`：`node render.js jobs.json`，jobs 是 `[{atlas,skel,out}]`，支持 `RENDER_BG` 环境变量设背景色。

### 四个必须知道的坑
1. **`new spine.TextureAtlas(txt)` 的 texture-loader 参数不生效** → 必须手动 `atlas.pages[i].setTexture(new spine.CanvasTexture(await loadImage(png)))`；否则 `MeshAttachment.updateUVs` 里 `region.page.texture.getImage()` 抛 `Cannot read properties of null (reading 'getImage')`。
2. **`SkeletonRenderer` 的方法叫 `draw(skeleton)` 不是 `render`**，且**默认 `triangleRendering=false` 走 `drawImages()`，只画 RegionAttachment、直接跳过 MeshAttachment** —— 这是"只渲染出零散碎片"的真因；卡片是 61 mesh + 16 region，所以必须 `r.triangleRendering = true`。
3. **Y 轴是反的**：Canvas 的 Y 向下，spine 的 Y 向上；用 `ctx.setTransform(sc,0,0,-sc, sc*(pad-off.x), H - sc*(pad-off.y))` 一次性翻正（比给 `skeleton.x/y` 加偏移更稳），否则整张立绘倒着。
4. 三角形之间会有 0.5px 抗锯齿缝：用 **2x 超采样再降采样**（`ss=2`）消除；`getBounds` 返回的 `off/size` 用于自动裁边。

### 性能与并行
- 单进程约 7s/张（2048² 图集解码占大头）→ 单跑 480 张要 1 小时；改成**按余数切 4 片、4 个 node 进程并行**后 10 分钟跑完。
- 坑：`Start-Process` 因环境里 `NO_PROXY`/`no_proxy` 大小写重复键抛"已添加项"，改用 `cmd /c start "" /b node ... > log 2>&1`；jobs.json 用 `[IO.File]::WriteAllText(..., UTF8Encoding($false))` 写，否则 BOM 让 `JSON.parse` 报 `Unexpected token '﻿'`（脚本里已 `.replace(/^\uFEFF/,"")` 兜底）。

### 已确认可用的素材
- 联动角色 **10099 = 雪拉（金发精灵弓手，绿衣白靴，带弓/箭袋）**、**10100 = 蕾姆（黑发豹尾，紫衣短裙）**；Q 版 `battlespine_10099_1` 也完整出图。
- 单张验证：`_work\spine\t_10099_1.png`（卡面，1049×1479）、`导出\立绘渲染\battlespine_10099_1.png`（Q 版，1471×1078）。
## 17. （2026-12-07）星落协议破解：明文 protobuf over TCP 8801

- 抓包：设备自带 `/system/bin/tcpdump`，`tcpdump -i any -s 0 -U -w /sdcard/login.pcap port 8801 or port 443`，走 `su 0 sh` 脚本启动（PowerShell 直传引号会被吞）。
- 帧格式：`[u32 BE 长度][u32 BE 命令号][protobuf]`，**明文、无 TLS/无签名**。
- 冷启动登录链：c2s `1002`（JWT + 渠道 + 账号 uid）→ s2c `101002`（玩家结构 + **服务端构建号** + 全局配置 JSON）→ 约 30 个模块初始化请求。
- 关键常量：端口 8801、渠道 `haoplay_cn`、appid 2070032、HAOPLAY uid <UID>、游戏 UID 10000001、昵称 **玩家**、Lv.60、玩家 UUID `32751776-8314-40F6-8DF8-592AEFC003FE`、服务端构建 `release-1.3.78-386-gdb6fcb701-2611171652`。
- 工具：`_work\tools\pbcap.py`（pcap→流重组→切帧→protobuf 解码→rpc_catalog.json/strings.json）、`timeline.py`（按时间排序）、`show_cmds.py`（结构打印 + JWT 解码）。
- 产物：`_work\capture\login.pcap`、`_work\capture\login\{rpc_catalog.json,strings.json,summary.txt,timeline.txt,login_chain.md}`。
- 未拿到：抽卡、战斗、商店购买/签到/邮件领取 —— 需要实际点击（会消耗资源）。

## 18. （2026-12-07）四类协议全部拿到（登录 / 招募 / 战斗 / 商店）

- 抓包：`_work\capture\{login,gacha1,battle1,shop1}.pcap`；解析器 `_work\tools\pbcap.py`。
- 协议：`[u32 len][u32 cmd][protobuf]`，明文 TCP 8801。
- 登录：`1002`(JWT) → `101002`(玩家结构 + 服务端构建 `release-1.3.78-386-gdb6fcb701-2611171652` + 全局配置 JSON)。
- 招募：`10502{2:{1:卡池id}}` → `110502`（`2.1` 抽到的 N 件、`2.2` 保底计数、`2.4` 资源增减）；稀有度码 `21000201`=4★、`21000202`=5★。
- 战斗：`1501`→`101501`(波次)、`1502`→`101502`、`1503`→`101503`(队伍+属性全量)、**本地战斗**、`1901`→`101901`(结算上报+4 个校验 blob)、`1902`→`101902`(奖励，金币 10000)。战斗全程无网络交互。
- 商店：`12002{2:{1:货架id}}` → `112002`（`1:` 货架状态含限购时间戳、`2:` 发放 `{1:type,2:itemId,3:count}`）。
- 结论：假服务端只需忽略 `1901` 的校验 blob 即可让战斗跑通；经济系统四类流转（花币/得币/花券/得物）都有实测样本。
- 文档：`_work\capture\login\login_chain.md`、`_work\capture\gacha1\gacha.md`、`_work\capture\battle1\battle.md`、`_work\capture\shop1\shop.md`。

---

# 十三、2026-12-09 05:30 · 本轮收工状态（重要）

## 已完成
- **资源**：国服 13,016 个 bundle（3.40GB）+ 日服独有 170 个（89.3MB）已下载；UnityCN key `yunguihaowan1234`
- **导出**：`<EXPORT> 文件 / 3.70GB）+ `<PROJECT> 1,205 + 立绘渲染 1,682 PNG）
- **协议**：`live_catalog.json` 覆盖 **105 条命令**（0 条未识别）；累计 **3,549 帧**（`_work\capture\live\stream.jsonl`）
- **文档**：`协议命令对照表.md`、`协议深度分析.md`、`生成资源手册.md`、`游戏系统结构.md`
- **假服务端**：`_work\server\fake.py` + `rpc_bank.json`（105 条回放）+ `dnatserver` 模式；`fake_ctl.py` 一键启停

## 客户端现状
- `星落_2.0.5_b129.apk` 已装在 emulator-5554，账号 `example_haoplay_cn` / uid **10000001** / 昵称 **玩家**
- **DNAT 已撤销、代理已停** → 客户端回到直连真服务器（139.224.75.95:8801），可正常玩
- 想再接管录包：`python _work\tools\dnat.py on` → `python _work\server\proxy8801.py` → 重启客户端（或 REJECT 踢掉旧连接）

## 恢复录制（下次开工）
```powershell
$py="<USERPROFILE>"
& $py -X utf8 "<PROJECT>"   # 监听 8801，记录到 stream.jsonl
& $py -X utf8 "<PROJECT>" on      # 劫持设备 8801
# 需要重连才会走代理：iptables REJECT 踢掉旧连接，或重启客户端
& $py -X utf8 "<PROJECT>" off     # 收工务必撤销
```

## 下次可做的三件事
1. 把新抓的 105 条灌进 `rpc_bank.json`，用 `fake.py` 单独起服（不依赖真服）跑一遍登录→主界面
2. 写数据改写器：`21000003`=金币、`21000001`=抽卡券、体力/经验字段（`1402` 应答里的 `5:` 属性表）
3. 补剩余可选样本：技能升级 `1412`（已有一条）、装备强化、服饰商店、好友

## 铁律（本轮新增）
- 改 `stream.jsonl` 相关脚本前先备份；代理日志用 ASCII，中文只在 JSON 里
- 帧格式：`[4B BE total=8+payload][4B BE cmd]`，len 不含帧头
- 接管期间客户端若卡「网络不稳定」，点「继续尝试连接」或杀进程重开

## 十四、离线化中期成果（2026-12-10 04:5x，无设备操作，全部纯离线完成）

### 1. 协议编解码器（已自测）
- `_work\tools\proto.py`：手写 protobuf `dec/enc/get_path/set_path`，对 **3,549 帧往返验证 100% 一致**
- `set_path` 用 `(字段号, 第几个)` 定位，支持重复字段；**修复过一次数据丢失事故**（早期版本把重复组整组替换，400B 帧缩成 97B）

### 2. 数值改写器（已实测）
- `_work\tools\modify.py`：`apply(cmd, hexstr)` 按 `RULES` 改写回包
- **金币** = `101106 → 2→2→1[i]→3`（物品 `21000003`），实测 24 帧序列 25,027,530 → 24,957,330
- **体力** = 物品 `21000024`，抓包值 212，与主界面 212/240 完全一致
- 实测：`04:56:10` 帧 97B→97B，体力 212→999，其余 5 条 entry 原样
- 等级改写：`101402` 的 `2.1.2` 属性对里 `{1:1}` = 等级，72→120 后长度不变（115B）、战力/经验未动

### 3. 数据表（`数据字段对照.md`）
- 42 项货币/材料的「物品 id → 最新值」全表
- 养成结构：属性 `1`=等级、`2`=突破数、`6`=经验、`40000102`=攻击、`40000103`=防御、`40000104`=生命，外层 `6`=战力

### 4. 假服务端 v0.2
- `_work\server\fake.py`：查表回放（应答命令 = 请求 + 100000，改写序号后回发）
- `bank2.json`：从 3,549 帧配对出 **1,711 对 / 105 条命令**，无未配对的请求
- 自测：**ok=67 bad=38**（失败的 38 条全是应答体被截断的）

### 5. ⚠️ 重要发现：历史抓包的应答体被截断在 400 字节
- 根因：`proxy8801.py` 的 `record()` 里写的是 `body[:400].hex()`
- 影响：**40 条命令的应答不完整**（含 `1002` 登录、`10502` 抽卡、`1503` 战斗初始化等），无法直接回放
- 已修复：改成 `body.hex()` 全量保存 → **下次接管时重新抓一遍即可补齐**
- 清单：`_work\capture\bank_status.json`（truncated / complete 两个列表）

### 6. 资源侧新增（离线可做）
- 从 `assets_luaconfig.bundle` 提取 **881 个 Lua 配置表**（74.4 MB）→ `资源\lua_config\`
- 从 `assets_lualogic.bundle` 提取 **13,719 个 Lua 逻辑脚本**（17.8 MB）→ `资源\lua_logic\`
- `Proto.lua` 是协议定义文件，含 **358 个 `*_REQ` 命令名**（如 `ACTIVITY_GET_ALL_REQ`、`GACHA_*`），已导出 `_work\capture\proto_identifiers.txt`（4,424 个标识符）
- 注意：这些 `.lua` 是**非标准 Lua 5.3 字节码**（自定义头），标准 undump 解析不了；字符串可直接读，结构化字段仍需专门解析器

### 7. 下一步（都可在下次登录时一次完成）
1. 重抓一次完整应答（proxy 已修好），重建 bank → 目标 selftest 105/105
2. 接管状态下验证「改金币/体力后客户端是否认」
3. 点一次「荣耀之地 → 防守阵容 → 保存」补最后一条 PVP 命令
4. 有设备时用 `fake.py --modify` 起本地服，实测离线登录

## 十五、骨灰盒 P1（2026-12-10）

- 工具：`_work\tools\wallet.py`（build/info/import）、`wallet_oneshot.py`（一键版）
- 抓包：138 帧全量，`_work\capture\live\stream.jsonl`；旧包备份 `stream_pre_p1.jsonl`
- 产物：`导出\星落_骨灰盒_v1.dsp`（211.8 KB）；`_work\server\wallet_bank.json`（40 命令）
- 账号：uid 10000001 / 玩家 / Lv.60 / example_haoplay_cn
- 待修：`fake.py` 的 `patch_seq`（wallet/公共库自测均报 seq 不符）
- 待补：若要让钱包覆盖抽卡/战斗命令，需再录一次含这些操作的会话
