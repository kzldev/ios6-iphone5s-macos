#!/bin/bash
# Read-only look at the phone's storage. Run after ./boot-ssh.sh check. Mounts nothing, writes nothing to the phone.
set -euo pipefail
cd "$(cd "$(dirname "$0")" && pwd)"; . tools/ssh.sh; W=work/flash/check-$(date +%Y%m%d-%H%M%S); mkdir -p "$W"; exec > >(tee "$W/report.txt") 2>&1
R 'echo ok' | grep -q ok || { echo "no SSH: run ./boot-ssh.sh check first"; exit 1; }
echo "== ramdisk"; R '/usr/bin/sw_vers; /usr/sbin/sysctl kern.bootargs hw.machine hw.model' || true
echo "== mounts"; R /sbin/mount
echo "== disks"; R 'ls -l /dev/disk* /dev/rdisk*' || true
echo "== storage"; R '/usr/sbin/ioreg -rw0 -c IOMedia | grep -E "\+-o|\"(Size|Preferred Block Size|Content|Writable|BSD Name|Whole)\""' || true
R "/usr/sbin/ioreg -rw0 -c ASPStorage | grep -iE 'firmware|capacity|vendor|chip|readonly|format' | cut -c1-200 | head -20" || true
echo "== nvram"; R '/usr/sbin/nvram -p' > "$W/nvram.txt" || true; wc -l < "$W/nvram.txt"
echo "== partition table"; R 'dd if=/dev/rdisk0 bs=4096 count=64 2>/dev/null' > "$W/head.bin"; ls -l "$W/head.bin"; head -c 24576 "$W/head.bin" > "$W/head6.bin"
python3 -I third_party/Skeuse/tools/skeuse_gpt.py show "$W/head6.bin" || true
A=$(python3 -I -c 'import struct,sys;b=open(sys.argv[1],"rb").read();print(struct.unpack_from("<Q",b,4128)[0] if b[4096:4104]==b"EFI PART" else 0)' "$W/head.bin")
[ "$A" -gt 4 ] && { R "dd if=/dev/rdisk0 bs=4096 skip=$((A-4)) count=5 2>/dev/null" > "$W/tail.bin"; python3 -I third_party/Skeuse/tools/skeuse_gpt.py check "$W/head6.bin" "$W/tail.bin" || true; }
echo "== done: $W"
