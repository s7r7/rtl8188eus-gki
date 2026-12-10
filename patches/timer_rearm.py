#!/usr/bin/env python3
# Use-after-free panic (try_to_del_timer_sync -> del_timer_sync on freed memory,
# confirmed in the phone's Honor crash db: F1 try_to_del_timer_sync,
# F2 del_timer_sync, F3 paging request at a freed address).
#
# Several driver timers re-arm themselves at the END of their own handler with an
# unconditional _set_timer()/mod_timer(). On unplug/stop the removal path calls
# del_timer_sync() to cancel them, but del_timer_sync() does NOT stop a handler
# that re-arms itself: the handler, already running, re-arms the timer AFTER the
# sync returns. The containing struct (dvobj / recvpriv inside the adapter) is
# then freed while the timer is still pending -> the next cancel touches freed
# memory and the kernel panics.
#
# Fix: do not re-arm when the driver can no longer run (surprise-removed or
# drv-stopped). rtw_dev_unload() sets drv_stopped BEFORE it stops the threads
# and cancels the timers, so by the time del_timer_sync() runs the guard is
# already true and no handler re-arms. del_timer_sync() then cancels a timer
# that stays cancelled, and the free that follows is safe.
import sys

def patch(path, needle, guarded, label):
    s = open(path).read()
    if guarded in s:
        print(f"{label}: already guarded")
        return
    n = s.count(needle)
    if n != 1:
        raise SystemExit(f"{label}: expected exactly 1 match of needle, found {n} in {path}")
    s = s.replace(needle, guarded)
    open(path, "w").write(s)
    print(f"{label}: timer re-arm now guarded by RTW_CANNOT_RUN")

D = sys.argv[1]

# dynamic_chk_timer (lives in dvobj) -- rtw_dynamic_check_timer_handlder()
patch(
    D + "/core/rtw_mlme.c",
    "exit:\n\t_set_timer(&pdvobj->dynamic_chk_timer, 2000);",
    "exit:\n\tif (adapter && !RTW_CANNOT_RUN(adapter))\n\t\t_set_timer(&pdvobj->dynamic_chk_timer, 2000);",
    "dynamic_chk_timer",
)

# signal_stat_timer (lives in recvpriv, inside the adapter) -- rtw_signal_stat_timer_hdl()
patch(
    D + "/core/rtw_recv.c",
    "set_timer:\n\trtw_set_signal_stat_timer(recvpriv);",
    "set_timer:\n\tif (!RTW_CANNOT_RUN(adapter))\n\t\trtw_set_signal_stat_timer(recvpriv);",
    "signal_stat_timer",
)
