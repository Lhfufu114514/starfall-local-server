import os,collections
root=r"<PROJECT>"
files=[os.path.join(dp,f) for dp,_,fs in os.walk(root) for f in fs][:400]
st=collections.Counter(); samples={}
for p in files:
    b=open(p,'rb').read(64)
    if b[:4]==b"\x1bLua" and len(b)>10 and b[4]==0: k="lua-ext-00"
    elif b[:4]==b"\x1bLua": k="lua-normal"
    elif b[:2]==b"--" or b.startswith(b"local ") or b.startswith(b"return"): k="text"
    else: k="other"
    st[k]+=1
    samples.setdefault(k,(os.path.basename(p),b[:24].hex()))
print("样本",len(files),dict(st))
for k,v in samples.items(): print(k,v)
