#!/usr/bin/env python3
"""vdpack.py VIDEO OUT N: first N pictures of an H.264 file for probe/vdtest.c, and OUT.sum: the checksum ffmpeg's decoder gives for each picture"""
import struct, subprocess, sys, zlib
v, o, n = sys.argv[1], sys.argv[2], sys.argv[3]; ff = ["ffmpeg", "-v", "error", "-i", v, "-frames:v", n, "-an"]
b = subprocess.run([*ff, "-c", "copy", "-bsf:v", "h264_mp4toannexb,h264_metadata=aud=insert", "-f", "h264", "-"], capture_output=True, check=True).stdout
w, h = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", v], capture_output=True, text=True).stdout.strip().strip(",").split(","))
nal = [x.rstrip(b"\0") for x in b.replace(b"\0\0\0\1", b"\0\0\1").split(b"\0\0\1")[1:]]; sps = pps = None; au = []
for x in nal:
    t = x[0] & 31
    if t == 9: au.append(b"")
    elif t == 7: sps = sps or x
    elif t == 8: pps = pps or x
    else: au[-1] += struct.pack(">I", len(x)) + x
c = b"\1" + sps[1:4] + b"\xff\xe1" + struct.pack(">H", len(sps)) + sps + b"\1" + struct.pack(">H", len(pps)) + pps
open(o, "wb").write(struct.pack("<4I", 0x61766331, w, h, len(c)) + c + b"".join(struct.pack("<I", len(a)) + a for a in au))
raw = subprocess.run([*ff, "-f", "rawvideo", "-pix_fmt", "nv12", "-"], capture_output=True, check=True).stdout; z = w * h * 3 // 2
open(o + ".sum", "w").writelines(f"S {zlib.adler32(raw[i:i+z]):08x}\n" for i in range(0, len(raw), z)); print(w, h, len(au), "samples", len(raw) // z, "pictures")
