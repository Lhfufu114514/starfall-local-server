# -*- coding: utf-8 -*-
import os, shutil, re, glob

SRC = r"<PROJECT>"
REPO = os.path.join(SRC, "repo", "starfall-local-server")

def copy_tree(src, dst, exts=None, max_mb=200, skip=()):
    n = 0
    for dp, dirs, fs in os.walk(src):
        dirs[:] = [d for d in dirs if d not in skip]
        for f in fs:
            if exts and os.path.splitext(f)[1].lower() not in exts:
                continue
            s = os.path.join(dp, f)
            try:
                if os.path.getsize(s) > max_mb * 1024 * 1024:
                    continue
            except OSError:
                continue
            rel = os.path.relpath(s, src)
            d = os.path.join(dst, rel)
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy2(s, d)
            n += 1
    return n

notes = os.path.join(REPO, "notes"); os.makedirs(notes, exist_ok=True)
n1 = 0
for f in glob.glob(os.path.join(SRC, "*.md")):
    shutil.copy2(f, os.path.join(notes, os.path.basename(f))); n1 += 1

n2 = copy_tree(os.path.join(SRC, "_work", "tools"), os.path.join(REPO, "tools", "extra"), {".py"}, skip={"__pycache__"})
n3 = copy_tree(os.path.join(SRC, "资源", "cdn_meta"), os.path.join(REPO, "data", "cdn_meta"), {".json"})
n4 = copy_tree(os.path.join(SRC, "资源", "cdn_meta_jp"), os.path.join(REPO, "data", "cdn_meta_jp"), {".json"})
n5 = copy_tree(os.path.join(SRC, "资源", "gamekee_wiki"), os.path.join(REPO, "data", "wiki"), {".md", ".csv", ".json", ".txt"})

os.makedirs(os.path.join(REPO, "assets"), exist_ok=True)
n6 = 0
for f in glob.glob(os.path.join(SRC, "宣传图", "*.png")):
    shutil.copy2(f, os.path.join(REPO, "assets", os.path.basename(f))); n6 += 1

print("notes", n1, "tools", n2, "meta", n3, "meta_jp", n4, "wiki", n5, "poster", n6)
