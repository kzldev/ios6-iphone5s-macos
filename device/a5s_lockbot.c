/* libA5sLockbot.dylib, loaded by lockbot, the process that starts USB services (app install, syslog, file access) for lockdownd.
 * It becomes "mobile" with setreuid(501, 501) to spawn a service and then goes back to root. iOS 10's kernel also drops the saved ID there, so
 * going back fails and every service after the first one never checks in. Keeping the effective ID at root is enough: the service is spawned with
 * POSIX_SPAWN_RESETIDS, which gives it the real ID. */
#include <sys/types.h>
#include <unistd.h>
static int my_setreuid(uid_t r, uid_t e) { return setreuid(r, r && r != (uid_t)-1 && !geteuid() ? (uid_t)-1 : e); }
static int my_setregid(gid_t r, gid_t e) { return setregid(r, r && r != (gid_t)-1 && !geteuid() ? (gid_t)-1 : e); }
__attribute__((used, section("__DATA,__interpose"))) static const struct { const void *new_, *old; } swap[] = {
    {(void *)my_setreuid, (void *)setreuid}, {(void *)my_setregid, (void *)setregid}};
