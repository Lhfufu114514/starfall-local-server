import os,subprocess,tempfile,sys
src=r"<PROJECT>"
d=bytearray(open(src,"rb").read())
for name,mods in {
  "v54": {4:0x54, 6:0x93},
  "v53": {4:0x53, 6:0x93},
}.items():
    p=bytearray(d)
    for k,v in mods.items(): p[k]=v
    f=os.path.join(tempfile.gettempdir(),name+".lua"); open(f,"wb").write(bytes(p))
    r=subprocess.run([sys.argv[1],"-jar",sys.argv[2],f],capture_output=True,text=True,encoding="utf-8",errors="replace")
    out=(r.stdout or "")
    err=(r.stderr or "")
    print(name,"rc=",r.returncode,"outlen=",len(out),"err=",err.strip().splitlines()[:1])
    if out: print("首行:",out.splitlines()[0][:120])
