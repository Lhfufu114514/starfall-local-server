"""按时间顺序输出 TCP 8801 上的帧时间线（含方向/命令/长度/前 80 字节 hex）"""
import json
import os
import struct
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pbcap  # noqa: E402

PORT = 8801


def main():
    pcap = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(pcap), "timeline.txt")
    pkts, linktype = pbcap.read_pcap(pcap)

    # 按流收集 (ts, seq, payload)
    flows = defaultdict(list)
    for ts, pkt in pkts:
        r = pbcap.pkt_ip_tcp(pkt, linktype)
        if not r:
            continue
        sip, sport, dip, dport, seq, payload = r
        if dport != PORT and sport != PORT:
            continue
        key = (sip, sport, dip, dport)
        flows[key].append((ts, seq, payload))

    lines = []
    events = []
    for key, segs in flows.items():
        sip, sport, dip, dport = key
        d = "c2s" if dport == PORT else "s2c"
        base = min(s for _, s, _ in segs)
        # 逐个包切帧：用累积流长度定位帧边界
        buf = b""
        for ts, seq, payload in sorted(segs, key=lambda x: x[1]):
            if not payload:
                continue
            offset = seq - base
            if offset > len(buf):
                buf += b"\x00" * (offset - len(buf))
            if offset + len(payload) > len(buf):
                buf += payload[len(buf) - offset:]
            else:
                buf = buf[:offset] + payload + buf[offset + len(payload):]
            # 尝试从上次位置继续切帧
            i = getattr(main, "_pos_%s_%s" % (sport, dport), None)
        # 简化：整段重组后切帧，但用每个包的 ts 作为帧近似时间
        buf, _ = pbcap.reassemble([(s, p) for _, s, p in segs])
        frames = pbcap.split_frames(buf)
        tss = sorted([t for t, _, _ in segs])
        for idx, (cmd, body) in enumerate(frames):
            approx = tss[min(idx, len(tss) - 1)]
            events.append((approx, d, cmd, len(body), body[:60].hex()))

    events.sort()
    t0 = events[0][0] if events else 0
    for ts, d, cmd, ln, hx in events:
        lines.append("%8.3f  %s  %-7d len=%-6d %s" % (ts - t0, d, cmd, ln, hx))

    open(out, "w", encoding="utf-8").write("\n".join(lines))
    print("\n".join(lines[:60]))
    print("... total %d frames -> %s" % (len(events), out))


if __name__ == "__main__":
    main()
