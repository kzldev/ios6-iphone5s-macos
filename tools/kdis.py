#!/usr/bin/env python3
"""dis.py RAW VA [BEFORE AFTER]: disassemble kernel code; '*' marks words changed from the stock n51 kernel."""
import capstone,struct,sys
d=open(sys.argv[1],"rb").read(); o=open("work/raw/n51.raw","rb").read(); B=0xfffffff007004000
v=int(sys.argv[2],16); b,a=(int(x,0) for x in (sys.argv[3:5] or ("0x40","0x20")))
md=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM)
for p in range(v-b-B,v+a-B,4):
    i=next(md.disasm(d[p:p+4],B+p),None); print("*" if d[p:p+4]!=o[p:p+4] else " ",">" if B+p==v else " ",hex(B+p),(i.mnemonic+" "+i.op_str) if i else d[p:p+4].hex())
