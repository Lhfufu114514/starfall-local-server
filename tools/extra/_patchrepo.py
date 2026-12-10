import io,re,os
m=os.path.join(r"<PROJECT>","modify.py")
s=open(m,encoding="utf-8").read()
s=s.replace('    src = r"D:\\鏄熻惤鎶㈡晳璁″垝\\_work\\capture\\live\\stream.jsonl"',
            '    src = os.environ.get("CAPTURE", "capture/live/stream.jsonl")')
if "import os" not in s.split("\n")[0:20].__str__():
    s=s.replace("import json","import json\nimport os",1)
open(m,"w",encoding="utf-8").write(s)
print("modify.py patched:", "os.environ.get" in s)

p=os.path.join(r"<PROJECT>","pbdecode.py")
t=open(p,encoding="utf-8").read()
t=t.replace('fr=frames(r"<PATH>")',
            'import sys\nfr=frames(sys.argv[1] if len(sys.argv)>1 else "capture.pcap")')
open(p,"w",encoding="utf-8").write(t)
print("pbdecode.py patched:", "sys.argv[1]" in t)
