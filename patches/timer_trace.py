#!/usr/bin/env python3
"""Debug: during device removal, log every timer the driver cancels (callback name,
flags, list pointer) before del_timer_sync, so the one that panics is identified."""
import sys
D = sys.argv[1]
p = D + "/include/osdep_service_linux.h"
s = open(p).read()
old = "\t*bcancelled = del_timer_sync(&ptimer->timer) == 1 ? 1 : 0;"
assert old in s
s = s.replace(old,
    "\tif (rtw_tm_trace) {\n"
    "\t\tprintk(KERN_ERR \"rtw-tm: cancel %ps flags=%x pprev=%px\\n\", ptimer->function, ptimer->timer.flags, ptimer->timer.entry.pprev);\n"
    "\t\tmdelay(60);\n"
    "\t}\n" + old, 1)
a = "__inline static void _cancel_timer(_timer *ptimer, u8 *bcancelled)"
assert a in s
s = s.replace(a, "extern int rtw_tm_trace;\n" + a, 1)
open(p, "w").write(s)

p = D + "/os_dep/linux/usb_intf.c"
s = open(p).read()
a = "static void rtw_dev_remove(struct usb_interface *pusb_intf)\n{"
i = s.index(a)
j = s.index("dvobj->processing_dev_remove = _TRUE;", i)
s = s[:j] + "rtw_tm_trace = 1;\n\t" + s[j:]
s = s.replace(a, "int rtw_tm_trace;\n" + a, 1) if s.count(a) == 1 else s
open(p, "w").write(s)
print("timer_trace.py: cancel logging armed in rtw_dev_remove")
