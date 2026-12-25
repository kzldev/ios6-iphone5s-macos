"""ipa_check.py DIR (an unpacked IPA): can this phone run it? Prints the binaries without a code signature; exit 1 with the reason if it cannot."""
import glob, os, plistlib, struct, sys
def die(t): sys.exit("cannot install: " + t)
apps = glob.glob(glob.escape(sys.argv[1]) + "/Payload/*.app")
if len(apps) != 1: die("no Payload/*.app inside, not an IPA")
app = os.path.realpath(apps[0]); info = plistlib.load(open(app + "/Info.plist", "rb")); name = info.get("CFBundleExecutable", ""); exe = os.path.realpath(os.path.join(app, name))
if not name or os.path.dirname(exe) != app or not os.path.isfile(exe): die("its executable is missing")
if tuple(int(x) for x in str(info.get("MinimumOSVersion", "0")).split(".")[:2]) > (6, 1): die(f"it wants iOS {info['MinimumOSVersion']}, this is 6.1.4")
def slices(b):
    if b[:4] == b"\xca\xfe\xba\xbe":
        for i in range(min(struct.unpack_from(">I", b, 4)[0], 16)): o, n = struct.unpack_from(">II", b, 16 + 20 * i); yield b[o:o+n]
    else: yield b
def look(b):
    q, sig, enc = 28, False, False
    for _ in range(struct.unpack_from("<I", b, 16)[0]):
        c, n = struct.unpack_from("<II", b, q)
        if c == 0x1d: sig = True
        if c == 0x21: enc = struct.unpack_from("<I", b, q + 16)[0] != 0
        if n < 8: break
        q += n
    return sig, enc
arm = [s for s in slices(open(exe, "rb").read()) if s[:4] == b"\xce\xfa\xed\xfe"]
if not arm: die("64-bit only, iOS 6 needs a 32-bit (armv7) app")
if any(look(s)[1] for s in arm): die("still encrypted by the App Store, a decrypted copy is needed")
for r, _, fs in os.walk(app):
    for n in fs:
        p = os.path.join(r, n)
        if os.path.islink(p) or not (p == exe or n.endswith(".dylib")): continue
        if any(s[:4] == b"\xce\xfa\xed\xfe" and not look(s)[0] for s in slices(open(p, "rb").read())): print(p)
