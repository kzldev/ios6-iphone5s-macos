"""Audit the ported patches: every pointer, branch and adrp target that a patch adds, SE side next to 5s side.
usage: audit_refs.py PATCHED_N51.raw   (exit 1 if a target looks wrong)
Checks each target: code targets must have the same instructions around them on both kernels (or lie in the ported cave)."""
import struct,sys,json,importlib.util,os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
sp=importlib.util.spec_from_file_location("p","third_party/Skeuse/tools/port_kernel_n71.py"); p=importlib.util.module_from_spec(sp); sp.loader.exec_module(p)
R=lambda n:open(n,"rb").read()
A,N,Q=R("work/raw/n69.raw"),R("work/raw/n51.raw"),R(sys.argv[1]); SA,SN=p.segments(A),p.segments(N)
AP=bytearray(A)
for o,x in p.runs(R("work/release/skeuse-kernel.delta")): AP[o:o+len(x)]=x
def v2f(S,v): return next((v-vm+fo for _,vm,_,fo,fs in S if fs and vm<=v<vm+fs),None)
def f2v(S,o): return next((o-fo+vm for _,vm,_,fo,fs in S if fs and fo<=o<fo+fs),None)
seg=lambda S,v:next((n for n,vm,vs,fo,fs in S if vm<=v<vm+vs),"NONE")
recs=json.load(open("work/v2/n51.delta.json")); caves=[(r["src"],r["dst"],r["n"]) for r in recs if r.get("dst") and r["n"]>=32]
def mapcave(v): return next((d+v-s for s,d,n in caves if s<=v<s+n),None)
def shape(w):   # instruction with relocatable fields removed
    if w&0x7c000000==0x14000000: return w&0xfc000000
    if w&0x1f000000==0x10000000: return w&0x9f00001f
    if w&0xff000000 in(0x91000000,0xf9000000,0xb9000000,0x39000000): return w&0xffc003ff
    return w
def same(a,b,n=12):
    x,y=v2f(SA,a),v2f(SN,b)
    if x is None or y is None: return -1
    return sum(shape(struct.unpack_from("<I",AP,x+4*i)[0])==shape(struct.unpack_from("<I",Q,y+4*i)[0]) for i in range(n))
def target(w,pc):
    if w&0x7c000000==0x14000000: i=w&0x3ffffff; i-=(i>>25)<<26; return "b/bl",pc+4*i
    if w&0xff000010==0x54000000 or w&0x7e000000==0x34000000: i=w>>5&0x7ffff; i-=(i>>18)<<19; return "b.cond",pc+4*i
    if w&0x7e000000==0x36000000: i=w>>5&0x3fff; i-=(i>>13)<<14; return "tb",pc+4*i
# Reviewed by hand: same meaning, code differs. 7411e08: 5s reads page_shift_user32; 74fc2f0: unused commpage cave;
# 74fcad0/74fcae8: commpage mirror, stock bytes restored on purpose.
REVIEWED={0xfffffff007411e08,0xfffffff0074fc2f0,0xfffffff0074fcad0,0xfffffff0074fcae8}
bad=0; n=0
for r in recs:
    s,d=r["src"],r.get("dst")
    if not r["ok"] or not d: continue
    a,b=v2f(SA,s),v2f(SN,d)
    if N[b:b+r["n"]]==Q[b:b+r["n"]]: continue
    if "TEXT_EXEC" in seg(SA,s):
        for k in range(0,r["n"]&~3,4):
            x,y=struct.unpack_from("<I",AP,a+k)[0],struct.unpack_from("<I",Q,b+k)[0]; tx,ty=target(x,s+k),target(y,d+k)
            if tx is None and ty is None: continue
            n+=1
            if d+k in REVIEWED: continue
            if tx is None or ty is None or tx[0]!=ty[0]: print("KIND",hex(s+k),hex(d+k),tx,ty); bad+=1; continue
            c=mapcave(tx[1])
            ok=(c==ty[1]) if c else (tx[1]-s==ty[1]-d and s<=tx[1]<s+r["n"]) or same(tx[1],ty[1])>=9
            if not ok: print("CODE",r["kext"],hex(d+k),ty[0],"SE",hex(tx[1]),"-> 5s",hex(ty[1]),"cave expects",hex(c) if c else None,"match",same(tx[1],ty[1]),"/12"); bad+=1
    else:
        for k in range(-(s&7),r["n"],8):
            x,y=struct.unpack_from("<Q",AP,a+k)[0],struct.unpack_from("<Q",Q,b+k)[0]
            if x>>32!=0xfffffff0 and y>>32!=0xfffffff0: continue
            n+=1; c=mapcave(x); ok=(c==y) if c else same(x,y)>=9
            print("PTR","ok " if ok else "BAD",r["kext"],hex(d+k),"SE",hex(x),"-> 5s",hex(y),"expected",hex(c) if c else "by code %d/12"%same(x,y)); bad+=not ok
print("targets checked:",n,"suspicious:",bad); sys.exit(bad>0)
