import sys,struct
b=open(sys.argv[1],"rb").read()
def segs():
    nc=struct.unpack_from("<I",b,16)[0]; o=32; out=[]
    for _ in range(nc):
        c,sz=struct.unpack_from("<II",b,o)
        if c==0x19: vm,vs,fo,fs=struct.unpack_from("<QQQQ",b,o+24); out.append((vm,fo,fs))
        o+=sz
    return out
def rd(va,n):
    for vm,fo,fs in segs():
        if fs and vm<=va<vm+fs: return b[va-vm+fo:va-vm+fo+n]
v=struct.unpack("<Q",rd(0xfffffff007065598,8))[0]
t0=v&0x3f; tg0=(v>>14)&3; t1=(v>>16)&0x3f; tg1=(v>>30)&3
gran={0:"4K",1:"64K",2:"16K"}; gran1={2:"4K",1:"16K",3:"64K"}
print(f"{sys.argv[1]}: TCR={v:#018x} T0SZ={t0}({64-t0}-bit) TG0={gran.get(tg0,tg0)} T1SZ={t1} TG1={gran1.get(tg1,tg1)}")
