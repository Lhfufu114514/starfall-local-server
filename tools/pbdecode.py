import struct, sys

def parse(buf, depth=0, maxdepth=3):
    out=[]; i=0
    while i < len(buf):
        key=0; shift=0
        while True:
            if i>=len(buf): return out
            b=buf[i]; i+=1; key |= (b&0x7f)<<shift; shift+=7
            if not b&0x80: break
        f=key>>3; wt=key&7
        if f==0 or f>1000: return out
        if wt==0:
            v=0; shift=0
            while True:
                if i>=len(buf): return out
                b=buf[i]; i+=1; v |= (b&0x7f)<<shift; shift+=7
                if not b&0x80: break
            out.append((f,'v',v))
        elif wt==2:
            ln=0; shift=0
            while True:
                if i>=len(buf): return out
                b=buf[i]; i+=1; ln |= (b&0x7f)<<shift; shift+=7
                if not b&0x80: break
            if i+ln>len(buf): return out
            sub=buf[i:i+ln]; i+=ln
            txt=None
            try:
                s=sub.decode('utf-8')
                if s.isprintable() and 1<=len(s)<=40: txt=s
            except Exception: pass
            if txt is not None:
                out.append((f,'s',txt))
            else:
                if depth<maxdepth:
                    inner=parse(sub, depth+1, maxdepth)
                    out.append((f,'m',inner if inner else sub[:16].hex()))
                else:
                    out.append((f,'b',len(sub)))
        elif wt==5:
            i+=4; out.append((f,'f32',''))
        elif wt==1:
            i+=8; out.append((f,'f64',''))
        else:
            return out
    return out

def dump(items, indent=0, maxitems=8):
    pad='  '*indent
    for f,t,v in items[:maxitems]:
        if t=='m':
            print(f"{pad}{f}: {{")
            dump(v, indent+1, maxitems)
            print(f"{pad}}}")
        else:
            print(f"{pad}{f}: {v}")

def frames(path):
    d=open(path,"rb").read(); off=24; out=[]
    while off+16<=len(d):
        ts,tu,incl,orig=struct.unpack("<IIII", d[off:off+16]); off+=16
        pkt=d[off:off+incl]; off+=incl
        if len(pkt)<20: continue
        if struct.unpack(">H", pkt[0:2])[0]!=0x0800: continue
        ip=pkt[20:]; ihl=(ip[0]&0xf)*4
        if ip[9]!=6: continue
        tcp=ip[ihl:]
        if len(tcp)<20: continue
        sp,dp=struct.unpack(">HH", tcp[:4]); doff=(tcp[12]>>4)*4
        pl=tcp[doff:]
        if pl and 8801 in (sp,dp): out.append((sp,dp,pl))
    return out

import sys
fr=frames(sys.argv[1] if len(sys.argv)>1 else "capture.pcap")
# 服务端→客户端 重组
buf=b""
for sp,dp,pl in fr:
    if sp==8801: buf+=pl
msgs=[]
while len(buf)>=8:
    ln,cmd=struct.unpack(">II", buf[:8])
    if ln>len(buf)-8: break
    body=buf[8:8+ln]; buf=buf[8+ln:]
    msgs.append((cmd,body))
print("server msgs:", len(msgs))
for cmd,body in msgs[:6]:
    print("\n== cmd",cmd,"len",len(body))
    dump(parse(body,0,4))
