#!/bin/bash
# device/build_cellular.sh ROOT OUT: the iOS 6 side of cellular for the 5s: Skeuse's three CoreTelephony tweaks and mobile data tool, plus copies of
# the iOS 6 programs under ROOT that talk to CommCenter, signed again with the entitlement iOS 10's CommCenter asks for. ROOT is not changed.
S0=$(cd "$(dirname "$0")" && pwd); . "$S0/../tools/platform.sh"; set -e; cd "$S0/.."; R=$(realpath "$1"); mkdir -p "$2"; O=$(realpath "$2"); C=third_party/Skeuse/tools/ondevice/commcenter; S=third_party/Skeuse/tools/ondevice/tbd; B=$TB; D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cc(){ "$B/clang" -target armv7s-apple-ios6.0 -marm -O2 -ffreestanding -fblocks -w -c "$1" -o "$D/o.o"; }
for f in SkeuseCTShared.m SkeuseCTSignal.c SkeuseCTSMS.c; do n=${f%.*}; cc $C/$f; "$B/ld" -arch armv7s -ios_version_min 6.0 -dylib -install_name /Library/MobileSubstrate/DynamicLibraries/$n.dylib -o "$O/$n.dylib" "$D/o.o" $C/{Foundation,CoreTelephony,libobjc}.tbd $S/{CoreFoundation,libSystem}.tbd 2>/dev/null; "$B/ldid" -S "$O/$n.dylib"; cp $C/$n.plist "$O/"; done
cc $C/skeuse_data.c; "$B/ld" -arch armv7s -ios_version_min 6.0 -bind_at_load -e _main -o "$O/skeuse_data" "$D/o.o" $C/SystemConfiguration.tbd $S/{CoreFoundation,libSystem}.tbd 2>/dev/null; "$B/ldid" -S "$O/skeuse_data"
SDK=$(ls -d "$TH"/sdks/iPhoneOS*.sdk | sort -V | head -1); "$B/clang" -target armv7s-apple-ios6.0 -isysroot "$SDK" -O2 -w -fno-stack-protector -c $C/../skeuse_ccwait.c -o "$D/o.o"
# The 9.3 SDK tbd files no longer list the string builtins: give the link local copies, used only if libSystem at run time does not provide them first.
printf 'int strcmp(const char *a, const char *b) { while (*a && *a == *b) a++, b++; return (unsigned char)*a - (unsigned char)*b; }\n' > "$D/cmp.c"; "$B/clang" -target armv7s-apple-ios6.0 -ffreestanding -fno-builtin -O2 -w -c "$D/cmp.c" -o "$D/cmp.o"
"$B/ld" -arch armv7s -ios_version_min 6.0 -syslibroot "$SDK" -o "$O/skeuse_ccwait" "$D/o.o" "$D/cmp.o" -lSystem 2>/dev/null; "$B/ldid" -S "$O/skeuse_ccwait"
rm -rf "$O/clients"; python3 -I -c "import runpy;[print(k) for k in runpy.run_path('$C/authorize_clients.py')['CLIENTS']]" | while read -r f; do mkdir -p "$O/clients/$(dirname "$f")"; cp "$R/$f" "$O/clients/$f"; done
LDID="$B/ldid" python3 -I $C/authorize_clients.py "$O/clients"; ls -la "$O"
