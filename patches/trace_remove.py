#!/usr/bin/env python3
"""Debug: slow markers along the USB disconnect / unload path (the phone panics
in del_timer_sync somewhere after rtw_ndev_uninit)."""
import sys, re
D = sys.argv[1]
T = 'do { printk(KERN_ERR "rtw-rm: %s:%d\\n", __func__, __LINE__); msleep(200); } while (0);'

def mark(path, func_head, lines):
    s = open(path).read()
    start = s.index(func_head)
    end = s.index("\n}\n", start)
    body = s[start:end]
    n = 0
    for line in lines:
        m = re.search(r"\n(\t+)" + re.escape(line), body)
        if not m:
            continue
        ind = m.group(1)
        body = body[:m.start()] + "\n" + ind + T + body[m.start():]
        n += 1
    open(path, "w").write(s[:start] + body + s[end:])
    return n

n = 0
n += mark(D + "/os_dep/linux/usb_intf.c", "static void rtw_dev_remove(struct usb_interface *pusb_intf)\n{",
          ["rtw_os_ndevs_unregister(dvobj);", "rtw_set_drv_stopped(padapter);", "rtw_stop_cmd_thread(padapter);",
           "rtw_usb_primary_adapter_deinit(padapter);", "usb_dvobj_deinit(pusb_intf);", "return;"])
n += mark(D + "/os_dep/linux/usb_intf.c", "static void rtw_usb_primary_adapter_deinit(_adapter *padapter)\n{",
          ["rtw_dev_unload(padapter);", "rtw_free_drv_sw(padapter);", "rtw_os_ndev_free(padapter);",
           "rtw_vmfree((u8 *)padapter, sizeof(_adapter));"])
n += mark(D + "/os_dep/linux/os_intfs.c", "void rtw_os_ndev_unregister(_adapter *adapter)\n{",
          ["rtw_cfg80211_ndev_res_unregister(adapter);", "if ((adapter->DriverState != DRIVER_DISAPPEAR) && netdev) {",
           "rtw_wiphy_unregister(adapter_to_wiphy(adapter));"])
n += mark(D + "/os_dep/linux/os_intfs.c", "void rtw_os_ndevs_unregister(struct dvobj_priv *dvobj)\n{",
          ["rtw_cfg80211_dev_res_unregister(dvobj);"])
n += mark(D + "/os_dep/linux/ioctl_cfg80211.c", "void rtw_wdev_unregister(struct wireless_dev *wdev)\n{",
          ["rtw_cfg80211_indicate_scan_done(adapter, _TRUE);", "if (pwdev_priv->pmon_ndev) {"])
n += mark(D + "/os_dep/linux/ioctl_cfg80211.c", "void rtw_wiphy_unregister(struct wiphy *wiphy)\n{",
          ["rtw_cfgvendor_detach(wiphy);", "return wiphy_unregister(wiphy);"])
n += mark(D + "/os_dep/linux/os_intfs.c", "u8 rtw_free_drv_sw(_adapter *padapter)\n{",
          ["free_mlme_ext_priv(&padapter->mlmeextpriv);", "rtw_free_cmd_priv(&padapter->cmdpriv);",
           "rtw_free_mlme_priv(&padapter->mlmepriv);", "_rtw_free_xmit_priv(&padapter->xmitpriv);",
           "_rtw_free_sta_priv(&padapter->stapriv);", "_rtw_free_recv_priv(&padapter->recvpriv);",
           "rtw_free_pwrctrl_priv(padapter);", "rtw_hal_free_data(padapter);", "return _SUCCESS;"])
n += mark(D + "/core/rtw_sta_mgt.c", "u32\t_rtw_free_sta_priv(struct\tsta_priv *pstapriv)\n{",
          ["rtw_mfree_sta_priv_lock(pstapriv);", "if (pstapriv->pallocated_stainfo_buf)", "return _SUCCESS;"])
n += mark(D + "/os_dep/linux/os_intfs.c", "u8 rtw_free_drv_sw(_adapter *padapter)\n{", ["if (is_primary_adapter(padapter))"])
print("trace_remove.py: %d markers" % n)
