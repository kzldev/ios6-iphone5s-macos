#!/bin/bash
# Builds the staged iOS 6.1.4 tree for the iPhone 5s from the downloaded IPSWs. Touches only work/rootfs.
set -euo pipefail
P=$(cd "$(dirname "$0")" && pwd); cd "$P"; W=work/rootfs; T=third_party/Skeuse/tools; PY=venv/bin/python
[ -d $W/ios6/System ] || { $PY tools/extract_ios6.py; $PY $T/hfsx.py extract $W/ios6.dmg $W/ios6 $W/ios6_owners.json; }
sys10() { # IPSW NAME: unpack the iOS 10.2.1 system image
  [ -f "$W/$2.done" ] && return; rm -rf "$W/$2"
  $PY - "$1" "$W/$2.dmg" <<'PY'
import plistlib, shutil, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    n = plistlib.loads(z.read("BuildManifest.plist"))["BuildIdentities"][0]["Manifest"]["OS"]["Info"]["Path"]; print("system image", n)
    with z.open(n) as s, open(sys.argv[2], "wb") as d: shutil.copyfileobj(s, d, 1 << 22)
PY
  $PY $T/hfsx.py extract "$W/$2.dmg" "$W/$2" | tail -1; rm -f "$W/$2.dmg"; touch "$W/$2.done"; }
sys10 ipsw/iPhone8,4_10.2.1_14D27.ipsw ios10_se & a=$!
sys10 ipsw/iPhone6,1_10.2.1_14D27.ipsw ios10_5s & b=$!
wait $a; wait $b
$PY $T/overlay.py apply --overlay release/skeuse-overlay.tar --ios6 $W/ios6 --ios10 $W/ios10_se --stage $W/stage --owners $W/owners.json
mkdir -p work/device; device/build.sh work/device/libA5sTouch.dylib
rm -rf work/device/gpu; $PY device/build_gpu.py $W/ios10_5s work/device/gpu
rm -rf work/device/camera; $PY device/build_camera.py $W/ios10_5s work/device/camera
rm -rf work/device/video; $PY device/build_video.py $W/ios10_5s $W/stage work/device/video
rm -rf work/device/cellular; device/build_cellular.sh $W/stage work/device/cellular
device/build_touchid.sh $W/ios10_5s work/device/touchid
$PY tools/port_rootfs_5s.py --stage $W/stage --ios10 $W/ios10_5s --owners $W/owners.json
cp $W/ios6/usr/lib/dyld $W/stage/usr/lib/dyld   # Apple's original: the 16K-page patch is not needed with 4K pages
$PY -I tools/cache_4k_5s.py $W/stage/System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s $W/ios6/System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s
$PY $T/build_flash_image.py --no-jb --staging "$P/$W/stage" --owners "$P/$W/owners.json" --stock-mount "$P/$W/ios6" --stock-owners "$P/$W/ios6_owners.json" --out "$P/$W/image"
