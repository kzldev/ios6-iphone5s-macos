#!/bin/sh
# Starts the secure coprocessor and then Touch ID, once the home screen is up. A refused SEP firmware panics the phone, so: only if seputil says
# the SEP's own log knows the ticket, and never again after a start that did not finish (delete the marker to retry).
PATH=/bin:/usr/bin:/sbin:/usr/sbin; F=/usr/local/standalone/firmware/a5s-sep.img4; M=/private/var/root/a5s-sep-unfinished; U=/usr/local/bin/seputil; J=/usr/libexec/a5s-touchid
echo "== $(date)"; [ -s $F ] || { echo "no SEP firmware for this phone (get-sep.sh)"; exit 0; }
/usr/libexec/skeuse_ccwait || { echo "home screen not up"; exit 0; }
if dmesg | grep -q "SEP/OS is alive"; then echo "SEP already runs"; else
    [ ! -e $M ] || { echo "last start did not finish, skipped ($M)"; exit 0; }
    $U --boot-check $F 2>&1 | grep -q "may boot with ART" || { echo "the SEP does not know this ticket, skipped"; exit 0; }
    touch $M; sync; sleep 1; $U --load $F; r=$?; sleep 3; dmesg | grep -q "SEP/OS is alive" || { echo "SEP did not start ($r)"; exit 0; }
    sleep 5; rm -f $M; sync; echo "SEP started"
fi
for j in biometrickitd10 touchidd; do launchctl load $J/com.skeuse.$j.plist; done; echo "Touch ID daemons loaded"
