"""Undo Skeuse's 16K-page patches in the armv7s dyld cache: 32-bit programs on the 5s use 4K pages (hw.pagesize 4096).
Left alone on purpose: the 16K-aligned header mappings (also valid with 4K). JavaScriptCore's getpagesize must go back too: its
allocator trusts mmap to return page-aligned memory, so with 16K it shifts a 4K-aligned block past its end and apps crash at random.
usage: cache_4k_5s.py CACHE STOCK_CACHE [--check]   (libobjc block trampolines are copied from the stock cache)"""
import sys
R = ( # offset, 16K patch, Apple's original
 (0x0f202ea,"4ff44042","4ff40052","CoreData trampoline size"),
 (0x0f20304,"0998810b023189030a9130464ff4804245f15ae9d0b921466ff30d01002007aa08ab8de841000291012103910493059206900aa94ff480420023304645f14ce920b904f440510a98084400e000200a90",
            "09984ff4805200f5805130460a9145f15ce938b1099930464ff4805245f154e9002030e024f00101002007aa08ab01248de8410002910aa903940493002305924ff480520690304645f146e90028e1d1","CoreData trampoline allocator"),
 (0x0f20376,"a1f58042","a1f58052","CoreData slot offset"),(0x0fe0006,"001f","401e","CoreData template 0"),(0x0fe100a,"001f","401e","CoreData template 1"),
 (0x2db5176,"43f6ff7a","40f6ff7a","QuartzCore shmem mask"),(0x2db518c,"6ff30d02","6ff30b02","QuartzCore shmem mask"),(0x2db5194,"6ff30d06","6ff30b06","QuartzCore shmem mask"),
 (0x51b4224,"0109a0e31eff2fe1","04c09fe50cc08fe0","JavaScriptCore getpagesize"))
OBJC = ((0x8e73c00, 0x600), (0x8e75000, 0x40), (0x8e76000, 0x40))   # imp_implementationWithBlock, trampoline pages
chk = "--check" in sys.argv; todo = []
with open(sys.argv[1], "rb" if chk else "r+b") as f:
    for o, new, old, n in R:
        new, old = bytes.fromhex(new), bytes.fromhex(old); assert len(new) == len(old), n; f.seek(o); c = f.read(len(old))
        st = "4K" if c == old else "16K" if c == new else "UNKNOWN"; print(f"  {o:#x} {n}: {st}"); assert st != "UNKNOWN", c.hex()
        if st == "16K": todo.append((o, old))
    s = open(sys.argv[2], "rb")
    for o, n in OBJC:
        s.seek(o); old = s.read(n); f.seek(o); same = f.read(n) == old; print(f"  {o:#x} libobjc trampolines: {'4K' if same else '16K'}")
        if not same: todo.append((o, old))
    if not chk:
        for o, old in todo: f.seek(o); f.write(old)
        print("restored", len(todo), "sites")
