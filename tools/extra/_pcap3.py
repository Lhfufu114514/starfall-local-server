import struct, collections
p=r"<USERPROFILE>"
d=open(p,"rb").read()
magic,vmaj,vmin,tz,sig,snap,link = struct.unpack("<IHHiIII", d[:24])
print("magic=%08x ver=%d.%d snaplen=%d linktype=%d size=%d"%(magic,vmaj,vmin,snap,link,len(d)))
off=24; ports=collections.Counter(); payloads=[]; total=0; proto_seen=collections.Counter()
while off+16<=len(d):
    ts,tu,incl,orig=struct.unpack("<IIII", d[off:off+16]); off+=16
    pkt=d[off:off+incl]; off+=incl; total+=1
    if link==113:
        if len(pkt)<16: continue
        eth=struct.unpack(">H", pkt[14:16])[0]
        ip=pkt[16:]
    elif link==1:
        if len(pkt)<14: continue
        eth=struct.unpack(">H", pkt[12:14])[0]
        ip=pkt[14:]
    else:
        print("unhandled linktype"); break
    if eth!=0x0800: proto_seen[hex(eth)]+=1; continue
    ihl=(ip[0]&0x0f)*4
    if ip[9]!=6: proto_seen["ip_proto_%d"%ip[9]]+=1; continue
    tcp=ip[ihl:]
    if len(tcp)<20: continue
    sport,dport=struct.unpack(">HH", tcp[:4])
    doff=(tcp[12]>>4)*4
    pl=tcp[doff:]
    ports[max(sport,dport)]+=1
    if pl: payloads.append((sport,dport,pl))
print("packets:",total,"payloads:",len(payloads),"others:",proto_seen.most_common(5))
print("ports:",ports.most_common(10))
for s,dp,pl in payloads[:15]:
    print(s,"->",dp,len(pl),pl[:20].hex())
