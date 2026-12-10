"""把星落的美术/文本/语音打包到 <EXPORT>）

输出结构：
  <EXPORT>
    01_剧情文本\          <- 星落抢救计划\剧情文本
    02_语音\              <- 星落抢救计划\语音库
    03_立绘成图\          <- 卡面渲染 / 战斗立绘 / 其他渲染
    04_动态立绘_Spine\    <- 每个 spine 一套：<名字>\{.skel,.atlas,<page>.png}
    05_索引\              <- manifest.jsonl / spine_manifest.json / 卡面索引.html / 语音索引
    README.md
"""
import json
import os
import shutil
import sys
import time

SRC = r"<PROJECT>"
DST = r"<EXPORT>"
TEXT_DIR = os.path.join(SRC, "导出", "text")
TEX_MAP = os.path.join(SRC, "_work", "spine", "tex_map.json")
LOG = os.path.join(SRC, "_work", "tools", "collect.log")

SPINE_NAME_HINT = ("cardspine_", "battlespine_", "npcspine_", "dialoghead_", "maincs_")


def log(msg):
    line = "%s %s" % (time.strftime("%H:%M:%S"), msg)
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def copy_tree(src, dst, label):
    if not os.path.isdir(src):
        log("skip missing %s" % src)
        return 0
    total = 0
    n = 0
    for root, dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        outdir = os.path.join(dst, rel) if rel != "." else dst
        os.makedirs(outdir, exist_ok=True)
        for f in files:
            s = os.path.join(root, f)
            d = os.path.join(outdir, f)
            try:
                shutil.copy2(s, d)
                total += os.path.getsize(s)
                n += 1
            except Exception as ex:
                log("copy fail %s: %r" % (s, ex))
        if n % 500 == 0 and n:
            log("%s: %d files, %.1f MB" % (label, n, total / 1e6))
    log("%s done: %d files, %.1f MB" % (label, n, total / 1e6))
    return n


def spine_sets():
    """扫描 导出\text 下的 atlas/skel 对，返回 [(name, atlas_path, skel_path)]"""
    found = {}
    for root, dirs, files in os.walk(TEXT_DIR):
        for f in files:
            base, ext = os.path.splitext(f)
            if ext.lower() not in (".atlas", ".skel"):
                continue
            found.setdefault(base, {})[ext.lower()] = os.path.join(root, f)
    out = []
    for name, d in sorted(found.items()):
        if ".atlas" in d and ".skel" in d:
            out.append((name, d[".atlas"], d[".skel"]))
    return out


def atlas_pages(atlas_path):
    pages = []
    with open(atlas_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if not s or ":" in s:
                continue
            pages.append(s)
    return pages


def main():
    os.makedirs(DST, exist_ok=True)
    os.makedirs(os.path.join(SRC, "_work", "tools"), exist_ok=True)
    open(LOG, "w", encoding="utf-8").close()

    log("=== 1/5 剧情文本 ===")
    copy_tree(os.path.join(SRC, "剧情文本"), os.path.join(DST, "01_剧情文本"), "剧情文本")

    log("=== 2/5 语音 ===")
    copy_tree(os.path.join(SRC, "语音库"), os.path.join(DST, "02_语音"), "语音")

    log("=== 3/5 立绘成图 ===")
    renders = [
        ("导出\\卡面渲染", "03_立绘成图\\卡面"),
        ("导出\\立绘渲染", "03_立绘成图\\战斗立绘"),
        ("导出\\其他渲染", "03_立绘成图\\其他CG与场景"),
    ]
    for rel, out in renders:
        copy_tree(os.path.join(SRC, rel), os.path.join(DST, out), out)

    log("=== 4/5 Spine 动态立绘 ===")
    sets = spine_sets()
    log("spine 套数: %d" % len(sets))
    out_root = os.path.join(DST, "04_动态立绘_Spine")
    manifest = []
    missing = 0
    copied = 0
    bytes_ = 0
    for idx, (name, atlas, skel) in enumerate(sets):
        target = os.path.join(out_root, name)
        os.makedirs(target, exist_ok=True)
        for srcf in (atlas, skel):
            try:
                shutil.copy2(srcf, os.path.join(target, os.path.basename(srcf)))
                bytes_ += os.path.getsize(srcf)
                copied += 1
            except Exception as ex:
                log("spine copy fail %s: %r" % (srcf, ex))
        pages = atlas_pages(atlas)
        pngs = []
        # 贴图与 atlas 在同一个 bundle key 目录下，只是 text\ -> tex\
        tex_dir = os.path.dirname(atlas.replace(os.sep + "text" + os.sep, os.sep + "tex" + os.sep))
        for pg in pages:
            key = os.path.basename(pg)
            src = os.path.join(tex_dir, key)
            if not os.path.exists(src):
                missing += 1
                continue
            try:
                shutil.copy2(src, os.path.join(target, key))
                bytes_ += os.path.getsize(src)
                copied += 1
                pngs.append(key)
            except Exception as ex:
                log("png copy fail %s: %r" % (src, ex))
        manifest.append({"name": name, "atlas": os.path.basename(atlas),
                         "skel": os.path.basename(skel), "png": pngs})
        if idx % 200 == 0:
            log("spine %d/%d  copied=%d  %.1f MB  missing_png=%d" % (idx, len(sets), copied, bytes_ / 1e6, missing))
    log("spine done: 套=%d 文件=%d %.1f MB 缺图=%d" % (len(sets), copied, bytes_ / 1e6, missing))

    log("=== 5/5 索引 ===")
    idx_dir = os.path.join(DST, "05_索引")
    os.makedirs(idx_dir, exist_ok=True)
    json.dump(manifest, open(os.path.join(idx_dir, "spine_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    src_html = os.path.join(SRC, "导出", "卡面索引.html")
    if os.path.exists(src_html):
        shutil.copy2(src_html, os.path.join(idx_dir, "卡面索引.html"))
    for f in ("index.jsonl",):
        p = os.path.join(SRC, "导出", f)
        if os.path.exists(p):
            shutil.copy2(p, os.path.join(idx_dir, f))
    voice_idx = os.path.join(SRC, "语音库", "index.json")
    if os.path.exists(voice_idx):
        shutil.copy2(voice_idx, os.path.join(idx_dir, "语音_index.json"))
    log("索引完成")

    # 汇总
    total_files = 0
    total_bytes = 0
    for root, dirs, files in os.walk(DST):
        for f in files:
            total_files += 1
            try:
                total_bytes += os.path.getsize(os.path.join(root, f))
            except Exception:
                pass
    log("=== 全部完成: %d 文件, %.2f GB ===" % (total_files, total_bytes / 1e9))


if __name__ == "__main__":
    main()
