"""在模拟器上把 →游戏服的 8801 流量劫持到 PC 代理。

用法:
  python dnat.py on            应用 DNAT（需 root）
  python dnat.py off           撤销 DNAT
  python dnat.py show          查看当前规则

规则:
  iptables -t nat -A OUTPUT -p tcp --dport 8801 -j DNAT --to-destination <PC_IP>:8801
  # 回程 SNAT，否则游戏收到来自 192.168.1.10 的包会丢弃
  iptables -t nat -A POSTROUTING -o wlan0 -p tcp -d <PC_IP> --dport 8801 -j MASQUERADE
"""
import subprocess
import sys

ADB = r"<OTHER_PROJECT>"
SERIAL = "emulator-5554"
PC_IP = "192.168.1.10"
PORT = 8801

MARK = "DSSJ8801"
RULES = [
    "iptables -t nat -D OUTPUT -p tcp --dport %d -j DNAT --to-destination %s:%d" % (PORT, PC_IP, PORT),
    "iptables -t nat -D POSTROUTING -o wlan0 -p tcp -d %s --dport %d -j MASQUERADE" % (PC_IP, PORT),
]
ADD = [
    "iptables -t nat -A OUTPUT -p tcp --dport %d -j DNAT --to-destination %s:%d" % (PORT, PC_IP, PORT),
    "iptables -t nat -A POSTROUTING -o wlan0 -p tcp -d %s --dport %d -j MASQUERADE" % (PC_IP, PORT),
]


def sh(cmd):
    return subprocess.run([ADB, "-s", SERIAL, "shell", "su 0 sh -c '%s'" % cmd],
                          capture_output=True, text=True, timeout=60)


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else "show"
    if action == "on":
        for r in RULES:
            sh(r)
        for r in ADD:
            p = sh(r)
            if p.returncode != 0:
                print("失败:", r, p.stderr)
                return
        sh("ip rule add fwmark 0x%x table main 2>/dev/null" % 0xD5)
        print("已开启：8801 → %s:%d" % (PC_IP, PORT))
    elif action == "off":
        for r in RULES:
            sh(r)
        print("已撤销")
    else:
        p = sh("iptables -t nat -L OUTPUT -n -v; echo ---; iptables -t nat -L POSTROUTING -n -v")
        print(p.stdout)


if __name__ == "__main__":
    main()
