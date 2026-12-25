# sourced: R CMD... runs CMD on the phone's SSH ramdisk. Picks the 5s when another iPhone is connected too.
. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/platform.sh"
R() {
  if ! port_open 2242; then
    local u; u=$(usb_serial | head -1 || true)
    [ -n "$u" ] || return 1
    bg env USBMUXD_SOCKET_ADDRESS="UNIX:$USBMUX_SOCK" "${IPROXY:-iproxy}" -s 127.0.0.1 -u "$u" 2242:22; sleep 1
  fi
  SSHPASS=alpine "$B/sshpass" -e ssh -F /dev/null -p 2242 -o ConnectTimeout=5 -o ServerAliveInterval=15 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR \
    -o IdentitiesOnly=yes -o PreferredAuthentications=password -o HostKeyAlgorithms=+ssh-rsa root@127.0.0.1 "$@"
}
