#!/usr/bin/env python3
"""hfs_flags.py IMAGE: list files of a raw HFS+ image as path -> (compressed flag, data size, resource size, has decmpfs xattr)."""
import struct, sys
def tree(d, ext, bs):
    b = b"".join(d[s*bs:(s+c)*bs] for s, c in ext if c); ns = struct.unpack_from(">H", b, 32)[0]; n = struct.unpack_from(">I", b, 24)[0]
    while n:
        o = n*ns; nx, _, k, _, cnt = struct.unpack_from(">IIbBH", b, o)
        for i in range(cnt):
            r = o + struct.unpack_from(">H", b, o+ns-2*(i+1))[0]; kl = struct.unpack_from(">H", b, r)[0]; e = r+2+kl; e += e & 1
            yield b[r+2:r+2+kl], b[e:o+ns]
        n = nx
def files(path):
    d = open(path, "rb").read(); vh = 1024; bs = struct.unpack_from(">I", d, vh+40)[0]
    fk = lambda o: [struct.unpack_from(">II", d, vh+o+16+8*i) for i in range(8)]
    x = {}
    for k, v in tree(d, fk(352), bs):
        cid, _, l = struct.unpack_from(">IIH", k, 2); x.setdefault(cid, []).append(k[12:12+2*l].decode("utf-16-be"))
    par, out = {}, []
    for k, v in tree(d, fk(272), bs):
        p, l = struct.unpack_from(">IH", k, 0); nm = k[6:6+2*l].decode("utf-16-be"); t = struct.unpack_from(">H", v)[0]
        if t == 1: par[struct.unpack_from(">I", v, 8)[0]] = (p, nm)
        if t == 2: out.append((p, nm, struct.unpack_from(">I", v, 8)[0], v[41], struct.unpack_from(">Q", v, 88)[0], struct.unpack_from(">Q", v, 168)[0]))
    def full(p, nm):
        while p in par and p != 1 and p != 2: p, a = par[p]; nm = a + "/" + nm
        return nm
    return {full(p, nm): (bool(fl & 0x20), ds, rs, "com.apple.decmpfs" in x.get(c, [])) for p, nm, c, fl, ds, rs in out}
if __name__ == "__main__":
    bad = 0
    for p, (c, ds, rs, a) in sorted(files(sys.argv[1]).items()):
        w = c != a or (c and ds) or (rs and not c); bad += bool(w)
        if w or p in sys.argv[2:]: print("BAD" if w else "ok ", p, "compressed" if c else "plain", ds, rs, a)
    print("inconsistent files:", bad); sys.exit(bool(bad))
