#!/system/bin/sh
# KernelSU action button: load the driver if needed, then toggle rtl0 between managed and monitor.
MODDIR=${0%/*}
IW=/data/data/com.termux/files/usr/bin/iw
[ -x "$IW" ] || IW=$(command -v iw)

sh "$MODDIR/load.sh" load
if ! ip link show rtl0 >/dev/null 2>&1; then
  echo "rtl0 not present: plug in the adapter (and enable OTG)."
  exit 0
fi
if [ -z "$IW" ] || [ ! -x "$IW" ]; then
  echo "iw not found. In Termux: pkg install root-repo && pkg install iw"
  ip link set rtl0 up
  sh "$MODDIR/load.sh" status
  exit 0
fi

cur=$($IW dev rtl0 info 2>/dev/null | awk '/type/ {print $2}')
ip link set rtl0 down
if [ "$cur" = "monitor" ]; then
  $IW dev rtl0 set type managed && echo "rtl0 -> managed"
else
  $IW dev rtl0 set type monitor && echo "rtl0 -> monitor"
fi
ip link set rtl0 up
echo
$IW dev rtl0 info
