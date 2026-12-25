#!/usr/bin/env python3
"""device/build_camera.py IOS10_ROOT OUT: the iPhone 5s camera out of Skeuse's SE plugin (h6isp_mediacapture.c) and iOS 10.2.1 for iPhone6,1.
Same kernel driver (AppleH6CamIn), other hardware: ISP firmware "athena", 8 MP rear and 1.2 MP front sensors with their own tuning files and
modes. The tables below are H6ISPSetfileSelector and getOutputPresets of the 5s's own H6ISP.mediacapture."""
import glob, gzip, os, subprocess, sys, tempfile
ROOT, OUT = sys.argv[1:]; here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T = here + "/third_party/Skeuse/tools/ondevice"
S = "System/Library/"; D = OUT + "/" + S + "MediaCapture/H6ISP"; os.makedirs(D, exist_ok=True)
SETFILES = (("IMX164_setfile_8121_01XX", 0x6e000, 0x3438), ("IMX164_setfile_8122_01XX", 0x72000, 0x3438), ("IMX149_setfile_8721_01XX", 0xdf000, 0x33d8),
            ("IMX149_setfile_8723_01XX", 0xe3000, 0x33d8), ("OV9760_setfile_4413_02XX", 0x110000, 0x38d0), ("OV9760_setfile_4441_02XX", 0x114000, 0x38d0),
            ("OV9762_setfile_7151_01XX", 0xef000, 0xa7f4), ("OV9762_setfile_7152_01XX", 0xfa000, 0xa7f4), ("OV9762_setfile_7153_01XX", 0x105000, 0xa7f4))
b = open(f"{ROOT}/{S}MediaCapture/H6ISP.mediacapture", "rb").read()
for n, o, l in SETFILES:
    assert b[o:o+2] == bytes.fromhex(n.split("_")[2]), f"{n}: not the 10.2.1 H6ISP.mediacapture"; open(f"{D}/{n}.bin", "wb").write(b[o:o+l])
open(D + "/adc-athena.bin", "wb").write(gzip.open(f"{ROOT}/{S}PrivateFrameworks/H6ISPServices.framework/adc-athena.bin.gz").read())

s = open(T + "/h6isp_mediacapture.c").read()
def sub(a, c, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a); s = s.replace(a, c)
def body(head, new):                      # replace one whole function
    global s
    i = s.index(head); j = s.index("\n}\n", i) + 3; s = s[:i] + new + s[j:]
sub("adc-poseidon.bin", "adc-athena.bin")
sub("s_in[1] = (uint64_t)fw_len;\n        s_in[2] = 0;", "s_in[1] = (uint64_t)fw_len;\n        s_in[2] = 0x11; /* device tree isp/sensor-type of N51 */")
body("static const char *pick_setfile(", '''static const char *pick_setfile(uint32_t sensor, uint16_t mod_id, size_t *out_exact_len) {
    switch (sensor) {
    case 0x164:  *out_exact_len = 0x3438; return (mod_id >> 4) == 2 ? "IMX164_setfile_8122_01XX.bin" : "IMX164_setfile_8121_01XX.bin";
    case 0x149:  *out_exact_len = 0x33d8; return mod_id == 3 ? "IMX149_setfile_8723_01XX.bin" : "IMX149_setfile_8721_01XX.bin";
    case 0x9760: *out_exact_len = 0x38d0; return mod_id == 3 ? "OV9760_setfile_4413_02XX.bin" : "OV9760_setfile_4441_02XX.bin";
    case 0x9762: *out_exact_len = 0xa7f4; return (mod_id >> 4) == 3 ? "OV9762_setfile_7153_01XX.bin" : (mod_id >> 4) == 2 ? "OV9762_setfile_7152_01XX.bin" : "OV9762_setfile_7151_01XX.bin";
    }
    return NULL;
}
''')
sub("    const char *sf_name = pick_setfile(st->channel, mod_id, sf_var, &exact_len);\n", '''    const char *sf_name = pick_setfile(sensor_id, mod_id, &exact_len);
    if (!sf_name) { h6log("[h6isp] ch=%u: no tuning file for sensor 0x%04x\\n", st->channel, sensor_id); return -1; }
''')
body("static void choose_isp_preset(", '''static void choose_isp_preset(uint32_t sensor, uint32_t out_w, uint32_t out_h, H6ISPPreset *p) {
    memset(p, 0, sizeof(*p));
    int wide = out_w * 100 > out_h * 155;
    if (sensor == 0x9760) {               /* front, 1472x960 */
        p->cfg_idx = wide; p->sc_crop_w = wide ? 1472 : 1280; p->sc_crop_h = wide ? 828 : 960;
    } else if (sensor == 0x9762) {        /* front, 1376x960 */
        p->cfg_idx = wide; p->sc_crop_w = wide ? 1376 : 1280; p->sc_crop_h = wide ? 776 : 960;
    } else if (out_w == 3264) {           /* rear, every pixel */
        p->cfg_idx = 0; p->sc_crop_w = 3264; p->sc_crop_h = 2448;
    } else if (!wide) {                   /* rear, binned 2x2 */
        p->cfg_idx = 2; p->sc_crop_w = 1632; p->sc_crop_h = 1224;
    } else {
        p->cfg_idx = 1; p->sc_crop_w = sensor == 0x149 ? 3072 : 3264; p->sc_crop_h = sensor == 0x149 ? 1728 : 1836;
    }
}
''')
sub("choose_isp_preset(st->channel, out_w, out_h, &preset);", "choose_isp_preset(st->hw_sensor_id, out_w, out_h, &preset);")
sub("bool still = sw == 4032 && sh == 3024 && w == 3264 && h == 2448;", "bool still = false; /* sensor and photo are both 3264x2448 */")
s = s.replace("4032", "3264").replace("3024", "2448")
if os.environ.get("REAR_ROTATE180") != "1":
    body("static int rear_needs_rotate180(", "static int rear_needs_rotate180(void) {\n    return 0;\n}\n")
TH = os.environ.get("THEOS", os.path.expanduser("~/theos")); B = (TH + "/toolchain/darwin/arm64/bin/" if os.path.isdir(TH + "/toolchain/darwin/arm64/bin") else TH + "/toolchain/linux/iphone/bin/")
with tempfile.TemporaryDirectory() as t:
    src = t + "/h6isp_5s.c"; open(src, "w").write(s); out = f"{OUT}/{S}MediaCapture/H6ISP.mediacapture"
    subprocess.run([B + "clang", "-target", "armv7s-apple-ios6.0", "-O2", "-marm", "-fno-stack-protector", "-w", "-I", T, "-c", src, "-o", t + "/o.o"], check=True)
    subprocess.run([B + "ld", "-arch", "armv7s", "-dylib", "-ios_version_min", "6.0", "-install_name", f"/{S}MediaCapture/H6ISP.mediacapture",
                    "-exported_symbol", "_H6ISPCaptureDeviceCreate", "-o", out, t + "/o.o", T + "/tbd/libSystem.tbd"], check=True, stderr=subprocess.DEVNULL)
    subprocess.run([B + "ldid", "-S", out], check=True)
print("camera:", ", ".join(sorted(os.listdir(D))))
