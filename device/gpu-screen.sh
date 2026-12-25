#!/bin/bash
# device/gpu-screen.sh on|off: draw the whole screen with the GPU, or in software again. "on" goes back to software by itself
# if the window server (backboardd) crashes within 25 seconds.
set -euo pipefail; cd "$(dirname "$0")/.."; . tools/ssh6.sh; P=/System/Library/LaunchDaemons/com.apple.backboardd.plist; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mk() { python3 -I - "$1" "$T/cur" "$T/$1" <<'PY'
import plistlib, sys
m, a, b = sys.argv[1:]; d = plistlib.load(open(a, "rb")); e = d["EnvironmentVariables"]; on = m == "on"
e.update(CA_NO_ACCEL="0" if on else "1", CA_ENABLE_OGL="1" if on else "0"); e.pop("DYLD_INSERT_LIBRARIES", None); d["StandardErrorPath"] = "/private/var/mobile/Library/Logs/backboardd.err"
if not on: e["DYLD_INSERT_LIBRARIES"] = "/usr/lib/libA5sTouch.dylib"   # with the GPU on, libSkeuSECompat brings the same touch fix
plistlib.dump(d, open(b, "wb"))
PY
}
S "cat $P" > "$T/cur"; mk on; mk off; tar -C "$T" -c --owner=0 --group=0 on off | S 'mkdir -p /.a5s_bb && cd /.a5s_bb && tar xf - && chmod 644 on off'
S "W=$1 P=$P sh -s" <<'R'
sw() { cp /.a5s_bb/$1 $P.new && chown root:wheel $P.new && chmod 644 $P.new && launchctl unload $P; mv $P.new $P; sleep 1; launchctl load $P; sync; }
L=/var/mobile/Library/Logs/CrashReporter; n() { ls $L /Library/Logs/CrashReporter | grep -c "^backboardd_\|^SpringBoard_"; }; pid() { launchctl list | grep 'com.apple.backboardd$' | cut -f1; }
rm -f /private/var/mobile/Library/Logs/backboardd.err; A=$(n); sw $W; sleep 6; p=$(pid); echo "backboardd pid $p"
if [ $W = on ]; then sleep 18; q=$(pid); B=$(n); echo "after 25 s: pid $q, new crash reports: $((B-A))"; if [ "$p" != "$q" ] || [ "$q" = - ] || [ $B -gt $A ]; then echo "CRASHED, back to software"; sw off; else echo "GPU screen is up"; fi; fi
cat /private/var/mobile/Library/Logs/backboardd.err 2>/dev/null | tail -20; tail -5 /private/var/mobile/Library/Logs/a5s_glcd.log
R
