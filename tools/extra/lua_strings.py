# -*- coding: utf-8 -*-
import struct,sys,os

class R:
    def __init__(s,p):
        s.d=open(p,"rb").read(); s.i=0
    def take(s,n):
        r=s.d[s.i:s.i+n]; s.i+=n; return r
    def byte(s):
        v=s.d[s.i]; s.i+=1; return v
    def int(s):
        v=struct.unpack_from("<i",s.d,s.i)[0]; s.i+=4; return v
    def size(s):
        v=struct.unpack_from("<Q",s.d,s.i)[0]; s.i+=8; return v
    def string(s):
        n=s.size()
        if n==0: return None
        return s.take(n-1)

def parse_func(r,strings):
    r.string(); r.int(); r.int(); r.byte(); r.byte(); r.byte()
    ncode=r.int(); r.take(ncode*4)
    nconst=r.int()
    for _ in range(nconst):
        t=r.byte()
        if t==0: pass
        elif t==1: r.take(1)
        elif t==3: r.take(8)
        elif t==19: r.take(8)
        elif t==4:
            st=r.string()
            if st: strings.append(st)
    nup=r.int(); r.take(nup*2)
    nproto=r.int()
    for _ in range(nproto): parse_func(r,strings)
    nl=r.int(); r.take(nl*4)
    nl2=r.int()
    for _ in range(nl2):
        r.string(); r.int(); r.int()
    nu=r.int()
    for _ in range(nu): r.string()

def extract(path):
    r=R(path)
    head=r.take(4)
    if head!=b"\x1bLua": raise ValueError("not lua bytecode")
    ver=r.byte(); r.byte(); r.take(6)
    sizes=[r.byte() for _ in range(5)]
    r.take(8); r.take(8)
    out=[]; parse_func(r,out)
    return ver,sizes,out

if __name__=="__main__":
    for p in sys.argv[1:]:
        try:
            ver,sizes,ss=extract(p)
            cjk=[x for x in ss if any("\u4e00"<=ch<="\u9fff" for ch in x.decode("utf-8","ignore"))]
            print("%-26s ver=%d sizes=%s strings=%d cjk=%d"%(os.path.basename(p),ver,sizes,len(ss),len(cjk)))
        except Exception as e:
            print("%-26s ERR %s"%(os.path.basename(p),e))

