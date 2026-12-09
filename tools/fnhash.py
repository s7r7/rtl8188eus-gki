#!/usr/bin/env python3
"""Print one line per function: name, instruction count, hash of normalized disassembly.
Usage: fnhash.py <llvm-objdump> <file.ko>"""
import hashlib, re, subprocess, sys

objdump, ko = sys.argv[1], sys.argv[2]
out = subprocess.run([objdump, "-d", "--no-show-raw-insn", "--no-leading-addr", ko],
                     capture_output=True, text=True).stdout
funcs, name, body = {}, None, []
hdr = re.compile(r"^(?:[0-9a-f]+ )?<(.+)>:$")
for line in out.splitlines():
    m = hdr.match(line.strip())
    if m:
        if name: funcs[name] = body
        name, body = m.group(1), []
        continue
    if name is None: continue
    s = line.strip()
    if not s or s.startswith("Disassembly"): continue
    s = re.sub(r"0x[0-9a-f]+ <([^>+]+)(\+0x[0-9a-f]+)?>", r"<\1\2>", s)   # branch targets -> symbolic
    s = re.sub(r"\s+", " ", s)
    body.append(s)
if name: funcs[name] = body
for n in sorted(funcs):
    b = funcs[n]
    print("FN %s %d %s" % (n, len(b), hashlib.md5("\n".join(b).encode()).hexdigest()[:12]))
