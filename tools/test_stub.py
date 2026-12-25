#!/usr/bin/env python3
"""Run the dyld stub in Unicorn with faked Darwin syscalls: init path, child path, crash handler."""
import struct, sys
from unicorn import *; from unicorn.arm_const import *
D = open("work/ramdisk/dyld.stub", "rb").read(); BASE = 0x2fe00000 + 0x35000
R = [UC_ARM_REG_R0 + i for i in range(13)] + [UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC]
def run(name, pid, argv, env, child=False, crash=False):
    u = Uc(UC_ARCH_ARM, UC_MODE_ARM); u.mem_map(BASE, 0x60000); u.mem_write(BASE, D[:0x22000]); u.mem_map(0x27000000, 0x100000)
    out, log, st = bytearray(), [], {"sa": {}}
    cs = lambda a: bytes(u.mem_read(a, 256)).split(b"\0")[0].decode() if a else None
    sp = 0x270f0000; q = 0x270f1000; ptr = []
    def put(x):
        nonlocal q; u.mem_write(q, x.encode() + b"\0"); a = q; q += len(x) + 1; return a
    A = [put(x) for x in argv]; E = [put(x) for x in env]
    w = [0x4000, len(A), *A, 0, *E, 0, 0]; u.mem_write(sp, struct.pack(f"<{len(w)}I", *w))
    def vec(p):
        r = []
        while (x := struct.unpack("<I", u.mem_read(p, 4))[0]): r.append(cs(x)); p += 4
        return r
    def intr(uc, no, _):
        n = uc.reg_read(UC_ARM_REG_R12); a = [uc.reg_read(r) for r in R[:5]]; ret = 0; carry = 0
        if n == 4: out.extend(uc.mem_read(a[1], a[2])); ret = a[2]
        elif n == 20: ret = pid
        elif n == 5: log.append(("open", cs(a[0]), a[1]))
        elif n == 46: st["sa"][a[0]] = struct.unpack("<4I", uc.mem_read(a[1], 16))
        elif n == 2: ret = 77; uc.reg_write(UC_ARM_REG_R1, int(child))
        elif n == 7: log.append(("wait4", a[0])); uc.mem_write(a[1], struct.pack("<I", 5))
        elif n == 59: log.append(("execve", cs(a[0]), vec(a[1]), vec(a[2]))); uc.emu_stop(); return
        elif n == 93: log.append(("sleep", struct.unpack("<I", uc.mem_read(a[4], 4))[0])); (crash and uc.emu_stop())
        elif n == 1: log.append(("exit", a[0])); uc.emu_stop(); return
        else: log.append(("??", n))
        uc.reg_write(UC_ARM_REG_R0, ret); c = uc.reg_read(UC_ARM_REG_CPSR); uc.reg_write(UC_ARM_REG_CPSR, c & ~(1 << 29) | carry << 29)
    u.hook_add(UC_HOOK_INTR, intr)
    u.reg_write(UC_ARM_REG_SP, sp); u.reg_write(UC_ARM_REG_R8, 0xdead)
    try: u.emu_start(BASE + 0x1028, BASE + 0x102c, count=200000)
    except UcError as e: print("ERR", e, hex(u.reg_read(UC_ARM_REG_PC)))
    print(f"=== {name}: pc {u.reg_read(UC_ARM_REG_PC)-BASE:#x} r8==sp {u.reg_read(UC_ARM_REG_R8)==sp==u.reg_read(UC_ARM_REG_SP)} handlers {sorted(st['sa'])}")
    if crash:
        lib = put("/usr/lib/libtest.dylib"); info = 0x270f3000; u.mem_write(info, struct.pack("<3I", 0x27000000, lib, 0)); u.mem_write(BASE + 0x21bf0, struct.pack("<3I", 1, 1, info))
        fr = 0x270f4000; u.mem_write(fr, struct.pack("<4I", fr + 8, BASE + 0x1eb1, 0, 0x27001235))
        mc = 0x270f5000; u.mem_write(mc, struct.pack("<20I", 0, 0x1234, 0xbad0, *range(7), fr, *range(8, 13), sp, BASE + 0x1eb0, 0x27001234, 0x60000030))
        uc_ = 0x270f6000; u.mem_write(uc_, struct.pack("<8I", *[0] * 7, mc)); si = 0x270f7000; u.mem_write(si, struct.pack("<4I", 5, 0, 1, 0))
        s2 = 0x270e0000; u.mem_write(s2, struct.pack("<I", uc_)); sa = st["sa"][5]
        for r, v in zip(R[:4], (sa[0], 1, 5, si)): u.reg_write(r, v)
        u.reg_write(UC_ARM_REG_SP, s2); out.clear()
        try: u.emu_start(sa[1], 0, count=200000)
        except UcError as e: print("ERR", e, hex(u.reg_read(UC_ARM_REG_PC)))
    print(out.decode(errors="replace")); print(*log, sep="\n")
run("init", 1, ["/sbin/launchd"], [])
run("child after fork", 1, ["/sbin/launchd"], [], child=True)
run("normal process", 9, ["/bin/ls"], ["A=1"], crash=True)
run("pid 1 real launchd crash", 1, ["/sbin/launchd"], ["T=1"], crash=True)
