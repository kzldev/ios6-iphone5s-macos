/* libA5sGPU: what Apple's native A7 OpenGL driver (AGXGLDriver, iOS 10) needs and iOS 6 does not have.
 * It stands in for AGXCompilerConnection.framework: same C++ object, but shaders go to a5s_glcd over a socket instead of XPC. */
#include <errno.h>
#include <pthread.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <syslog.h>
#include <unistd.h>
#include <dispatch/dispatch.h>
#include "a5s_glc.h"

typedef void (^glc_reply)(const void *, size_t);
struct conn { const void *const *vt; void *queue; uint32_t kind, arch, zero[8], fscache, xpc; };   /* 0x38 bytes, read by the driver */
_Static_assert(sizeof(struct conn) == 0x38, "layout");
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER; static int sock = -1; static pid_t sock_pid;

static int io(int fd, void *b, size_t n, int wr) {
    for (char *p = b; n;) { ssize_t r = wr ? write(fd, p, n) : read(fd, p, n); if (r < 0 && errno == EINTR) continue; if (r <= 0) return -1; p += r; n -= r; }
    return 0;
}
static int dial(void) {
    struct sockaddr_un a; int one = 1, e = 0; memset(&a, 0, sizeof a); a.sun_family = AF_UNIX; strcpy(a.sun_path, GLC_SOCK);
    for (int i = 0; i < 100; i++) {   /* up to 10 s: the service may still be starting */
        int s = socket(AF_UNIX, SOCK_STREAM, 0); if (s < 0) return -1;
        setsockopt(s, SOL_SOCKET, SO_NOSIGPIPE, &one, sizeof one); if (!connect(s, (void *)&a, sizeof a)) return s;
        e = errno; close(s); if (e != ENOENT && e != ECONNREFUSED) break; usleep(100000);
    }
    syslog(LOG_ERR, "a5s gpu: shader service: %s", strerror(e)); return -1;
}
static int build(struct conn *c, dispatch_data_t state, dispatch_data_t bitcode, glc_reply reply) {
    const void *s = 0, *b = 0; size_t sn = 0, bn = 0; dispatch_data_t sm = dispatch_data_create_map(state, &s, &sn), bm = bitcode ? dispatch_data_create_map(bitcode, &b, &bn) : 0;
    uint32_t q[4] = { GLC_REQ, c->arch, sn, bn }, r[3] = { 0, 0, 0 }; void *out = 0; int st = 0;
    pthread_mutex_lock(&lock);
    for (int t = 0; t < 2 && !out; t++) {
        if (sock < 0 || sock_pid != getpid()) { sock = dial(); sock_pid = getpid(); } if (sock < 0) break;
        if (io(sock, q, sizeof q, 1) || io(sock, (void *)s, sn, 1) || io(sock, (void *)b, bn, 1) || io(sock, r, sizeof r, 0) || r[0] != GLC_RSP || r[2] > GLC_MAX || !(out = malloc(r[2] + 1)) || io(sock, out, r[2], 0)) { close(sock); sock = -1; free(out); out = 0; }
    }
    pthread_mutex_unlock(&lock);
    if (out) { st = r[1]; if (r[2]) reply(out, r[2]); }
    if (!st) syslog(LOG_ERR, "a5s gpu: shader build failed, state %zu, bitcode %zu, reply %u", sn, bn, r[2]);
    free(out); if (sm) dispatch_release(sm); if (bm) dispatch_release(bm); return st;
}
static void dtor(struct conn *c) { (void)c; }
static void dtor_free(struct conn *c) { free(c); }
static const void *const vtable[] = { dtor, dtor_free, build };
struct conn *create(uint32_t arch) __asm__("__Z24CompilerConnectionCreatej");
struct conn *create(uint32_t arch) { struct conn *c = calloc(1, sizeof *c); c->vt = vtable; c->kind = 3; c->arch = arch; return c; }
void destroy(struct conn **c) __asm__("__Z25CompilerConnectionDestroyRP18CompilerConnection");
void destroy(struct conn **c) { if (*c) dtor_free(*c); }
void *keys(void *f) __asm__("__Z33CompilerFSCacheGetShaderCacheKeysPK15CompilerFSCache");
void *keys(void *f) { (void)f; return 0; }
void _os_trace_with_buffer(void *so, const char *msg, uint8_t type, const void *buf, size_t n, void *b) { (void)so; (void)buf; (void)n; (void)b; if (type & 0x10) syslog(LOG_ERR, "a5s gpu: %s", msg); }
