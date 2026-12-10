"""星落 假服务端 v0.1 —— 查表回放版

原理：
  - 客户端帧：[u32 BE len][u32 BE cmd][protobuf]
  - 应答命令 = 请求命令 + 100000
  - 应答体来自 bank.json（真实服务器抓包），只把 1.3（序号）改成请求里的序号
  - 没抓到的命令回一个最小包：1:{1:resp, 3:seq}

用法：
  python fake.py --port 8801            # 正常监听
  python fake.py --selftest             # 本地自测（起 18801，回放 bank 里所有请求）
"""
import json
import os
import socket
import struct
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BANK_PATH = os.path.join(HERE, "bank2.json")

# 可选：加载 local 目录下的改写器（proto.py / modify.py），用于离线时把金币/体力改大
TOOLS = os.path.join(os.path.dirname(HERE), "tools")
if TOOLS not in sys.path:
    sys.path.append(TOOLS)
try:
    from modify import apply as apply_modify, ITEM_NAMES
    HAVE_MODIFY = True
except Exception:
    HAVE_MODIFY = False
    print("[fake] 未加载 modify.py，改写功能关闭")


# ---------- protobuf 最小工具 ----------
def varint(b, i):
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
            raise ValueError("varint too long")
    raise ValueError("varint eof")


def enc_varint(v):
    out = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        if v:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def enc_key(field, wt):
    return enc_varint((field << 3) | wt)


def split_fields(buf):
    """-> [(field, wt, raw_bytes_including_key)]"""
    items = []
    i = 0
    n = len(buf)
    while i < n:
        start = i
        key, i = varint(buf, i)
        f, wt = key >> 3, key & 7
        if wt == 0:
            _, i = varint(buf, i)
        elif wt == 1:
            i += 8
        elif wt == 5:
            i += 4
        elif wt == 2:
            ln, i = varint(buf, i)
            i += ln
        else:
            raise ValueError("bad wiretype %d" % wt)
        if i > n:
            raise ValueError("truncated")
        items.append((f, wt, buf[start:i]))
    return items


def payload_of(raw, wt):
    """去掉 key 后返回 payload"""
    i = 0
    key, i = varint(raw, i)
    if (key & 7) == 2:
        ln, i = varint(raw, i)
        return raw[i:i + ln]
    return raw[i:]


def patch_seq(body, resp_cmd, seq):
    """把应答体里 1:{1:..,3:seq} 的序号改成 seq"""
    try:
        items = split_fields(body)
    except Exception:
        return body
    out = bytearray()
    patched = False
    for f, wt, raw in items:
        if f == 1 and wt == 2:
            sub = payload_of(raw, wt)
            try:
                subitems = split_fields(sub)
            except Exception:
                out += raw
                continue
            newsub = bytearray()
            for sf, swt, sraw in subitems:
                if sf == 3 and swt == 0:
                    newsub += enc_key(3, 0) + enc_varint(seq)
                    patched = True
                else:
                    newsub += sraw
            if not patched:  # 没有 3 字段就补一个
                newsub += enc_key(3, 0) + enc_varint(seq)
                patched = True
            out += enc_key(1, 2) + enc_varint(len(newsub)) + newsub
        else:
            out += raw
    if not patched:
        # 整个 body 里没有 1:{...} 头 → 在最前面补一个
        sub = enc_key(1, 0) + enc_varint(resp_cmd) + enc_key(3, 0) + enc_varint(seq)
        return enc_key(1, 2) + enc_varint(len(sub)) + sub + body
    return bytes(out)


def minimal_body(resp_cmd, seq):
    sub = enc_key(1, 0) + enc_varint(resp_cmd) + enc_key(3, 0) + enc_varint(seq)
    return enc_key(1, 2) + enc_varint(len(sub)) + sub


# ---------- 服务端 ----------
class FakeServer:
    def __init__(self, port, bank, verbose=True, modify=False):
        self.port = port
        self.bank = bank
        self.verbose = verbose
        self.modify = modify
        self.changes = []
        self.hits = {}
        self.misses = {}
        self.conns = 0
        self.lock = threading.Lock()

    def serve_forever(self):
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("0.0.0.0", self.port))
        srv.listen(8)
        print("[fake] listening on 0.0.0.0:%d, bank=%d" % (self.port, len(self.bank)))
        while True:
            c, addr = srv.accept()
            with self.lock:
                self.conns += 1
                cid = self.conns
            print("[fake] conn #%d from %s" % (cid, addr))
            threading.Thread(target=self.handle, args=(c, cid), daemon=True).start()

    def read_exact(self, c, n):
        buf = b""
        while len(buf) < n:
            chunk = c.recv(n - len(buf))
            if not chunk:
                return None
            buf += chunk
        return buf

    def handle(self, c, cid):
        c.settimeout(600)
        try:
            while True:
                hdr = self.read_exact(c, 8)
                if not hdr:
                    break
                ln, cmd = struct.unpack(">II", hdr)
                if ln > 8 * 1024 * 1024:
                    print("[fake] #%d bad len %d cmd %d" % (cid, ln, cmd))
                    break
                body = self.read_exact(c, ln) if ln else b""
                if body is None:
                    break
                resp_cmd, resp = self.respond(cmd, body)
                c.sendall(struct.pack(">II", len(resp), resp_cmd) + resp)
                if self.verbose:
                    print("[fake] #%d %s %d -> %d (%d B)" % (
                        cid, "hit " if str(cmd) in self.bank else "MISS", cmd, resp_cmd, len(resp)))
        except Exception as ex:
            print("[fake] #%d error: %r" % (cid, ex))
        finally:
            try:
                c.close()
            except Exception:
                pass
            print("[fake] #%d closed" % cid)

    def seq_of(self, body):
        try:
            for f, wt, raw in split_fields(body):
                if f == 1 and wt == 2:
                    sub = payload_of(raw, wt)
                    for sf, swt, sraw in split_fields(sub):
                        if sf == 3 and swt == 0:
                            return varint(payload_of(sraw, 0), 0)[0]
        except Exception:
            pass
        return 0

    def respond(self, cmd, body):
        seq = self.seq_of(body)
        ent = self.bank.get(str(cmd))
        if ent is None:
            with self.lock:
                self.misses[cmd] = self.misses.get(cmd, 0) + 1
            return cmd + 100000, minimal_body(cmd + 100000, seq)
        with self.lock:
            self.hits[cmd] = self.hits.get(cmd, 0) + 1
        raw = bytes.fromhex(ent["body_hex"])
        if self.modify and HAVE_MODIFY:
            new_hex, changed = apply_modify(ent["resp_cmd"], raw.hex())
            if changed:
                raw = bytes.fromhex(new_hex)
                self.changes.extend(changed)
        return ent["resp_cmd"], patch_seq(raw, ent["resp_cmd"], seq)


# ---------- 自测 ----------
def selftest():
    bank = json.load(open(BANK_PATH, encoding="utf-8"))
    srv = FakeServer(18801, bank, verbose=False)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    time.sleep(0.4)

    ok = bad = 0
    errs = []
    for k in sorted(bank, key=int):
        ent = bank[k]
        req = bytes.fromhex(ent["req_hex"])
        cmd = int(k)
        try:
            s = socket.create_connection(("127.0.0.1", 18801), timeout=5)
            s.sendall(struct.pack(">II", len(req), cmd) + req)
            hdr = s.recv(8)
            ln, rcmd = struct.unpack(">II", hdr)
            body = b""
            while len(body) < ln:
                body += s.recv(ln - len(body))
            s.close()
            seq_req = srv.seq_of(req)
            seq_resp = srv.seq_of(body)
            if rcmd != cmd + 100000:
                raise AssertionError("resp cmd %d != %d" % (rcmd, cmd + 100000))
            if seq_req != seq_resp and seq_req != 0:
                raise AssertionError("seq %d != %d" % (seq_req, seq_resp))
            ok += 1
        except Exception as ex:
            bad += 1
            errs.append((cmd, repr(ex)))

    print("SELFTEST ok=%d bad=%d" % (ok, bad))
    for e in errs[:10]:
        print("  FAIL", e)
    return 0 if bad == 0 else 1


def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    port = 8801
    bank_path = BANK_PATH
    modify = "--modify" in sys.argv
    for i, a in enumerate(sys.argv):
        if a == "--port":
            port = int(sys.argv[i + 1])
        if a == "--bank":
            bank_path = sys.argv[i + 1]
    bank = json.load(open(bank_path, encoding="utf-8"))
    print("[fake] bank=%s 命令数=%d 改写=%s" % (bank_path, len(bank), modify))
    FakeServer(port, bank, modify=modify).serve_forever()


if __name__ == "__main__":
    main()
