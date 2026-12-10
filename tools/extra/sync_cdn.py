"""星落 CDN 全量资源同步器

用法:
  python sync_cdn.py            # 从 APK 清单里的 11,418 个 key 同步
  python sync_cdn.py --probe    # 只检查，不下载

产物:
  D:\\星落抢救计划\\资源\\cdn_meta\\   updateinfo.json / versions_*.json / 四组 manifest
  D:\\星落抢救计划\\资源\\bundles\\     <key>.bundle（原样，含 32 字节头）

特性: 断点续传（已存在且大小>0 即跳过）、6 线程、失败重试 3 次、进度写 _work\\tools\\sync_progress.log
"""
import os, sys, json, ssl, time, threading, zipfile, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

ROOT = r"<PROJECT>"
APK = os.path.join(ROOT, "APK", "星落_2.0.5_b129.apk")
META = os.path.join(ROOT, "资源", "cdn_meta")
BUNDLES = os.path.join(ROOT, "资源", "bundles")
LOG = os.path.join(ROOT, "_work", "tools", "sync_progress.log")
CDN = "https://elpis.17995cdn.com/Android"
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

os.makedirs(META, exist_ok=True)
os.makedirs(BUNDLES, exist_ok=True)
os.makedirs(os.path.dirname(LOG), exist_ok=True)

lock = threading.Lock()
stat = {"ok": 0, "skip": 0, "fail": 0, "bytes": 0}


def log(msg):
    line = time.strftime("%H:%M:%S ") + msg
    with lock:
        print(line, flush=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def get(url, retries=3, timeout=60):
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "UnityPlayer/2021.3.45f2"})
            with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
                return r.read()
        except Exception as e:  # noqa
            last = e
            time.sleep(1.5 * (i + 1))
    raise last


def fetch_meta():
    ui = get(CDN + "/UpdateInfo/updateinfo.json")
    open(os.path.join(META, "updateinfo.json"), "wb").write(ui)
    uij = json.loads(ui)
    log("updateinfo: %s latest=%s" % (uij.get("file"), uij.get("latestVersion")))
    vf = uij["file"]
    vb = get(CDN + "/Bundles/" + vf)
    open(os.path.join(META, vf), "wb").write(vb)
    vj = json.loads(vb)
    log("versions: " + ", ".join("%s v%s" % (d["name"], d["ver"]) for d in vj["data"]))
    for d in vj["data"]:
        name = d["name"].lower()
        fn = "%s_%s.json" % (name, d["hash"])
        try:
            b = get(CDN + "/Bundles/" + fn)
            open(os.path.join(META, fn), "wb").write(b)
            log("manifest %s ok %d bytes" % (fn, len(b)))
        except Exception as e:
            log("manifest %s FAIL %s" % (fn, e))
    return vj


def lists_from_apk():
    z = zipfile.ZipFile(APK)
    pa = json.loads(z.read("assets/PlayerAssets/playerassets.json"))
    return [d["key"] for d in pa["data"]]


def one(key):
    dst = os.path.join(BUNDLES, key + ".bundle")
    if os.path.exists(dst) and os.path.getsize(dst) > 32:
        with lock:
            stat["skip"] += 1
        return
    try:
        b = get(CDN + "/Bundles/" + key + ".bundle", timeout=120)
    except Exception as e:
        with lock:
            stat["fail"] += 1
        log("FAIL %s %s" % (key, e))
        return
    tmp = dst + ".part"
    open(tmp, "wb").write(b)
    os.replace(tmp, dst)
    with lock:
        stat["ok"] += 1
        stat["bytes"] += len(b)
        n = stat["ok"] + stat["skip"]
        if n % 25 == 0:
            log("进度 ok=%d skip=%d fail=%d  累计 %.1f MB  (%.1f%%)"
                % (stat["ok"], stat["skip"], stat["fail"], stat["bytes"] / 1e6,
                   100.0 * n / total[0]))


total = [1]


def main():
    probe = "--probe" in sys.argv
    vj = fetch_meta()
    keys = lists_from_apk()
    total[0] = len(keys)
    log("待同步 bundle: %d 个（来自 APK playerassets.json）" % len(keys))
    if probe:
        return
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=6) as ex:
        list(ex.map(one, keys))
    log("完成 ok=%d skip=%d fail=%d  %.1f MB  用时 %.1f 分钟"
        % (stat["ok"], stat["skip"], stat["fail"], stat["bytes"] / 1e6, (time.time() - t0) / 60))


if __name__ == "__main__":
    main()
