# -*- coding: utf-8 -*-
"""星落国服 (A162/D415/O170/V6) 全量资源同步器。

数据来源：线上 4 个分组清单（UnityCN 加密，已用 brute_force_key 找到的 16 字节 key 解密）
  arts_*.json / data_*.json / other_*.json / video_*.json
清单里的 32-hex 就是下载 key：https://elpis.17995cdn.com/Android/Bundles/<key>.bundle

用法：
  python sync_cn.py            # 断点续传全量同步
  python sync_cn.py --pairs    # 只重新生成 pairs 文件
"""
import json
import os
import re
import ssl
import sys
import time
import urllib.request
import concurrent.futures as cf

KEY = b"yunguihaowan1234"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
META = os.path.join(ROOT, "资源", "cdn_meta")
OUT = os.path.join(ROOT, "资源", "bundles")
PAIRS = os.path.join(META, "cn_pairs.json")
LOG = os.path.join(ROOT, "_work", "tools", "sync_cn.log")
BASE = "https://elpis.17995cdn.com/Android/Bundles/%s.bundle"
UA = "UnityPlayer/2021.3.45f2"

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

state = {"ok": 0, "skip": 0, "fail": 0, "bytes": 0}


def log(msg):
    line = "%s %s" % (time.strftime("%H:%M:%S"), msg)
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def build_pairs():
    import UnityPy

    UnityPy.set_assetbundle_decrypt_key(KEY)
    pat_n = re.compile(rb"[\x20-\x7e]{4,}\.bundle")
    pat_h = re.compile(rb"[0-9a-f]{32}")
    pairs = {}
    for fn in sorted(os.listdir(META)):
        if not re.match(r"(arts|data|other|video)_[0-9a-f]{32}\.json$", fn):
            continue
        env = UnityPy.load(os.path.join(META, fn))
        names, hashes = [], []
        for obj in env.objects:
            if obj.type.name in ("MonoBehaviour", "TextAsset"):
                raw = obj.get_raw_data()
                names = [m.group().decode() for m in pat_n.finditer(raw)]
                hashes = [m.group().decode() for m in pat_h.finditer(raw)]
        for n, h in zip(names, hashes):
            pairs.setdefault(n, h)
    json.dump(pairs, open(PAIRS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log("manifest pairs: %d 条 -> %s" % (len(pairs), PAIRS))
    return pairs


def fetch(item):
    name, h = item
    out = os.path.join(OUT, h + ".bundle")
    if os.path.exists(out) and os.path.getsize(out) > 32:
        state["skip"] += 1
        return
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(BASE % h, headers={"User-Agent": UA})
            data = urllib.request.urlopen(req, timeout=180, context=ctx).read()
            tmp = out + ".part"
            with open(tmp, "wb") as f:
                f.write(data)
            os.replace(tmp, out)
            state["ok"] += 1
            state["bytes"] += len(data)
            done = state["ok"] + state["skip"]
            if done % 100 == 0:
                log("进度 %d/%d  (新下载 %d, 跳过 %d, 失败 %d, 本session %.1f MB)"
                    % (done, TOTAL, state["ok"], state["skip"], state["fail"], state["bytes"] / 1048576))
            return
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (attempt + 1))
    state["fail"] += 1
    log("FAIL %s (%s) %s" % (h, name, last))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    pairs = json.load(open(PAIRS, encoding="utf-8")) if (os.path.exists(PAIRS) and "--pairs" not in sys.argv) else build_pairs()
    items = list(pairs.items())
    TOTAL = len(items)
    log("待同步 %d 个 bundle（国服 A162/D415/O170/V6）" % TOTAL)
    t0 = time.time()
    workers = int(os.environ.get("SYNC_WORKERS", "16"))
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(fetch, items))
    files = [f for f in os.listdir(OUT) if f.endswith(".bundle")]
    size = sum(os.path.getsize(os.path.join(OUT, f)) for f in files)
    log("完成：下载 %d 跳过 %d 失败 %d，用时 %.1f 分钟；目录共 %d 个文件 %.2f GB"
        % (state["ok"], state["skip"], state["fail"], (time.time() - t0) / 60, len(files), size / 1073741824))
