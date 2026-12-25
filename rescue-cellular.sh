#!/bin/bash
# The phone hangs while starting because of the cellular job: put the job file from before back. Deletes nothing.
#   booted but stuck:  ./usb-ssh.sh && ./rescue-cellular.sh live
#   otherwise:         DFU, ./boot-ssh.sh install && ./rescue-cellular.sh
set -euo pipefail
cd "$(dirname "$0")"; M=${1:-ramdisk}
fix='set -e; B=$X/.skeuse_backup/cell; J=$X/System/Library/LaunchDaemons/com.apple.CommCenter.plist; D=$X/Library/MobileSubstrate/DynamicLibraries
[ -s $B/CommCenter.plist ] || { echo "no backup on the phone, nothing changed"; exit 1; }
[ ! -e $J ] || [ -e $B/CommCenter10.plist ] || cp -p $J $B/CommCenter10.plist
C=$X/System/Library/LaunchDaemons/com.skeuse.ccstart.plist; [ ! -e $C ] || mv -f $C $B/
cp -p $B/CommCenter.plist $J.t; mv -f $J.t $J; mkdir -p $B/tweaks; for f in $D/SkeuseCT*; do [ -e "$f" ] && mv -f "$f" $B/tweaks/; done; sync; cmp $J $B/CommCenter.plist && echo "job file is back"'
case $M in
live) . tools/ssh6.sh; S "X=; $fix"; echo "now restart the phone: DFU, ./boot-ios6.sh full";;
ramdisk) . tools/ssh.sh; R '/usr/bin/sw_vers -productVersion' | grep -q '^12\.' || { echo "not the SSH ramdisk"; exit 1; }
  R "mkdir -p /mnt1; /sbin/mount | grep -q ' /mnt1 ' || /sbin/mount_hfs /dev/disk0s2 /mnt1; X=/mnt1; $fix; cd /; /sbin/umount /mnt1 && echo unmounted"; echo "now: DFU, ./boot-ios6.sh full";;
*) echo "usage: $0 [live]"; exit 1;;
esac
