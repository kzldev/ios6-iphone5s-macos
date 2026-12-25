/* libA5sInstall.dylib: lets installd install your own IPAs (ad-hoc, self-signed or re-signed). Only installd loads it (DYLD_INSERT_LIBRARIES of its
 * job). Apple's check runs first and its answer is used when it passes; when it fails, the identifier and entitlements installd needs are read
 * from the app's own code signature. Without a code signature at all, or with App Store encryption still on, the install is refused:
 * the kernel could not run such an app. Log: /private/var/mobile/Library/Logs/a5s_install.log. Off: remove it from the job's plist. */
#include <CoreFoundation/CoreFoundation.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include "a5s_cert.h"    /* made by build.sh: a throw-away certificate, installd only shows its name */
extern int MISValidateSignatureAndCopyInfo(CFStringRef path, CFDictionaryRef opts, CFDictionaryRef *info);
extern const CFStringRef kMISValidationInfoEntitlements, kMISValidationInfoSignerCertificate, kMISValidationInfoSigningID;

static void say(const char *f, ...) {
    char b[700]; va_list a; va_start(a, f); int n = vsnprintf(b, sizeof b - 1, f, a); va_end(a); if (n > (int)sizeof b - 2) n = sizeof b - 2; b[n++] = '\n';
    int fd = open("/private/var/mobile/Library/Logs/a5s_install.log", O_WRONLY | O_CREAT | O_APPEND, 0644); if (fd >= 0) { write(fd, b, n); close(fd); }
}
static uint32_t be(const void *p) { const uint8_t *b = p; return b[0] << 24 | b[1] << 16 | b[2] << 8 | b[3]; }
static uint32_t le(const void *p) { uint32_t v; memcpy(&v, p, 4); return v; }

/* one 32-bit slice: 1 = signature found, 0 = none, -1 = still encrypted */
static int slice(const uint8_t *m, size_t n, char *ident, size_t in, CFDictionaryRef *ent) {
    if (n < 28 || le(m) != 0xfeedface) return 0;
    uint32_t nc = le(m + 16), o = 28, so = 0, sn = 0;
    for (; nc--; ) {
        if (o + 20 > n) return 0;
        uint32_t c = le(m + o), z = le(m + o + 4);
        if (z < 8 || z > n - o) return 0;
        if (c == 0x1d) so = le(m + o + 8), sn = le(m + o + 12);
        if (c == 0x21 && le(m + o + 16)) return -1;
        o += z;
    }
    if (!so || so > n || sn > n - so || sn < 12) return 0;
    const uint8_t *s = m + so; if (be(s) != 0xfade0cc0) return 0;
    uint32_t cnt = be(s + 8); int got = 0;
    for (uint32_t i = 0; i < cnt && 20 + i * 8 <= sn; i++) {
        uint32_t bo = be(s + 16 + i * 8); if (bo > sn - 8 || bo > sn) continue;
        const uint8_t *b = s + bo; uint32_t l = be(b + 4); if (l > sn - bo) continue;
        if (be(b) == 0xfade0c02 && l > 44) {
            uint32_t io = be(b + 20); if (io >= l) continue;
            size_t k = strnlen((char *)b + io, l - io); if (k >= in || k == l - io) continue;
            memcpy(ident, b + io, k); ident[k] = 0; got = 1;
        } else if (be(b) == 0xfade7171 && l > 8 && !*ent) {
            CFDataRef d = CFDataCreate(NULL, b + 8, l - 8); CFPropertyListRef p = d ? CFPropertyListCreateWithData(NULL, d, 0, NULL, NULL) : NULL;
            if (p && CFGetTypeID(p) == CFDictionaryGetTypeID()) *ent = p; else if (p) CFRelease(p);
            if (d) CFRelease(d);
        }
    }
    return got;
}

static int read_signature(CFStringRef path, char *ident, size_t in, CFDictionaryRef *ent) {
    char p[1024]; struct stat st; int r = 0;
    if (!CFStringGetFileSystemRepresentation(path, p, sizeof p) || stat(p, &st)) return 0;
    if (S_ISDIR(st.st_mode)) {
        CFURLRef u = CFURLCreateFromFileSystemRepresentation(NULL, (UInt8 *)p, strlen(p), true); CFBundleRef b = u ? CFBundleCreate(NULL, u) : NULL; CFURLRef x = b ? CFBundleCopyExecutableURL(b) : NULL;
        int ok = x && CFURLGetFileSystemRepresentation(x, true, (UInt8 *)p, sizeof p); if (x) CFRelease(x); if (b) CFRelease(b); if (u) CFRelease(u);
        if (!ok || stat(p, &st)) return 0;
    }
    int fd = open(p, O_RDONLY); if (fd < 0 || st.st_size < 32) { if (fd >= 0) close(fd); return 0; }
    size_t n = st.st_size; const uint8_t *m = mmap(NULL, n, PROT_READ, MAP_PRIVATE, fd, 0); close(fd); if (m == MAP_FAILED) return 0;
    if (be(m) == 0xcafebabe) {
        uint32_t k = be(m + 4);
        for (uint32_t i = 0; i < k && i < 16 && 28 + i * 20 <= n && r <= 0; i++) {
            uint32_t o = be(m + 16 + i * 20), z = be(m + 20 + i * 20); if (o > n || z > n - o) continue;
            int q = slice(m + o, z, ident, in, ent); if (q) r = q;
        }
    } else r = slice(m, n, ident, in, ent);
    munmap((void *)m, n); return r;
}

static int validate(CFStringRef path, CFDictionaryRef opts, CFDictionaryRef *info) {
    if (info) *info = NULL;
    int r = MISValidateSignatureAndCopyInfo(path, opts, info); if (!r) return 0;
    char p[1024] = "?", id[256] = ""; CFDictionaryRef ent = NULL; if (path) CFStringGetCString(path, p, sizeof p, kCFStringEncodingUTF8);
    int s = path ? read_signature(path, id, sizeof id, &ent) : 0;
    say("%s: Apple's check says %#x; %s%s", p, r, s > 0 ? "installing with its own signature, id " : s < 0 ? "refused, App Store encryption is still on" : "refused, no 32-bit code signature (run ldid -S on it)", s > 0 ? id : "");
    if (s <= 0) { if (ent) CFRelease(ent); return r; }
    if (info) {
        if (*info) CFRelease(*info);
        CFMutableDictionaryRef d = CFDictionaryCreateMutable(NULL, 0, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks), e = ent ? CFDictionaryCreateMutableCopy(NULL, 0, ent) : CFDictionaryCreateMutable(NULL, 0, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
        CFStringRef i = CFStringCreateWithCString(NULL, id, kCFStringEncodingUTF8);
        if (!CFDictionaryContainsKey(e, CFSTR("application-identifier"))) CFDictionarySetValue(e, CFSTR("application-identifier"), i);
        CFDictionarySetValue(d, kMISValidationInfoEntitlements, e); CFDictionarySetValue(d, kMISValidationInfoSigningID, i); CFRelease(i); CFRelease(e);
        CFDataRef c = CFDataCreate(NULL, a5s_cert, sizeof a5s_cert); CFDictionarySetValue(d, kMISValidationInfoSignerCertificate, c); CFRelease(c);   /* DER bytes on iOS 6 */
        *info = d;
    }
    if (ent) CFRelease(ent);
    return 0;
}
__attribute__((used, section("__DATA,__interpose"))) static const struct { const void *new_, *old; } swap[] = {{(void *)validate, (void *)MISValidateSignatureAndCopyInfo}};
