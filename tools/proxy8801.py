"""星落 8801 透明代理（透传 + 全量记录 + 就地改写）

用法:
  python proxy8801.py                # 默认监听 0.0.0.0:8801，上游读 upstream.json
  python proxy8801.py --upstream 1.2.3.4:8801
  python proxy8801.py --listen 8801 --upstream-host x.x.x.x

产物:
  _work/capture/live/stream.jsonl   每帧一条：时间/连接号/方向/cmd/长度/hex/字段树
  _work/server/proxy.log            运行日志

改写规则（可选）: _work/server/rewrite.json
  {"<s2c_cmd>": [{"path": "2.2.1.2", "value": 999999}]}   # path 用 pbdecode 的树路径
"""
import argparse
import json
import os
import socket
import struct
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CAP = os.path.normpath(os.path.join(HERE, "..", "capture", "live"))
os.makedirs(CAP, exist_ok=True)

LOCK = threading.Lock()
LOG = open(os.path.join(HERE, "proxy.log"), "a", encoding="utf-8")
STREAM = open(os.path.join(CAP, "stream.jsonl"), "a", encoding="utf-8")


def log(msg):
    line = "%s %s" % (time.strftime("%H:%M:%S"), msg)
    with LOCK:
        print(line, flush=True)
        LOG.write(line + "\n")
        LOG.flush()


# ---------------- protobuf 通用解码 ----------------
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
            break
    raise ValueError("varint")


def try_decode(b, depth=0, max_depth=6):
    """尽力解码成树；解不动就返回 None"""
    if depth > max_depth or not b:
        return None
    i = 0
    out = {}
    try:
        while i < len(b):
            key, i = read_varint(b, i)
            fn, wt = key >> 3, key & 7
            if fn == 0:
                return None
            if wt == 0:
                v, i = read_varint(b, i)
                out.setdefault(str(fn), []).append(v)
            elif wt == 2:
                ln, i = read_varint(b, i)
                if ln > len(b) - i:
                    return None
                chunk = b[i:i + ln]
                i += ln
                sub = try_decode(chunk, depth + 1, max_depth)
                if sub is not None and isinstance(sub, dict) and sub:
                    out.setdefault(str(fn), []).append(sub)
                else:
                    try:
                        s = chunk.decode("utf-8")
                        if s.isprintable() and len(s) <= 200:
                            out.setdefault(str(fn), []).append(s)
                        else:
                            out.setdefault(str(fn), []).append({"hex": chunk.hex()})
                    except Exception:
                        out.setdefault(str(fn), []).append({"hex": chunk.hex()})
            elif wt == 5:
                if i + 4 > len(b):
                    return None
                out.setdefault(str(fn), []).append(struct.unpack_from("<I", b, i)[0])
                i += 4
            elif wt == 1:
                if i + 8 > len(b):
                    return None
                out.setdefault(str(fn), []).append(struct.unpack_from("<Q", b, i)[0])
                i += 8
            else:
                return None
        return out
    except Exception:
        return None


def load_rewrite():
    p = os.path.join(HERE, "rewrite.json")
    if not os.path.exists(p):
        return {}
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception as e:
        log("rewrite.json parse error: %s" % e)
        return {}


def apply_rewrite(cmd, body, rules):
    """rules: {"10502": [{"path":"2.1","value":1}]}  —— 目前只支持顶层字段整体替换"""
    ops = rules.get(str(cmd))
    if not ops:
        return body
    # 简化实现：整包替换（"hex"）或按顶层字段重编码（"set"）
    for op in ops:
        if "hex" in op:
            return bytes.fromhex(op["hex"])
    return body


# ---------------- 帧收发 ----------------
class Conn:
    def __init__(self, cid, sock, upstream):
        self.cid = cid
        self.sock = sock
        self.up = upstream
        self.rules = load_rewrite()
        self.seq = 0

    def pump(self, src, dst, direction):
        buf = b""
        rawmode = False
        first = True
        try:
            while True:
                data = src.recv(65536)
                if not data:
                    break
                if first:
                    first = False
                    log("conn%d %s first32=%s" % (self.cid, direction, data[:32].hex()))
                if rawmode:
                    dst.sendall(data)
                    continue
                buf += data
                while len(buf) >= 8:
                    ln = struct.unpack_from(">I", buf, 0)[0]
                    cmd = struct.unpack_from(">I", buf, 4)[0]
                    total = 8 + ln          # ln = payload 长度；整帧 = 8 + ln
                    if ln > 8 * 1024 * 1024:
                        log("conn%d %s bad frame len %d head=%s -> raw passthrough" % (
                            self.cid, direction, ln, buf[:32].hex()))
                        rawmode = True
                        dst.sendall(buf)
                        buf = b""
                        continue
                    if len(buf) < total:
                        break
                    frame = buf[:total]
                    buf = buf[total:]
                    body = frame[8:total]
                    if direction == "s2c":
                        nb = apply_rewrite(cmd, body, self.rules)
                        if nb is not body:
                            frame = struct.pack(">II", len(nb), cmd) + nb
                            body = nb
                    self.record(direction, cmd, body)
                    dst.sendall(frame)
        except Exception as e:
            log("conn%d %s end (%s)" % (self.cid, direction, type(e).__name__))
        finally:
            for s in (src, dst):
                try:
                    s.shutdown(socket.SHUT_RDWR)
                except Exception:
                    pass
                try:
                    s.close()
                except Exception:
                    pass

    def record(self, direction, cmd, body):
        tree = try_decode(body)
        rec = {
            "t": time.strftime("%H:%M:%S"),
            "conn": self.cid,
            "dir": direction,
            "cmd": cmd,
            "len": len(body),
            "hex": body.hex(),          # 完整保存：离线回放需要完整应答
            "tree": tree,
        }
        with LOCK:
            STREAM.write(json.dumps(rec, ensure_ascii=False) + "\n")
            STREAM.flush()
        log("conn%d %s cmd=%d len=%d %s" % (
            self.cid, direction, cmd, len(body),
            "" if tree is None else json.dumps(tree, ensure_ascii=False)[:160]))


def handle(cid, client, host, port):
    try:
        up = socket.create_connection((host, port), timeout=15)
    except Exception as e:
        log("conn%d upstream fail %s:%d (%r)" % (cid, host, port, e))
        client.close()
        return
    up.settimeout(None)
    client.settimeout(None)
    log("conn%d up -> %s:%d" % (cid, host, port))
    c = Conn(cid, client, up)
    t1 = threading.Thread(target=c.pump, args=(client, up, "c2s"), daemon=True)
    t2 = threading.Thread(target=c.pump, args=(up, client, "s2c"), daemon=True)
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    log("conn%d closed" % cid)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--listen", type=int, default=8801)
    ap.add_argument("--upstream", default=None, help="host:port")
    args = ap.parse_args()

    host, port = None, 8801
    if args.upstream:
        host, port = args.upstream.split(":")
        port = int(port)
    else:
        cfgp = os.path.join(HERE, "upstream.json")
        if os.path.exists(cfgp):
            cfg = json.load(open(cfgp, encoding="utf-8"))
            host, port = cfg["host"], int(cfg.get("port", 8801))
    if not host:
        raise SystemExit("缺少上游：--upstream host:port 或 upstream.json")

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", args.listen))
    srv.listen(16)
    log("listen 0.0.0.0:%d -> upstream %s:%d" % (args.listen, host, port))
    cid = 0
    while True:
        client, addr = srv.accept()
        cid += 1
        threading.Thread(target=handle, args=(cid, client, host, port), daemon=True).start()


if __name__ == "__main__":
    main()
