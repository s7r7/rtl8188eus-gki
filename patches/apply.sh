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

# debug only (slow): trace interface bring-up step by step
[ "${RTW_TRACE:-0}" = 1 ] && python3 "$(dirname "$0")/trace.py" "$D"

# CFI: correctly typed tasklet callbacks (the casts make the phone kernel panic)
python3 "$(dirname "$0")/cfi.py" "$D"

# CFI: report mismatching indirect calls (and keep running) instead of panicking
python3 "$(dirname "$0")/cfi_report.py" "$D"

# CFI: ndo_start_xmit must return netdev_tx_t, not int (the phone's CFI kernel
# reported rtw_xmit_entry as a type mismatch on the first transmitted packet)
sed -i 's/^extern int rtw_xmit_entry(/extern netdev_tx_t rtw_xmit_entry(/' "$D/include/xmit_osdep.h"
sed -i 's/^int rtw_xmit_entry(_pkt \*pkt, _nic_hdl pnetdev)/netdev_tx_t rtw_xmit_entry(_pkt *pkt, _nic_hdl pnetdev)/' "$D/os_dep/linux/xmit_linux.c"
sed -i 's/^static int rtw_cfg80211_monitor_if_xmit_entry(/static netdev_tx_t rtw_cfg80211_monitor_if_xmit_entry(/' "$D/os_dep/linux/ioctl_cfg80211.c"
sed -i 's/^static int mgnt_xmit_entry(/static netdev_tx_t mgnt_xmit_entry(/' "$D/os_dep/linux/mlme_linux.c"
echo "== xmit entry types"
grep -n "netdev_tx_t rtw_xmit_entry\|netdev_tx_t rtw_cfg80211_monitor_if_xmit_entry\|netdev_tx_t mgnt_xmit_entry" "$D/include/xmit_osdep.h" "$D/os_dep/linux/xmit_linux.c" "$D/os_dep/linux/ioctl_cfg80211.c" "$D/os_dep/linux/mlme_linux.c"

# debug only (slow): markers along the disconnect path
[ "${RTW_TRACE:-0}" = 1 ] && python3 "$(dirname "$0")/trace_remove.py" "$D"

# debug only: log each timer cancelled during removal
[ "${RTW_TRACE:-0}" = 1 ] && python3 "$(dirname "$0")/timer_trace.py" "$D"

# Use-after-free panic (try_to_del_timer_sync on freed memory): self-rearming
# timers must not re-arm once the driver is stopped / the adapter is removed,
# or del_timer_sync races the re-arm and the freed timer is cancelled later.
python3 "$(dirname "$0")/timer_rearm.py" "$D"

# Same use-after-free, the WPS/PixieDust path: the per-station RX reorder timer
# re-arms itself while a station is being freed. Gate its re-arm on ->enable and
# clear enable (under the queue lock) before cancelling in rtw_free_stainfo.
python3 "$(dirname "$0")/reorder_timer.py" "$D"

# Unplug panic: walking the station hash list in _rtw_free_sta_priv to cancel
# the per-station RX reordering timers faults on the phone (the list leads into
# unmapped memory: first del_timer_sync faulted, then plain reads at
# _rtw_free_sta_priv+0x78). At removal no frame is received any more and the
# timers are not pending (trace showed pprev=0), so skip that walk.
python3 - "$D/core/rtw_sta_mgt.c" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
i = s.index("u32\t_rtw_free_sta_priv(struct\tsta_priv *pstapriv)")
a = s.index("\t\t/*\tdelete all reordering_ctrl_timer\t\t*/", i)
b = s.index("_exit_critical_bh(&pstapriv->sta_hash_lock, &irqL);", a)
b = s.index("\n", b) + 1
s = s[:a] + "\t\t/* GKI: station walk skipped at removal (faulted on the phone) */\n" + s[b:]
open(p, "w").write(s)
print("free_sta_priv: reorder-timer station walk removed")
PY
