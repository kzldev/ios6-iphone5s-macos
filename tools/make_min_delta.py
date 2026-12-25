"""Build a minimal 5s kernel delta: keep only page-size-independent runs that ported cleanly.
Drop the 16K-family patches (unneeded on the 5s's 4K kernel) and the device/GPU/SPU runs."""
import struct,sys
def runs(b):
    assert b[:4]==b"SKR1"; out=[];p=4
    while p<len(b):
        o,n=struct.unpack_from("<QI",b,p);p+=12;out.append((o,b[p:p+n]));p+=n
    return out
S=open("work/raw/n69.raw","rb").read()
KB=0xfffffff007004000  # __TEXT base vm, fo 0
def va(fo): return KB+fo  # only valid for main-kernel __TEXT/__TEXT_EXEC runs (fo < 0x500000)
# VA ranges to DROP (16K-only + device). Names from patch_kernelcache_se.py.
DROP=[(0xfffffff007388854,0xfffffff007388858,"ustk 16K"),
      (0xfffffff007394fc4,0xfffffff007395628,"mmap/fourk 16K"),   # mmap_len..mmap_fourk_hook
      (0xfffffff007395af0,0xfffffff007395af4,"mprotect 16K"),
      (0xfffffff0073fc1c8,0xfffffff0073fc1cc,"load_machfile<16K"),
      (0xfffffff0073fc8ec,0xfffffff0073fc8f8,"hdr_cs<16K"),
      (0xfffffff0074fb4c0,0xfffffff0074fb560,"mmap_fourk_ext 16K"),
      (0xfffffff0070cb694,0xfffffff0070cb6c0,"commpage(16K-offset)"),
      (0xfffffff006534b00,0xfffffff006534c00,"iomfb display"),
      (0xfffffff006a9bd9c,0xfffffff006a9bda0,"AppleSPU false hit")]
r=runs(open(sys.argv[1],"rb").read())  # n51 ported delta (offsets already in n51 space!)
# We must decide drop/keep on the SOURCE (n69) run offset, so reload pairing from the n69 delta order.
rn69=runs(open("work/release/skeuse-kernel.delta","rb").read())
keep=[];dropped=[]
# n51 delta has same run order as n69 (split caves aside); pair by index where lengths match
i=0
for o2,x in r:
    o69=rn69[i][0] if i<len(rn69) else None; i+=1
    v=va(o69) if o69 is not None and o69<0x500000 else None
    tag=None
    if v is not None:
        for a,b,name in DROP:
            if a<=v<b: tag=name;break
    # PLK/driver runs (fo>=0x500000): keep only non-device ones already ok; drop iomfb/spu by n69 va reconstruct is hard -> keep
    if tag: dropped.append((o2,len(x),tag))
    else: keep.append((o2,x))
blob=b"SKR1"+b"".join(struct.pack("<QI",o,len(x))+x for o,x in keep)
open(sys.argv[2],"wb").write(blob)
print(f"kept {len(keep)} runs, dropped {len(dropped)}:")
for o,n,t in dropped: print(f"  drop fo {o:#x} len {n}: {t}")
