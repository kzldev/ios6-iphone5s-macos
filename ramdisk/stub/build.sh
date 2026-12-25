#!/bin/bash
# build.sh STOCK_DYLD OUT: put the stub in dyld's __TEXT tail (0x20740..0x21000) and route __dyld_start through it.
set -euo pipefail; H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; P=arm-none-eabi-
${P}gcc -Os -mcpu=cortex-a9 -mthumb -marm -mthumb -ffreestanding -fPIE -mpic-data-is-text-relative -fno-jump-tables -fno-builtin -fno-tree-loop-distribute-patterns -mfloat-abi=soft -nostdlib -Wall -T "$H/stub.ld" -Wl,--build-id=none "$H/start.S" "$H/stub.c" -o "$T/s.elf"
${P}objcopy -O binary "$T/s.elf" "$T/s.bin"; cp "$T/s.elf" "$H/stub.elf"
python3 -I - "$1" "$2" "$T/s.bin" <<'PY'
import sys, struct
d = bytearray(open(sys.argv[1], "rb").read()); s = open(sys.argv[3], "rb").read(); print("stub bytes", len(s), "of", 0x21000 - 0x20740)
assert len(s) <= 0x21000 - 0x20740 and not any(d[0x20740:0x21000]); assert d[0x1028:0x102c] == bytes.fromhex("0d80a0e1")
d[0x20740:0x20740+len(s)] = s; struct.pack_into("<I", d, 0x1028, 0xea000000 | ((0x20740 - 0x1028 - 8) >> 2)); open(sys.argv[2], "wb").write(d)
PY
