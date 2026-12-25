#!/bin/bash
# One-time macOS setup: a Theos toolchain dir like the Linux one (Xcode clang/ld + Homebrew ldid), Link: Legacy iOS Kit check, Python venv.
# Run from the repo root. Everything heavy (IPSWs, work/, Legacy iOS Kit if KIT points elsewhere) needs ~30 GB free: this script warns if the volume is too full.
set -euo pipefail
cd "$(cd "$(dirname "$0")/.." && pwd)"
[ "$(uname -s)" = Darwin ] || { echo "macOS only"; exit 1; }
XC=$(xcode-select -p); TC=$XC/Toolchains/XcodeDefault.xctoolchain/usr/bin
[ -x "$TC/clang" ] && [ -x "$TC/ld" ] || { echo "Xcode command line tools not found at $TC (xcode-select -p)"; exit 1; }
command -v ldid >/dev/null || { echo "install ldid first: brew install ldid"; exit 1; }
TBD=${THEOS:-$HOME/theos}/toolchain/darwin/arm64/bin; mkdir -p "$TBD"
for t in clang ld; do ln -sf "$TC/$t" "$TBD/$t"; done; ln -sf "$(command -v ldid)" "$TBD/ldid"
echo "theos toolchain: $TBD -> clang, ld (Xcode), ldid (Homebrew)"
K=${KIT:-$HOME/Legacy-iOS-Kit}
[ -d "$K" ] || echo "missing Legacy iOS Kit at $K: git clone --depth 1 https://github.com/LukeZGD/Legacy-iOS-Kit \"$K\""
[ -x "$K/bin/macos/irecovery" ] || echo "Legacy iOS Kit macOS binaries missing: run its ./restore.sh once to fetch bin/macos"
python3 -m venv venv 2>/dev/null || true; venv/bin/pip -q install pyimg4 remotezip numpy capstone unicorn
free=$(df -g . | awk 'NR==2{print $4}'); [ "$free" -ge 40 ] || echo "WARNING: only ${free} GB free here; the build needs ~30 GB plus the IPSWs - move the repo to a bigger volume"
for f in ipsw/iPhone5,1_6.1.4_10B350.ipsw ipsw/iPhone6,1_10.2.1_14D27.ipsw ipsw/iPhone8,4_10.2.1_14D27.ipsw boot/keys.txt; do [ -s "$f" ] || echo "still needed: $f"; done
