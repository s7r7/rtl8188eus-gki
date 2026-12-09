#!/system/bin/sh
# Manual control: sh /data/adb/modules/rtl8188eus_gki/load.sh load|unload|status
MODDIR=${0%/*}
KO=$(ls "$MODDIR"/*.ko 2>/dev/null | head -1)
# Do not use the wlan%d / p2p%d names: Android's Qualcomm Wi-Fi HAL owns wlan0/wlan1/p2p0
# and would try to drive our interface (system_server restarts, freezes).
# rtw_fw_iol=0: the IOL efuse-patch path hangs at interface up on this phone
PARAMS="ifname=rtl%d if2name=rtlp%d rtw_fw_iol=0"
NAME=$(basename "$KO" .ko)

is_loaded() { grep -q "^$NAME " /proc/modules; }

case "$1" in
  load)
    if is_loaded; then echo "[i] $NAME already loaded"; exit 0; fi
    if ! grep -q '^cfg80211 ' /proc/modules; then echo "[!] vendor cfg80211 is not loaded yet"; exit 1; fi
    if insmod "$KO" $PARAMS; then
      echo "[+] $NAME loaded"
      rm -f "$MODDIR/no_autoload"
    else
      echo "[!] insmod failed. Last kernel messages:"
      dmesg | grep -iE "$NAME|8188|symbol|disagrees|cfi|module" | tail -20
      exit 1
    fi
    ;;
  unload)
    rmmod "$NAME" && echo "[+] $NAME unloaded"
    ;;
  status)
    grep -E "^($NAME|cfg80211) " /proc/modules
    ip -o link | grep -oE '(rtl|rtlp|wlan)[0-9]+[^ ]*' 
    [ -f "$MODDIR/no_autoload" ] && echo "[i] autoload at boot is OFF"
    ;;
  *)
    echo "usage: sh $MODDIR/load.sh load|unload|status"
    ;;
esac
