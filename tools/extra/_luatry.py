import os,subprocess,tempfile,sys
MARKER=b"\x28\x77\x40\x01"
src=r"<PROJECT>"
d=open(src,"rb").read(); m=d.find(MARKER)
body=d[m+4:]
num=bytes.fromhex("0000000000287740")   # 370.5 double LE (5.3 LUAC_NUM)
variants={
 "5.3_std": b"\x1bLua\x53\x00\x19\x93\r\n\x1a\n\x04\x08\x04\x08\x08\x78\x56\x00\x00\x00\x00\x00\x00"+num,
 "5.3_noinstr": b"\x1bLua\x53\x00\x19\x93\r\n\x1a\n\x04\x08\x08\x78\x56\x00\x00\x00\x00\x00\x00"+num,
 "5.4_std": b"\x1bLua\x54\x00\x19\x93\r\n\x1a\n\x04\x08\x04\x08\x08\x78\x56\x00\x00\x00\x00\x00\x00"+num,
 "orig_tail": d[:m+4],
}
java=sys.argv[1]; jar=sys.argv[2]
for name,head in variants.items():
    p=os.path.join(tempfile.gettempdir(),"t_%s.lua"%name)
    open(p,"wb").write(head+body)
    r=subprocess.run([java,"-jar",jar,p],capture_output=True,text=True,encoding="utf-8",errors="replace")
    out=(r.stdout or "")+(r.stderr or "")
    print(name,"rc=",r.returncode,"len=",len(r.stdout or ""),out.strip().splitlines()[:1])
