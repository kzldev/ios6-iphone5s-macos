/* Show a test picture through iOS 6's own IOMobileFramebuffer/IOSurface, the path QuartzCore uses.
   Checks: swap struct translation (sel 5), default surface (sel 3), scanout addresses (bands = wrong), stride, colours. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <unistd.h>
#include <mach/mach_time.h>
typedef const void *CFT; typedef struct { float w, h; } Size; typedef struct { float x, y, w, h; } Rect; typedef struct fb *FB; typedef struct sf *SF;
extern const char kCFTypeDictionaryKeyCallBacks[], kCFTypeDictionaryValueCallBacks[];
extern CFT CFDictionaryCreateMutable(CFT, long, const void *, const void *), CFNumberCreate(CFT, long, const void *); extern void CFDictionarySetValue(CFT, CFT, CFT);
extern CFT kIOSurfaceIsGlobal, kIOSurfaceWidth, kIOSurfaceHeight, kIOSurfacePixelFormat, kIOSurfaceBytesPerElement, kIOSurfaceBytesPerRow, kIOSurfaceAllocSize, kCFBooleanTrue;
extern SF IOSurfaceCreate(CFT); extern int IOSurfaceLock(SF, uint32_t, uint32_t *), IOSurfaceUnlock(SF, uint32_t, uint32_t *); extern void *IOSurfaceGetBaseAddress(SF);
extern size_t IOSurfaceGetBytesPerRow(SF), IOSurfaceGetWidth(SF), IOSurfaceGetHeight(SF); extern uint32_t IOSurfaceGetID(SF);
extern int IOMobileFramebufferGetMainDisplay(FB *), IOMobileFramebufferGetDisplaySize(FB, Size *), IOMobileFramebufferGetLayerDefaultSurface(FB, int, SF *);
extern int IOMobileFramebufferSwapBegin(FB, int *), IOMobileFramebufferSwapSetLayer(FB, int, SF, Rect, Rect, uint32_t), IOMobileFramebufferSwapEnd(FB), IOMobileFramebufferSwapWait(FB, int, uint32_t);
extern void *IOServiceMatching(const char *); extern unsigned IOServiceGetMatchingService(unsigned, void *); extern int IOServiceOpen(unsigned, unsigned, unsigned, unsigned *), IOObjectGetClass(unsigned, char *); extern unsigned mach_task_self_;
#define P(...) do { printf(__VA_ARGS__); fflush(stdout); } while (0)
static int W, H;
static void num(CFT d, CFT k, int v) { CFDictionarySetValue(d, k, CFNumberCreate(0, 3, &v)); }
static SF mk(void) {
    CFT d = CFDictionaryCreateMutable(0, 0, kCFTypeDictionaryKeyCallBacks, kCFTypeDictionaryValueCallBacks); int row = (W * 4 + 63) & ~63;
    num(d, kIOSurfaceWidth, W); num(d, kIOSurfaceHeight, H); num(d, kIOSurfacePixelFormat, 0x42475241 /* BGRA */); num(d, kIOSurfaceBytesPerElement, 4);
    num(d, kIOSurfaceBytesPerRow, row); num(d, kIOSurfaceAllocSize, (row * H + 0xfff) & ~0xfff); CFDictionarySetValue(d, kIOSurfaceIsGlobal, kCFBooleanTrue);
    return IOSurfaceCreate(d);
}
/* white 4 px frame; top: red, green, blue, white bars; middle: grey ramp and a diagonal; bottom: two-colour checker; box moves with f */
static void draw(SF s, int f) {
    IOSurfaceLock(s, 0, 0); uint8_t *b = IOSurfaceGetBaseAddress(s); size_t r = IOSurfaceGetBytesPerRow(s);
    static const uint32_t bar[4] = { 0xffff0000, 0xff00ff00, 0xff0000ff, 0xffffffff }; int bx = (f * 8) % (W - 100);
    for (int y = 0; y < H; y++) { uint32_t *p = (uint32_t *)(b + y * r); for (int x = 0; x < W; x++) {
        uint32_t c; int g = x * 255 / W;
        if (y < H / 3) c = bar[x * 4 / W]; else if (y < 2 * H / 3) c = 0xff000000 | g * 0x10101; else c = ((x >> 5) ^ (y >> 5)) & 1 ? 0xffff8000 : 0xff004080;
        int d = x - y * W / H; if (d > -3 && d < 3) c = 0xffff00ff;
        if (y > H / 2 - 50 && y < H / 2 + 50 && x >= bx && x < bx + 100) c = 0xffffff00;
        if (x < 4 || y < 4 || x >= W - 4 || y >= H - 4) c = 0xffffffff;
        p[x] = c; } }
    IOSurfaceUnlock(s, 0, 0);
}
static int show(FB fb, SF s, int w, int h, int *waited) {
    int t = 0, a = IOMobileFramebufferSwapBegin(fb, &t); Rect q = { 0, 0, w, h };
    int b = IOMobileFramebufferSwapSetLayer(fb, 0, s, q, q, 0), c = IOMobileFramebufferSwapEnd(fb); *waited = c ? 0 : IOMobileFramebufferSwapWait(fb, t, 0);
    if (a || b || c) P("  swap %d: begin %x set %x end %x wait %x\n", t, a, b, c, *waited);
    return a ? a : b ? b : c;
}
int main(void) {
    FB fb = 0; Size z = { 0, 0 }; SF def = 0, s[2]; int e, w, bad = 0;
    P("\n[fbtest] iOS 6 display path\n"); e = IOMobileFramebufferGetMainDisplay(&fb); P(" main display %x %p\n", e, (void *)fb); 
    static const char *const cls[] = { "IOPlatformExpertDevice", "IOMobileFramebuffer", "AppleCLCD", "IOSurfaceRoot", "IOHIDEventService" };
    for (int i = 0; i < 5; i++) { char n[128] = "-"; unsigned c = 0, v = IOServiceGetMatchingService(0, IOServiceMatching(cls[i])); int o = -1; if (v) { IOObjectGetClass(v, n); if (i == 1 || i == 3) o = IOServiceOpen(v, mach_task_self_, 0, &c); }
        P("  %s: %x class %s open %x\n", cls[i], v, n, o); }
    if (e || !fb) return 1;
    e = IOMobileFramebufferGetDisplaySize(fb, &z); W = z.w; H = z.h; P(" size %x %dx%d\n", e, W, H); if (W < 200 || H < 200) return 2;
    e = IOMobileFramebufferGetLayerDefaultSurface(fb, 0, &def); P(" default surface %x %p\n", e, (void *)def);
    for (int i = 0; i < 2; i++) { s[i] = mk(); if (!s[i]) { P(" IOSurfaceCreate failed\n"); return 3; } P(" surface id %u row %u base %p\n", IOSurfaceGetID(s[i]), (unsigned)IOSurfaceGetBytesPerRow(s[i]), IOSurfaceGetBaseAddress(s[i])); }
    P(" picture in 10 s, for ~25 s: take a photo of it\n"); sleep(10); draw(s[0], 0);
    e = show(fb, s[0], W, H, &w); sleep(15);
    mach_timebase_info_data_t tb; mach_timebase_info(&tb); uint64_t t0 = mach_absolute_time(); int n = 0;
    for (; n < 120 && !e; n++) { draw(s[n & 1], n); int k = show(fb, s[n & 1], W, H, &w); bad += k || w; }
    unsigned ms = (unsigned)((mach_absolute_time() - t0) * tb.numer / tb.denom / 1000000); sleep(3);
    int back = def ? show(fb, def, IOSurfaceGetWidth(def), IOSurfaceGetHeight(def), &w) : -1;
    P("[fbtest] first swap %x, %d frames in %u ms, bad %d, text back %x\n", e, n, ms, bad, back); return e || bad;
}
