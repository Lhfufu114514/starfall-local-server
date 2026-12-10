import json,re,os
src=r"<PROJECT>"
dst=r"<PROJECT>"
bank=json.load(open(src,encoding="utf-8"))
tok=re.compile(rb"eyJ[A-Za-z0-9_\-.]{20,}")
def scrub(h):
    b=bytes.fromhex(h)
    b2=tok.sub(lambda m: b"R"*len(m.group()), b)
    return b2.hex()
out={}; n=0
for k,v in bank.items():
    item=dict(v)
    for f in ("req_hex","body_hex"):
        if f in item:
            new=scrub(item[f]); n+= (new!=item[f]); item[f]=new
    out[k]=item
os.makedirs(os.path.dirname(dst),exist_ok=True)
json.dump(out,open(dst,"w",encoding="utf-8"),ensure_ascii=False)
raw=open(dst,"rb").read()
print("wrote",dst,os.path.getsize(dst),"bytes; scrubbed fields:",n)
print("残留 eyJ:", raw.count(b"eyJ"))
