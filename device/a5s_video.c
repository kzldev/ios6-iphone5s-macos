/* libA5sVideo.dylib: what iOS 10's H.264 and MPEG-4 decoder plug-ins call and iOS 6 does not have. device/build_video.py */
#include <CoreFoundation/CoreFoundation.h>
#define X __attribute__((visibility("default")))
X const CFStringRef kCMSampleAttachmentKey_BytesOfClearDataCount = CFSTR("BytesOfClearDataCount");
X const CFStringRef kCMSampleAttachmentKey_CryptorInitializationVector = CFSTR("CryptorInitializationVector");
X const CFStringRef kVTDecompressionPropertyKey_EnableIOFenceDecode = CFSTR("EnableIOFenceDecode");
X int FigSignalErrorAt2(int err) { return err; }
/* only encrypted streams get here: refused */
X int FigH264Bridge_CreateHLSfMP4ParsingInfoFromAVCCData(void) { return -12911; }
X int FigH264Bridge_LocateSliceHeaderForHLSfMP4EncryptableNAL(void) { return -12911; }
X void FigH264Bridge_HLSfMP4ParsingInfoDestroy(void *p) {}
X void *voucher_copy(void) { return 0; }
X void *voucher_adopt(void *v) { return 0; }
X void os_release(void *o) { if (o) CFRelease(o); }
