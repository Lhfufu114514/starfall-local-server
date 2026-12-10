# -*- coding: utf-8 -*-
"""wallet_oneshot.py —— PC 版「一键骨灰盒」：起代理 → 等玩家登录 → 自动导出 .dsp

用法（玩家侧，一条命令）：
    python wallet_oneshot.py --out "%USERPROFILE%\Desktop\我的星落数据.dsp" --seconds 180

原理：
  adb 把设备 8801 重定向到本机代理（无需 root，用 adb reverse 反过来不行——是设备→宿主的 TCP，
  所以用 iptables 在设备侧 DNAT，或让玩家把代理指向本机）；
  本脚本负责：拉起 proxy8801.py → 等待帧数增长 → 调 wallet.py build → 收尾。
"""
import argparse, os, subprocess, sys, time, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))          # <PROJECT>
SRV = os.path.join(ROOT, "_work", "server", "proxy8801.py")
CAP = os.path.join(ROOT, "_work", "capture", "live", "stream.jsonl")
ADB = r"<OTHER_PROJECT>"

def frames():
    if not os.path.exists(CAP):
        return 0
    n = 0
    with open(CAP, encoding="utf-8", errors="replace") as f:
        for _ in f:
            n += 1
    return n

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seconds", type=int, default=180, help="最长等待时间")
    ap.add_argument("--no-adb", action="store_true")
    a = ap.parse_args()

    before = frames()
    print("[1/4] 启动本地代理 :8801 → 官方服务器（不改证书、不改客户端）")
    p = subprocess.Popen([sys.executable, "-X", "utf8", SRV], cwd=os.path.dirname(SRV),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)

    if not a.no_adb:
        print("[2/4] 设备侧接管 8801（需要 adb + root；没有 root 就手动设代理）")
        subprocess.run([ADB, "shell", "su 0 sh /data/local/tmp/dnat_on.sh"], capture_output=True)

    print("[3/4] 请在游戏里登录一次（最多等 %d 秒）..." % a.seconds)
    t0 = time.time(); last = before
    while time.time() - t0 < a.seconds:
        time.sleep(3)
        now = frames()
        if now != last:
            print("      已录 %d 帧" % now)
            last = now
    got = frames()

    print("[4/4] 收尾并打包（新增 %d 帧）" % (got - before))
    try:
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "wallet.py"),
                        "build", "--capture", CAP, "--out", a.out], check=False)
    finally:
        p.terminate()
        if not a.no_adb:
            subprocess.run([ADB, "shell", "su 0 sh /data/local/tmp/dnat_off.sh"], capture_output=True)
    print("完成：", a.out)

if __name__ == "__main__":
    main()
