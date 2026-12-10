import struct, collections
p=r"<USERPROFILE>"
d=open(p,"rb").read()
maxb=struct.unpack(">I", d[:4])[0]
if maxb!=0xa1b2c3d4:
    print("unexpected", hex(maxb)); raise SystemExit
off=24; ports=collections.Counter(); payloads=[]; total=0
while off+16<=len(d):
    ts,tu,incl,orig=struct.unpack(">IIII", d[off:off+16]); off+=16
    pkt=d[off:off+incl]; off+=incl; total+=1
    if len(pkt)<34: continue
    ihl=(pkt[0]&0x0f)*4
    if pkt[9]!=6: continue
    tcp=pkt[ihl:]
    if len(tcp)<20: continue
    sport,dport=struct.unpack(">HH", tcp[:4])
    doff=(tcp[12]>>4)*4
    pl=tcp[doff:]
    ports[(sport<dport and 'out' or 'in', dport if sport<dport else sport)]+=1
    if pl: payloads.append((sport,dport,pl))
print("packets:",total,"tcp payloads:",len(payloads))
print("ports:",ports.most_common(10))
for s,dp,pl in payloads[:15]:
    print(s,"->",dp,len(pl),pl[:20].hex())
