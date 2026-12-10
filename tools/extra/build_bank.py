"""把已抓到的 pcap 抽成「请求命令 -> 应答体」回放库。

规律：整个星落协议是 应答命令号 == 请求命令号 + 100000
  (1002→101002, 1301→101301, 1501→101501, 10502→110502, 1901→101901, 12002→112002 ...)

输出 _work\server\bank.json:
  { "<req_cmd>": { "resp_cmd": <int>, "body_hex": "<应答 protobuf 体>" }, ... }
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pbcap  # noqa: E402

ROOT = r"<PROJECT>"
OUT = os.path.join(ROOT, "_work", "server", "bank.json")
PCAPS = [
    os.path.join(ROOT, "_work", "capture", "login.pcap"),
    os.path.join(ROOT, "_work", "capture", "gacha1.pcap"),
    os.path.join(ROOT, "_work", "capture", "battle1.pcap"),
    os.path.join(ROOT, "_work", "capture", "shop1.pcap"),
]
PORT = 8801


def frames_by_cmd(pcap):
    pkts, linktype = pbcap.read_pcap(pcap)
    flows = {}
    for ts, pkt in pkts:
        r = pbcap.pkt_ip_tcp(pkt, linktype)
        if not r:
            continue
        sip, sport, dip, dport, seq, payload = r
        if dport != PORT and sport != PORT:
            continue
        key = (sip, sport, dip, dport)
        flows.setdefault(key, []).append((seq, payload))
    out = {}
    for key, segs in flows.items():
        buf, _ = pbcap.reassemble(segs)
        d = "c2s" if key[3] == PORT else "s2c"
        out.setdefault(d, []).extend(pbcap.split_frames(buf))
    return out


def main():
    bank = {}
    stats = []
    for pcap in PCAPS:
        if not os.path.exists(pcap):
            print("skip missing", pcap)
            continue
        fr = frames_by_cmd(pcap)
        s2c = {}
        for cmd, body in fr.get("s2c", []):
            s2c.setdefault(cmd, body)
        for cmd, body in fr.get("c2s", []):
            want = cmd + 100000
            if want in s2c:
                bank[str(cmd)] = {"resp_cmd": want, "req_hex": body.hex(), "body_hex": s2c[want].hex()}
        stats.append("%s: c2s=%d s2c=%d 可用=%d" % (
            os.path.basename(pcap), len(fr.get("c2s", [])), len(fr.get("s2c", [])), len(bank)))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(bank, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n".join(stats))
    print("bank: %d 个可回放命令 -> %s" % (len(bank), OUT))
    print("命令：", " ".join(sorted(bank, key=int)))


if __name__ == "__main__":
    main()
