"""Emulate the libsystem_c QoS hooks: ramdisk file vs Skeuse's cache version must give the same registers."""
import sys; from unicorn import *; from unicorn.arm_const import *
D=open(sys.argv[1],"rb").read()[:0x8000]; f=open(sys.argv[2],"rb"); f.seek(0x92a8000); C=f.read(0x8000)
def run(m,a,b,r):   # b: possible exits
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB); u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A15); u.mem_map(0,0x8000); u.mem_map(0x100000,0x1000); u.mem_write(0,m); u.reg_write(UC_ARM_REG_SP,0x100800)
    R=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R11]
    for q,v in zip(R,r): u.reg_write(q,v)
    u.hook_add(UC_HOOK_CODE,lambda u,x,s,_:x in b and u.emu_stop()); u.emu_start(a|1,0x7ff0,count=100); e=u.reg_read(UC_ARM_REG_PC)&~1; assert e in b,hex(e); return [e]+[u.reg_read(q) for q in R]+[u.reg_read(UC_ARM_REG_CPSR)>>30&1]
n=0
for p in (0x21,0x19,0x15,0x11,0x09,0x05,0): x=run(D,0x66a0,(0x66a4,),(p,1,2,3,0)); assert x==run(C,0x66a0,(0x66a4,),(p,1,2,3,0)); n+=1; print("  kernel QoS %#x -> iOS 6 queue %d"%(p,x[5]))
for q in (0,1,2,3,128,7):
    for o in (0,1): x=run(D,0x63b2,(0x63c4,0x63d8),(q,o,2,3,0)); assert x==run(C,0x63b2,(0x63c4,0x63d8),(q,o,2,3,0)); n+=1; print("  iOS 6 queue %d overcommit %d -> priority %#x, exit %#x"%(q,o,x[4],x[0]))
print(n,"cases identical to Skeuse's version")
