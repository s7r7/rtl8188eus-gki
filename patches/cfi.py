#!/usr/bin/env python3
"""Kernel CFI fix: tasklet callbacks are cast from void f(void *) to void f(unsigned long).
The tasklet core then calls them through the unsigned-long type, which a CFI kernel
(like the phone's GKI kernel) treats as a violation and panics. Add correctly typed wrappers."""
import re, sys, glob, os
D = sys.argv[1]
cast = re.compile(r"\(\s*void\s*\(\s*\*\s*\)\s*\(\s*unsigned long\s*\)\s*\)\s*([A-Za-z_]\w*)")
hdr = re.compile(r"\n([A-Za-z_][^\n;#]*\([^;{}]*\)\s*)\n\{")
n = 0
for p in glob.glob(os.path.join(D, "**", "*.c"), recursive=True):
    s = open(p, errors="ignore").read()
    while True:
        m = cast.search(s)
        if not m:
            break
        fn = m.group(1)
        w = fn + "_cfi_tcb"
        # start of the function that contains this tasklet_init()
        starts = [h.start() + 1 for h in hdr.finditer(s, 0, m.start())]
        assert starts, (p, fn)
        at = starts[-1]
        wrapper = "/* CFI-safe tasklet callback */\nstatic void %s(unsigned long data)\n{\n\t%s((void *)data);\n}\n\n" % (w, fn)
        s = s[:m.start()] + w + s[m.end():]
        s = s[:at] + wrapper + s[at:]
        n += 1
    open(p, "w").write(s)
print("cfi.py: wrapped %d tasklet callbacks" % n)
