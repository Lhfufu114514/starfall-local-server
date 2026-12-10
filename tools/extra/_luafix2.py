import os,subprocess,tempfile,sys
src=r"<PROJECT>"
d=bytearray(open(src,"rb").read())
print("head48",bytes(d[:48]).hex())
print("len",len(d))
p=bytearray(d); p[4]=0x54; p[7]=0x93
f1=os.path.join(tempfile.gettempdir(),"fix_54.lua"); open(f1,"wb").write(bytes(p))
r=subprocess.run([sys.argv[1],"-jar",sys.argv[2],f1],capture_output=True,text=True,encoding="utf-8",errors="replace")
print("patch54 rc=",r.returncode,"outlen=",len(r.stdout or ""))
print((r.stdout or "")[:300])
print("ERR",(r.stderr or "")[:300])
