"""星落 (cn.haoplay.game.and.elpis) 抓包 -> 协议目录

用法:
  python pbcap.py <pcap> [--port 8801] [--out DIR]

做的事:
  1. 解析 pcap(LINUX_SLL2) -> IPv4/TCP
  2. 按四元组分流、按 seq 重组双向字节流
  3. 按 [u32 len][u32 cmd][protobuf body] 切帧(带重同步)
  4. 通用 protobuf 解码(递归, 带深/长限制)
  5. 输出 rpc_catalog.json / strings.json / summary.txt
"""
import json
import os
import struct
import sys
from collections import defaultdict

LINKTYPE_SLL2 = 276


# ---------------- pcap ----------------
def read_pcap(path):
    data = open(path, "rb").read()
    if data[:4] == b"\xd4\xc3\xb2\xa1":
        endian, nano = "<", False
    elif data[:4] == b"\xa1\xb2\xc3\xd4":
        endian, nano = ">", False
    elif data[:4] == b"\x4d\x3c\xb2\xa1":
        endian, nano = "<", True
    elif data[:4] == b"\xa1\xb2\x3c\x4d":
        endian, nano = ">", True
    else:
        raise SystemExit("not a pcap: %r" % data[:4])
    # linktype 在全局头 [20:24]
    linktype = struct.unpack_from(endian + "I", data, 20)[0]
    if linktype != LINKTYPE_SLL2 and linktype != 1:
        print("[warn] linktype=%d (expect 276/1)" % linktype)
    off = 24
    pkts = []
    while off + 16 <= len(data):
        ts, tusec, incl, orig = struct.unpack_from(endian + "IIII", data, off)
        off += 16
        pkt = data[off:off + incl]
        off += incl
        pkts.append((ts + (tusec / 1e9), pkt))
    return pkts, linktype


def pkt_ip_tcp(pkt, linktype):
    if linktype == LINKTYPE_SLL2:
        if len(pkt) < 20:
            return None
        proto = struct.unpack_from(">H", pkt, 0)[0]
        if proto != 0x0800:
            return None
        ip = pkt[20:]
    else:
        ip = pkt[14:]
    if len(ip) < 20:
        return None
    if (ip[0] >> 4) != 4:
        return None
    ihl = (ip[0] & 0xF) * 4
    proto = ip[9]
    if proto != 6:
        return None
    tcp = ip[ihl:]
    if len(tcp) < 20:
        return None
    sport, dport, seq = struct.unpack_from(">HHI", tcp, 0)
    doff = (tcp[12] >> 4) * 4
    payload = tcp[doff:]
    total_len = struct.unpack_from(">H", ip, 2)[0]
    if len(payload) + ihl + doff > total_len:
        payload = payload[:max(0, total_len - ihl - doff)]
    sip = ".".join(str(b) for b in ip[12:16])
    dip = ".".join(str(b) for b in ip[16:20])
    return sip, sport, dip, dport, seq, payload


# ---------------- 流重组 ----------------
def reassemble(segs):
    """segs: [(seq, bytes)] -> (bytes, gaps)"""
    if not segs:
        return b"", 0
    segs.sort(key=lambda x: x[0])
    out = bytearray()
    cur = None
    gaps = 0
    for seq, data in segs:
        if not data:
            continue
        if cur is None:
            cur = seq
            out += data
            cur += len(data)
            continue
        if seq > cur:
            gaps += seq - cur
            out += b"\x00" * 0
        if seq + len(data) <= cur:
            continue
        skip = cur - seq
        out += data[skip:]
        cur += len(data) - skip
    return bytes(out), gaps


# ---------------- 帧 ----------------
def split_frames(buf):
    frames = []
    i = 0
    n = len(buf)
    while i + 8 <= n:
        ln = struct.unpack_from(">I", buf, i)[0]
        cmd = struct.unpack_from(">I", buf, i + 4)[0]
        if 2 <= ln <= n - i - 8 and cmd < 0x7FFFFFFF:
            body = buf[i + 8:i + 8 + ln]
            frames.append((cmd, body))
            i += 8 + ln
        else:
            i += 1
    return frames


# ---------------- protobuf ----------------
def read_varint(b, i):
    shift = 0
    val = 0
    while i < len(b):
        c = b[i]
        i += 1
        val |= (c & 0x7F) << shift
        if not (c & 0x80):
            return val, i
        shift += 7
        if shift > 63:
            return None, i
    return None, i


def printable(b):
    try:
        s = b.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if not s:
        return ""
    good = sum(1 for ch in s if ch.isprintable() or ch in "\t\r\n")
    return s if good / len(s) > 0.85 else None


def pb_decode(b, depth=0, maxdepth=8):
    if depth > maxdepth or not b:
        return None
    out = defaultdict(list)
    i = 0
    n = len(b)
    while i < n:
        key, i = read_varint(b, i)
        if key is None:
            return None
        f, wt = key >> 3, key & 7
        if f <= 0 or f > 4096:
            return None
        if wt == 0:
            v, i = read_varint(b, i)
            if v is None:
                return None
            out[f].append(v)
        elif wt == 1:
            if i + 8 > n:
                return None
            out[f].append(struct.unpack_from("<Q", b, i)[0])
            i += 8
        elif wt == 5:
            if i + 4 > n:
                return None
            out[f].append(struct.unpack_from("<I", b, i)[0])
            i += 4
        elif wt == 2:
            ln, i = read_varint(b, i)
            if ln is None or i + ln > n:
                return None
            chunk = b[i:i + ln]
            i += ln
            s = printable(chunk) if ln <= 4096 else None
            if s is not None:
                out[f].append(s)
            else:
                sub = pb_decode(chunk, depth + 1, maxdepth) if ln > 2 else None
                out[f].append(sub if sub is not None else {"hex": chunk.hex()})
        else:
            return None
    return dict(out)


# ---------------- 主流程 ----------------
def main():
    pcap = sys.argv[1]
    port = 8801
    outdir = os.path.dirname(os.path.abspath(pcap))
    args = sys.argv[2:]
    for k, a in enumerate(args):
        if a == "--port":
            port = int(args[k + 1])
        if a == "--out":
            outdir = args[k + 1]
    os.makedirs(outdir, exist_ok=True)

    pkts, linktype = read_pcap(pcap)
    flows = defaultdict(lambda: defaultdict(list))
    nbytes = 0
    for ts, pkt in pkts:
        r = pkt_ip_tcp(pkt, linktype)
        if not r:
            continue
        sip, sport, dip, dport, seq, payload = r
        if dport != port and sport != port:
            continue
        nbytes += len(payload)
        flows[(sip, sport, dip, dport)][seq].append(payload)

    print("packets=%d flows=%d payload_bytes=%d" % (len(pkts), len(flows), nbytes))

    catalog = {}
    strings = {}
    summary = []
    for (sip, sport, dip, dport), segs in sorted(flows.items(), key=lambda x: -sum(len(v) for v in x[1].values())):
        merged = []
        for seq, chunks in segs.items():
            merged.append((seq, b"".join(chunks)))
        buf, gaps = reassemble(merged)
        frames = split_frames(buf)
        direction = "c2s" if dport == port else "s2c"
        summary.append("%s:%d -> %s:%d [%s] bytes=%d gaps=%d frames=%d" % (sip, sport, dip, dport, direction, len(buf), gaps, len(frames)))
        for cmd, body in frames:
            tree = pb_decode(body)
            ent = catalog.setdefault(str(cmd), {"cmd": cmd, "count": 0, "dirs": set(), "lens": [], "samples": []})
            ent["count"] += 1
            ent["dirs"].add(direction)
            ent["lens"].append(len(body))
            if len(ent["samples"]) < 3:
                ent["samples"].append({"dir": direction, "len": len(body), "hex": body.hex()[:400], "tree": tree})
            collect_strings(tree, cmd, strings)

    out = {}
    for k, v in catalog.items():
        v["dirs"] = sorted(v["dirs"])
        v["lens"] = sorted(set(v["lens"]))[:12]
        out[k] = v
    json.dump(out, open(os.path.join(outdir, "rpc_catalog.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    strings = {k: sorted(v) for k, v in strings.items()}
    json.dump(strings, open(os.path.join(outdir, "strings.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(outdir, "summary.txt"), "w", encoding="utf-8").write("\n".join(summary))

    print("\n".join(summary[:12]))
    print("\ncmd inventory (cmd: count dirs lens):")
    for k in sorted(out, key=lambda x: int(x)):
        v = out[k]
        print("  %-8s %3d  %-6s %s" % (k, v["count"], ",".join(v["dirs"]), v["lens"][:5]))
    print("\nstrings: %d keys" % len(strings))


def collect_strings(tree, cmd, acc, path=""):
    if not isinstance(tree, dict):
        return
    for k, vs in tree.items():
        p = "%s.%s" % (path, k) if path else str(k)
        for v in vs:
            if isinstance(v, str):
                acc.setdefault(v, set()).add("%s@%s" % (cmd, p))
            elif isinstance(v, dict):
                collect_strings(v, cmd, acc, p)
    return


if __name__ == "__main__":
    main()
