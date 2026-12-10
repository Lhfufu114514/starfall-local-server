import os
m=r"<PROJECT>"
lines=open(m,encoding="utf-8").read().split("\n")
idx=[i for i,l in enumerate(lines) if 'D:\\' in l]
print("命中行:",[(i+1,lines[i]) for i in idx])
for i in idx:
    lines[i]='    src = os.environ.get("CAPTURE", "capture/live/stream.jsonl")'
txt="\n".join(lines)
if "\nimport os" not in txt:
    txt=txt.replace("import json","import json\nimport os",1)
open(m,"w",encoding="utf-8").write(txt)
print("ok, 残留:", 'D:\\' in txt)
