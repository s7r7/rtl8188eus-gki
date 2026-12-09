#!/system/bin/sh
# Loads the driver once root is active, then brings rtl0 up whenever the adapter is plugged in.
# Bootloop guard: if a previous load never finished, autoload is turned off.
MODDIR=${0%/*}
LOG=/data/local/tmp/rtl8188eus.log
MARK="$MODDIR/.loading"
exec >>"$LOG" 2>&1
echo "=== start $(date) ==="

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
sleep 10

touch "$MARK"; sync
sh "$MODDIR/load.sh" load
rm -f "$MARK"; sync

# bring rtl0 up each time the adapter (re)appears
last=""
while grep -q '^8188eu ' /proc/modules; do
  idx=$(cat /sys/class/net/rtl0/ifindex 2>/dev/null)
  if [ -n "$idx" ] && [ "$idx" != "$last" ]; then
    sleep 2
    ip link set rtl0 up && echo "rtl0 up (ifindex $idx)"
    last=$idx
  fi
  [ -z "$idx" ] && last=""
  sleep 3
done
