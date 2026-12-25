#!/usr/bin/env python3
"""Port the Skeuse n69 kernel delta one changed-instruction cluster at a time.

port_fine.py TARGET_RAW NAME OUT.delta
Stock port_kernel_n71.py uses one shift per run (up to 42 KB). Here every cluster gets its own shift from its own
surroundings, then the replaced instruction and its context are compared (address fields masked)."""
import importlib.util, json, struct, sys
import numpy as np
sp = importlib.util.spec_from_file_location("p", "third_party/Skeuse/tools/port_kernel_n71.py"); p = importlib.util.module_from_spec(sp); sp.loader.exec_module(p)
S = open("work/raw/n69.raw", "rb").read(); T = open(sys.argv[1], "rb").read(); name, out = sys.argv[2:4]
base = p.runs(open("work/release/skeuse-kernel.delta", "rb").read())
names = {int(l.split()[0], 16): l.split('"')[1] for l in open("work/out/names_se.txt") if '"' in l}
cave = lambda o, x: len(x) >= 16 and S[o:o+len(x)].count(0) >= .9 * len(x)
fine = []
for o, x in base:
    if cave(o, x) or o >= 0x1600000: fine.append((o, x)); continue
    a = o & ~3; e = (o + len(x) + 3) & ~3; new = S[a:o] + x + S[o+len(x):e]
    ch = [i for i in range(0, e - a, 4) if new[i:i+4] != S[a+i:a+i+4]]
    cl = [[ch[0], ch[0]]]
    for i in ch[1:]:
        if i - cl[-1][1] <= 16: cl[-1][1] = i
        else: cl.append([i, i])
    fine += [(a + s, new[s:t+4]) for s, t in cl]
log = []
blob = p.port(S, T, list(fine), name, log=lambda *a: log.append(" ".join(map(str, a))))
open(out, "wb").write(blob)
res = p.runs(blob)
wS, mS = p.masked(S); wT, mT = p.masked(T); segS, rS = p.kext_map(S); segT, rT = p.kext_map(T)
va = lambda segs, f: next((vm + f - fo for _, vm, _, fo, fs in segs if fs and fo <= f < fo + fs), 0)
if len(res) != len(fine): print("NOTE run count differs (split caves/unmapped):", len(fine), "->", len(res))
rep = []
for (o, x), (o2, y) in zip(fine, res):
    if cave(o, x):
        ok = T[o2:o2+len(y)].count(0) == len(y); old = ctx = float(ok)
    else:
        a, b, k = o // 4, o2 // 4, max(1, len(x) // 4)
        old = float(np.mean(mS[a:a+k] == mT[b:b+k]))
        ctx = float(np.mean(np.r_[mS[a-16:a] == mT[b-16:b], mS[a+k:a+k+16] == mT[b+k:b+k+16]])); ok = old == 1 and ctx >= .8
    v = va(segS, o); nm = next((n for q, n in names.items() if o < 0x500000 and v <= q < v + len(x)), "")
    rep.append(dict(ok=bool(ok), src=v, dst=va(segT, o2), so=o, to=o2, n=len(x), old=round(old, 2), ctx=round(ctx, 2), name=nm,
                    kext=p.owner(rS, o)[0].replace("com.apple.", ""), tkext=p.owner(rT, o2)[0].replace("com.apple.", "")))
json.dump(rep, open(out + ".json", "w"), indent=1)
bad = [r for r in rep if not r["ok"]]
print(f"{name}: {len(rep)-len(bad)} ok, {len(bad)} need work")
for r in bad: print(f"  {r['src']:#x} -> {r['dst']:#x} n={r['n']:4d} old={r['old']:.2f} ctx={r['ctx']:.2f} {r['kext']} -> {r['tkext']} {r['name']}")
print("\n".join(l for l in log if "stats" in l or "problems" in l or "moved" in l or "piece" in l))
