import io,os,sys,json,traceback
import UnityPy

KEY=b"yunguihaowan1234"

def main():
    key, src, outroot, name = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    base = r"<PROJECT>" if src=="cn" else r"<PROJECT>"
    path = os.path.join(base, key + ".bundle")
    UnityPy.set_assetbundle_decrypt_key(KEY)
    raw = open(path,"rb").read()
    body = raw[32:] if raw[32:39]==b"UnityFS" else raw
    env = UnityPy.load(body)
    _ = env.files
    recs=[]
    sub = key[:2]
    for o in list(env.objects):
        t=o.type.name
        try:
            if t=="Texture2D":
                d=o.read(); im=d.image
                if im is None: continue
                p=os.path.join(outroot,"tex",sub,key,"%s.png"%d.m_Name)
                os.makedirs(os.path.dirname(p),exist_ok=True); im.save(p)
                recs.append({"type":t,"name":d.m_Name,"file":p,"w":im.width,"h":im.height})
            elif t=="TextAsset":
                d=o.read(); nm=d.m_Name
                ext=os.path.splitext(nm)[1].lower()
                if ext not in (".txt",".json",".skel",".atlas",".bytes",".xml",".csv",".lua",".ab",".asset"): ext=".bytes"
                p=os.path.join(outroot,"text",sub,key,nm if nm.lower().endswith(ext) else nm+ext)
                os.makedirs(os.path.dirname(p),exist_ok=True)
                data=d.m_Script
                if isinstance(data,str): data=data.encode("utf-8","surrogateescape")
                open(p,"wb").write(data)
                recs.append({"type":t,"name":nm,"file":p,"size":len(data)})
            elif t=="AudioClip":
                d=o.read()
                try:
                    wav=d.export().wav if hasattr(d,"export") else None
                except Exception:
                    wav=None
                if not wav:
                    try: wav=d.samples
                    except Exception: wav=None
                if wav:
                    p=os.path.join(outroot,"audio",sub,key,"%s.wav"%d.m_Name)
                    os.makedirs(os.path.dirname(p),exist_ok=True)
                    with open(p,"wb") as fh: fh.write(wav)
                    recs.append({"type":t,"name":d.m_Name,"file":p,"size":len(wav)})
            elif t=="Mesh":
                d=o.read()
                p=os.path.join(outroot,"mesh",sub,key,"%s.obj"%d.m_Name)
                os.makedirs(os.path.dirname(p),exist_ok=True)
                try:
                    open(p,"w").write(d.export() if isinstance(d.export(),str) else "")
                    recs.append({"type":t,"name":d.m_Name,"file":p})
                except Exception:
                    pass
        except Exception:
            recs.append({"type":t,"error":traceback.format_exc(limit=1)})
    for r in recs:
        r.update({"key":key,"src":src,"bundle":name})
        print("REC:"+json.dumps(r,ensure_ascii=False))
main()


