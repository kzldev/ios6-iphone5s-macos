#!/usr/bin/env python3
"""Decrypt the iOS 6.1.4 root filesystem from the IPSW with its published key."""
import os, plistlib, re, shutil, sys, zipfile
sys.path.insert(0, "third_party/Skeuse/tools"); import vfdecrypt
key = re.search(r"RootFSKey\s*=\s*([0-9a-f]{72})", open("third_party/Skeuse/docs/keys_6.1.4_iPhone5,1.txt").read())[1]
with zipfile.ZipFile("ipsw/iPhone5,1_6.1.4_10B350.ipsw") as z:
    n = plistlib.loads(z.read("Restore.plist"))["SystemRestoreImages"]["User"]; print("rootfs", n, flush=True)
    with z.open(n) as s, open("work/rootfs/enc.dmg", "wb") as d: shutil.copyfileobj(s, d, 1 << 22)
vfdecrypt.decrypt_dmg("work/rootfs/enc.dmg", "work/rootfs/ios6.dmg", key); os.remove("work/rootfs/enc.dmg"); print("decrypted", os.path.getsize("work/rootfs/ios6.dmg"))
