#!/usr/bin/env python3
"""Hardware video decoding for the 5s: iOS 10.2.1's own 32-bit H.264 and MPEG-4 decoder plug-ins, taken out of its dyld cache with the same steps as
the GPU driver (build_gpu.py), a small library for the calls iOS 6 lacks, and front doors at the names iOS 6 loads.
usage: build_video.py IOS10_ROOT STAGE OUT_TREE   (STAGE: where Skeuse's software H264H2.videodecoder is)"""
import os, shutil, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); STAGE, FINAL = map(os.path.abspath, sys.argv[2:4]); sys.argv = [sys.argv[0], sys.argv[1], FINAL]
__file__ = HERE + "/build_gpu.py"; exec(open(__file__).read().split("\nX.main()")[0])   # its helpers and paths, not its build
VD = "/System/Library/VideoDecoders/"; LIB = b"/usr/lib/libA5sVideo.dylib"; N = ("H264H6", "MP4VH6")
L.COMPAT_PATH = R.COMPAT_PATH = LIB
L.COMPAT_SYMS.clear(); L.COMPAT_SYMS.update((b"_FigSignalErrorAt2", b"_os_release", b"_voucher_adopt", b"_voucher_copy", b"_kVTDecompressionPropertyKey_EnableIOFenceDecode",
    b"_kCMSampleAttachmentKey_BytesOfClearDataCount", b"_kCMSampleAttachmentKey_CryptorInitializationVector", b"_FigH264Bridge_CreateHLSfMP4ParsingInfoFromAVCCData",
    b"_FigH264Bridge_HLSfMP4ParsingInfoDestroy", b"_FigH264Bridge_LocateSliceHeaderForHLSfMP4EncryptableNAL"))
X.GLES10_TARGETS = R.TARGETS = [(VD + n + ".videodecoder", tmp + VD + n + ".videodecoder") for n in N]; sys.argv = sys.argv[:1]
os.makedirs(tmp + VD); os.makedirs(tmp + "/usr/lib"); X.main()
for _, p in X.GLES10_TARGETS: L.patch_binary(p)
R.main()
for _, p in X.GLES10_TARGETS:
    a = text_refs(p); K.compact_dylib(p); b = text_refs(p); assert a and a == b, f"{p}: {len(set(a.items()) ^ set(b.items()))} data references not moved"; strings_last(p)
    subprocess.run([BIN + "/ldid", "-S", p], check=True); print(f"  {os.path.basename(p)}: all {len(a)} data references follow the move")
# The iOS 9.3 SDK ships IOKit only as a .tbd, without headers: declare the three calls a5s_vdec.c makes.
IOINC = os.path.join(tmp, "ioinc"); os.makedirs(os.path.join(IOINC, "IOKit"), exist_ok=True)
open(os.path.join(IOINC, "IOKit/IOKitLib.h"), "w").write(
    "typedef unsigned int io_service_t, io_object_t, mach_port_t, kern_return_t;\n"
    "typedef const struct __CFDictionary *CFDictionaryRef;\n"
    "typedef struct __CFDictionary *CFMutableDictionaryRef;\n"
    "extern CFMutableDictionaryRef IOServiceMatching(const char *);\n"
    "extern io_service_t IOServiceGetMatchingService(mach_port_t, CFDictionaryRef);\n"
    "extern kern_return_t IOObjectRelease(io_object_t);\n")
def lib(src, out, name, *a, libs=()):
    c = [BIN + "/clang", "-target", "armv7s-apple-ios6.0", "-isysroot", SDK, "-O2", "-fno-stack-protector", "-fvisibility=hidden", "-Wall", "-Wno-incompatible-sysroot", "-I", IOINC, *a]
    subprocess.run([*c, "-c", f"{HERE}/{src}", "-o", "o.o"], check=True)
    subprocess.run([BIN + "/ld", "-arch", "armv7s", "-dylib", "-ios_version_min", "6.0", "-compatibility_version", "1.0", "-current_version", "1.0", "-install_name", name, "-o", out, "o.o", "-syslibroot", SDK, "-lSystem", *libs], check=True)
    subprocess.run([BIN + "/ldid", "-S", out], check=True)
lib("a5s_video.c", tmp + LIB.decode(), LIB.decode(), libs=("-framework", "CoreFoundation"))
for new, old, sw in (("H264H6", "H264H2", "H264SW"), ("MP4VH6", "MP4VH2", "MP4VSW")):
    q = VD + old + ".videodecoder"; lib("a5s_vdec.c", tmp + q, q, f"-DNEW={new}", f"-DNEWREG={new}Register", f"-DOLD={sw}", f"-DREG={old}Register", libs=("-framework", "IOKit", "-framework", "CoreFoundation"))
    assert b"libA5sVideo" not in open(STAGE + q, "rb").read() and b"H264H6Register" not in open(STAGE + q, "rb").read() and b"MP4VH6Register" not in open(STAGE + q, "rb").read(), "STAGE already has the front doors: build from a fresh one"
    shutil.copy(STAGE + q, tmp + VD + sw + ".videodecoder")
for t in ("System", "usr"): shutil.copytree(tmp + "/" + t, FINAL + "/" + t, dirs_exist_ok=True)
print("built into", FINAL)
