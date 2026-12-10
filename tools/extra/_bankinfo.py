import json,collections,os
p=r"<PROJECT>"
d=json.load(open(p,encoding="utf-8"))
print("type",type(d).__name__,"len",len(d))
k=list(d)[:3]; print("sample keys",k)
print("sample",json.dumps(d[k[0]],ensure_ascii=False)[:300])
cnt=collections.Counter()
for kk,v in d.items():
    cnt[v.get("req_cmd") or v.get("cmd")]+=1
print("distinct req cmds",len(cnt))
