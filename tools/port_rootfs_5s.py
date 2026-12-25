#!/usr/bin/env python3
"""iPhone 5s (N51AP/N53AP, A7) hardware step for a staged Skeuse iOS 6.1.4 tree.

port_rootfs_5s.py --stage DIR --ios10 DIR --owners owners.json
--ios10 is the 5s's own iOS 10.2.1 system. Conservative first-boot setup: software rendering, no A9-only daemons."""
import argparse, json, os, plistlib, shutil, stat, sys
ap = argparse.ArgumentParser(); [ap.add_argument(x, required=True) for x in ("--stage", "--ios10", "--owners")]; a = ap.parse_args()
own = json.load(open(a.owners)); S = lambda r: os.path.join(a.stage, r); T = lambda r: os.path.join(a.ios10, r); warn = []
SB, MT, TUN = "System/Library/CoreServices/SpringBoard.app", "System/Library/Frameworks/MediaToolbox.framework", "Library/Audio/Tunings"
LD, OFF = "System/Library/LaunchDaemons", "System/Library/LaunchDaemons.a5s-off"
def put(rel, data, mode=0o644):
    os.makedirs(os.path.dirname(S(rel)), exist_ok=True)
    if os.path.lexists(S(rel)): os.remove(S(rel))
    open(S(rel), "wb").write(data); os.chmod(S(rel), mode); own[rel] = [0, 0, mode, stat.S_IFREG]
def link(rel, to):
    if os.path.lexists(S(rel)): os.remove(S(rel))
    os.symlink(to, S(rel)); own[rel] = [0, 0, 0o755, stat.S_IFLNK]
caps = open(S(f"{SB}/N69AP.plist"), "rb").read(); plistlib.loads(caps)
for n in ("N51AP", "N51DEV", "N53AP", "N53DEV", "iPhone6,1", "iPhone6,2"): put(f"{SB}/{n}.plist", caps)
for n in ("N51", "N53"):
    for d in (MT, TUN): link(f"{d}/{n}", "N69")
print("capabilities, MediaToolbox, audio tunings: N51/N53 <- N69")
fw = "usr/share/firmware/multitouch"; got = []
for n in sorted(os.listdir(T(fw))) if os.path.isdir(T(fw)) else []:
    if n.upper().startswith(("N51", "N53")):
        d = open(T(f"{fw}/{n}"), "rb").read()
        try:
            p = plistlib.loads(d)
            ctl = [v for v in p.values() if isinstance(v, dict)]
            for v in ctl: v["DisablePowerForUILock"] = True
            ctl or warn.append(f"{n}: no touch controller entries"); d = plistlib.dumps(p)
        except Exception: warn.append(f"{n}: not a plist, copied as is")
        put(f"{fw}/{n}", d); got.append(n)
print("multitouch:", got); got or warn.append("no N51/N53 multitouch file in the 5s system")
w = "usr/share/firmware/wifi"; n = 0
for r, ds, fs in os.walk(T(w)):
    for f in fs:
        rel = os.path.relpath(os.path.join(r, f), a.ios10); p = os.path.join(r, f)
        if os.path.islink(p): os.makedirs(os.path.dirname(S(rel)), exist_ok=True); link(rel, os.readlink(p))
        elif not os.path.lexists(S(rel)): put(rel, open(p, "rb").read()); n += 1
print("wifi firmware files added:", n, sorted(os.listdir(T(w))) if os.path.isdir(T(w)) else "NONE")
DSC = "System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s"
with open(S(DSC), "r+b") as f:
    for off, what in ((0x165CC5E, "CoreLocation"), (0x17770E1, "CoreMotion")):
        f.seek(off); cur = f.read(4)
        if cur == b"N69\0": f.seek(off); f.write(b"N51\0"); print("board id patched:", what)
        else: warn.append(f"{what}: unexpected bytes {cur!r}, skipped")
warn.append("locationd / VirtualAudio keep the N69 id (they need re-signing); affects location and audio routing only")
# Wi-Fi: the 5s chip uses the Legacy driver, whose protocol only Apple's own iOS 10 loader speaks. 64-bit programs need dyld64.
import struct, subprocess, hashlib
b = bytearray(open(T("usr/libexec/wifiFirmwareLoaderLegacy"), "rb").read()); q = 32
for _ in range(struct.unpack_from("<I", b, 16)[0]):
    c, n = struct.unpack_from("<II", b, q)
    if c == 0xe: b[q+12:q+28] = b"/usr/lib/dyld64\0"
    q += n
# The loader locks itself into iOS 10's sandbox, which here can refuse to open the firmware (Wi-Fi was then missing after some boots): both sandbox_init calls -> "mov w0, #0".
sb = [i for i in range(0x4000, 0x6500, 4) if (w := struct.unpack_from("<I", b, i)[0]) >> 26 == 0x25 and i + (((w & 0x3ffffff) ^ 0x2000000) - 0x2000000) * 4 == 0x6950]
assert sb == [0x5858, 0x58b8], "not the 10.2.1 wifiFirmwareLoaderLegacy"
for i in sb: struct.pack_into("<I", b, i, 0x52800000)
TH = os.environ.get("THEOS", os.path.expanduser("~/theos")); LDID = os.path.join(TH, "toolchain/darwin/arm64/bin/ldid" if os.path.isdir(os.path.join(TH, "toolchain/darwin/arm64/bin")) else "toolchain/linux/iphone/bin/ldid"); WL = "usr/libexec/wifiFirmwareLoaderLegacy"
put(WL, b, 0o755); ent = subprocess.run([LDID, "-e", T(WL)], capture_output=True, check=True).stdout
open("work/device/wifi.ent", "wb").write(ent); subprocess.run([LDID, "-Swork/device/wifi.ent", S(WL)], check=True)
p = f"{LD}/com.apple.wifiFirmwareLoader.plist"; d = plistlib.load(open(S(p), "rb")); d.update(ProgramArguments=["/" + WL], ThrottleInterval=10); put(p, plistlib.dumps(d))
# Bluetooth: BCM43342A1 "Chardonnay" firmware out of iOS 10's BlueTool; script names are the device tree's product-id (N51AP).
bt = open(T("usr/sbin/BlueTool"), "rb").read(); BD, ID = "private/etc/bluetool", "dcd1fcb1ee141995ffe4c593b7fdce9a30b5ab01"
HCD = (("2393_Chardonnay_OS_MUR", 0xf082a, 68645, "55afbd4d5e42525b"), ("2394_Chardonnay_OS_TDK", 0x101450, 68642, "3124cbd3d66d4918"), ("2395_Chardonnay_OS_USI", 0x112073, 68642, "093f3ad67b1c2dc7"))
for n, o, l, h in HCD:
    x = bt[o:o+l]; assert hashlib.sha256(x).hexdigest().startswith(h), "not the 10.2.1 BlueTool"; put(f"{BD}/BCM43342A1_14.3.1090.{n}_20161108.hcd", x)
sl = "bcm -s 0x01,0x00,0x00,0x01,0x01,0x00,0x01,0x00,0x00,0x00,0x00,0x01"
put(f"{BD}/{ID}.boot.script", f"device -D\nwake on\npower off\nmsleep 100\npower on\nmsleep 100\nhci reset\nbcm -B\nmsleep 200\nbcm -w /etc/bluetool/BCM43342A1_14.3.1090.{HCD[0][0]}_20161108.hcd\nmsleep 200\ndevice -s 115200\nmsleep 200\nbcm -B\nmsleep 200\nhci reset\nbcm -A\nbcm -N\n{sl}\nmsleep 200\nquit\n".encode())
put(f"{BD}/{ID}.init.script", b"quit\n"); put(f"{BD}/{ID}.deepsleep.script", f"device -D -S\nwake on\nhci reset\n{sl}\nwake off\nquit\n".encode())
put("usr/lib/libA5sTouch.dylib", open("work/device/libA5sTouch.dylib", "rb").read(), 0o755); print("Wi-Fi loader, Bluetooth firmware, touch power fix")
# GPU: Apple's native A7 OpenGL driver and the 64-bit shader service (device/build_gpu.py). device/gpu-screen.sh off = software drawing.
for t in ("gpu", "camera", "video"):   # video: the A7's own H.264/MPEG-4 decoder (device/build_video.py)
    if t == "camera":   # the SE's sensor files and ISP firmware: this chip does not start with them
        d = "System/Library/MediaCapture/H6ISP"; shutil.rmtree(S(d)); [own.pop(k) for k in list(own) if k.startswith(d + "/")]
    for r, _, fs in os.walk(f"work/device/{t}"):
        for n in fs: f = os.path.join(r, n); put(os.path.relpath(f, f"work/device/{t}"), open(f, "rb").read(), 0o644 if n.endswith((".plist", ".bin")) else 0o755)
print("camera: 5s ISP firmware, sensor files and plugin")
put(f"{LD}/com.a5s.glcd.plist", open("device/com.a5s.glcd.plist", "rb").read())
p = f"{LD}/com.apple.backboardd.plist"; d = plistlib.load(open(S(p), "rb")); d["EnvironmentVariables"].update(CA_NO_ACCEL="0", CA_ENABLE_OGL="1"); put(p, plistlib.dumps(d)); print("backboardd: draws with the GPU")
# Installing IPAs over USB: installd accepts your own apps, lockbot can start more than one USB service (device/a5s_install.c, a5s_lockbot.c).
for job, lib in (("com.apple.mobile.installd", "libA5sInstall"), ("com.apple.mobile.lockbot", "libA5sLockbot")):
    put(f"usr/lib/{lib}.dylib", open(f"work/device/{lib}.dylib", "rb").read(), 0o755); p = f"{LD}/{job}.plist"; d = plistlib.load(open(S(p), "rb"))
    d.setdefault("EnvironmentVariables", {})["DYLD_INSERT_LIBRARIES"] = f"/usr/lib/libSkeuSECompat.dylib:/usr/lib/{lib}.dylib"; put(p, plistlib.dumps(d))
print("IPA install over USB")
# Cellular: iOS 10's CommCenter runs the modem; iOS 6 programs get the entitlement it asks for and three small tweaks (device/build_cellular.sh).
C = "work/device/cellular"; MS = "Library/MobileSubstrate/DynamicLibraries"
for r, _, fs in os.walk(f"{C}/clients"):
    for n in fs: f = os.path.join(r, n); q = os.path.relpath(f, f"{C}/clients"); put(q, open(f, "rb").read(), os.stat(S(q)).st_mode & 0o7777)
for n in os.listdir(C):
    if n.startswith("SkeuseCT"): put(f"{MS}/{n}", open(f"{C}/{n}", "rb").read(), 0o755)
put("usr/libexec/skeuse_data", open(f"{C}/skeuse_data", "rb").read(), 0o755)
d = plistlib.load(open("third_party/Skeuse/deploy/commcenter10/System/Library/LaunchDaemons/com.skeuse.commcenter10.plist", "rb")); d.update(Label="com.apple.CommCenter", RunAtLoad=True, KeepAlive=True)
d.setdefault("EnvironmentVariables", {})["SKEUSE_SHIM_LOG"] = "/dev/null"; put("usr/libexec/skeuse_cc_service.plist", plistlib.dumps(d))
# Started only once the home screen is up (Skeuse's waiter): as a normal boot job it could leave the phone hanging at start.
if os.path.lexists(S(f"{LD}/com.apple.CommCenter.plist")): os.remove(S(f"{LD}/com.apple.CommCenter.plist")); own.pop(f"{LD}/com.apple.CommCenter.plist", None)
OD = "third_party/Skeuse/tools/ondevice"; put("usr/libexec/skeuse_ccwait", open(f"{C}/skeuse_ccwait", "rb").read(), 0o755); put("usr/libexec/skeuse_ccstart.sh", open(f"{OD}/skeuse_ccstart.sh", "rb").read(), 0o755)
put(f"{LD}/com.skeuse.ccstart.plist", open(f"{OD}/skeuse_ccstart.plist", "rb").read())
# Touch ID (device/build_touchid.sh). The SEP firmware is signed for one phone, get-sep.sh; without it nothing starts. seputil: Apple's, from iOS 10.
TI = "work/device/touchid"; KX = "System/Library/Extensions/AppleBiometricSensor.kext/PlugIns/AppleMesaLib.plugin"
for n in ("skeuse_biometrickitd10", "skeuse_touchidd"): put(f"usr/libexec/{n}", open(f"{TI}/{n}", "rb").read(), 0o755)
put("usr/bin/tidctl", open(f"{TI}/tidctl", "rb").read(), 0o755); put("usr/libexec/a5s_sepstart.sh", open("device/a5s_sepstart.sh", "rb").read(), 0o755); put(f"{LD}/com.a5s.sepstart.plist", open("device/com.a5s.sepstart.plist", "rb").read())
if os.path.exists(f"{TI}/touchid_ridges.txt"): put("usr/share/skeuse/touchid_ridges.txt", open(f"{TI}/touchid_ridges.txt", "rb").read())
b = bytearray(open(T("usr/libexec/seputil"), "rb").read()); i = b.index(b"/usr/lib/dyld\0"); b[i:i+16] = b"/usr/lib/dyld64\0"; put("usr/local/bin/seputil", b, 0o755)
open("work/device/seputil.ent", "w").write('<?xml version="1.0"?><plist version="1.0"><dict><key>platform-application</key><true/></dict></plist>'); subprocess.run([LDID, "-Swork/device/seputil.ent", S("usr/local/bin/seputil")], check=True)
if os.path.exists("boot/sep-firmware.img4"): put("usr/local/standalone/firmware/a5s-sep.img4", open("boot/sep-firmware.img4", "rb").read(), 0o600)
for n in ("com.skeuse.biometrickitd10.plist", "com.skeuse.touchidd.plist"): put(f"usr/libexec/a5s-touchid/{n}", open(f"{TI}/{n}", "rb").read())
for n in os.listdir(TI):
    if n.startswith("SkeuseTouchID"): put(f"{MS}/{n}", open(f"{TI}/{n}", "rb").read(), 0o755)
for r, _, fs in os.walk(f"{TI}/AppleMesaLib.plugin"):
    for n in fs: f = os.path.join(r, n); put(f"{KX}/{os.path.relpath(f, TI + '/AppleMesaLib.plugin')}", open(f, "rb").read(), 0o755)
# It looks for iOS 10's Bluetooth daemon in an endless loop (two thirds of a core): that class becomes nil, as in Skeuse's cc10_shim.c.
CC = "usr/libexec/skeuse_commcenter10"; b = bytearray(open(S(CC), "rb").read())
for o, x in ((0x5c1ebc, "00f144f9"), (0x5c3c60, "20f344f9"), (0x5c3c88, "20f344f9")): assert b[o:o+4].hex() in (x, "e0031faa"), "not the 10.2.1 CommCenter"; b[o:o+4] = bytes.fromhex("e0031faa")
ent = subprocess.run([LDID, "-e", S(CC)], capture_output=True, check=True).stdout; put(CC, b, 0o755)
open("work/device/cc10.ent", "wb").write(ent); subprocess.run([LDID, "-Swork/device/cc10.ent", S(CC)], check=True)
# Networks Apple has no settings for (tools/carrier_bundle.py)
CB = "System/Library/Carrier Bundles/iPhone"; subprocess.run([sys.executable, "tools/carrier_bundle.py", "work/device/carrier", "--data"], check=True)
for r, ds, fs in os.walk("work/device/carrier"):
    for n in fs + ds:
        f = os.path.join(r, n); q = f"{CB}/{os.path.relpath(f, 'work/device/carrier')}"
        if os.path.islink(f): link(q, os.readlink(f))
        elif os.path.isfile(f): put(q, open(f, "rb").read())
# The modem has no firmware of its own: it is loaded from here on every start, signed by Apple for this one modem (tools/get_bb.py).
FW = "work/bb/fw"; BB = "usr/local/standalone/firmware/Baseband/Mav7Mav8"
if os.path.exists(f"{FW}/bbticket.der"):
    for n in os.listdir(FW): put(f"{BB}/{n}", open(f"{FW}/{n}", "rb").read())
    print("cellular: CommCenter 10 and your modem's firmware")
else: print("cellular: CommCenter 10, but NO modem firmware (work/bb/fw): no network until tools/get_bb.py has been run")
os.makedirs(S(OFF), exist_ok=True); own[OFF] = [0, 0, 0o755, stat.S_IFDIR]
for x in ("com.skeuse.seploader", "com.skeuse.aoploader", "com.skeuse.mtlcd"):
    if os.path.exists(S(f"{LD}/{x}.plist")): os.rename(S(f"{LD}/{x}.plist"), S(f"{OFF}/{x}.plist")); own[f"{OFF}/{x}.plist"] = own.pop(f"{LD}/{x}.plist"); print("disabled:", x)
json.dump(own, open(a.owners, "w")); print("\n".join("WARNING: " + x for x in warn))
