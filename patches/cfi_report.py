#!/usr/bin/env python3
"""Replace the module's trapping __cfi_check_fail with one that reports the bad
indirect call (target + full backtrace, first 5 times) and lets it continue.
The phone's CFI kernel otherwise panics on any callback type mismatch into this
out-of-tree driver, and its crash log keeps only two stack frames."""
import sys
D = sys.argv[1]
p = D + "/os_dep/linux/os_intfs.c"
s = open(p).read()
s += r'''

/* ---- GKI: report CFI type mismatches into this module instead of panicking ---- */
void __cfi_check_fail(void *data, void *ptr);
__visible noinline void __cfi_check_fail(void *data, void *ptr)
{
	static atomic_t rtw_cfi_reports = ATOMIC_INIT(0);

	if (atomic_inc_return(&rtw_cfi_reports) <= 5) {
		printk(KERN_ERR "rtw-cfi: indirect call type mismatch, target %pS\n", ptr);
		dump_stack();
	}
}
'''
open(p, "w").write(s)
print("cfi_report.py: permissive __cfi_check_fail added")
