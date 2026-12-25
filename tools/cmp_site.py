"""Disassemble a VA window in n69 and n51 side by side, to see what differs at a patch site."""
import sys,struct; from capstone import *
md=Cs(CS_ARCH_ARM64,CS_MODE_LITTLE_ENDIAN)
def segs(b):
    nc=struct.unpack_from("<I",b,16)[0]; o=32; out=[]
    for _ in range(nc):
        c,sz=struct.unpack_from("<II",b,o)
        if c==0x19:
            vm,vs,fo,fs=struct.unpack_from("<QQQQ",b,o+24); out.append((vm,fo,fs))
        o+=sz
    return out
def v2f(S,v):
    for vm,fo,fs in S:
        if fs and vm<=v<vm+fs: return v-vm+fo
def dis(path,va,n):
    b=open(path,"rb").read(); fo=v2f(segs(b),va)
    if fo is None: return ["<not in segments>"]
    return [f"{i.address:#x} {i.mnemonic} {i.op_str}" for i in md.disasm(b[fo:fo+n*4],va)]
va=int(sys.argv[3],16); n=int(sys.argv[4]) if len(sys.argv)>4 else 10
A=dis(sys.argv[1],va,n); B=dis(sys.argv[2],va,n)
for a,b in zip(A,B): print(f"{a:44s} | {'  != ' if a.split(' ',1)[1:]!=b.split(' ',1)[1:] else '     '}{b}")
