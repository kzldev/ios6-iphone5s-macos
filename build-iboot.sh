#!/bin/bash
# Patch iBSS/iBEC (decrypted in boot/) and set the kernel boot-args.
#   radar_20804515=0 -use_hwpagesize : 32-bit programs get 4K pages like on real iOS 6 hardware. By default 10.2.1 on a
#   1 GB device runs a 4K kernel but forces 16K on them, and dyld fails: "mmap() error 22 ... segment=__LINKEDIT".
#   No serial=3: it moves the console off the screen.
set -euo pipefail; cd "$(cd "$(dirname "$0")" && pwd)"; . tools/platform.sh; M=$K/resources/sshrd/IM4M7
ARGS=${ARGS:-"rd=md0 -v debug=0x14e wdt=-1 radar_20804515=0 -use_hwpagesize cs_enforcement_disable=1 amfi_get_out_of_my_way=1"}
"$B/iBoot64Patcher" boot/iBSS.n51.dec boot/iBSS.patched >/dev/null; "$B/iBoot64Patcher" boot/iBEC.n51.dec boot/iBEC.patched -b "$ARGS" >/dev/null
for t in iBSS iBEC; do tt=$(echo "$t" | tr A-Z a-z); "$B/img4" -i boot/$t.patched -o boot/$t.img4 -M "$M" -T "$tt" -A >/dev/null; done
python3 - "$ARGS" <<'PY'
import sys
a=sys.argv[1].encode(); d=open("boot/iBEC.patched","rb").read(); o=open("boot/iBEC.n51.dec","rb").read(); p=d.find(a+b"\0"); assert p>0, "boot-args not found in iBEC"
print("boot-args at", hex(p), "length", len(a), "\n  replaced stock bytes:", o[p:p+len(a)+1]); print("  words changed:", sum(d[i:i+4]!=o[i:i+4] for i in range(0,len(o),4)))
PY

# iBEC.full: same arguments, root on flash
"$B/iBoot64Patcher" boot/iBEC.n51.dec boot/iBEC.patched.full -b "${ARGS/rd=md0/rd=disk0s2}" >/dev/null; "$B/img4" -i boot/iBEC.patched.full -o boot/iBEC.full.img4 -M "$M" -T ibec -A >/dev/null; strings -a boot/iBEC.full.img4 | grep 'rd=disk0s2'
