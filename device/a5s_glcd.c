/* a5s_glcd: OpenGL ES shader compiler service for the 32-bit A7 driver. iOS 10's compiler (AGXCompilerCore) is arm64 only.
 * Same calls as Apple's AGXCompilerService.xpc; results are kept in a cache on disk, so each shader is compiled once. */
#include <CommonCrypto/CommonDigest.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <unistd.h>
#include "a5s_glc.h"
#define CORE  "/System/Library/PrivateFrameworks/AGXCompilerCore.framework/AGXCompilerCore"
#define CACHE "/private/var/mobile/Library/Caches/a5s_shaders"
#define LOG(...) (fprintf(stderr, "a5s_glcd: " __VA_ARGS__), fputc('\n', stderr))
static void *(*gl_create)(const void *, size_t, uint32_t);
static int (*gl_build)(void *, const void *, size_t, const void *, size_t, uint32_t, const void **, size_t *);
static void (*gl_release)(void *);
static struct { uint32_t arch; void *ctx; } ctxs[4]; static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;

static int io(int fd, void *b, size_t n, int wr) {
    for (char *p = b; n;) { ssize_t r = wr ? write(fd, p, n) : read(fd, p, n); if (r < 0 && errno == EINTR) continue; if (r <= 0) return -1; p += r; n -= r; }
    return 0;
}
static int answer(int fd, uint32_t st, const void *d, uint32_t n) { uint32_t h[3] = { GLC_RSP, st, n }; return io(fd, h, sizeof h, 1) || io(fd, (void *)d, n, 1); }
static void hung(int s) { (void)s; static const char m[] = "a5s_glcd: compiler hung, restarting\n"; write(2, m, sizeof m - 1); _exit(1); }

static int serve(int fd) {
    uint32_t q[4]; if (io(fd, q, sizeof q, 0) || q[0] != GLC_REQ || q[2] > GLC_MAX || q[3] > GLC_MAX) return -1;
    size_t n = (size_t)q[2] + q[3]; uint8_t *in = malloc(n + 1); if (!in || io(fd, in, n, 0)) { free(in); return -1; }
    unsigned char h[32]; CC_SHA256_CTX c; CC_SHA256_Init(&c); CC_SHA256_Update(&c, q, sizeof q); CC_SHA256_Update(&c, in, (CC_LONG)n); CC_SHA256_Final(h, &c);
    char p[128], tmp[140]; int o = snprintf(p, sizeof p, CACHE "/"); for (int i = 0; i < 20; i++) o += snprintf(p + o, sizeof p - o, "%02x", h[i]);
    struct stat s; int f = open(p, O_RDONLY), rc;
    if (f >= 0) {
        void *d = !fstat(f, &s) && s.st_size > 0 && s.st_size <= GLC_MAX ? malloc(s.st_size) : 0; int ok = d && !io(f, d, s.st_size, 0); close(f);
        if (ok) { rc = answer(fd, 2, d, (uint32_t)s.st_size); free(d); free(in); return rc; } free(d);
    }
    pthread_mutex_lock(&lock); int i = 0; while (i < 3 && ctxs[i].ctx && ctxs[i].arch != q[1]) i++;
    if (!ctxs[i].ctx || ctxs[i].arch != q[1]) { ctxs[i].arch = q[1]; ctxs[i].ctx = gl_create(0, 0, q[1]); LOG("compiler for architecture %u: %p", q[1], ctxs[i].ctx); }
    const void *d = 0; size_t dn = 0; int ok = 0; alarm(60);
    if (ctxs[i].ctx) ok = gl_build(ctxs[i].ctx, in, q[2], q[3] ? in + q[2] : 0, q[3], q[1], &d, &dn) & 1;
    alarm(0); if (!d || dn > GLC_MAX) dn = 0;
    LOG("%s: state %u, bitcode %u -> %zu bytes", ok ? "compiled" : "FAILED", q[2], q[3], dn); if (!ok && dn) LOG("%.*s", (int)(dn < 600 ? dn : 600), (const char *)d);
    if (ok && dn) {   /* write beside, then rename: a crash cannot leave half a shader */
        snprintf(tmp, sizeof tmp, "%s.tmp", p); f = open(tmp, O_WRONLY | O_CREAT | O_TRUNC, 0600); if (f >= 0) { int bad = io(f, (void *)d, dn, 1); close(f); if (bad || rename(tmp, p)) unlink(tmp); }
    }
    rc = answer(fd, ok, d, (uint32_t)dn); if (ctxs[i].ctx) gl_release(ctxs[i].ctx); pthread_mutex_unlock(&lock); free(in); return rc;
}
static void *client(void *a) { int fd = (int)(intptr_t)a; while (!serve(fd)) {} close(fd); return 0; }

int main(void) {
    signal(SIGPIPE, SIG_IGN); signal(SIGALRM, hung); void *l = dlopen(CORE, RTLD_NOW); if (!l) { LOG("%s", dlerror()); return 1; }
    gl_create = dlsym(l, "GLCompilerCreate"); gl_build = dlsym(l, "GLCompilerBuildRequest"); gl_release = dlsym(l, "GLCompilerReleaseReply"); if (!gl_create || !gl_build || !gl_release) { LOG("GLCompiler* missing"); return 1; }
    mkdir(CACHE, 0700); struct sockaddr_un a = { .sun_family = AF_UNIX }; strcpy(a.sun_path, GLC_SOCK); unlink(GLC_SOCK); int s = socket(AF_UNIX, SOCK_STREAM, 0);
    if (s < 0 || bind(s, (void *)&a, sizeof a) || chmod(GLC_SOCK, 0600) || listen(s, 32)) { LOG("%s: %s", GLC_SOCK, strerror(errno)); return 1; }
    LOG("ready");
    for (;;) {
        int c = accept(s, 0, 0); uid_t u; gid_t g; pthread_t t; if (c < 0) { if (errno != EINTR) sleep(1); continue; }
        if (getpeereid(c, &u, &g) || (u && u != 501) || pthread_create(&t, 0, client, (void *)(intptr_t)c)) { close(c); continue; } pthread_detach(t);
    }
}
