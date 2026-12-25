#!/usr/bin/env python3
"""scan_data_refs.py PATCHED STOCK: every address formed by patched code, with its section."""
import capstone,struct,sys
b=open(sys.argv[1],"rb").read(); a=open(sys.argv[2],"rb").read(); B=0xfffffff007004000
md=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM)
secs=[];q=32
for i in range(struct.unpack_from("<I",b,16)[0]):
    c,s=struct.unpack_from("<II",b,q)
    if c==0x19:
        seg=b[q+8:q+24].rstrip(b"\0").decode()
        for k in range(struct.unpack_from("<I",b,q+64)[0]):
            r=q+72+80*k; secs.append((seg+"."+b[r:r+16].rstrip(b"\0").decode(),*struct.unpack_from("<QQI",b,r+32)))
    q+=s
def va(o):
    for n,v,s,f in secs:
        if f and f<=o<f+s: return v+o-f,n
    return B+o,"?"
def sec(x): return next((n for n,v,s,f in secs if v<=x<v+s),"NONE")
imm=lambda x:(lambda t:t-((t>>20)<<21))(((x>>5&0x7ffff)<<2)|(x>>29&3))
W=lambda o:struct.unpack_from("<I",b,o)[0]
for o in range(0,len(a),4):
    if a[o:o+4]==b[o:o+4]: continue
    v,n=va(o); x=W(o)
    if "text" not in n.lower() and "__TEXT_EXEC" not in n: continue
    if x&0x9f000000==0x10000000: print(hex(v),"adr",hex(v+imm(x)),sec(v+imm(x)))
    if x&0x9f000000==0x90000000:
        pg=(v&~0xfff)+(imm(x)<<12); rd=x&31; hit=0
        for j in range(1,12):
            i=next(md.disasm(b[o+4*j:o+4*j+4],v+4*j),None)
            if not i: break
            y=W(o+4*j)
            if (y>>5&31)==rd and ((y&0xffc00000)==0x91000000 or (y&0x3b000000)==0x39000000):
                off=(y>>10&0xfff)<<(0 if (y&0xffc00000)==0x91000000 else (y>>30)); t=pg+off
                print(hex(v),i.mnemonic,i.op_str,"->",hex(t),sec(t)); hit=1
                if (y&31)==rd: break
        if not hit: print(hex(v),"adrp",hex(pg),sec(pg))
