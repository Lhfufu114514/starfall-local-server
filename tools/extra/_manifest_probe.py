import re, zipfile
p=r"<PROJECT>"
z=zipfile.ZipFile(p)
data=z.read("AndroidManifest.xml")
# 粗略从二进制 XML 中抽取 targetSdkVersion 数值：找 0x01010270 属性名索引较麻烦，这里直接扫尾部 int 池
import struct
print("manifest bytes", len(data))
# 简单法：找字符串 "targetSdkVersion" 不存在于 binary xml（用资源 id），改为打印 package/min/target via androguard 不可用
# 退路：打印 libtnet 是否存在
names=[n for n in z.namelist() if "libtnet" in n or "libsecsdk" in n or "cacert" in n.lower()]
print(names[:10])
