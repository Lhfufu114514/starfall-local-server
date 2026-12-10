# 星落抢救计划（Elpis / ELPISOUL）

> 目标：在《星落》服务器还活着的时候，把能抢的东西全部抢下来，并做出可离线运行/可离线浏览的版本。
> 立项：2026-12-05　发起：用户　执行：DSH agent

## 0. 一句话现状

APK 已拆解、**资源没有加密**（只加了 32 字节头）、**global-metadata 只是整体 XOR 0x66**（已还原为合法 metadata v29），游戏已在雷电模拟器上跑起来（卡在 loading，等待联网登录）。
真正的黄金窗口是现在：官方 CDN 仍然在线，可以直接把最新全量资源拉下来存档。

## 1. 项目信息

| 项 | 值 |
|---|---|
| 游戏 | 《星落》ELPISOUL（日服名「星落：深淵のエルピス」） |
| 类型 | 异世界冒险扫荡 / 半即时战术养成 RPG（含抽卡） |
| 开发 / 发行 | 云鬼 / 海南好玩互动娱乐（HaoPlay） |
| 公测 | 2024-07-23（国服） |
| Android 包名 | `cn.haoplay.game.and.elpis` |
| iOS 包名 | `cn.haoplay.game.ios.elpis` |
| 官网 | https://xl.haoplay.com.cn/ |
| 启动 Activity | `cn.haoplay.game.and.elpis/com.pn.sdk.activitys.PnAppStartUpActivity` → Unity `com.unity3d.player.UnityPlayerActivity` |
| 客户端版本 | 2.0.5（buildVersion 129） |
| 引擎 | **Unity 2021.3.45f2** + IL2CPP + **XLua** + **xasset**（资源框架）+ FMOD |
| 状态 | 国服仍在运营（2026-11-20 还有停机维护），但公司被列入经营异常（2026-10-27）、停止更新新卡、客服消失 |

## 2. 目录结构（照搬「双生视界单机版复活项目」）

```
<PROJECT>
├─ APK\                     原始安装包（星落_2.0.5_b129.apk，3,159,904,891 B）
├─ XL_Re\                   逆向/拆包产物
│   ├─ APK_Unpacked\        APK 解包
│   ├─ il2cpp\              libil2cpp + metadata（已解密）+ dump
│   ├─ assets\              导出的资源
│   ├─ server\              本地假服务端（待建）
│   └─ hooks\               客户端 hook/patch（待建）
├─ _work\                   中间产物
│   ├─ il2cpp\              metadata 还原、dump
│   ├─ fakeserver\          抓包/假服务端
│   ├─ pki\                 自签 CA（复用双生视界那套思路）
│   ├─ re\                  RVA 索引、反编译脚本
│   ├─ shots\               截图取证
│   └─ tools\               工具脚本
├─ 资源\                     导出的美术/音频/剧情（后期）
├─ Tools -> <OTHER_PROJECT>   （目录联接，复用 il2cppdumper/ghidra/JDK 等）
└─ README.md / RESUME.md
```

## 3. 已确认的技术事实（可复用，别重做）

### 3.1 资源包 = 32 字节头 + 标准 UnityFS
- `assets/PlayerAssets/*.bundle` 共 11,418 个，总 3035 MB。
- 每个 `.bundle` **前 32 字节是 xasset 的自定义头**，从第 32 字节开始就是标准 `UnityFS`（`5.x.x` / `2021.3.32f1c1`）。
- 验证：`d.find(b"UnityFS") == 32`；`d[32:40] == b"UnityFS"`。
- 少数超大文件本身是 MP4（如 59 MB 的 `3fdeb5c6...bundle` 头是 `ftypmp42`）→ 视频没包头。
- **导出方法：`data[32:]` 直接喂 UnityPy 即可。**

### 3.2 global-metadata.dat = 整体 XOR 0x66
- 原文件 8,752,052 B，头 8 字节是自定义头，其余 **逐字节 XOR 0x66**。
- 还原后 `magic=AF1BB1FA`、`version=29`，31 个 section 完全连续、末尾正好等于文件长度 → **metadata 完整无损**。
- 还原脚本产物：`_work\il2cpp\global-metadata.v29.dat`（另有 v24/v27/v31 试验品）。
- 已知：`Il2CppDumper` 直接喂会抛 `System.IndexOutOfRangeException`（在 `Metadata..ctor`），待解决；可换 Cpp2IL / Il2CppInspector，或自写解析（section 表已经验证过）。

### 3.3 在线资源（黄金窗口，趁现在拉）
- 更新清单：`https://elpis.17995cdn.com/Android/UpdateInfo/updateinfo.json`
  ```json
  {"file":"versions_vA162.D415.O170.V6_134405862109014364.json","hash":"7f339db6...",
   "downloadURL":"https://elpis.17995cdn.com/Android/Bundles",
   "playerURL":"https://xl.haoplay.com.cn/dl","latestVersion":"1.2", ...}
  ```
- 线上最新：**Arts 162 / Data 415 / Other 170 / Video 6**（APK 内置只有 137/342/142/6）→ 线上比包内新。
- 资源根：`https://elpis.17995cdn.com/Android/Bundles/`
- 客户端资源清单：`assets/PlayerAssets/playerassets.json`（628 KB，xasset 清单，每条 `{key, offset:32}`）。
- **下一步就是写个爬虫把 Bundles/ 全量同步到本地。**

### 3.4 安全组件（改装时要注意）
- `libsecsdk.so`、`libthemis.so`、`libr9t.so`、`libmsaoaidsec.so`、Bugly、TapTap SDK、小米/华为推送。
- dex/lib 里出现 `xposed`、`frida` 字符串 → 有反调试/反 hook 探测（未见 jiagu/bangcle 等壳）。
- `boot.config` 里 `wait-for-native-debugger=0`（好消息，不卡调试器）。
- `res/xml/network_security_config.xml` 只有 `cleartextTrafficPermitted`，**没有 `<pin-set>`** → 无声明式证书固定，系统 CA + mitm 有戏。

## 4. 待办（优先级）

1. **P0 抢数据**：全量同步 `elpis.17995cdn.com/Android/Bundles/`（含 updateinfo → versions_*.json → 每个 key 的 bundle）。
2. **P1 抓包**：游戏在模拟器跑通 → 装系统 CA + 透明代理，抓登录/主界面/战斗。需要能登（游客或用户回家协助）。
3. **P1 代码结构**：修通 metadata dump（Il2CppDumper/Cpp2IL/自写），产出类名方法名，定位网络层（协议、加解密）。
4. **P2 资源导出**：UnityPy 批量导贴图/模型/Live2D/音频/剧情文本。
5. **P3 假服务端**：按协议文档搭本地服务端（复用双生视界那套 Python 版 gateway 架构）。

## 5. 铁律

- 本目录只做**个人研究/数字化保存**，不传播、不收费、不分发资源本体。
- 所有中间产物只写 `_work\`；`APK\` 只放原始包。
- 一手结论必须带证据（日志/字节/URL），不许猜完就当结论。
- 每动一次环境（模拟器/服务/证书）都记到 `RESUME.md`，方便断点续跑。
