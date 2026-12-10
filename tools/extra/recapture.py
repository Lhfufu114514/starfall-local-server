#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重抓流水线：start（挂 DNAT+起代理） / stop（撤 DNAT+停代理+重建 bank/ntf+自测） / status

用法：
    python recapture.py start   # 需要模拟器已启动、游戏在桌面
    python recapture.py stop
    python recapture.py status
"""
import os
import signal
import subprocess
import sys
import time

ROOT = r"<PROJECT>"
WORK = os.path.join(ROOT, "_work")
LIVE = os.path.join(WORK, "capture", "live")
TOOLS = os.path.join(WORK, "tools")
SERVER = os.path.join(WORK, "server")
ADB = r"<OTHER_PROJECT>"
PKG = "cn.haoplay.game.and.elpis"
PY = sys.executable


def run(cmd, timeout=120):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


def adb(*args):
    return run('"%s" -s emulator-5554 %s' % (ADB, " ".join(args)))


def dnat(action):
    r = run('"%s" -X utf8 "%s" %s' % (PY, os.path.join(TOOLS, "dnat.py"), action))
    return (r.stdout or r.stderr or "").strip()


def proxy_pids():
    r = run('powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8801 -State Listen '
            '-ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess"')
    return [int(x) for x in (r.stdout or "").split() if x.strip().isdigit()]


def cmd_status():
    dev = adb("get-state")
    print("adb:", (dev.stdout or dev.stderr or "").strip() or "?")
    print("代理监听 8801:", proxy_pids() or "无")
    print("DNAT 规则:")
    print(dnat("show").strip()[:400])
    live = os.path.join(LIVE, "stream.jsonl")
    n = sum(1 for _ in open(live, encoding="utf-8", errors="replace")) if os.path.exists(live) else 0
    print("实时抓包帧数:", n)
    probe = adb("shell pidof " + PKG)
    print("游戏 pid:", (probe.stdout or "").strip() or "未运行")


def cmd_start():
    os.makedirs(LIVE, exist_ok=True)
    for path in (os.path.join(LIVE, "stream.jsonl"),
                 os.path.join(SERVER, "proxy.log")):
        if os.path.exists(path):
            os.remove(path)
    print(dnat("on"))
    log = open(os.path.join(SERVER, "proxy.log"), "a", encoding="utf-8")
    subprocess.Popen([PY, "-X", "utf8", os.path.join(SERVER, "proxy8801.py"),
                      "--bind", "0.0.0.0", "--port", "8801",
                      "--capture", os.path.join(LIVE, "stream.jsonl")],
                     creationflags=0x00000008, stdout=log, stderr=log)
    time.sleep(2)
    print("代理 pid:", proxy_pids())
    print("\n>>> 现在请手动操作：点 START → 短信登录 → 进主界面 → 点【成员】【商店】【抽卡页】")
    print(">>> 完成后执行：python recapture.py stop")


def cmd_stop():
    for pid in proxy_pids():
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    print(dnat("off"))
    time.sleep(1)
    steps = [
        ("build_bank.py", ""),
        ("build_ntf.py", ""),
        ("bank_check.py", ""),
        ("fake.py", "--selftest --bank %s" % os.path.join(SERVER, "bank2.json")),
    ]
    for tool, args in steps:
        path = os.path.join(TOOLS if tool != "fake.py" else SERVER, tool)
        if not os.path.exists(path):
            print("[缺] %s" % tool)
            continue
        r = run('"%s" -X utf8 "%s" %s' % (PY, path, args), timeout=600)
        tail = " | ".join((r.stdout or r.stderr or "").strip().splitlines()[-2:])
        print("[%s] %s" % (tool, tail))
    print("\n验收：101002 > 3000B、101106 > 1000B、selftest 105/105")


COMMANDS = {"start": cmd_start, "stop": cmd_stop, "status": cmd_status}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(1)
    COMMANDS[sys.argv[1]]()
