"""Independent check of a ported SKR1 delta: is the code being replaced in T the same (address fields masked) as in S?"""
import sys, struct, importlib.util
import numpy as np
S,T,D0,D1,tool=sys.argv[1:6]
sp=importlib.util.spec_from_file_location("p",tool); p=importlib.util.module_from_spec(sp); sp.loader.exec_module(p)
S=open(S,"rb").read();T=open(T,"rb").read(); r0=p.runs(open(D0,"rb").read()); r1=p.runs(open(D1,"rb").read())
assert sum(len(x) for _,x in r0)==sum(len(x) for _,x in r1)
wS,mS=p.masked(S); wT,mT=p.masked(T); segT,rgT=p.kext_map(T); segS,rgS=p.kext_map(S)
# pair runs in order, handling split caves by length
i=0;off=0; pairs=[]
for o2,x in r1:
    o,y=r0[i]; pairs.append((o+off,o2,len(x))); off+=len(x)
    if off==len(y): i+=1;off=0
good=bad=0
for o,o2,n in pairs:
    a=o//4; b=o2//4; k=(o%4+n+3)//4
    cave=n>=16 and S[o:o+n].count(0)>=.9*n
    if (o-o2)%4: print(f"UNALIGNED {o:#x} {n}"); continue
    old=np.mean(mS[a:a+k]==mT[b:b+k]); ctx=np.mean(np.r_[mS[a-24:a]==mT[b-24:b], mS[a+k:a+k+24]==mT[b+k:b+k+24]])
    zero=T[o2:o2+n].count(0)/n
    ok=(zero==1.0) if cave else old==1.0 and ctx>=.8
    good+=ok; bad+=not ok
    va=next(vm+o-fo for _,vm,_,fo,fs in segS if fs and fo<=o<fo+fs)
    print("ok " if ok else "BAD","cave " if cave else "patch",f"S={va:#x} fo {o:#x}->{o2:#x} len={n:6d} old={old:.2f} ctx={ctx:.2f} zero={zero:.2f}",p.owner(rgS,o)[0].replace("com.apple.",""),"->",p.owner(rgT,o2)[0].replace("com.apple.",""))
print("good",good,"bad",bad)
