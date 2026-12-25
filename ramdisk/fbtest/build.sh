#!/bin/bash
# build.sh OUT: armv7s program linked against the ramdisk's own iOS 6.1.4 libraries.
set -euo pipefail; H=$(cd "$(dirname "$0")" && pwd); . "$H/../../tools/platform.sh"; T=$H/../../work/ramdisk/tree; B=$TB; SDK=$(ls -d "$TH"/sdks/iPhoneOS*.sdk | sort -V | head -1)
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT; F=$T/System/Library
"$B/clang" -target armv7s-apple-ios6.0 -isysroot "$SDK" -O2 -Wall -fno-stack-protector -c "$H/fbtest.c" -o "$D/f.o"
"$B/ld" -arch armv7s -ios_version_min 6.0 -no_pie -e _main -o "$1" "$D/f.o" ${CRT:-} -L"$T/usr/lib" "$T/usr/lib/libSystem.B.dylib" -dylib_file /none:/none \
  "$F/Frameworks/CoreFoundation.framework/CoreFoundation" "$F/Frameworks/IOKit.framework/Versions/A/IOKit" "$F/PrivateFrameworks/IOSurface.framework/IOSurface" "$F/PrivateFrameworks/IOMobileFramebuffer.framework/IOMobileFramebuffer" -syslibroot "$T"
"$B/ldid" -S "$1"; file "$1"
