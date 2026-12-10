import os,sys,subprocess,tempfile
FIXED = (b'\x1B\x4C\x75\x61\x54\x00\x19\x93\x0D\x0A\x1A\x0A\x04\x08\x08\x78'
         b'\x56\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x28\x77\x40\x01')
MARKER = b'\x28\x77\x40\x01'
root=r"<PROJECT>"
target=sys.argv[1]
p=os.path.join(root,target)
d=open(p,'rb').read()
m=d.find(MARKER)
print("file",target,"size",len(d),"marker@",m,"head",d[:8].hex())
if m>=16:
    fixed=FIXED+d[m+4:]
elif m>=0:
    fixed=d
else:
    fixed=d
tmp=os.path.join(tempfile.gettempdir(),os.path.basename(target))
open(tmp,'wb').write(fixed)
print("wrote",tmp,len(fixed))
