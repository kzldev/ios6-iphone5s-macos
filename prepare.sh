#!/bin/bash
# Fetch and unpack everything build-kernel.sh and build-iboot.sh need. Run once, before the build scripts.
#   ./prepare.sh          5s/SE 10.2.1 kernels and 5s boot files from Apple, Skeuse release files, ported kernel patch
#   ./prepare.sh ssh DIR  installer boot files from the SSH ramdisk (iOS 12.0, 16A366) that Legacy iOS Kit built in DIR
# Needs boot/keys.txt, two lines "NAME IV KEY" (or "NAME IVKEY") for the 5s (n51) 10.2.1 iBSS and iBEC; the keys are on theapplewiki.com.
set -euo pipefail; cd "$(cd "$(dirname "$0")" && pwd)"; . tools/platform.sh; M=$K/resources/sshrd/IM4M7
mkdir -p boot/ssh work/{fw,raw,release,v2,out,rootfs} release ipsw
if [ "${1:-}" = ssh ]; then
  S=${2:?usage: ./prepare.sh ssh DIR}; cp "$S/iBSS.im4p" boot/ssh/iBSS.img4; cp "$S"/{DeviceTree,Kernelcache,RestoreRamdisk,Trustcache}.img4 "$S/iBEC.dec" boot/ssh/
  T=$(mktemp); trap 'rm -f "$T"' EXIT
  # nand-readonly=1: the driver refuses writes. With a ramdisk root it allows them only if nand-enable-reformat is set.
  for m in "check:rd=md0 debug=0x2014e -v wdt=-1 nand-readonly=1" "install:rd=md0 debug=0x2014e -v wdt=-1 nand-enable-reformat=1 -restore"; do
    "$B/iBoot64Patcher" boot/ssh/iBEC.dec "$T" -b "${m#*:}" >/dev/null; "$B/img4" -i "$T" -o "boot/ssh/iBEC.${m%%:*}.img4" -M "$M" -T ibec -A >/dev/null; done
  echo "boot/ssh ready"; exit
fi
[ -s boot/keys.txt ] || { echo "missing boot/keys.txt, see the top of this script"; exit 1; }
PY=venv/bin/python; REL=https://github.com/KiwiOnGit/Skeuse/releases/download/v1.2.9
[ -s work/fw/n51_kernelcache.release.n51 ] && [ -s work/fw/n69_kernelcache.release.n69 ] || $PY tools/fetch.py work/fw
[ -s release/skeuse-overlay.tar ] || curl -fL --retry 3 -o release/skeuse-overlay.tar $REL/skeuse-overlay.tar
[ -s work/release/skeuse-kernel.delta ] || curl -fL --retry 3 -o work/release/skeuse-kernel.delta $REL/skeuse-kernel.delta
$PY - <<'P'
import pyimg4
for n in ("n51", "n69"):
    p = pyimg4.IM4P(open(f"work/fw/{n}_kernelcache.release.{n}", "rb").read()); k = bytes(p.payload.extra or b""); p.payload.decompress(); d = bytes(p.payload.data)
    if n == "n51": open("work/v2/kpp.bin", "wb").write(k)
    open(f"work/raw/{n}.raw", "wb").write(d if not k or d.endswith(k) else d + k); print(n, len(d), "KPP", len(k))
P
while read -r n key; do "$B/img4" -i work/fw/n51_$n.n51.RELEASE.im4p -o boot/$n.n51.dec -k "${key// /}" >/dev/null; done < <(tr -d '\r' < boot/keys.txt | grep -E '^iB(SS|EC) ')
"$B/img4" -i work/fw/n51_DeviceTree.n51ap.im4p -o boot/DeviceTree.img4 -M "$M" -T rdtr >/dev/null
$PY tools/port_fine.py work/raw/n51.raw n51 work/v2/n51.delta >/dev/null   # reports 3 "problems", same as in the build that boots
echo "ready: now ./build-iboot.sh, ./build-kernel.sh, ./build-rootfs.sh"
