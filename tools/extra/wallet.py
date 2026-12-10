# -*- coding: utf-8 -*-
"""wallet.py —— 把一次抓包中的账号数据打包成「骨灰盒」.dsp 文件

用法：
    python wallet.py build --capture _work/capture/live/stream.jsonl --out 导出/我的星落数据.dsp
    python wallet.py info  --dsp 某文件.dsp
    python wallet.py import --dsp 某文件.dsp --out _work/server/wallet_bank.json
"""
import argparse, json, os, re, sys, time, zipfile, hashlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from proto import dec
except Exception:
    dec = None

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FMT = 1

def load_frames(path):
    out = []
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line:
            continue
        try:
            o = json.loads(line)
        except Exception:
            continue
        if "cmd" in o and "hex" in o:
            out.append(o)
    return out

def jsafe(o, depth=0):
    """把 protobuf 解码结果转成可 JSON 序列化的结构"""
    if depth > 12:
        return "..."
    if isinstance(o, dict):
        out = {}
        for k, v in o.items():
            key = k.decode("utf-8", "replace") if isinstance(k, bytes) else str(k)
            out[key] = jsafe(v, depth + 1)
        return out
    if isinstance(o, (list, tuple)):
        return [jsafe(v, depth + 1) for v in o]
    if isinstance(o, bytes):
        return o.hex()
    if isinstance(o, (str, int, float, bool)) or o is None:
        return o
    return repr(o)

def try_decode(hexstr):
    if dec is None or not hexstr:
        return None
    try:
        return jsafe(dec(bytes.fromhex(hexstr)))
    except Exception:
        return None


def _varint(b, i):
    r = 0; s = 0
    while i < len(b):
        x = b[i]; i += 1
        r |= (x & 0x7F) << s
        if not (x & 0x80):
            return r, i
        s += 7
        if s > 63:
            raise ValueError("varint too long")
    raise ValueError("eof")

def pb_parse(b):
    """极简 protobuf 解析：返回 [(field, wire, value)]"""
    out = []; i = 0
    while i < len(b):
        key, i = _varint(b, i)
        f, w = key >> 3, key & 7
        if f == 0:
            raise ValueError("field 0")
        if w == 0:
            v, i = _varint(b, i)
        elif w == 2:
            n, i = _varint(b, i)
            if n < 0 or i + n > len(b):
                raise ValueError("len")
            v = b[i:i + n]; i += n
        elif w == 5:
            v = b[i:i + 4]; i += 4
        elif w == 1:
            v = b[i:i + 8]; i += 8
        else:
            raise ValueError("wire %d" % w)
        out.append((f, w, v))
    return out

def pb_tree(b, depth=0):
    """把 protobuf 解析成可 JSON 的树；能递归的就递归，否则给字符串/hex"""
    if depth > 8:
        return b.hex()
    try:
        fields = pb_parse(b)
    except Exception:
        return b.hex()
    if not fields:
        return b.hex()
    tree = {}
    for f, w, v in fields:
        if w == 2:
            sub = None
            if len(v) >= 2:
                try:
                    t = pb_tree(v, depth + 1)
                    if isinstance(t, dict):
                        sub = t
                except Exception:
                    sub = None
            if sub is not None:
                val = sub
            else:
                try:
                    txt = v.decode("utf-8")
                    val = txt if txt.isprintable() and txt else v.hex()
                except Exception:
                    val = v.hex()
        else:
            val = v if isinstance(v, int) else v.hex()
        tree.setdefault(str(f), []).append(val)
    return tree

def extract_account(frames):
    """从所有 s2c 帧里尽力提取 uid / 昵称 / 等级"""
    uid = name = level = None
    texts = set()
    ints = set()
    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str):
            if 2 <= len(o) <= 20 and all(ch.isprintable() for ch in o):
                texts.add(o)
        elif isinstance(o, int):
            ints.add(o)
    # 精确路径：101002 → 2 → 2 → {1:账号, 2:uid, 4:等级, 6:昵称}
    for f in frames:
        if f.get("dir") != "s2c" or f.get("cmd") != 101002:
            continue
        try:
            t = pb_tree(bytes.fromhex(f.get("hex", "")))
            p1 = t["2"][0]["2"][0]
            acc_name = p1.get("1", [""])[0]
            uid = p1.get("2", [None])[0]
            level = p1.get("4", [None])[0]
            nick = p1.get("6", [""])[0]
            return {"uid": uid, "nickname": nick, "level": level,
                    "account": acc_name,
                    "channel": p1.get("12", [""])[0]}
        except Exception:
            pass
    for f in frames:
        if f.get("dir") != "s2c":
            continue
        try:
            raw = bytes.fromhex(f.get("hex", ""))
        except Exception:
            continue
        walk(pb_tree(raw))
    for i in ints:
        if 10000000 < i < 99999999:
            uid = i
            break
    for t in texts:
        if 1 <= len(t) <= 12 and not re.match(r"^[0-9a-zA-Z_\-.]+$", t):
            name = t
            break
    for i in ints:
        if 1 <= i <= 200:
            level = i
            break
    return {"uid": uid, "nickname": name, "level": level,
            "texts": sorted(texts)[:30]}

def summary(frames):
    try:
        return extract_account(frames)
    except Exception as e:
        return {"error": str(e)}
    acc = {}
    for f in frames:
        if f.get("dir") != "s2c":
            continue
        c = f.get("cmd")
        if c not in (101002, 101302, 101134, 101106):
            continue
        tree = try_decode(f.get("hex", ""))
        if not tree:
            continue
        # 尽力而为：抓 uid / 昵称 / 等级
        def walk(node, path=()):
            if isinstance(node, dict):
                for k, v in node.items():
                    walk(v, path + (k,))
            elif isinstance(node, list):
                for v in node:
                    walk(v, path + ("[]",))
            else:
                if isinstance(node, str) and 2 <= len(node) <= 24 and not any(ch.isdigit() for ch in node):
                    acc.setdefault("strings", set()).add(node)
                if isinstance(node, int) and 10000000 < node < 999999999:
                    acc.setdefault("ids", set()).add(node)
        walk(tree)
    return {
        "uids": sorted(acc.get("ids", []))[:20],
        "strings": sorted(acc.get("strings", []))[:40],
    }

def build(capture, out, note=""):
    frames = load_frames(capture)
    if not frames:
        print("没有可用的抓包帧"); return 1
    truncated = sum(1 for f in frames if len(f.get("hex", "")) == 800)  # 400 字节 = 800 hex
    decoded = {}
    for f in frames:
        key = "%s:%s" % (f.get("dir"), f.get("cmd"))
        if key in decoded or len(decoded) > 400:
            continue
        t = try_decode(f.get("hex", ""))
        if t is not None:
            decoded[key] = t
    manifest = {
        "format": FMT,
        "kind": "elpis-wallet",
        "game": "星落 / Elpisoul / 深淵のエルピス",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "source": "live-capture",
        "frames": len(frames),
        "truncated_hint": "%d 帧长度恰为 400 字节，可能是旧版工具截断" % truncated,
        "note": note,
    }
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=1))
        z.writestr("frames.jsonl", "\n".join(json.dumps(f, ensure_ascii=False) for f in frames))
        z.writestr("decoded.json", json.dumps(decoded, ensure_ascii=False)[:20_000_000])
        z.writestr("account.json", json.dumps(summary(frames), ensure_ascii=False, indent=1))
        z.writestr("README.txt",
                   "这是《星落》玩家数据「骨灰盒」。\n"
                   "包含：一次登录期间的完整通信帧（protobuf 明文），可在本地假服务端回放/导入。\n"
                   "不包含：密码、Token、支付信息。\n"
                   "用途：游戏关服后，用本地客户端恢复自己的角色数据。\n")
    print("已生成 %s（%.1f KB，%d 帧）" % (out, os.path.getsize(out) / 1024, len(frames)))
    return 0

def info(path):
    with zipfile.ZipFile(path) as z:
        m = json.loads(z.read("manifest.json"))
        a = json.loads(z.read("account.json")) if "account.json" in z.namelist() else {}
    print(json.dumps(m, ensure_ascii=False, indent=1))
    if a:
        print("账号线索：", json.dumps(a, ensure_ascii=False)[:400])
    return 0

def import_(path, out):
    """把 .dsp 转成 fake.py 认的 bank：{请求cmd: {req_hex, resp_cmd, body_hex}}"""
    with zipfile.ZipFile(path) as z:
        frames = [json.loads(x) for x in z.read("frames.jsonl").decode("utf-8").split("\n") if x.strip()]
    bank = {}
    pending = {}
    for f in frames:
        c = f.get("cmd"); d = f.get("dir")
        if d == "c2s":
            pending.setdefault(c, []).append(f.get("hex", ""))
        elif d == "s2c" and pending.get(c - 100000):
            req = pending[c - 100000].pop(0)
            bank[str(c - 100000)] = {"req_hex": req, "resp_cmd": c, "body_hex": f.get("hex", "")}
    json.dump(bank, open(out, "w", encoding="utf-8"), ensure_ascii=False)
    print("已导入 %d 条命令 → %s" % (len(bank), out))
    return 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("--capture", required=True); b.add_argument("--out", required=True); b.add_argument("--note", default="")
    i = sub.add_parser("info");  i.add_argument("--dsp", required=True)
    m = sub.add_parser("import"); m.add_argument("--dsp", required=True); m.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "build": sys.exit(build(a.capture, a.out, a.note))
    if a.cmd == "info":  sys.exit(info(a.dsp))
    if a.cmd == "import": sys.exit(import_(a.dsp, a.out))
