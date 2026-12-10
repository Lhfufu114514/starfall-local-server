import sys,os,json,UnityPy
UnityPy.set_assetbundle_decrypt_key(b"yunguihaowan1234")
name=sys.argv[1]
pairs=json.load(open(r"<PROJECT>"))
raw=open(os.path.join(r"<PROJECT>",pairs[name]+".bundle"),"rb").read()
env=UnityPy.load(raw[32:]); _=env.files
out=r"<PROJECT>"; os.makedirs(out,exist_ok=True)
for o in env.objects:
    if o.type.name=="Texture2D":
        t=o.read()
        if t.m_Width>=1024:
            p=os.path.join(out,"%s.png"%t.m_Name); t.image.save(p); print("saved",p,t.m_Width,t.m_Height)
