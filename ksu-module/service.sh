#!/system/bin/sh
# Loads the driver at boot, after the vendor cfg80211 is up.
# Bootloop guard: if a previous load never finished (kernel crash), autoload is turned off.
MODDIR=${0%/*}
LOG=/data/local/tmp/rtl8188eus.log
MARK="$MODDIR/.loading"
exec >>"$LOG" 2>&1
echo "=== boot $(date) ==="

if [ -f "$MODDIR/no_autoload" ]; then
  echo "autoload is OFF (use the action button or load.sh load)"
  exit 0
fi
if [ -f "$MARK" ]; then
  echo "previous load did not finish -> autoload turned OFF for safety"
  rm -f "$MARK"
  touch "$MODDIR/no_autoload"
  exit 0
fi

i=0
while ! grep -q '^cfg80211 ' /proc/modules; do
  i=$((i + 1))
  [ $i -gt 90 ] && { echo "vendor cfg80211 never loaded, giving up"; exit 1; }
  sleep 2
done
sleep 15

touch "$MARK"; sync
sh "$MODDIR/load.sh" load
rm -f "$MARK"; sync
