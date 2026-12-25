#!/bin/bash
# device/gpu-try.sh: puts the GPU driver on the phone and runs Skeuse's offscreen OpenGL test. The home screen is not touched.
set -euo pipefail; cd "$(dirname "$0")/.."; . tools/ssh6.sh; G=work/device/gpu
tar -C $G -c --owner=0 --group=0 System usr | S 'cd / && tar xf - && chmod 755 usr/libexec/a5s_glcd usr/lib/libA5sGPU.dylib && echo copied'
S 'cat > /System/Library/LaunchDaemons/com.a5s.glcd.plist' < device/com.a5s.glcd.plist
S 'P=/System/Library/LaunchDaemons/com.a5s.glcd.plist; chown root:wheel $P; chmod 644 $P; launchctl unload $P 2>/dev/null; launchctl load $P; sleep 2; launchctl list | grep a5s; cat /private/var/mobile/Library/Logs/a5s_glcd.log
/usr/local/bin/skeuse_glestest; echo rc=$?; tail -20 /private/var/mobile/Library/Logs/a5s_glcd.log; ls -t /var/mobile/Library/Logs/CrashReporter /Library/Logs/CrashReporter 2>/dev/null | grep -i gles | head -3'
