# -*- coding: utf-8 -*-
import re,os,json,sys,collections
SRC=r"<PROJECT>"
DST=r"<PROJECT>"
pat=re.compile(rb'(?:[\xe4-\xe9][\x80-\xbf]{2}|[\x20-\x7e]){2,}')
noise=re.compile(r'^[\s\[\]\(\)\{\}<>/%=\-\+\.,:;!\?"\'\\|*#@&`~^_0-9a-zA-Z]*$')
def runs(d,mincjk=2):
    out=[]
    for m in pat.finditer(d):
        s=m.group()
        try: t=s.decode("utf-8")
        except Exception: continue
        if sum(1 for ch in t if "\u4e00"<=ch<="\u9fff")>=mincjk: out.append(t)
    return out
def clean(t):
    t=t.strip()
    t=re.sub(r'\[/?[a-zA-Z0-9=,#\-\]]+\]','',t)   # fgui 富文本标签
    return t.strip()
def main():
    os.makedirs(DST,exist_ok=True)
    groups={"剧情/对话":[], "系统/界面":[], "其它":[]}
    index=[]; allseen=set(); allout=[]
    for dp,_,fs in os.walk(SRC):
        for f in fs:
            if not (f.endswith(".lua") or f.endswith(".bytes")): continue
            p=os.path.join(dp,f)
            try: d=open(p,"rb").read()
            except Exception: continue
            if not any(0xe4<=b<=0xe9 for b in d[:200000]): pass
            rs=[clean(t) for t in runs(d)]
            rs=[t for t in rs if t and not noise.match(t)]
            if len(rs)<80: continue
            low=f.lower()
            if "plotword" in low or "plot" in low: g="剧情/对话"
            elif "word" in low or "text" in low or "cstext" in low: g="系统/界面"
            else: g="其它"
            groups[g].append((f,len(rs)))
            out=os.path.join(DST,g.replace("/","_"),f+".txt")
            os.makedirs(os.path.dirname(out),exist_ok=True)
            with open(out,"w",encoding="utf-8") as fh:
                for i,t in enumerate(rs,1): fh.write("[%06d] %s\n"%(i,t))
            index.append({"file":f,"group":g,"lines":len(rs),"out":out})
            for t in rs:
                if t not in allseen and len(t)>=4:
                    allseen.add(t); allout.append(t)
    with open(os.path.join(DST,"全部文本_去重.txt"),"w",encoding="utf-8") as fh:
        fh.write("\n".join(allout))
    json.dump(index,open(os.path.join(DST,"index.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print("文件数",len(index),"唯一文本行",len(allout))
    for g,v in groups.items(): print(" ",g,len(v),v[:3])
main()
