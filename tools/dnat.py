"""把设备上 →游戏服 8801 的流量劫持到本机代理（需要 root）。

用法:
  python dnat.py on  --pc 192.168.1.10            # 启用
  python dnat.py off                              # 撤销
  python dnat.py show                             # 查看现有规则
  python dnat.py on  --pc 192.168.1.10 --serial emulator-5554

设备选择：
  环境变量 ADB        adb 可执行文件路径（默认 "adb"，即依赖 PATH）
  环境变量 ANDROID_SERIAL 或 --serial 指定设备

规则:
  OUTPUT      : 8801 → <PC_IP>:8801
  POSTROUTING : 回程包做 MASQUERADE，否则游戏会因为源 IP 是内网地址而丢包
"""
import argparse
import os
import socket
import subprocess
import sys

PORT = 8801
IFACE = "wlan0"


def adb():
    return os.environ.get("ADB", "adb")


def sh(serial, cmd):
    args = [adb()]
    if serial:
        args += ["-s", serial]
    args += ["shell", "su 0 sh -c '%s'" % cmd]
    return subprocess.run(args, capture_output=True, text=True, timeout=60)


def rules(pc_ip):
    dst = "%s:%d" % (pc_ip, PORT)
    del_out = ("iptables -t nat -D OUTPUT -p tcp --dport %d -j DNAT --to-destination %s"
               % (PORT, dst))
    del_post = ("iptables -t nat -D POSTROUTING -o %s -p tcp -d %s --dport %d -j MASQUERADE"
                % (IFACE, pc_ip, PORT))
    return del_out, del_post


def guess_lan_ip():
    """拿本机在局域网里的地址（不产生真实流量）。"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def main():
    ap = argparse.ArgumentParser(description="设备侧 8801 DNAT 开关")
    ap.add_argument("action", nargs="?", default="show", choices=["on", "off", "show"])
    ap.add_argument("--pc", help="本机局域网 IP（默认自动探测）")
    ap.add_argument("--serial", default=os.environ.get("ANDROID_SERIAL", ""),
                    help="设备序列号（默认取 ANDROID_SERIAL）")
    args = ap.parse_args()

    if args.action == "on":
        pc_ip = args.pc or guess_lan_ip()
        del_out, del_post = rules(pc_ip)
        add_out = del_out.replace(" -D ", " -A ")
        add_post = del_post.replace(" -D ", " -A ")
        for r in (del_out, del_post):
            sh(args.serial, r)          # 先清，避免重复叠加
        for r in (add_out, add_post):
            p = sh(args.serial, r)
            if p.returncode != 0:
                print("失败:", r, (p.stdout or "") + (p.stderr or ""))
                sys.exit(1)
        print("已开启：设备 8801 → %s:%d" % (pc_ip, PORT))
        print("别忘了在本机跑 python proxy8801.py（或 fake.py --port %d）" % PORT)
    elif args.action == "off":
        pc_ip = args.pc or guess_lan_ip()
        for r in rules(pc_ip):
            sh(args.serial, r)
        print("已撤销")
    else:
        p = sh(args.serial, "iptables -t nat -L OUTPUT -n -v; echo ---; "
                            "iptables -t nat -L POSTROUTING -n -v")
        print(p.stdout or p.stderr)


if __name__ == "__main__":
    main()
