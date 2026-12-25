#!/usr/bin/env python3
"""carrier_bundle.py OUT_DIR [--data]: carrier settings for networks Apple never made a bundle for (their name is just "Carrier" otherwise).
--data also writes the access point for mobile internet."""
import os, plistlib, sys
NETS = {"Beeline_kz": ("40101", "Beeline", ("BeeLine KZ", "Beeline KZ", "BEELINE KZ", "Beeline"), "internet.beeline.kz", "@internet.beeline", "")}   # access point: mobile-broadband-provider-info
out, data = sys.argv[1], "--data" in sys.argv
for n, (plmn, name, shown, apn, user, pw) in NETS.items():
    d = f"{out}/{n}.bundle"; os.makedirs(d, exist_ok=True); none = {"apn": "", "username": "", "password": "", "type-mask": 0}
    w = lambda f, p: plistlib.dump(p, open(f"{d}/{f}", "wb"))
    w("Info.plist", dict(CFBundleIdentifier="com.apple." + n, CFBundleName=n, CFBundleExecutable=n, CFBundlePackageType="BNDL", CFBundleSignature="????", CFBundleVersion="1.0", CFBundleShortVersionString="1.0", CFBundleInfoDictionaryVersion="6.0", CFBundleDevelopmentRegion="English", CFBundleDeviceFamily="iPhone", CFBundleIconFile=""))
    w("version.plist", dict(BuildVersion="1", CFBundleShortVersionString="1.0", CFBundleVersion="1.0", ProjectName=n))
    w("carrier.plist", dict(CarrierName=name, SupportedSIMs=[plmn], StatusBarImages=[dict(CarrierName=s, StatusBarCarrierName=name, AllowPrefixMatching=True) for s in shown],
        AllowEDGEEditing=True, APNEditabilityTypemask=53, SupportsNITZ=True, ShowTTY=False, VisualVoicemailServiceName="none", MandatoryVerify={"SIMs": []},
        apns=[{"apn": apn, "username": user, "password": pw, "type-mask": 49} if data else none, none, none]))
    if os.path.lexists(f"{out}/{plmn}"): os.remove(f"{out}/{plmn}")
    os.symlink(n + ".bundle", f"{out}/{plmn}"); print(n, plmn, "with mobile internet" if data else "name only")
