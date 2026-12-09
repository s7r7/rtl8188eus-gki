#!/system/bin/sh
SKIPUNZIP=0
set_perm_recursive "$MODPATH" 0 0 0755 0644
set_perm "$MODPATH/load.sh" 0 0 0755
set_perm "$MODPATH/service.sh" 0 0 0755
set_perm "$MODPATH/action.sh" 0 0 0755

KREL=$(uname -r)
ui_print "- Kernel: $KREL"
case "$KREL" in
  5.10.*-android12-9-*) ui_print "- Kernel generation OK (android12-5.10)";;
  *) ui_print "! This driver was built for android12-5.10 GKI only"; abort "! Wrong kernel";;
esac

if [ -d /data/adb/modules/usbwifi_gki ]; then
  ui_print "! Old module 'usbwifi_gki' is installed."
  ui_print "! Disable or remove it, it tries to replace cfg80211."
fi

if [ -f "$MODPATH/report.txt" ]; then
  ui_print "- Build check: $(grep '^RESULT' "$MODPATH/report.txt")"
fi
ui_print "- First load is manual: press the action button after reboot."
ui_print "- After one successful load, it loads at every boot."
ui_print "- Bootloop? Hold Volume Down at boot (safe mode) to disable modules."
