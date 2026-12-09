#!/system/bin/sh
# KernelSU action button: load the driver if it is not loaded, then show status.
MODDIR=${0%/*}
sh "$MODDIR/load.sh" load
echo
sh "$MODDIR/load.sh" status
echo
echo "Log: /data/local/tmp/rtl8188eus.log"
