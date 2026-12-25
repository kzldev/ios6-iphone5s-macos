#!/bin/bash
# Rebuild boot/kernel.stage{1,2,3}.img4 from the stock 5s 10.2.1 kernel and the Skeuse patches.
set -euo pipefail
cd "$(cd "$(dirname "$0")" && pwd)"; . tools/platform.sh
export PYTHONPATH=$(echo venv/lib/python3*/site-packages)
venv/bin/python tools/make_n51.py
venv/bin/python tools/make_nosep.py
for s in 1 2; do venv/bin/python tools/audit_refs.py work/v2/n51.stage$s.raw; done   # every pointer/branch the patches add
for s in 1 2 3; do venv/bin/python - $s <<'PY'
import pyimg4, sys
s=sys.argv[1]; raw=open(f"work/v2/n51.stage{s}.raw","rb").read(); kpp=open("work/v2/kpp.bin","rb").read()
stock=pyimg4.IM4P(open("work/fw/n51_kernelcache.release.n51","rb").read())
if raw.endswith(kpp): raw=raw[:-len(kpp)]
p=pyimg4.IM4P(fourcc="rkrn", description=stock.description, payload=raw); p.payload.compress(pyimg4.Compression.LZSS); p.payload.extra=kpp
open(f"boot/kernel.stage{s}.im4p","wb").write(p.output())
q=pyimg4.IM4P(open(f"boot/kernel.stage{s}.im4p","rb").read()); e=q.payload.extra; q.payload.decompress(); d=bytes(q.payload.data)
if d.endswith(kpp) and not raw.endswith(kpp): d=d[:-len(kpp)]
assert d==raw and bytes(e)==kpp, "round trip failed"; print(f"stage{s}: packed, round trip and KPP OK", q.fourcc, len(raw), len(kpp))
PY
"$B/img4" -i boot/kernel.stage$s.im4p -o boot/kernel.stage$s.img4 -M "$K/resources/sshrd/IM4M7" -T rkrn; done
