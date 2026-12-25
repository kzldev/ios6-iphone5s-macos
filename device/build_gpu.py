"""Builds the 5s's hardware OpenGL ES for iOS 6: Apple's native A7 driver out of iOS 10.2.1's 32-bit dyld cache, turned into
stand-alone libraries with Skeuse's tools, plus our shim and shader service.  usage: build_gpu.py IOS10_ROOT OUT_TREE"""
import glob, os, re, shutil, struct, subprocess, sys, tempfile
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SK = P + "/third_party/Skeuse/tools"; sys.path.insert(0, SK)
IOS10, OUT = map(os.path.abspath, sys.argv[1:3]); CACHE = IOS10 + "/System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s"
TH = os.environ.get("THEOS", os.path.expanduser("~/theos")); BIN = TH + ("/toolchain/darwin/arm64/bin" if os.path.isdir(TH + "/toolchain/darwin/arm64/bin") else "/toolchain/linux/iphone/bin"); SDK = min(glob.glob(TH + "/sdks/iPhoneOS*.sdk"), key=lambda p: tuple(int(x) for x in re.findall(r"\d+", os.path.basename(p))[:2]))
tmp = tempfile.mkdtemp(); import atexit; atexit.register(shutil.rmtree, tmp, True); os.chdir(tmp); open("codesign", "w").write("#!/bin/sh\nexit 0\n"); os.chmod("codesign", 0o755); os.environ["PATH"] = tmp + ":" + os.environ["PATH"]
import link_se_gpu_compat as L, extract_gles10 as X, rebuild_gpu_dyld_info as R, compact_gpu_dylib as K
SHIM = b"/usr/lib/libA5sGPU.dylib"; ACC = b"/System/Library/PrivateFrameworks/AGXCompilerConnection.framework/AGXCompilerConnection"
MER = b"/System/Library/PrivateFrameworks/GPUSupport.framework/libGPUSupportMercury.dylib"; MER1 = MER.replace(b"Mercury", b"Mercur1")   # iOS 6 has its own Mercury
L.COMPAT_PATH = R.COMPAT_PATH = SHIM; L.COMPAT_SYMS.add(b"__os_trace_with_buffer")
R.PATH_REWRITES += [(MER, MER1), (ACC, SHIM.ljust(len(ACC), b"\0"))]
T = [("/System/Library/Extensions/AGXGLDriver.bundle/AGXGLDriver",) * 2, (MER.decode(), MER1.decode())]
X.DSC10 = R.DSC10 = CACHE; X.GLES10_TARGETS = R.TARGETS = [(a, tmp + b) for a, b in T]; sys.argv = sys.argv[:1]

def text_refs(path):
    """every pc-relative reference from code into a data segment: {address of the add: target}"""
    b = open(path, "rb").read(); n = struct.unpack_from("<I", b, 16)[0]; o = 28; data = []; text = None
    for _ in range(n):
        c, s = struct.unpack_from("<2I", b, o)
        if c == 1:
            nm = b[o+8:o+24].rstrip(b"\0"); vm, vs = struct.unpack_from("<2I", b, o + 24)
            if nm.startswith(b"__DATA"): data.append((vm, vm + vs))
            for i in range(struct.unpack_from("<I", b, o + 48)[0]):
                q = o + 56 + 68 * i
                if b[q:q+16].rstrip(b"\0") == b"__text": text = struct.unpack_from("<3I", b, q + 32)
        o += s
    va, sz, fo = text; p = 0; lo = {}; hi = {}; out = {}
    while p + 2 <= sz:
        a = struct.unpack_from("<H", b, fo + p)[0]
        if K.is_thumb32(a):
            c = struct.unpack_from("<H", b, fo + p + 2)[0]
            if K.is_movw(a, c): r, v = K.decode_movw_movt(a, c); lo[r] = v; hi.pop(r, None)
            elif K.is_movt(a, c): r, v = K.decode_movw_movt(a, c); hi[r] = v
            elif a == 0xf8df:   # ldr.w r, [pc, #n]
                r = c >> 12; q = fo + ((va + p + 4) & ~3) - va + (c & 0xfff)
                if q + 4 <= len(b): w = struct.unpack_from("<I", b, q)[0]; lo[r], hi[r] = w & 0xffff, w >> 16
            p += 4; continue
        v = None
        if a & 0xff78 == 0x4478:
            r = (a >> 4) & 8 | a & 7
            if r in lo: v = hi.get(r, 0) << 16 | lo[r]
        elif a & 0xf800 == 0x4800:   # ldr r, [pc, #n]: literal pool
            r = (a >> 8) & 7; q = fo + ((va + p + 4) & ~3) - va + (a & 255) * 4; w = struct.unpack_from("<I", b, q)[0]; lo[r], hi[r] = w & 0xffff, w >> 16
        if v is not None:
            t = (va + p + 4 + v) & 0xffffffff
            for i, (s, e) in enumerate(data):
                if s <= t < e: out[va + p] = (i, t - s)
        p += 2
    return out

def strings_last(path):
    """ldid cuts the file after the string table, so nothing may follow it"""
    b = bytearray(open(path, "rb").read()); n = struct.unpack_from("<I", b, 16)[0]; o = 28
    for _ in range(n):
        c, s = struct.unpack_from("<2I", b, o)
        if c == 2: so, sz = struct.unpack_from("<2I", b, o + 16); b += b"\0" * (-len(b) % 4); struct.pack_into("<I", b, o + 16, len(b)); b += b[so:so+sz]
        if c == 1 and b[o+8:o+18] == b"__LINKEDIT": le = o
        o += s
    fo = struct.unpack_from("<I", b, le + 32)[0]; z = len(b) - fo; struct.pack_into("<I", b, le + 28, (z + 0xfff) & ~0xfff); struct.pack_into("<I", b, le + 36, z); open(path, "wb").write(b)

X.main()
for _, p in X.GLES10_TARGETS: L.patch_binary(p)
R.main()
# our kernel keeps the page shared with 32-bit programs where iOS 6 looks for it, 0xffff1000, not iOS 10's 0xffff4000
p = X.GLES10_TARGETS[1][1]; b = open(p, "rb").read(); old, new = (struct.pack("<4H", *K.encode_movw_movt(False, 1, v), *K.encode_movw_movt(True, 1, 0xffff)) for v in (0x4020, 0x1020))
assert b.count(old) == 1; open(p, "wb").write(b.replace(old, new))
for _, p in X.GLES10_TARGETS:
    a = text_refs(p); K.compact_dylib(p); b = text_refs(p); assert a and a == b, f"{p}: {len(set(a.items()) ^ set(b.items()))} data references not moved"; strings_last(p)
    subprocess.run([BIN + "/ldid", "-S", p], check=True); print(f"  {os.path.basename(p)}: all {len(a)} data references follow the move")
D = P + "/device"; U = tmp + "/usr/"; os.makedirs(U + "lib"); os.makedirs(U + "libexec")
def run(*a): subprocess.run(a, check=True)
run(BIN + "/clang", "-target", "armv7s-apple-ios6.0", "-isysroot", SDK, "-O2", "-fblocks", "-fno-stack-protector", "-Wall", "-Wno-incompatible-sysroot", "-c", D + "/a5s_gpu.c", "-o", "s.o")
C = P + "/work/rootfs/stage/usr/lib/libSkeuSECompat.dylib"
run(BIN + "/ld", "-arch", "armv7s", "-dylib", "-ios_version_min", "6.0", "-compatibility_version", "1.0", "-current_version", "1.0", "-install_name", SHIM.decode(), "-o", U + "lib/libA5sGPU.dylib", "s.o", "-syslibroot", SDK, "-lSystem", "-reexport_library", C)
run(BIN + "/clang", "-target", "arm64-apple-ios10.0", "-isysroot", SDK, "-O2", "-Wall", "-Wno-incompatible-sysroot", "-c", D + "/a5s_glcd.c", "-o", "d.o")
run(BIN + "/ld", "-arch", "arm64", "-ios_version_min", "10.0", "-bind_at_load", "-e", "_main", "-syslibroot", SDK, "-o", U + "libexec/a5s_glcd", "d.o", "-lSystem")
b = bytearray(open(U + "libexec/a5s_glcd", "rb").read()); i = b.index(b"/usr/lib/dyld\0"); assert b[i+13:i+16] == b"\0" * 3; b[i:i+16] = b"/usr/lib/dyld64\0"; open(U + "libexec/a5s_glcd", "wb").write(b)
run(BIN + "/ldid", "-S", U + "lib/libA5sGPU.dylib"); run(BIN + "/ldid", "-S", U + "libexec/a5s_glcd"); os.chmod(U + "libexec/a5s_glcd", 0o755)
for f in ("Info.plist",): shutil.copy(IOS10 + "/System/Library/Extensions/AGXGLDriver.bundle/" + f, tmp + "/System/Library/Extensions/AGXGLDriver.bundle/")
for t in ("System", "usr"): shutil.copytree(tmp + "/" + t, OUT + "/" + t, dirs_exist_ok=True)
print("built into", OUT)
