import json,os
bank=json.load(open(r"<PROJECT>",encoding="utf-8"))
rows=[]
for k,v in bank.items():
    req=bytes.fromhex(v.get("req_hex",""))
    body=bytes.fromhex(v.get("body_hex",""))
    rows.append((int(k), v.get("resp_cmd"), len(req), len(body), v.get("resp_cmd",0)-int(k)))
rows.sort()
out=[r"<PROJECT>"]
L=[]
L.append("# 星落 · 本地服务端命令清单（v0.1，105 条）\n")
L.append("> 来源：真实登录/抽卡/战斗/商店等会话的透明代理抓包，`bank2.json`（请求 hex + 应答 hex 全量，无截断）。\n")
L.append("> 约定：应答命令号 = 请求命令号 + 100000；抓包格式 `{t,conn,dir,command,payload_hex}`。\n")
L.append("| 请求命令 | 应答命令 | 请求字节 | 应答字节 | 备注 |")
L.append("|---|---|---|---|---|")
note={1002:"登录（含 JWT）",1105:"心跳",1501:"进入战斗",1503:"战斗编队/初始化",1901:"战果上报（含 13: 校验块）",1902:"战果领取",10502:"抽卡（10 连）",10504:"抽卡记录（XL 提供，待补）"}
for cmd,rc,rl,bl,d in rows:
    L.append("| %d | %s | %d | %d | %s |"%(cmd, rc, rl, bl, note.get(cmd,"")))
open(out[0],"w",encoding="utf-8").write("\n".join(L)+"\n")
print("wrote",out[0],"rows",len(rows))
print("total bytes req",sum(r[2] for r in rows),"resp",sum(r[3] for r in rows))
