import json
for p in [r"<PROJECT>", r"<PROJECT>"]:
    d=json.load(open(p,encoding="utf-8"))
    k=next(iter(d))
    print(p.split("\\")[-1], "entries",len(d), "sample keys",list(d[k].keys()))
