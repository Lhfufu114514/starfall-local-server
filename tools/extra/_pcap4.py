import struct, collections
p=r"<USERPROFILE>"
d=open(p,"rb").read()
off=24; ports=collections.Counter(); payloads=[]; total=0
while off+16<=len(d):
    ts,tu,incl,orig=struct.unpack("<IIII", d[off:off+16]); off+=16
    pkt=d[off:off+incl]; off+=incl; total+=1
    if len(pkt)<20: continue
    eth=struct.unpack(">H", pkt[0:2])[0]
    ip=pkt[20:]
    if eth!=0x0800 or len(ip)<20: continue
    ihl=(ip[0]&0x0f)*4
    if ip[9]!=6: continue
    tcp=ip[ihl:]
    if len(tcp)<20: continue
    sport,dport=struct.unpack(">HH", tcp[:4])
    doff=(tcp[12]>>4)*4
    pl=tcp[doff:]
    ports[max(sport,dport)]+=1
    if pl: payloads.append((ts,sport,dport,pl))
print("packets:",total,"payloads:",len(payloads))
print("ports:",ports.most_common(10))
for ts,s,dp,pl in payloads[:20]:
    print(s,"->",dp,len(pl),pl[:24].hex())
