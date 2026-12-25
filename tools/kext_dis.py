#!/usr/bin/env python3
"""kext_dis.py RAW VA LEN: disassemble kernel or kext code (segment-aware) and annotate the strings it loads."""
import capstone, struct, sys
d = open(sys.argv[1], "rb").read(); v, n = (int(x, 0) for x in sys.argv[2:4]); o, S = 32, []
for _ in range(struct.unpack_from("<I", d, 16)[0]):
    c, s = struct.unpack_from("<II", d, o)
    if c == 0x19: S.append(struct.unpack_from("<4Q", d, o + 24))
    o += s
fo = lambda a: next((f + a - b for b, _, f, z in S if b <= a < b + z), None)
def text(a):
    p = fo(a); s = d[p:p + 130].split(b"\0")[0] if p is not None else b""
    return s.decode() if len(s) > 3 and all(31 < c < 127 or c in (9, 10) for c in s) else ""
R = {}
for i in capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM).disasm(d[fo(v):fo(v) + n], v):
    t = i.op_str.split(", "); note = ""
    if i.mnemonic == "adrp": R[t[0]] = int(t[1][1:], 16)
    elif i.mnemonic == "add" and len(t) == 3 and t[1] in R and t[2][0] == "#": note = text(R[t[1]] + int(t[2][1:], 16))
    print(hex(i.address)[-9:], i.mnemonic, i.op_str, (" ; " + repr(note)) if note else "")
