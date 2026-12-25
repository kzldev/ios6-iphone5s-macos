import sys
from remotezip import RemoteZip
u="http://appldnld.apple.com/ios10.2.1/031-96803-20170112-6151BFBE-D81D-11E6-8553-F701D55B5B9D/iPhone_4.7_10.2.1_14D27_Restore.ipsw"
with RemoteZip(u) as z: open(sys.argv[1],"wb").write(z.read("kernelcache.release.n71"))
