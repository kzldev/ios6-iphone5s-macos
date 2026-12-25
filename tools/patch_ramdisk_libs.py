"""Apply Skeuse's iOS 6 -> iOS 10 kernel ABI patches (made for the dyld cache) to the ramdisk's on-disk libraries.
usage: patch_ramdisk_libs.py CACHE TREE OUTDIR   (prints "path" per patched file)"""
import struct, sys, os
cache, tree, out = sys.argv[1:]; B = 0x30000000
h = lambda s: bytes.fromhex(s); sel = lambda o, a, b: (o, bytes([a, 0x21]), bytes([b, 0x21]))
P = [(o, h(a), h(b)) for o, a, b in (
    (0x1d58ff2,"05d2","05e0"),(0x1d590a6,"05d2","05e0"),(0x1d59138,"05d2","05e0"),(0x1d591cc,"0cd2","0ce0"),(0x1d592ac,"0bd2","0be0"),  # IOKit: inline matching MIG -> OOL
    (0x4fe0452,"0021","0521"),                                             # IOMFB vsync notification type
    (0x4fe5112,"8068","4068"),(0x4fe522c,"8268","4268"),                   # IOSurface seed offset
    (0x93a0230,"032b","9b42"),(0x93abbea,"08bf","00bf"),                   # libxpc: iOS 10 wire version, log spam
    (0x939af04,"f0b503af","00207047"),(0x939b1dc,"80b56f46","00207047"),(0x939b1f0,"81b090b5","00207047"),(0x939b8c8,"f0b503af","00207047"),  # sandbox_*
    # _dispatch_worker_thread2: clear this root's pending flag (movs r0,#0; str r0,[r5]; nops), falls into the stock drain call
    (0x928a7c0,"55e8000f013845e800010029f8d1","0020286000bf00bf00bf00bf00bf"),
    (0x935f6f8,"030083e8","0000a0e1"))] + [sel(*x) for x in (              # gettimeofday; IOSurface selectors
    (0x4fe4e44,6,4),(0x4fe5522,11,9),(0x4fe57fa,12,10),(0x4fe5930,12,10),(0x4fe5aea,12,10),(0x4fe5c70,13,11),(0x4fe5ef8,23,20),(0x4fe6682,17,14),
    (0x4fe670e,18,15),(0x4fe68b8,16,13),(0x4fe52d8,14,12),(0x4fe610e,25,22),(0x4fe6084,24,21),(0x4fe5f78,7,5),(0x4fe6008,10,8),(0x4fe4fec,4,2),(0x4fe508c,5,3))]
c = open(cache, "rb"); hd = c.read(0x40); assert hd[:4] == b"dyld"; mo, mc, io, ic = struct.unpack_from("<4I", hd, 16)
c.seek(mo); a, s, fo = struct.unpack("<QQQ", c.read(24)); assert (a, fo) == (B, 0)
c.seek(io); im = []
for i in range(ic):
    addr, _, _, po, _ = struct.unpack("<QQQII", c.read(32)); im.append((addr, po))
files, bad = {}, 0
for o, old, new in P:
    base, po = max((x for x in im if x[0] <= B + o), key=lambda x: x[0]); c.seek(po); name = c.read(256).split(b"\0")[0].decode(); f = os.path.realpath(tree + name)
    d = files.setdefault(f, bytearray(open(f, "rb").read())); k = B + o - base
    c.seek(o - 8); ctx = c.read(8); got = bytes(d[k:k+len(old)])
    ok = got == old and bytes(d[k-4:k]) == ctx[4:]   # the word before that may be a pc-relative constant
    print(f"  {'ok ' if ok else 'BAD'} {name.split('/')[-1]}+{k:#x} {got.hex()} -> {new.hex()}" + ("" if ok else f" (want {old.hex()}, context {bytes(d[k-8:k]).hex()} vs {ctx.hex()})")); bad += not ok
    if ok: d[k:k+len(old)] = new
# libsystem_c workqueue QoS translation (iOS 10 <-> iOS 6): Skeuse's two caves, moved to free header padding of the disk file.
def bw(pc, t):
    i = t - pc - 4; S = i >> 31 & 1; j1, j2 = 1 ^ (i >> 23 & 1) ^ S, 1 ^ (i >> 22 & 1) ^ S
    return struct.pack("<HH", 0xf000 | S << 10 | i >> 12 & 0x3ff, 0x9000 | j1 << 13 | j2 << 11 | i >> 1 & 0x7ff)
f = os.path.realpath(tree + "/usr/lib/system/libsystem_c.dylib"); d = files.setdefault(f, bytearray(open(f, "rb").read())); end = 28 + struct.unpack_from("<I", d, 20)[0]
for hook, orig, body, n, new_at, exits in ((0x66a0, "1ffa80fb", 0x92a8620, 54, 0xc00, ((50, 0x66a4),)), (0x63b2, "80b211f0010f", 0x92a86a0, 46, 0xc80, ((36, 0x63c4), (42, 0x63d8)))):
    c.seek(body); x = bytearray(c.read(n)); src = body - 0x92a8000
    o = h(orig); assert bytes(d[hook:hook+len(o)]) == o and not any(d[new_at-32:new_at+n+16]) and end + 32 < new_at, "libsystem_c layout"
    for q, t in exits: assert x[q:q+4] == bw(src + q, t), "cave exit differs"; x[q:q+4] = bw(new_at + q, t)
    d[new_at:new_at+n] = x; d[hook:hook+len(o)] = (bw(hook, new_at) + b"\x00\xbf" * 3)[:len(o)]; print(f"  ok  libsystem_c+{hook:#x} -> cave {new_at:#x}")
if bad: sys.exit(f"{bad} sites do not match")
for f, d in files.items():
    r = os.path.relpath(f, os.path.realpath(tree)); os.makedirs(os.path.dirname(f"{out}/{r}"), exist_ok=True); open(f"{out}/{r}", "wb").write(d); print(r)
