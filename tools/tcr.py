"""Find writes to TCR_EL1 constants / ID of page granule: print code around msr tcr_el1 in __TEXT_EXEC."""
import sys,struct; from capstone import *
b=open(sys.argv[1],"rb").read(); md=Cs(CS_ARCH_ARM64,CS_MODE_LITTLE_ENDIAN)
fo,vm,n=0x7c000,0xfffffff007080000,0x480000
for o in range(fo,fo+n,4):
    w=struct.unpack_from("<I",b,o)[0]
    if w&0xffffffe0==0xd5182040:
        print("--- msr tcr_el1 @",hex(vm+o-fo))
        for i in md.disasm(b[o-48:o+4],vm+o-48-fo): print(hex(i.address),i.mnemonic,i.op_str)
