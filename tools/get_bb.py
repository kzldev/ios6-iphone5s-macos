#!/usr/bin/env python3
"""get_bb.py INFO MANIFEST BBFW OUTDIR [--send]: Apple's signature for the iPhone 5s modem firmware.
INFO is the output of `a5s_bbload info|nonce|sign` on the phone; the ECID is read from the environment variable ECID.
Without --send nothing leaves the computer: the request is built, checked and shown with the private numbers hidden.
With --send Apple gets: ECID, modem serial, modem chip and certificate id, the nonce if INFO has one. OUTDIR gets signed images and bbticket.der."""
import sys, os, plistlib, zipfile, hashlib, uuid, urllib.request, struct, ssl
ROOT = "b0b1730ecbc7ff4505142c49f1295e6eda6bcaed7e2c68c5be91b5a11001f024"      # SHA-256 of "Apple Root CA": Apple's signing server uses it, Linux does not ship it
def apple_tls():
    c = urllib.request.urlopen("https://www.apple.com/appleca/AppleIncRootCertificate.cer", timeout=20).read()
    assert hashlib.sha256(c).hexdigest() == ROOT, "this is not Apple's root certificate"
    return ssl.create_default_context(cadata=c)
def info(p):
    d = {}
    for l in open(p):
        k, v = l.split(); d[k] = bytes.fromhex(v)
    return d
def request(i, ident, ecid):
    s, c, h = i["serial"], i["chipid"], i["pkhash"]
    assert s[:2] == b"\x16\x20" and c[:2] == b"\x17\x00" and h[:2] == b"\x18\x01", "unexpected answer from the modem"
    chip = struct.unpack_from("<Q", c, 3)[0] >> 32 & 0xffffffff
    want = int(ident["BbChipID"], 16); assert chip == want, f"modem chip {chip:#x}, the manifest is for {want:#x}"
    num = lambda k: int(ident[k], 16)
    r = {"@HostPlatformInfo": "mac", "@VersionInfo": "libauthinstall-850.0.2", "@UUID": str(uuid.uuid4()).upper(), "@BBTicket": True,
         "ApECID": ecid, "ApBoardID": num("ApBoardID"), "ApChipID": num("ApChipID"), "ApSecurityDomain": num("ApSecurityDomain"), "ApProductionMode": True, "UniqueBuildID": ident["UniqueBuildID"],
         "BbChipID": chip, "BbGoldCertId": int.from_bytes(h[3:7], "big"), "BbSNUM": s[2:6][::-1],      # the boot ROM sends it with the low byte first
         "BbProvisioningManifestKeyHash": ident["BbProvisioningManifestKeyHash"], "BbActivationManifestKeyHash": ident["BbActivationManifestKeyHash"],
         "BasebandFirmware": {k: v for k, v in ident["Manifest"]["BasebandFirmware"].items() if k != "Info"}}
    if "manifestquery" in i: r["BbNonce"] = i["manifestquery"][12:32]
    return r
def stitch(img, blob):
    assert 0 < len(blob) < len(img); return img[:-len(blob)] + blob      # signature and certificates are the last part of the image
if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--send"]; i = info(a[0]); m = plistlib.load(open(a[1], "rb")); z = zipfile.ZipFile(a[2])
    ident = next(b for b in m["BuildIdentities"] if b["Info"]["DeviceClass"] == "n51ap")
    ecid = os.environ.get("ECID", ""); r = request(i, ident, int(ecid, 0) if ecid else 0)
    fw = ident["Manifest"]["BasebandFirmware"]
    for n, k in (("rpm.mbn", "RPM"), ("sbl2.mbn", "SBL2"), ("apps.mbn", "APPS"), ("dsp1.mbn", "DSP1"), ("dsp2.mbn", "DSP2"), ("dsp3.mbn", "DSP3")):
        d = z.read(n); h = fw[k + "-DownloadDigest"]; print(f"{n}: {'matches the manifest' if hashlib.sha1(d).digest() == h else 'digest is not a plain SHA-1 of the file'}")
    hide = {"ApECID", "BbSNUM", "@UUID", "BbNonce"}
    for k, v in r.items(): print(f"  {k} = {'<hidden>' if k in hide else (v.hex() if isinstance(v, bytes) else (sorted(v) if isinstance(v, dict) else v))}")
    if "--send" not in sys.argv: print("dry run: nothing was sent"); sys.exit(0)
    assert ecid, "set ECID"
    q = urllib.request.Request("https://gs.apple.com/TSS/controller?action=2", plistlib.dumps(r), {"Content-Type": 'text/xml; charset="utf-8"', "User-Agent": "InetURL/1.0"})
    t = urllib.request.urlopen(q, timeout=40, context=apple_tls()).read().decode("utf-8", "replace"); head, _, body = t.partition("&REQUEST_STRING="); print("Apple:", head[:200])
    if not body: sys.exit(1)
    p = plistlib.loads(body.encode()); os.umask(0o077); os.makedirs(a[3], exist_ok=True); b = p.get("BasebandFirmware", {}); print("answer has", sorted(p), sorted(b))
    for n in ("sbl1", "restoresbl1", "sbl2", "rpm", "apps", "dsp1", "dsp2", "dsp3"):
        d = z.read(n + ".mbn"); k = {"sbl1": "SBL1-Blob", "restoresbl1": "RestoreSBL1-Blob"}.get(n)
        if k in b: d = stitch(d, b[k]); print(f"{n}: signed ({len(b[k])} bytes)")
        open(os.path.join(a[3], n + ".mbn"), "wb").write(d)
    if "BBTicket" in p: open(os.path.join(a[3], "bbticket.der"), "wb").write(p["BBTicket"]); print("bbticket:", len(p["BBTicket"]), "bytes")
