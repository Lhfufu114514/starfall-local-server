# -*- coding: utf-8 -*-
import os,sys,json,time,subprocess,threading
from concurrent.futures import ThreadPoolExecutor, as_completed

PY=r"<USERPROFILE>"
ONE=r"<PROJECT>"
ROOT=r"<PROJECT>"
OUT=os.path.join(ROOT,"导出")
TOOLS=os.path.join(ROOT,"_work","tools")
IDX=os.path.join(OUT,"index.jsonl")
DONE=os.path.join(TOOLS,"export_done.txt")
LOG=os.path.join(TOOLS,"export_all.log")

WORKERS=int(os.environ.get("EXPORT_WORKERS","6"))
LIMIT=int(os.environ.get("EXPORT_LIMIT","0"))
ONLY=os.environ.get("EXPORT_ONLY","")  # cn / jp / ""

def load_pairs():
    m={}
    for f in ("cn_pairs.json","jp_pairs.json"):
        p=os.path.join(ROOT,"资源","cdn_meta" if f.startswith("cn") else "cdn_meta_jp",f)
        try:
            for k,v in json.load(open(p,encoding="utf-8")).items(): m.setdefault(v,k)
        except Exception: pass
    return m

def main():
    os.makedirs(OUT,exist_ok=True); os.makedirs(TOOLS,exist_ok=True)
    names=load_pairs()
    tasks=[]
    for src,d in (("cn",os.path.join(ROOT,"资源","bundles")),("jp",os.path.join(ROOT,"资源","jp_bundles"))):
        if ONLY and ONLY!=src: continue
        if not os.path.isdir(d): continue
        for fn in os.listdir(d):
            if not fn.endswith(".bundle"): continue
            tasks.append((fn[:-7],src,names.get(fn[:-7],"")))
    tasks.sort()
    done=set()
    if os.path.exists(DONE):
        done={l.strip() for l in open(DONE,encoding="utf-8") if l.strip()}
    tasks=[t for t in tasks if t[0] not in done]
    if LIMIT: tasks=tasks[:LIMIT]
    total=len(tasks)
    log=open(LOG,"a",encoding="utf-8")
    log.write("%s 开始：待导出 %d（workers=%d，已完成历史 %d）\n"%(time.strftime("%H:%M:%S"),total,WORKERS,len(done))); log.flush()
    lock=threading.Lock(); dn=open(DONE,"a",encoding="utf-8"); idx=open(IDX,"a",encoding="utf-8")
    st={"ok":0,"err":0,"files":0,"bytes":0,"t0":time.time()}
    def run(t):
        key,src,name=t
        try:
            r=subprocess.run([PY,"-X","utf8",ONE,key,src,OUT,name],capture_output=True,timeout=180)
            return key,src,name,r.returncode,(r.stdout or b"").decode("utf-8","replace"),(r.stderr or b"").decode("utf-8","replace")
        except Exception as e:
            return key,src,name,-9,"",str(e)
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs=[ex.submit(run,t) for t in tasks]
        for i,f in enumerate(as_completed(futs),1):
            key,src,name,rc,out,err=f.result()
            nrec=0; nb=0
            with lock:
                for line in out.splitlines():
                    if not line.startswith("REC:"): continue
                    idx.write(line[4:]+"\n"); nrec+=1
                    try:
                        r=json.loads(line[4:])
                        if r.get("file") and os.path.exists(r["file"]): nb+=os.path.getsize(r["file"])
                    except Exception: pass
                dn.write(key+"\n")
                if rc==0: st["ok"]+=1
                else: st["err"]+=1
                st["files"]+=nrec; st["bytes"]+=nb
                if i%50==0 or i==total:
                    el=time.time()-st["t0"]; rate=i/el if el else 0
                    eta=(total-i)/rate/60 if rate else 0
                    log.write("%s 进度 %d/%d (ok %d, err %d, 文件 %d, %.1f MB, %.2f/s, ETA %.0f min)\n"%(
                        time.strftime("%H:%M:%S"),i,total,st["ok"],st["err"],st["files"],st["bytes"]/1048576,rate,eta)); log.flush()
    idx.close(); dn.close()
    log.write("%s 完成：ok %d, err %d, 文件 %d, %.2f MB, 用时 %.1f min\n"%(time.strftime("%H:%M:%S"),st["ok"],st["err"],st["files"],st["bytes"]/1048576,(time.time()-st["t0"])/60))
    log.close()
main()
