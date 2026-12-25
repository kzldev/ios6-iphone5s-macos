/* Shared by libA5sGPU.dylib (32-bit, inside every GL process) and a5s_glcd (64-bit shader compiler service). */
#define GLC_SOCK "/private/var/mobile/Library/Caches/a5s_glcd.sock"
#define GLC_REQ  0x51434c47u   /* 'GLCQ': magic, arch, state length, bitcode length; then both blobs */
#define GLC_RSP  0x52434c47u   /* 'GLCR': magic, status (0 failed, 1 compiled, 2 from cache), length; then the reply */
#define GLC_MAX  (32u << 20)
