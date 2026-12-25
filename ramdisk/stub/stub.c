/* Crash reporter + tiny test init, placed in the zero tail of iOS 6 dyld's __TEXT. Raw Darwin/arm32 syscalls only.
 * Every process enters through dyld, so it covers all of them. PID 1 started by the kernel runs the tests first. */
#pragma GCC visibility push(hidden)
typedef unsigned u32;
#define DYLD_BASE 0x2fe00000u
__attribute__((naked, noinline)) static u32 sc(u32 a, u32 b, u32 c, u32 d, u32 n) {
  __asm__("push {r4-r7,r12,lr}\n ldr r12,[sp,#24]\n mov r4,#0\n mov r5,#0\n mov r6,#0\n svc #0x80\n"
          "it cs\n movcs.w r0,#-1\n pop {r4-r7,r12,pc}"); }
__attribute__((naked, noinline)) static int forkp(void) {           /* child: r1 = 1 */
  __asm__("push {r4-r7,r12,lr}\n mov r12,#2\n svc #0x80\n it cs\n movcs.w r0,#-1\n bcs 1f\n cmp r1,#0\n it ne\n movne r0,#0\n 1: pop {r4-r7,r12,pc}"); }
static inline const char *pic(const char *p) { __asm__("" : "+r"(p)); return p; }  /* no constant pointer tables */
static void s(const char *p) { u32 n = 0; while (p[n]) n++; sc(2, (u32)p, n, 0, 4); }
static void h(const char *l, u32 v) { char b[10]; int i; s(l); for (i = 7; i >= 0; i--, v >>= 4) b[i] = "0123456789abcdef"[v & 15]; b[8] = 0; s(b); }
static void nap(u32 sec) { u32 tv[2] = { sec, 0 }; __asm__ volatile("mov r0,#0\n mov r1,#0\n mov r2,#0\n mov r3,#0\n mov r4,%0\n mov r12,#93\n svc #0x80" :: "r"(tv) : "r0","r1","r2","r3","r4","r12","cc","memory"); }
extern char stub_start[];
static u32 dyldmh(void) { u32 p = (u32)stub_start & ~0xfffu; while (*(u32 *)p != 0xfeedface) p -= 0x1000; return p; }
static void where(const char *l, u32 a) {
  u32 d = dyldmh(), best = d, i; const char *n = "dyld"; u32 *ai = (u32 *)(d + 0x21bf0), *e = (u32 *)ai[2];
  h(l, a); a &= ~1u;
  if (a < d || a >= d + 0x21000) { best = 0; n = "?"; if (e) for (i = 0; i < ai[1]; i++, e += 3) if (e[0] <= a && e[0] > best) { best = e[0]; n = (char *)e[1]; } }
  s(" "); s(n); h("+", a - best); s("\n"); }
__attribute__((used)) static void crash(u32 sig, u32 *si, u32 *uc) {
  u32 *m = (u32 *)uc[7], *r = m + 3, fp, i, me = sc(0, 0, 0, 0, 20);
  h("\n*** CRASH pid ", me); h(" sig ", sig); h(" code ", si[2]); h(" fsr ", m[1]); h(" far ", m[2]); s("\n");
  where("pc ", r[15]); where("lr ", r[14]);
  for (i = 0; i < 13; i++) { h(i % 4 ? " " : "\n", r[i]); } h(" sp ", r[13]); h(" cpsr ", r[16]); s("\n");
  for (fp = r[7], i = 0; i < 7 && fp > 0x1000 && !(fp & 3); i++) { where(" < ", ((u32 *)fp)[1]); if (((u32 *)fp)[0] <= fp) break; fp = ((u32 *)fp)[0]; }
  if (me == 1) { s("pid 1 stopped, take a photo\n"); for (;;) nap(60); }
  sc(99, 0, 0, 0, 1); }
__attribute__((naked, used)) static void tramp(void) { __asm__("mov r0,r2\n mov r1,r3\n ldr r2,[sp]\n b crash"); }
static void run(const char *a, const char *b) {
  const char *av[4] = { a, b, "test", 0 }, *ev[3]; u32 st = 0; int p;
  ev[0] = pic("PATH=/usr/bin:/bin:/usr/sbin:/sbin"); ev[1] = pic("T=1"); ev[2] = 0;
  s("\n>> "); s(a); s(" "); s(b); s("\n");
  p = forkp();
  if (!p) { sc((u32)a, (u32)av, (u32)ev, 0, 59); s("execve failed\n"); sc(98, 0, 0, 0, 1); }
  if (p < 0) { s("fork failed\n"); return; }
  sc(p, (u32)&st, 0, 0, 7); h("<< status ", st); s("\n"); }
__attribute__((used)) void stub_main(u32 *sp) {                      /* sp: mh, argc, argv..., 0, env..., 0 */
  static const unsigned char sg[] = { 4, 5, 6, 10, 11, 12 }; u32 sa[4] = { (u32)tramp | 1, (u32)tramp | 1, 0, 0x40 }, i;
  int init = sc(0, 0, 0, 0, 20) == 1 && sp[1] == 1 && !sp[4];
  if (init) for (i = 0; i < 3; i++) sc((u32)"/dev/console", 2, 0, 0, 5);
  for (i = 0; i < sizeof sg; i++) sc(sg[i], (u32)sa, 0, 0, 46);
  if (!init) return;
  s("\n#### pid 1: waiting 15 s for drivers ####\n"); nap(15); s("\n\n#### iOS 6 on 5s: pid 1 alive ####\n");
  run("/bin/cat", "/private/etc/hello"); run("/bin/ls", "/"); run("/bin/bash", "/private/etc/rc.boot");
  s("\nphoto now; real launchd in 25 s\n"); nap(25);
  { const char *av[2], *ev[2]; av[0] = pic("/sbin/launchd"); av[1] = 0; ev[0] = pic("T=1"); ev[1] = 0; sc((u32)av[0], (u32)av, (u32)ev, 0, 59); }
  s("exec launchd failed\n"); for (;;) nap(60); }
