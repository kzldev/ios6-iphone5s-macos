#!/bin/bash
# usbmuxd has to be our own instance to see the SSH ramdisk, which has no lockdownd.
#   ./usb-ssh.sh        switch (Linux: asks for the sudo password)        ./usb-ssh.sh undo   back to normal
set -euo pipefail
. "$(cd "$(dirname "$0")" && pwd)/tools/platform.sh"
if [ "$(uname -s)" = Darwin ]; then
  # No root needed: a private usbmuxd on our own socket (no lockdownd preflight); iproxy is pointed at it by tools/platform.sh.
  if [ "${1:-}" = undo ]; then
    pkill -f "usbmuxd.*$USBMUX_SOCK" || true; echo "private usbmuxd stopped"; exit 0
  fi
  pgrep -f "usbmuxd.*$USBMUX_SOCK" >/dev/null && { echo "already switched"; exit 0; }
  "$B/usbmuxd" -pf -S "$USBMUX_SOCK" -P /tmp/a5s-usbmuxd.pid >/tmp/a5s-usbmuxd.log 2>&1 </dev/null &
  sleep 2
  pgrep -f "usbmuxd.*$USBMUX_SOCK" >/dev/null && echo "usbmuxd switched" || { echo "usbmuxd did not start"; exit 1; }
  exit 0
fi
if [ "${1:-}" = undo ]; then
    sudo pkill -f "$B/usbmuxd" || true; sleep 1
    sudo launchctl kickstart -k system/com.apple.usbmuxd 2>/dev/null || true; echo "normal usbmuxd is back"; exit 0
  fi
  pgrep -f "$B/usbmuxd" >/dev/null && { echo "already switched"; exit 0; }
  sudo pkill -x usbmuxd || true; sleep 1
  sudo "$B/usbmuxd" -pf >/tmp/a5s-usbmuxd.log 2>&1 &
  sleep 2
  pgrep -f "$B/usbmuxd" >/dev/null && echo "usbmuxd switched" || { echo "usbmuxd did not start"; exit 1; }
  exit 0
fi
if [ "${1:-}" = undo ]; then sudo pkill -x usbmuxd || true; sleep 1; sudo systemctl start usbmuxd; echo "normal usbmuxd is back"; exit 0; fi
pgrep -af '^(/usr/bin/)?usbmuxd .*--no-preflight' >/dev/null && { echo "already switched"; exit 0; }
sudo systemctl stop usbmuxd; sleep 1; sudo pkill -x usbmuxd || true; sudo /usr/bin/usbmuxd --no-preflight --user usbmux; sleep 2
pgrep -af 'usbmuxd .*--no-preflight' >/dev/null && echo "usbmuxd switched" || { echo "usbmuxd did not start"; exit 1; }
