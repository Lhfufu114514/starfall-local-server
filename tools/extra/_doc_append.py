import io
p=r"<PROJECT>"
s=open(p,encoding="utf-8").read()
add = """
---

## 10. 我们的开源仓库（已上线）

**https://github.com/Lhfufu114514/starfall-local-server**

| 文件 | 作用 |
|---|---|
| `server/bank.json` | 105 条命令的请求+应答全量 hex（**已脱敏，JWT 抹除**） |
| `server/fake.py` | 回放服务端（`--port` 监听 / `--selftest` 自测） |
| `server/ntf.json` | 服务端主动推送样本 |
| `tools/proxy8801.py` | 透明代理 + 录制器 |
| `tools/dnat.py` | 设备侧 8801 DNAT 开关（root） |
| `tools/proto.py` / `modify.py` / `pbdecode.py` / `wallet.py` | 字段定位 / 数值改写 / pcap 解析 / 骨灰盒 |
| `docs/PROTOCOL.md` | 帧格式、登录链、字段路径（与 XL 的 `Wire.java` 互相印证） |
| `docs/CAPTURE.md` | 抓包完整步骤 + 6 个坑 |
| `docs/API.md` / `docs/FIELDS.md` / `docs/commands.md` | 命令-字段树 / 字段对照 / 105 命令清单 |

不含游戏本体与美术资源；脚本内绝对路径已改为参数/环境变量。
"""
if "## 10. 我们的开源仓库" not in s:
    s = s.rstrip() + "\n" + add
    open(p,"w",encoding="utf-8").write(s)
print("ok", len(s))
