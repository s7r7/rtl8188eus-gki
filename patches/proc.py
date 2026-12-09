#!/usr/bin/env python3
import sys
p = sys.argv[1]
s = open(p).read()

anchor = "#define RTW_PROC_NAME DRV_NAME\n"
assert anchor in s
s = s.replace(anchor, anchor + "/* GKI: proc_get_parent_data is not exported; never reached, see rtw_adapter_proc_init */\n"
              "#undef proc_get_parent_data\n#define proc_get_parent_data(inode) ((void *)NULL)\n", 1)

fn = "struct proc_dir_entry *rtw_adapter_proc_init(struct net_device *dev)\n{"
i = s.index(fn)
j = s.index("\tif (drv_proc == NULL) {", i)
s = s[:j] + "\tif (1) /* GKI: per-interface proc files disabled */\n\t\treturn NULL;\n\n" + s[j:]

old = "if (dir_dev == NULL) {\n\t\trtw_warn_on(1);\n\t\treturn;"
n = s.count(old)
s = s.replace(old, "if (dir_dev == NULL) { /* GKI: never created */\n\t\treturn;")
open(p, "w").write(s)
print("proc.py: patched, %d deinit/replace guards" % n)
