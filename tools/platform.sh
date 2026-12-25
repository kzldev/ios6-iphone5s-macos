# sourced: host tool paths and small shims shared by the scripts, so they run on Linux and macOS.
K=${KIT:-$HOME/Legacy-iOS-Kit}; TH=${THEOS:-$HOME/theos}
# USBMUX_SOCK: on macOS our own usbmuxd runs without root on this socket, so iproxy and friends must be pointed at it.
USBMUX_SOCK=${USBMUX_SOCK:-/tmp/a5s-usbmuxd.sock}
if [ "$(uname -s)" = Darwin ]; then B=$K/bin/macos; TB=$TH/toolchain/darwin/arm64/bin
else B=$K/bin/linux/x86_64; TB=$TH/toolchain/linux/iphone/bin; fi
# port_open N: something is listening on TCP port N on this machine
port_open() { if [ "$(uname -s)" = Darwin ]; then lsof -nP -iTCP:"$1" -sTCP:LISTEN >/dev/null 2>&1; else ss -ltn | grep -q ":$1 "; fi; }
# mfi_check: on Linux the apple_mfi_fastcharge module breaks USB while loaded
mfi_check() { [ "$(uname -s)" = Linux ] || return 0; lsmod | grep -q '^apple_mfi_fastcharge' && { echo "run: sudo modprobe -r apple_mfi_fastcharge"; exit 1; }; return 0; }
# usb_serial: USB serial of the Apple device in Recovery / ramdisk mode (05ac:0601) = the UDID iproxy -u wants
usb_serial() {
  if [ "$(uname -s)" = Darwin ]; then
    ioreg -r -c IOUSBHostDevice -l -w 0 | awk '/<class IOUSBHostDevice/{if(v==1452&&b==1537&&s!=""){print s; f=1; exit} v=b=s=""; next} /"idVendor" = /{v=$NF} /"bcdDevice" = /{b=$NF} /"USB Serial Number" = /{s=$NF; gsub(/"/,"",s)} END{if(!f&&v==1452&&b==1537&&s!="")print s}'
  else
    local d; for d in /sys/bus/usb/devices/*; do [ "$(cat "$d/idVendor" 2>/dev/null)" = 05ac ] && [ "$(cat "$d/bcdDevice" 2>/dev/null)" = 0601 ] && cat "$d/serial" && return 0; done
  fi
}
# bg CMD...: start a background helper that outlives the shell that started it (no setsid on macOS)
bg() { if command -v setsid >/dev/null 2>&1; then setsid "$@" >/dev/null 2>&1 </dev/null & else "$@" >/dev/null 2>&1 </dev/null & fi; }
