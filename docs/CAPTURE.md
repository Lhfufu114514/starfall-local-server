# 抓包指南（以及我们踩过的坑）

## 为什么不能用 mitmproxy

客户端走 **libtnet**（腾讯网络库），特征：

1. **不读系统代理**（`http_proxy` 改了没用）；
2. **直连 IP**，DNS 结果直接连；
3. 即使强行劫持，也不信任用户 CA（自建根证书会被断）。

所以必须在**设备侧**把 TCP 流量改道。

## 方案 A：设备侧 DNAT（我们用的）

前提：设备 root（模拟器一般直接 `su`）。

```bash
# 设备上执行，或者用 tools/dnat.py on 自动做
iptables -t nat -A OUTPUT -p tcp --dport 8801 -j DNAT --to-destination <PC_IP>:8801
iptables -t nat -A POSTROUTING -p tcp -d <PC_IP> --dport 8801 -j MASQUERADE
```

PC 侧跑 `tools/proxy8801.py`：

```bash
# upstream.json: {"host": "<真实网关IP>", "port": 8801}
python tools/proxy8801.py
```

代理会：读帧 → 记日志（`stream.jsonl`）→ 原样转发 → 记录应答。链路对客户端完全透明。

用完记得撤销（`tools/dnat.py off`），否则客户端会一直连你。

## 方案 B：VPNService（未实现）

面向真机玩家的路线：App 内起 VpnService，把 8801 引到本地 loopback。骨灰盒最终形态应该走这条。

## 方案 C：直接监听 8801（调试用）

如果只想验证假服务端，不起上游转发，直接 `python server/fake.py --port 8801`。

---

## 踩过的坑（按损失排序）

### 1. 截断 400 字节（最惨）

第一版录制器写的是 `"hex": body[:400].hex()`，导致**所有大于 400 字节的应答都被截断**，包括：

- `101002`（登录，3,168 B）
- `10502` 抽卡（1,821 B）
- `101106`（1,121 B）
- `1503` 战斗编队（4,115 B）

一共 40 条命令作废，整轮抓包白做。

**教训：录制一律 `body.hex()` 全量，宁可文件大。**

### 2. `-U` 不加以防缓冲丢失

`tcpdump -w` 默认带块缓冲，中途 kill 会丢最后一片。要么 `-U`，要么发 SIGTERM 让它 flush。

### 3. adb 拉取中文路径会失败

`adb pull /sdcard/x.pcap "D:\中文路径\x.pcap"` 报 `cannot create file`。
先 `adb pull` 到 `%TEMP%`，再 `Copy-Item`。

### 4. PowerShell 的 `Start-Process` 会被环境变量搞死

环境里同时存在 `NO_PROXY` / `no_proxy` 时，`Start-Process` 抛「已添加项」。
改用 Python 的 `DETACHED_PROCESS` 拉起子进程更稳。

### 5. 客户端会缓存失败状态

DNAT 撤掉后，客户端可能卡在「当前网络不稳定」弹窗，反复重试也不恢复。
**直接 `am force-stop` 杀进程重开**即可，不要重启模拟器。

### 6. 心跳要回，但不用回内容

`1105` 心跳不回，客户端 `~30s` 后主动断链。回一个空 `101105` 就够。
