#!/usr/bin/env python3
"""Debug tracing: print a marker at each step of interface bring-up so the last
marker before a crash shows where it happens."""
import sys, re
D = sys.argv[1]
T = 'printk(KERN_ERR "rtw-trace: %s:%d\\n", __func__, __LINE__);'

# 1) every hal init stage of rtl8188eu_hal_init
p = D + "/hal/rtl8188e/usb/usb_halinit.c"
s = open(p).read()
a = "#endif /* DBG_HAL_INIT_PROFILING */\n"
assert a in s
s = s.replace(a, a + '#undef HAL_INIT_PROFILE_TAG\n#define HAL_INIT_PROFILE_TAG(stage) printk(KERN_ERR "rtw-trace: hal stage %d\\n", (int)(stage))\n', 1)
open(p, "w").write(s)

# 2) the steps of _netdev_open
p = D + "/os_dep/linux/os_intfs.c"
s = open(p).read()
start = s.index("int _netdev_open(struct net_device *pnetdev)\n{")
end = s.index("\n}\n", start)
body = s[start:end]
n = 0
for line in ["status = rtw_hal_init(padapter);", "status = rtw_start_drv_threads(padapter);",
             "rtw_intf_start(padapter);", "rtw_cfg80211_init_wiphy(padapter);",
             "rtw_cfg80211_init_wdev_data(padapter);", "rtw_led_control(padapter, LED_CTL_NO_LINK);",
             "rtw_netif_carrier_on(pnetdev);", "rtw_netif_wake_queue(pnetdev);"]:
    m = re.search(r"\n(\t+)" + re.escape(line), body)
    if not m:
        continue
    ind = m.group(1)
    body = body[:m.start()] + "\n" + ind + T + "\n" + ind + line + "\n" + ind + T + body[m.end():]
    n += 1
s = s[:start] + body + s[end:]
open(p, "w").write(s)
print("trace.py: hal stages + %d netdev_open points" % n)
