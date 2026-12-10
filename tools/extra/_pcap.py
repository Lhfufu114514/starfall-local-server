import struct, collections
p=r"<USERPROFILE>"
d=open(p,"rb").read()
if len(d)<24:
    print("too small", len(d)); raise SystemExit
magic=struct.unpack("<I", d[:4])[0]
print("magic=%08x size=%d"%(magic,len(d)))
off=24; ports=collections.Counter(); payloads=[]
while off+16<=len(d):
    ts,tu,incl,orig=struct.unpack("<IIII", d[off:off+16]); off+=16
    pkt=d[off:off+incl]; off+=incl
    if len(pkt)<34: continue
    ihl=(pkt[0]&0x0f)*4
    proto=pkt[9]
    if proto!=6: continue
    src=pkt[12:16]; dst=pkt[16:20]
    tcp=pkt[ihl:]
    if len(tcp)<20: continue
    sport,dport=struct.unpack(">HH", tcp[:4])
    doff=(tcp[12]>>4)*4
    pl=tcp[doff:]
    ports[dport]+=1
    if pl: payloads.append((sport,dport,pl))
print("dst ports:",ports.most_common(8))
print("payload packets:",len(payloads))
for s,dp,pl in payloads[:12]:
    print(s,"->",dp,len(pl),pl[:24].hex())
