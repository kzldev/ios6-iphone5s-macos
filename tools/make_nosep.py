"""stage3 = stage2 + SEP-less AppleKeyStore (tethered boot starts no sepOS, real AKS calls would hang the UI).
Skeuse's P27_CAVE answers the calls instead. Cost: keychain items are only obfuscated, not protected by the SEP."""
import struct, ast, re, importlib.util
from unicorn import *; from unicorn.arm64_const import *
sp=importlib.util.spec_from_file_location("p","third_party/Skeuse/tools/port_kernel_n71.py"); p=importlib.util.module_from_spec(sp); sp.loader.exec_module(p)
b=bytearray(open("work/v2/n51.stage2.raw","rb").read()); S=p.segments(bytes(b)); f=lambda v:next(v-vm+fo for _,vm,_,fo,fs in S if fs and vm<=v<vm+fs)
src=open("third_party/Skeuse/tools/patch_kernelcache_p28.py").read(); cave=ast.literal_eval(re.search(r"^P27_CAVE = (\[.*?^\])",src,re.S|re.M).group(1))
C,J,E=0xfffffff006e68b00,0xfffffff006e69390,0xfffffff006b33fac; blob=struct.pack(f"<{len(cave)}I",*cave)
assert not any(b[f(C):f(C)+len(blob)]), "cave space is in use"; assert struct.unpack_from("<I",b,f(J))[0]==0x14000000|(0xfffffff006e69e00-J)//4
b[f(C):f(C)+len(blob)]=blob; struct.pack_into("<I",b,f(J),0x14000000|((C-J)//4&0x3ffffff)); open("work/v2/n51.stage3.raw","wb").write(b)
o=open("work/v2/n51.stage2.raw","rb").read(); diff=[i for i in range(0,len(b),4) if b[i:i+4]!=o[i:i+4]]
assert set(diff)<=set(range(f(C),f(C)+len(blob),4))|{f(J)}, "stage3 differs outside the stub"; print("stage3 differs from stage2 in",len(diff),"words, all in the stub")
# emulate externalMethod(this, selector, args) for every selector: must return without leaving the caves
def run(sel,nout,sout):
    u=Uc(UC_ARCH_ARM64,UC_MODE_ARM); M=(1<<64)-1
    for a in (C&~0xfff,0xfffffff006e69000,E&~0xfff): u.mem_map(a,0x1000); u.mem_write(a,bytes(b[f(a):f(a)+0x1000]))
    u.mem_map(0x10000,0x4000); A,O,D,R=0x10000,0x11000,0x12000,0x13000; u.mem_write(R,b"\xc0\x03\x5f\xd6")
    u.mem_write(A+0x48,struct.pack("<QI",O if nout else 0,nout)); u.mem_write(A+0x58,struct.pack("<QI",D if sout else 0,sout))
    u.reg_write(UC_ARM64_REG_X1,sel); u.reg_write(UC_ARM64_REG_X2,A); u.reg_write(UC_ARM64_REG_LR,R); u.reg_write(UC_ARM64_REG_SP,0x13f00)
    u.emu_start(E,R,count=2000); assert u.reg_read(UC_ARM64_REG_PC)==R, f"sel {sel} left the caves at {u.reg_read(UC_ARM64_REG_PC):#x}"
    return u.reg_read(UC_ARM64_REG_W0), struct.unpack("<Q",u.mem_read(O,8))[0], bytes(u.mem_read(D,16)).hex()
for sel in range(0,64):
    x=[run(sel,1,0),run(sel,0,16)]
    if any(v[0]!=0xe00002c2 for v in x): print("  sel",sel,"scalar out: ret %#x value %d"%x[0][:2],"| struct out: ret %#x %s"%(x[1][0],x[1][2]))
print("stage3: SEP-less AppleKeyStore, selectors 0..63 all return; the rest give 0xe00002c2")
