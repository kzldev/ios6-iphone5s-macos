#!/usr/bin/env python3
"""Final n51 (iPhone6,1, 10.2.1) kernel: verified clusters + 5s-specific fixes. Writes work/v2/n51.stage{1,2}.raw

stage1 = main kernel, AMFI, sandbox, pthread only (first boot, verbose log). stage2 = every verified patch."""
import importlib.util, json, struct, sys
sp = importlib.util.spec_from_file_location("p", "third_party/Skeuse/tools/port_kernel_n71.py"); p = importlib.util.module_from_spec(sp); sp.loader.exec_module(p)
T = open("work/raw/n51.raw", "rb").read(); segs = p.segments(T)
v2f = lambda v: next(v - vm + fo for _, vm, _, fo, fs in segs if fs and vm <= v < vm + fs)
rep = json.load(open("work/v2/n51.delta.json")); runs = p.runs(open("work/v2/n51.delta", "rb").read()); assert len(rep) == len(runs)
PAGE16 = {"ustk_hook", "mmap_len_hook", "mmap_phase_check", "mmap_fixed_addr_4k", "mmap_fourk_hook", "mprotect_hook", "load_machfile_resid", "hdr_cs_valid_nop"}
CORE = {"kernel", "driver.AppleMobileFileIntegrity", "security.sandbox", "kec.pthread", "?"}
fix = [(v2f(0xfffffff0070cb73c), 0x1297ffe1, 0x129dffe1, "commpage pmap_enter -> 0xffff1000"),
       (v2f(0xfffffff0070cb750), 0x1297ffe1, 0x129dffe1, "commpage pmap_find_phys -> 0xffff1000")]
def adrp(rd, pc, t):
    d = ((t & ~0xfff) - (pc & ~0xfff)) >> 12; return 0x90000000 | (d & 3) << 29 | (d >> 2 & 0x7ffff) << 5 | rd
# __common moved by +0x4000 (n69 -> n51), the ported cluster got the wrong page.
post = [
    (v, adrp(8, v, 0xfffffff0075b3000), adrp(8, v, 0xfffffff0075b6000), "handler pointer in __common 0x75b6ca8") for v in (0xfffffff0074b3d64, 0xfffffff0074b5348)]
s = T.find(b"\0executable_path=\0") + 1; assert s == 0x464e4
for stage in (1, 2):
    b = bytearray(T); used = skipped = 0
    for r, (o, x) in zip(rep, runs):
        why = None if r["ok"] else "unverified"
        if r["name"] in PAGE16: why = "16K workaround"
        if stage == 1 and r["kext"] not in CORE: why = "later stage"
        if why: skipped += 1; (stage == 2) and print(f"  skip {r['src']:#x} {r['kext']} {r['name']}: {why}"); continue
        b[o:o+len(x)] = x; used += 1
    for f, old, new, n in fix:
        assert struct.unpack_from("<I", T, f)[0] == old, n; struct.pack_into("<I", b, f, new)
    for v, old, new, n in post:
        got = struct.unpack_from("<I", b, v2f(v))[0]; assert got == old, f"{n}: {got:#x}"; struct.pack_into("<I", b, v2f(v), new)
    # arm64 commpage mirror: SE only (its commpage sits at page+0x1000). On the 5s it is at page+0 already, so the copy
    # to commPagePtr-0x1000 hits foreign memory (first boot: zone_array -> panic "Invalid mutex"). Keep the stock code.
    for lo, hi in ((0xfffffff0070cba7c, 0xfffffff0070cba80), (0xfffffff0074fcab8, 0xfffffff0074fcaec)):
        b[v2f(lo):v2f(lo)+hi-lo] = T[v2f(lo):v2f(lo)+hi-lo]
    b[s] = 0
    # Pointers in data that were copied with the SE's address: (slot, SE value, 5s value, what)
    for v, old, new, n in ((0xfffffff007068830, 0xfffffff0073bbb68, 0xfffffff0073bca54, "sysent[366] -> plain ENOSYS stub"),
                           (0xfffffff006f6b460, 0xfffffff006e529c0, 0xfffffff006e689c0, "IOMFB sMethods[8] slot -> vsync cave")):
        got = struct.unpack_from("<Q", b, v2f(v))[0]
        if b[v2f(v):v2f(v)+8] == T[v2f(v):v2f(v)+8]: continue   # cluster not in this stage
        assert got == old, f"{n}: {got:#x}"; struct.pack_into("<Q", b, v2f(v), new)
    open(f"work/v2/n51.stage{stage}.raw", "wb").write(b)
    print(f"stage{stage}: {used} clusters + 5 fixes - commpage mirror, {skipped} skipped, {sum(b[i:i+4] != T[i:i+4] for i in range(0, len(T), 4))} words changed")
    # every branch we introduced must land on code (inside an executable segment) and on non-zero bytes
    bad = 0
    for n, vm, _, fo, fs in segs:
        if "TEXT_EXEC" not in n: continue
        for i in range(0, fs, 4):
            if b[fo+i:fo+i+4] != T[fo+i:fo+i+4]:
                w = struct.unpack_from("<I", b, fo + i)[0]
                if w & 0x7c000000 == 0x14000000:
                    t = p.pcrel(w, vm + i)
                    try: f = v2f(t); okk = any("TEXT_EXEC" in q[0] and q[3] <= f < q[3] + q[4] for q in segs) and b[f:f+4] != b"\0\0\0\0"
                    except StopIteration: okk = False
                    if not okk: bad += 1; print(f"  BAD branch {vm+i:#x} -> {t:#x}")
    print(f"  branch targets: {'all valid' if not bad else str(bad)+' invalid'}")
