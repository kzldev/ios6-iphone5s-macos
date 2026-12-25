/* Stands where iOS 6's VideoToolbox looks for the iPhone 5's decoder (H264H2 / MP4VH2.videodecoder, no such hardware here): registers the A7's own
 * decoder, iOS 10's plug-in talking to AppleVXD393. If that cannot be used, the software one stays in charge.   -DNEW= -DNEWREG= -DOLD= -DREG= */
#include <dlfcn.h>
#include <stddef.h>
#include <unistd.h>
#include <IOKit/IOKitLib.h>
#define S_(x) #x
#define S(x) S_(x)
static int go(const char *file, const char *fn) {
    void *h = dlopen(file, RTLD_NOW); void (*reg)(void) = h ? (void (*)(void))dlsym(h, fn) : NULL;
    if (reg) reg();
    return reg != NULL;
}
__attribute__((visibility("default"))) void REG(void) {
    io_service_t s = IOServiceGetMatchingService(0, IOServiceMatching("AppleVXD393"));
    if (s) IOObjectRelease(s);
    if (s && access("/private/var/tmp/a5s-video-off", F_OK) && go("/System/Library/VideoDecoders/" S(NEW) ".videodecoder", S(NEWREG))) return;
    go("/System/Library/VideoDecoders/" S(OLD) ".videodecoder", S(REG));
}
