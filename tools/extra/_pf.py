import struct, collections, sys
def frames(path):
    d=open(path,"rb").read()
    off=24; out=[]
    while off+16<=len(d):
        ts,tu,incl,orig=struct.unpack("<IIII", d[off:off+16]); off+=16
        pkt=d[off:off+incl]; off+=incl
        if len(pkt)<20: continue
        eth=struct.unpack(">H", pkt[0:2])[0]
        if eth!=0x0800: continue
        ip=pkt[20:]; ihl=(ip[0]&0xf)*4
        if ip[9]!=6: continue
        tcp=ip[ihl:]
        if len(tcp)<20: continue
        sport,dport=struct.unpack(">HH", tcp[:4]); doff=(tcp[12]>>4)*4
        pl=tcp[doff:]
        if pl and 8801 in (sport,dport): out.append((sport,dport,pl,ts))
    return out
for p in [r"<USERPROFILE>", r"<USERPROFILE>"]:
    fr=frames(p)
    print("==",p,"8801 payloads:",len(fr))
    # 重组客户端→服务端流，按 8 字节头切包
    buf=b""; msgs=[]
    for s,dp,pl,ts in fr:
        if dp==8801: buf+=pl
    while len(buf)>=8:
        ln,cmd=struct.unpack(">II", buf[:8])
        if ln>len(buf)-8: break
        body=buf[8:8+ln]; buf=buf[8+ln:]
        msgs.append((cmd,ln,body))
    print("  client msgs:",len(msgs))
    for cmd,ln,body in msgs[:12]:
        print("   cmd=%d len=%d %s"%(cmd,ln,body[:24].hex()))
