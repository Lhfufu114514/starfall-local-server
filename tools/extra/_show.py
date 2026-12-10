import json,os,base64,re
base=r"<PROJECT>"
cat=json.load(open(os.path.join(base,"rpc_catalog.json"),encoding="utf-8"))
def brief(t,maxitems=6,strlen=110):
    if not isinstance(t,dict): return repr(t)[:strlen]
    parts=[]
    for k in sorted([x for x in t if x!="hex"],key=lambda x:int(x)):
        for v in t[k][:maxitems]:
            if isinstance(v,dict):
                parts.append("%s:{%s}"%(k,brief(v,maxitems,strlen)))
            else:
                parts.append("%s:%s"%(k,repr(v)[:strlen]))
    if "hex" in t: parts.append("hex=%dB"%len(t["hex"])//2)
    return " ".join(parts)
def walk(t,path="",out=None):
    out=[] if out is None else out
    if isinstance(t,dict):
        for k,vs in t.items():
            for v in vs:
                if isinstance(v,dict): walk(v,path+"."+k,out)
                elif isinstance(v,str) and v.startswith("eyJ"): out.append((path+"."+k,v))
    return out
for cmd in ["101002","101105","101106","101107","101114","101119","101120","101123","101133","101301","1120","1501","1133","10001","10801"]:
    e=cat.get(cmd)
    if not e: continue
    print("="*100); print("cmd %s count=%d dirs=%s lens=%s"%(cmd,e["count"],",".join(e["dirs"]),e["lens"]))
    for s in e["samples"][:1]:
        print("  [%s len=%d]"%(s["dir"],s["len"]))
        print("   ",brief(s["tree"])[:900])
        for p,j in walk(s["tree"]):
            try:
                body=j.split(".")[1]; body+="="*(-len(body)%4)
                print("    JWT@%s: %s"%(p,base64.urlsafe_b64decode(body).decode("utf-8","replace")))
            except Exception as ex: print("    JWT decode fail",ex)
