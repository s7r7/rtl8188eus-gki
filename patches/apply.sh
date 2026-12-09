#!/bin/sh
# Source changes so the driver only uses symbols the phone's GKI kernel exports.
# Usage: apply.sh <rtl8188eus source dir>
set -e
D=$1

# clang 12 does not know this warning flag
sed -i '/-Wno-cast-function-type/d' "$D/Makefile"

# filp_open/kernel_read live in a symbol namespace on GKI
sed -i 's/^MODULE_LICENSE("GPL");/&\nMODULE_IMPORT_NS(VFS_internal_I_am_really_a_filesystem_and_am_NOT_a_driver);/' "$D/os_dep/linux/os_intfs.c"

# yield() is not exported on this kernel -> cond_resched()
sed -i 's/^\tyield();/\tcond_resched();/' "$D/os_dep/osdep_service.c"

# kernel_read() is not exported: optional config-file loading reports "not supported",
# the driver then uses its built-in tables
sed -i 's/rlen = kernel_read(fp, buf + sum, len - sum, &fp->f_pos);/rlen = -EOPNOTSUPP; \/* kernel_read not exported on GKI *\//' "$D/os_dep/osdep_service.c"

# proc_get_parent_data() is not exported: keep the driver-level /proc files,
# but do not create the per-interface ones (the only users of that function)
python3 "$(dirname "$0")/proc.py" "$D/os_dep/linux/rtw_proc.c"

echo "== patch check"
grep -n "MODULE_IMPORT_NS" "$D/os_dep/linux/os_intfs.c"
grep -n "cond_resched();\|EOPNOTSUPP; /\* kernel_read" "$D/os_dep/osdep_service.c"
grep -n "GKI:" "$D/os_dep/linux/rtw_proc.c"
! grep -n "kernel_read(\|^\tyield();" "$D/os_dep/osdep_service.c"

# debug: trace interface bring-up step by step
python3 "$(dirname "$0")/trace.py" "$D"

# CFI: correctly typed tasklet callbacks (the casts make the phone kernel panic)
python3 "$(dirname "$0")/cfi.py" "$D"

# CFI: report mismatching indirect calls (and keep running) instead of panicking
python3 "$(dirname "$0")/cfi_report.py" "$D"
