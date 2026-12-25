#!/bin/sh
# iPhone 5s must already be in the pongoOS shell (USB 05ac:4141).
set -e
D="$(cd "$(dirname "$0")" && pwd)"; S="$D/../third_party/PongoOS/scripts"
python3 "$S/module_load.py" "$D/build/a32probe"; sleep 1
python3 "$S/fetch_stdout.py"
python3 "$S/issue_cmd.py" a32probe; sleep 1
python3 "$S/fetch_stdout.py"
