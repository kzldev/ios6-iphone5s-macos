/* vdtest FILE [v]: decodes an elementary dump (tools/vdpack.py) through iOS 6's VideoToolbox; prints a checksum of every picture's visible pixels */
#include <CoreFoundation/CoreFoundation.h>
#include <CoreMedia/CoreMedia.h>
#include <CoreVideo/CoreVideo.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/time.h>
static int W, H, got, bad; static uint32_t fmt; static double first, last;
static double now(void) { struct timeval t; gettimeofday(&t, 0); return t.tv_sec * 1e3 + t.tv_usec / 1e3; }
static uint32_t adler(uint32_t s, const uint8_t *p, int n) { uint32_t a = s & 0xffff, b = s >> 16; for (int i = 0; i < n; i++) { a += p[i]; if (a >= 65521) a -= 65521; b += a; if (b >= 65521) b -= 65521; } return b << 16 | a; }
static int quiet; static const char *dump;
static void out(void *rc, void *fr, OSStatus st, uint32_t info, CVImageBufferRef img, CMTime pts, CMTime dur) {
    if (st || !img) { if (bad++ < 5) printf("picture %d: status %d info %u\n", (int)fr, (int)st, info); return; }
    last = now(); if (!got++) { first = last; fmt = CVPixelBufferGetPixelFormatType(img); printf("format %c%c%c%c %zux%zu row %zu surface %d\n", fmt >> 24, fmt >> 16, fmt >> 8, fmt, CVPixelBufferGetWidth(img), CVPixelBufferGetHeight(img), CVPixelBufferGetBytesPerRowOfPlane(img, 0), CVPixelBufferGetIOSurface(img) != NULL); }
    if (quiet) return;
    CVPixelBufferLockBaseAddress(img, 1); uint32_t s = 1; FILE *f = dump && got == 1 ? fopen(dump, "wb") : NULL;
    for (int p = 0; p < 2; p++) for (int y = 0; y < (p ? H / 2 : H); y++) { const uint8_t *r = (uint8_t *)CVPixelBufferGetBaseAddressOfPlane(img, p) + y * CVPixelBufferGetBytesPerRowOfPlane(img, p); s = adler(s, r, W); if (f) fwrite(r, 1, W, f); }
    if (f) fclose(f);
    CVPixelBufferUnlockBaseAddress(img, 1); printf("S %08x\n", s);
}
int main(int c, char **v) {
    setvbuf(stdout, 0, _IOLBF, 0); FILE *f = fopen(v[1], "rb"); uint32_t h[4]; if (!f || fread(h, 4, 4, f) != 4) return 1;
    quiet = c > 2 && v[2][0] == 'q'; dump = c > 2 && !quiet ? v[2] : 0; W = h[1]; H = h[2]; uint8_t *x = malloc(h[3]); fread(x, 1, h[3], f);
    CFDataRef d = CFDataCreate(0, x, h[3]); CFStringRef k = h[0] == 'avc1' ? CFSTR("avcC") : CFSTR("esds");
    CFDictionaryRef a = CFDictionaryCreate(0, (const void **)&k, (const void **)&d, 1, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
    CFStringRef k2 = CFSTR("SampleDescriptionExtensionAtoms"); CFDictionaryRef e = CFDictionaryCreate(0, (const void **)&k2, (const void **)&a, 1, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
    CMFormatDescriptionRef fd; printf("format description %d\n", (int)CMVideoFormatDescriptionCreate(0, h[0], W, H, e, &fd));
    void *vt = dlopen("/System/Library/PrivateFrameworks/VideoToolbox.framework/VideoToolbox", 1); if (!vt) vt = dlopen("/System/Library/Frameworks/VideoToolbox.framework/VideoToolbox", 1);
    int (*create)(void *, CMFormatDescriptionRef, CFDictionaryRef, CFDictionaryRef, void *, void **) = dlsym(vt, "VTDecompressionSessionCreate");
    int (*dec)(void *, CMSampleBufferRef, uint32_t, void *, uint32_t *) = dlsym(vt, "VTDecompressionSessionDecodeFrame");
    int (*wait)(void *) = dlsym(vt, "VTDecompressionSessionWaitForAsynchronousFrames"); int (*fin)(void *) = dlsym(vt, "VTDecompressionSessionFinishDelayedFrames"); void (*inv)(void *) = dlsym(vt, "VTDecompressionSessionInvalidate");
    struct { void *fn, *rc; } cb = { out, 0 }; void *s = 0; int r = create(0, fd, 0, 0, &cb, &s); printf("session %d\n", r); if (r) return 2;
    for (const char **n = (const char *[]){ "H264H6", "MP4VH6", "H264SW", 0 }; *n; n++) { char b[99]; snprintf(b, 99, "/System/Library/VideoDecoders/%s.videodecoder", *n); void *p = dlopen(b, RTLD_NOLOAD | 1); if (p) printf("loaded %s\n", *n); }
    int n = 0; uint32_t z; double t0 = now();
    while (fread(&z, 4, 1, f) == 1) {
        uint8_t *m = malloc(z); fread(m, 1, z, f); CMBlockBufferRef bb; CMSampleBufferRef sb; size_t sz = z; uint32_t inf = 0;
        CMBlockBufferCreateWithMemoryBlock(0, m, z, kCFAllocatorMalloc, 0, 0, z, 0, &bb); CMSampleTimingInfo ti = { CMTimeMake(1, 30), CMTimeMake(n, 30), kCMTimeInvalid };
        CMSampleBufferCreate(0, bb, 1, 0, 0, fd, 1, 1, &ti, 1, &sz, &sb); r = dec(s, sb, 1, (void *)n, &inf); if (r) printf("decode %d -> %d\n", n, r); CFRelease(sb); CFRelease(bb); n++; if (r && bad++ > 5) break;
    }
    if (fin) fin(s); if (wait) wait(s); double t = now() - t0; inv(s); printf("in %d out %d bad %d: %.0f ms, %.1f pictures/s\n", n, got, bad, t, got * 1e3 / t); return 0;
}
