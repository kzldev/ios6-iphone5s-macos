// Read-only pongoOS module: can this SoC run a 32-bit (AArch32) kernel?
// Self-contained declarations (match PongoOS example/include/pongo.h), no newlib needed.
struct pongo_exports { const char *name; void *value; };
extern int iprintf(const char *fmt, ...);
extern void command_register(const char *name, const char *desc, void (*cb)(const char *cmd, char *args));

#define RD(r) ({ unsigned long long v; __asm__ volatile("mrs %0, " #r : "=r"(v)); v; })

static const char *el(unsigned f) {
    return f == 0 ? "absent" : f == 1 ? "AArch64 only" : f == 2 ? "AArch64+AArch32" : "unknown";
}

static void a32probe(const char *cmd, char *args) {
    (void)cmd; (void)args;
    unsigned long long pfr = RD(ID_AA64PFR0_EL1);
    iprintf("A32PROBE midr=%llx pfr0=%llx mmfr0=%llx el=%llu\n",
            RD(MIDR_EL1), pfr, RD(ID_AA64MMFR0_EL1), RD(CurrentEL) >> 2);
    for (int i = 0; i < 4; i++)
        iprintf("EL%d: %s\n", i, el((unsigned)(pfr >> (4 * i)) & 0xf));
    iprintf("VERDICT: stock iOS 6 kernel %s\n",
            ((pfr >> 4) & 0xf) == 2 ? "MAY RUN (AArch32 EL1 present)" : "CANNOT RUN (no AArch32 EL1)");
}

void module_entry(void) { command_register("a32probe", "AArch32 EL1 check", a32probe); }
char *module_name = "a32probe";
struct pongo_exports exported_symbols[] = {{.name = 0, .value = 0}};
