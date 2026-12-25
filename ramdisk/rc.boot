#!/bin/bash
# First iOS 6 userland test on the iPhone 5s. Runs from RAM only: mounts nothing, writes nothing to flash.
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
exec >/dev/console 2>&1 </dev/null
echo; echo "=================================="
echo " iOS 6 USERLAND IS RUNNING ON 5s"
echo "=================================="
echo "[1] bash $BASH_VERSION pid $$"
echo "[2] exec cat:"; /bin/cat /System/Library/CoreServices/SystemVersion.plist | /usr/bin/sed -n 's/.*<string>\(.*\)<\/string>.*/    \1/p'
echo "[3] sysctl:"; /usr/sbin/sysctl hw.machine hw.model kern.osversion kern.osrelease hw.pagesize hw.memsize
echo "[4] files:"; /bin/ls /
[ "$1" = test ] && { echo "bash OK, test phase done"; exit 0; }
echo "[5] launchd jobs:"; /bin/launchctl list
echo "[6] clock:"; /bin/date
[ -x /usr/bin/fbtest ] && { /usr/bin/fbtest; echo "[7] fbtest exit code $?"; }
n=0
while :; do n=$((n+1)); echo "alive $n  $(/bin/date +%T)"; /bin/sleep 5; done
