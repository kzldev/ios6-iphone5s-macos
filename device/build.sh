#!/bin/bash
# device/build.sh OUT: libA5sInstall.dylib (next to OUT; own IPAs, see a5s_install.c) and libA5sTouch.dylib, Skeuse's touch power fix alone. Their copy sits in the GPU library, which backboardd
# does not load with software rendering; without the fix touch dies after the screen has been locked.
S=$(cd "$(dirname "$0")" && pwd); . "$S/../tools/platform.sh"; set -euo pipefail; cd "$S/.."; T=third_party/Skeuse/tools; B=$TB; SDK=$(ls -d "$TH"/sdks/iPhoneOS*.sdk | sort -V | head -1); D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
"$B/clang" -target armv7s-apple-ios6.0 -isysroot "$SDK" -O1 -fno-stack-protector -w -c $T/skeuse_mtpower.c -o "$D/t.o"
"$B/ld" -arch armv7s -dylib -ios_version_min 6.0 -install_name /usr/lib/libA5sTouch.dylib -undefined dynamic_lookup -o "$1" "$D/t.o" $T/ondevice/tbd/{CoreFoundation,IOKit,libSystem}.tbd
"$B/ldid" -S "$1"
openssl req -x509 -newkey rsa:2048 -nodes -keyout /dev/null -subj "/CN=Installed from your computer" -days 9000 -outform DER -out "$D/c.der"
{ echo "static const unsigned char a5s_cert[] = {"; od -An -v -tx1 "$D/c.der" | sed 's/ \([0-9a-f][0-9a-f]\)/0x\1,/g'; echo "};"; } > "$D/a5s_cert.h"
echo "--- !tapi-tbd
tbd-version: 4
targets: [ armv7s-ios ]
install-name: /usr/lib/libmis.dylib
exports:
  - targets: [ armv7s-ios ]
    symbols: [ _MISValidateSignatureAndCopyInfo, _kMISValidationInfoEntitlements, _kMISValidationInfoSignerCertificate, _kMISValidationInfoSigningID ]
..." > "$D/libmis.tbd"
# The 9.3 SDK tbd files do not list memcpy/memset; the dylib gets the real ones from iOS 6 libSystem at run time.
cat > "$D/builtins.c" <<'EOF'
void *memcpy(void *d, const void *s, unsigned long n) { char *a = d; const char *b = s; while (n--) *a++ = *b++; return d; }
void *memset(void *d, int c, unsigned long n) { char *a = d; while (n--) *a++ = c; return d; }
EOF
"$B/clang" -target armv7s-apple-ios6.0 -ffreestanding -fno-builtin -O2 -w -c "$D/builtins.c" -o "$D/builtins.o"
"$B/clang" -target armv7s-apple-ios6.0 -isysroot "$SDK" -I"$D" -O1 -fno-stack-protector -w -c device/a5s_install.c -o "$D/i.o"; O="$(dirname "$1")/libA5sInstall.dylib"
"$B/ld" -arch armv7s -dylib -ios_version_min 6.0 -install_name /usr/lib/libA5sInstall.dylib -syslibroot "$SDK" -o "$O" "$D/i.o" "$D/builtins.o" "$D/libmis.tbd" -framework CoreFoundation -lSystem
"$B/ldid" -S "$O"
"$B/clang" -target armv7s-apple-ios6.0 -isysroot "$SDK" -O1 -fno-stack-protector -w -c device/a5s_lockbot.c -o "$D/l.o"; O="$(dirname "$1")/libA5sLockbot.dylib"
"$B/ld" -arch armv7s -dylib -ios_version_min 6.0 -install_name /usr/lib/libA5sLockbot.dylib -syslibroot "$SDK" -o "$O" "$D/l.o" -lSystem
"$B/ldid" -S "$O"
