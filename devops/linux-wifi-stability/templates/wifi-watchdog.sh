#!/bin/bash
# WiFi watchdog: detect gateway unreachable, recover via NM reconnect or driver reload.
# Run as root (systemd service) so modprobe works without sudo.
# Adjust IFACE / GATEWAY / module name per host before installing.
IFACE="wlxe0ad4752659c"      # e.g. wlan0 / wlo1 — check `ip link`
GATEWAY="192.168.0.1"        # from `ip route` default via ...
MODULE="rtw88_8821cu"        # from `lsmod` for the dongle in use
CHECK_INTERVAL=15
FAIL_THRESHOLD=3
fails=0

while true; do
    sleep "$CHECK_INTERVAL"
    if ping -c 1 -W 3 "$GATEWAY" &>/dev/null; then
        fails=0
    else
        fails=$((fails+1))
        if [ "$fails" -ge "$FAIL_THRESHOLD" ]; then
            logger -t wifi-watchdog "Gateway unreachable ${fails}x — attempting recovery"
            nmcli device disconnect "$IFACE" 2>/dev/null
            sleep 2
            nmcli device connect "$IFACE" 2>/dev/null
            sleep 5
            if ! ping -c 1 -W 3 "$GATEWAY" &>/dev/null; then
                logger -t wifi-watchdog "NM reconnect failed — reloading $MODULE driver"
                nmcli device disconnect "$IFACE" 2>/dev/null
                sleep 1
                modprobe -r "$MODULE" 2>/dev/null
                sleep 2
                modprobe "$MODULE" 2>/dev/null
                sleep 8
                nmcli device connect "$IFACE" 2>/dev/null
            fi
            fails=0
        fi
    fi
done
