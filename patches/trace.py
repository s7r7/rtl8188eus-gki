#!/usr/bin/env python3
"""Debug tracing: print a marker at each step of interface bring-up so the last
marker before a crash shows where it happens."""
import sys, re
D = sys.argv[1]
T = 'do { printk(KERN_ERR "rtw-trace: %s:%d\\n", __func__, __LINE__); msleep(300); } while (0);'

# 1) every hal init stage of rtl8188eu_hal_init
p = D + "/hal/rtl8188e/usb/usb_halinit.c"
s = open(p).read()
a = "#endif /* DBG_HAL_INIT_PROFILING */\n"
assert a in s
s = s.replace(a, a + '#undef HAL_INIT_PROFILE_TAG\n#define HAL_INIT_PROFILE_TAG(stage) do { printk(KERN_ERR "rtw-trace: hal %s\\n", #stage); msleep(300); } while (0)\n', 1)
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

# 3) end of rtl8188eu_hal_init and every step of rtw_hal_init after it
p = D + "/hal/rtl8188e/usb/usb_halinit.c"
s = open(p).read()
a = "\treturn status;\n}\n\nvoid _ps_open_RF("
assert a in s
s = s.replace(a, "\t" + T + "\n" + a, 1)
open(p, "w").write(s)

p = D + "/hal/hal_intf.c"
s = open(p).read()
start = s.index("uint\t rtw_hal_init(_adapter *padapter)")
end = s.index("\n}\n", start)
body = s[start:end]
k = 0
for line in ["rtw_set_hw_init_completed(padapter, _TRUE);", "rtw_restore_mac_addr(padapter);",
             "for (i = 0; i < dvobj->iface_nums; i++)", "rtw_led_control(padapter, LED_CTL_POWER_ON);",
             "init_hw_mlme_ext(padapter);", "rtw_hal_init_opmode(padapter);", "return status;"]:
    m = re.search(r"\n(\t+)" + re.escape(line), body)
    assert m, line
    ind = m.group(1)
    body = body[:m.start()] + "\n" + ind + T + body[m.start():]
    k += 1
s = s[:start] + body + s[end:]
open(p, "w").write(s)
print("trace.py: + %d rtw_hal_init points" % k)
