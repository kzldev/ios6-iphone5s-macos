#!/bin/bash
# Boot the iOS 12 SSH ramdisk on the iPhone 5s and wait for SSH on localhost:2242 (root/alpine).
#   ./boot-ssh.sh check    storage forced read-only by the driver (nand-readonly=1)
#   ./boot-ssh.sh install  storage writable; booting alone writes nothing
set -euo pipefail
P=$(cd "$(dirname "$0")" && pwd); . "$P/tools/platform.sh"; M=${1:-check}; cd "$P/boot/ssh"
case $M in check|install) ;; *) echo "usage: $0 check|install"; exit 1;; esac
for f in iBSS iBEC.$M RestoreRamdisk DeviceTree Trustcache Kernelcache; do [ -s $f.img4 ] || { echo "missing boot/ssh/$f.img4"; exit 1; }; done
mfi_check

# Wait for the phone to be in DFU mode (like Legacy iOS Kit): up to 3 minutes.
if ! "$B/irecovery" -q 2>/dev/null | grep -q 'MODE: DFU'; then
  echo "Waiting for the phone in DFU mode: hold Power+Home ~10 s, release Power, keep Home ~10 s more..."
  for i in $(seq 180); do "$B/irecovery" -q 2>/dev/null | grep -q 'MODE: DFU' && { echo "DFU detected"; break; }; sleep 1; done
fi
"$P/usb-ssh.sh"   # ask for sudo now, not in the middle
q=$("$B/irecovery" -q 2>&1 || true); echo "$q" | grep -E '^(MODE|PRODUCT|MODEL|CPID):' || true
grep -q 'MODE: DFU' <<<"$q" || { echo "The phone is not in DFU mode."; exit 1; }
grep -qi 'CPID: 0x8960' <<<"$q" && grep -qi 'n51ap' <<<"$q" || { echo "Not an iPhone6,1 (n51ap), refusing."; exit 1; }
"$B/gaster" pwn; "$B/gaster" reset
echo "[1/6] iBSS"; "$B/irecovery" -f iBSS.img4
for i in $(seq 30); do "$B/irecovery" -q 2>/dev/null | grep -q 'MODE: Recovery' && break; sleep 1; done; sleep 1
echo "[2/6] iBEC ($M)"; "$B/irecovery" -f iBEC.$M.img4 || true
for i in $(seq 60); do "$B/irecovery" -q 2>/dev/null | grep -q 'MODE: Recovery' && break; [ "$i" = 60 ] && { echo "iBEC did not come up; replug and retry from DFU"; exit 1; }; sleep 1; done; sleep 2
echo "[3/6] ramdisk (140 MB)"; "$B/irecovery" -f RestoreRamdisk.img4; "$B/irecovery" -c ramdisk
echo "[4/6] DeviceTree"; "$B/irecovery" -f DeviceTree.img4; "$B/irecovery" -c devicetree
echo "[5/6] Trustcache"; "$B/irecovery" -f Trustcache.img4; "$B/irecovery" -c firmware
echo "[6/6] kernel"; "$B/irecovery" -f Kernelcache.img4; "$B/irecovery" -c bootx || true
. "$P/tools/ssh.sh"; echo "waiting for SSH (replug the cable if nothing happens for a minute)"
for i in $(seq 90); do R 'echo ok' 2>/dev/null | grep -q ok && { echo "SSH is up"; exit 0; }; sleep 2; done; echo "SSH did not come up"; exit 1
