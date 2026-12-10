import json,os
base=r"<PROJECT>"
cat=json.load(open(os.path.join(base,"rpc_catalog.json"),encoding="utf-8"))
def brief(t,d=0):
    if not isinstance(t,dict): return repr(t)[:200]
    if d>7: return "..."
    parts=[]
    for k in sorted([x for x in t if x!="hex"],key=lambda x:int(x)):
        for v in t[k][:12]:
            if isinstance(v,dict): parts.append(str(k)+":{"+brief(v,d+1)+"}")
            else: parts.append(str(k)+":"+repr(v)[:150])
    if "hex" in t: parts.append("hex("+str(len(t["hex"])//2)+"B)")
    return " ".join(parts)
for cmd in ["10502","110502","101106","101302","101102","1102","1302"]:
    e=cat.get(cmd)
    if not e: continue
    print("="*100); print("cmd",cmd,"count",e["count"],e["dirs"],"lens",e["lens"])
    for s in e["samples"][:2]:
        print("  [%s %dB]"%(s["dir"],s["len"]))
        print("   ",brief(s["tree"])[:1200])
