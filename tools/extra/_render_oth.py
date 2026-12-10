# -*- coding: utf-8 -*-
import os, json, glob, subprocess, sys
root = r"<PROJECT>"
out  = r"<PROJECT>"
os.makedirs(out, exist_ok=True)
prefs = {"CG","InGameCg","eventcovers","dialoghead","npcspine","mainbg"}
jobs = []
for ap in glob.glob(os.path.join(root, "**", "*.atlas"), recursive=True):
    base = os.path.splitext(os.path.basename(ap))[0]
    if base.split("_")[0] in prefs:
        sk = os.path.splitext(ap)[0] + ".skel"
        if os.path.exists(sk):
            jobs.append({"atlas": ap.replace("\\","/"), "skel": sk.replace("\\","/"),
                         "out": os.path.join(out, base + ".png").replace("\\","/")})
print("jobs", len(jobs))
NODE = r"<PATH>"
for i in range(4):
    part = jobs[i::4]
    jf = rf"<PROJECT>"
    with open(jf, "w", encoding="utf-8") as fh:
        json.dump(part, fh, ensure_ascii=False)
    log = open(rf"<PROJECT>", "w", encoding="utf-8")
    subprocess.Popen([NODE, r"<PROJECT>", jf],
                     stdout=log, stderr=subprocess.STDOUT,
                     creationflags=0x00000008)
print("launched 4 shards")
