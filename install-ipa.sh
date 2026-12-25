#!/bin/bash
# ./install-ipa.sh APP.ipa...: installs IPAs on the booted iOS 6 phone over USB. Needs a 32-bit app without App Store encryption; one without
# any code signature gets an ad-hoc one here first (the kernel starts nothing unsigned).
set -euo pipefail; cd "$(dirname "$0")"; . tools/platform.sh; LD=$TB/ldid
[ $# -gt 0 ] || { sed -n 2,3p "$0"; exit 1; }
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT; bad=0
for f; do
    rm -rf "$D/x"; mkdir "$D/x"; bsdtar -xf "$f" -C "$D/x" --no-same-owner || { bad=1; continue; }
    if r=$(python3 -I tools/ipa_check.py "$D/x"); then
        in="$f"
        if [ -n "$r" ]; then
            echo "$(basename "$f"): no code signature, adding an ad-hoc one"; while IFS= read -r b; do "$LD" -S "$b"; done <<< "$r"
            in="$D/app.ipa"; rm -f "$in"; (cd "$D/x" && bsdtar --format zip -cf "$in" Payload)
        fi
        echo "== $(basename "$f")"; LD_LIBRARY_PATH="$B/lib" DYLD_LIBRARY_PATH="$B/lib" "$B/ideviceinstaller" install "$in" 2>&1 | grep -E 'Complete|ERROR|Could not' || bad=1
    else bad=1; fi
done
exit $bad
