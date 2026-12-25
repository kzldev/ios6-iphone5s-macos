#!/bin/bash
# iPhone 5s (iPhone6,1 / n51ap) tethered boot of the patched 10.2.1 kernel. Nothing is written to the phone.
#   ./boot-ios6.sh [ios6|screen|full|stage1|stage2|stage3|stock]
#   full = installed iOS 6 from flash (disk0s2), stage3 kernel, after flash-ios6.sh
#   screen = stage2 kernel (all driver patches) + the same ramdisk: display test (ramdisk/fbtest)
#   ios6 = stage1 kernel + iOS 6 test ramdisk (build-ramdisk.sh); the others stop at "md0 has not been configured"
# Phone must be in DFU: hold Power+Home 10 s, release Power, keep Home ~10 s more; the screen stays black.
set -euo pipefail
P=$(cd "$(dirname "$0")" && pwd); cd "$P/boot"
. "$P/tools/platform.sh"; M=${1:-ios6}; RD=; IB=iBEC.img4; case $M in ios6) M=stage1; RD=ramdisk.img4;; screen) M=stage2; RD=ramdisk.img4;; full) M=stage3; IB=iBEC.full.img4;; esac; KC=kernel.$M.img4
for f in iBSS.img4 $IB DeviceTree.img4 "$KC" $RD; do [ -s "$f" ] || { echo "missing boot/$f"; exit 1; }; done
mfi_check

# Wait for the phone to be in DFU mode (like Legacy iOS Kit): up to 3 minutes.
if ! "$B/irecovery" -q 2>/dev/null | grep -q 'MODE: DFU'; then
  echo "Waiting for the phone in DFU mode: hold Power+Home ~10 s, release Power, keep Home ~10 s more..."
  for i in $(seq 180); do "$B/irecovery" -q 2>/dev/null | grep -q 'MODE: DFU' && { echo "DFU detected"; break; }; sleep 1; done
fi
q=$("$B/irecovery" -q 2>&1 || true); echo "$q" | grep -E '^(MODE|PRODUCT|MODEL|CPID):' || true
grep -q 'MODE: DFU' <<<"$q" || { echo "The phone is not in DFU mode."; exit 1; }
grep -qi 'CPID: 0x8960' <<<"$q" && grep -qi 'n51ap' <<<"$q" || { echo "Not an iPhone6,1 (n51ap), refusing."; exit 1; }
"$B/gaster" pwn; "$B/gaster" reset
echo "[1/4] iBSS"; "$B/irecovery" -f iBSS.img4; sleep 3
echo "[2/4] iBEC"; "$B/irecovery" -f $IB
for i in $(seq 60); do "$B/irecovery" -q 2>/dev/null | grep -q 'MODE: Recovery' && break; [ "$i" = 60 ] && { echo "iBEC did not come up; replug the cable and retry from DFU"; exit 1; }; sleep 1; done; sleep 2
# The secure coprocessor's nonce of this boot: get-sep.sh needs it for a ticket that is valid until the phone restarts (Touch ID).
sn=$("$B/irecovery" -q 2>/dev/null | sed -n 's/^SNON: *//p' | tr -d ' \r') || sn=; [ -z "$sn" ] || { (umask 077; echo "$sn" > sep-nonce.txt); echo "SEP nonce saved to boot/sep-nonce.txt"; }
[ -z "$RD" ] || { echo "[3/4] iOS 6 ramdisk"; "$B/irecovery" -f "$RD"; "$B/irecovery" -c ramdisk; }
echo "[3/4] DeviceTree"; "$B/irecovery" -f DeviceTree.img4; "$B/irecovery" -c devicetree
echo "[4/4] $KC"; "$B/irecovery" -f "$KC"; "$B/irecovery" -c bootx || true
echo ">> Sent. Photograph the text on the phone's screen. To exit: hold Power+Home until the Apple logo."
