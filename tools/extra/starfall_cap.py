#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""星落抓包环境一键准备：等 adb → root → 装自签 CA 到系统信任库 → 设全局代理 → 启动游戏。
用法: python starfall_cap.py [--status|--proxy-only|--clear-proxy]
"""
import os, subprocess, sys, time

LD = r"<OTHER_PROJECT>"
ADB = os.path.join(LD, "adb.exe")
LDC = os.path.join(LD, "ldconsole.exe")
PKI = r"<OTHER_PROJECT>"
HOSTIP = "192.168.1.10"
PROXY_PORT = "8888"
PKG = "cn.haoplay.game.and.elpis"
ACT = "cn.haoplay.game.and.elpis/com.pn.sdk.activitys.PnAppStartUpActivity"

def run(args, timeout=180):
    p = subprocess.run(args, capture_output=True, timeout=timeout)
    return ((p.stdout or b"") + (p.stderr or b"")).decode("utf-8", "replace").strip()

def sh(cmd, timeout=180):
    inner = cmd.replace('"', '\\"')
    return run([ADB, "shell", 'su -c "%s"' % inner], timeout=timeout)

def dev_state():
    out = run([ADB, "devices"])
    for line in out.splitlines()[1:]:
        if "emulator-5554" in line or "127.0.0.1:5555" in line:
            if line.strip().endswith("device"):
                return "device"
            if "offline" in line:
                return "offline"
    return "absent"

def wait_device(limit=300):
    t0 = time.time()
    while time.time() - t0 < limit:
        if dev_state() == "device":
            return True
        time.sleep(5)
    return False

def main():
    args = sys.argv[1:]
    if "--status" in args:
        print("adb state:", dev_state())
        if dev_state() == "device":
            print("id:", sh("id"))
            print("cacerts(12ba):", sh("ls /system/etc/security/cacerts | grep 12ba"))
            print("proxy:", run([ADB, "shell", "settings get global http_proxy"]))
            print("pkg:", run([ADB, "shell", "pm list packages | grep elpis"]))
        return
    if "--clear-proxy" in args:
        run([ADB, "shell", "settings put global http_proxy :0"])
        run([ADB, "shell", "settings delete global http_proxy"])
        print("proxy cleared")
        return
    if not wait_device():
        print("!! 模拟器 adb 仍未上线，先在 GUI 里重启模拟器")
        return 2
    print("== adb online")
    ident = sh("id")
    print("== su:", ident)
    if "uid=0" not in ident:
        print("== 未 root，先开 root（需重启模拟器）")
        run([LDC, "modify", "--index", "0", "--root", "1"])
        run([LDC, "reboot", "--index", "0"])
        time.sleep(30)
        if not wait_device(360):
            print("!! root 重启后 adb 没回来")
            return 3
        print("== su:", sh("id"))
    # 1) CA
    sh("mkdir -p /data/local/tmp/cap")
    if "12ba1d7a.0" not in sh("ls /data/local/tmp/cap/cacerts 2>/dev/null"):
        sh("rm -rf /data/local/tmp/cap/cacerts; mkdir -p /data/local/tmp/cap/cacerts")
        sh("cp /apex/com.android.conscrypt/cacerts/* /data/local/tmp/cap/cacerts/ 2>/dev/null")
        run([ADB, "push", os.path.join(PKI, "ca.crt"), "/data/local/tmp/cap/ca.crt"])
        sh("cp /data/local/tmp/cap/ca.crt /data/local/tmp/cap/cacerts/12ba1d7a.0; chmod 644 /data/local/tmp/cap/cacerts/*")
    out = sh("mount --bind /data/local/tmp/cap/cacerts /apex/com.android.conscrypt/cacerts 2>&1; "
             "mount --bind /data/local/tmp/cap/cacerts /system/etc/security/cacerts 2>&1; "
             "echo CA=$(ls /system/etc/security/cacerts | grep -c 12ba)")
    print("== CA:", out.replace("\n", " "))
    # 2) 清掉双生视界的 hosts 补丁（避免干扰星落解析）
    out = sh("umount /system/etc/hosts 2>/dev/null; echo HOSTS_LINES=$(wc -l < /system/etc/hosts)")
    print("== hosts:", out.replace("\n", " "))
    # 3) 代理
    run([ADB, "shell", "settings put global http_proxy %s:%s" % (HOSTIP, PROXY_PORT)])
    print("== proxy:", run([ADB, "shell", "settings get global http_proxy"]))
    print("== pkg:", run([ADB, "shell", "pm list packages | grep elpis"]))
    if "--proxy-only" not in args:
        out = run([ADB, "shell", "am start -n %s" % ACT])
        print("== start:", out.splitlines()[0] if out else "")
    print("READY")

if __name__ == "__main__":
    sys.exit(main() or 0)
