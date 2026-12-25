#!/bin/bash
# boot/ramdisk.img4: Apple's iOS 6.1.4 restore ramdisk (armv7s, on-disk dylibs) with every flashing tool removed
# and /etc/rc.boot replaced by ramdisk/rc.boot.
set -euo pipefail
cd "$(cd "$(dirname "$0")" && pwd)"; . tools/platform.sh; W=work/ramdisk; S=work/rootfs/stage; R=$W/test.dmg
H() { "$B/hfsplus" "$R" "$@" >/dev/null; }
# hfsplus recompresses a file it overwrites and iOS 10 rejects the result ("invalid resource map"): always rm first.
put() { H rm "$2" 2>/dev/null || true; H add "$1" "$2"; H chmod "${3:-755}" "$2"; H chown 0:0 "$2"; }
cp $W/rd.dmg $R; H grow 20971520
for f in usr/local/bin/restored_external usr/local/bin/ioflashstoragetool usr/sbin/asr usr/sbin/fdisk usr/sbin/nvram sbin/newfs_hfs usr/bin/TiSerialFlasher private/etc/rc.boot; do H rm "$f"; done
ramdisk/stub/build.sh $W/tree/usr/lib/dyld $W/dyld.stub 2>&1 | grep -v RWX
put $W/dyld.stub usr/lib/dyld; echo "hello from iOS 6 cat" > $W/hello; put $W/hello private/etc/hello 644
put ramdisk/rc.boot private/etc/rc.boot
put $W/ssh/bin/bash bin/bash; put $W/ssh/bin/bash bin/sh
for l in libreadline.6.0 libhistory.6.0 libncurses.5; do put $W/ssh/usr/lib/$l.dylib usr/lib/$l.dylib; done
# iOS 6 -> iOS 10 kernel ABI fixes for IOKit, IOSurface, IOMobileFramebuffer, libsystem_kernel
rm -rf $W/libs; venv/bin/python tools/patch_ramdisk_libs.py $S/System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s $W/tree $W/libs | grep -v '^  ok' > $W/libs.txt; [ "$(wc -l < $W/libs.txt | tr -d ' ')" = 8 ]
while read -r f; do "$TB/ldid" -S "$W/libs/$f"; put "$W/libs/$f" "$f"; echo "patched $f"; done < $W/libs.txt
ramdisk/fbtest/build.sh $W/fbtest; put $W/fbtest usr/bin/fbtest
for f in bin/ls bin/sleep bin/date usr/sbin/sysctl; do put $S/$f $f; done
if [ "$(uname -s)" = Darwin ]; then
  DEV=$(hdiutil attach -nomount -noverify -imagekey diskimage-class=CRawDiskImage $R | awk '/^\/dev\/disk/{print $1; exit}')
  fsck_hfs -n -f "$DEV" | tail -1; hdiutil detach "$DEV" >/dev/null
else
  fsck.hfsplus -n -f $R | tail -1
fi
python3 - "$R" <<'PY'
import sys; sys.path.insert(0, "tools"); import hfs_flags
f, o = hfs_flags.files(sys.argv[1]), hfs_flags.files("work/ramdisk/rd.dmg")
for p, v in f.items():
    if v[0]: assert o.get(p) == v, f"{p}: compressed but not Apple's original data"
    else: assert not v[2] and not v[3], f"{p}: plain file with compression leftovers"
print(len(f), "files: compressed ones are Apple's originals, replaced ones are plain", f["usr/lib/dyld"])
PY
"$B/img4" -i $R -o boot/ramdisk.img4 -M "$K/resources/sshrd/IM4M7" -T rdsk -A
