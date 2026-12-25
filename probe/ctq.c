/* ctq: what iOS 6's CoreTelephony hears from CommCenter: registration, network, operator name, signal */
#include <CoreFoundation/CoreFoundation.h>
#include <dlfcn.h>
#include <stdio.h>
typedef struct { int d, e; } R;
static void cb(void) {}
static void p(const char *n, CFTypeRef s) { char b[300] = "(none)"; CFStringRef d = s ? CFStringCreateWithFormat(0, 0, CFSTR("%@"), s) : 0; if (d) CFStringGetCString(d, b, 300, kCFStringEncodingUTF8); printf("%s = %s\n", n, b); }
int main(void) {
    void *h = dlopen("/System/Library/Frameworks/CoreTelephony.framework/CoreTelephony", 1); void *(*mk)(void *, void *, void *) = dlsym(h, "_CTServerConnectionCreate"); void *c = mk(0, cb, 0);
    const char *q[] = { "_CTServerConnectionGetRegistrationStatus", "_CTServerConnectionCopyServingPLMN", "_CTServerConnectionCopyOperatorName", "_CTServerConnectionCopyLocalizedOperatorName", "_CTServerConnectionCopyCarrierBundleInfoArray", 0 };
    for (int i = 0; q[i]; i++) { R (*f)(void *, CFTypeRef *) = dlsym(h, q[i]); CFTypeRef o = 0; if (!f) { printf("%s: absent\n", q[i]); continue; } R r = f(c, &o); printf("[%d %d] ", r.d, r.e); p(q[i] + 19, o); }
    const char *g[] = { "CTRegistrationGetStatus", "CTRegistrationCopyOperatorName", "CTRegistrationCopyLocalizedOperatorName", "CTRegistrationGetCurrentRadioAccessTechnology", 0 };
    for (int i = 0; g[i]; i++) { CFTypeRef (*f)(void *) = dlsym(h, g[i]); if (f) p(g[i], f(0)); }
    int (*s)(void) = dlsym(h, "CTGetSignalStrength"); if (s) printf("signal %d of 100\n", s()); return 0;
}
