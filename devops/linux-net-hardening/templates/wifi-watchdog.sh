#!/bin/bash
# WiFi watchdog: enforce power-save OFF and recover stale association.
# Install as /usr/local/bin/wifi-watchdog-<host>.sh + oneshot service + timer
# (OnBootSec=45s, OnUnitActiveSec=60s, AccuracySec=5s, WantedBy=timers.target).
# Works for NetworkManager AND netplan/networkd hosts. Adjust IFACE per host.
IFACE=wlan0            # e.g. wlxe0ad4752659c on NM hosts
STATE=/run/wifi-watchdog.failcount
LOG=/var/log/wifi-watchdog.log
log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$LOG"; }

IW=$(command -v iw || echo /usr/sbin/iw)
# 1) Enforce power-save off (brcmfmac re-enables PS at every association)
"$IW" dev "$IFACE" set power_save off 2>/dev/null

# 2) Gateway reachability
GW=$(ip route show default 2>/dev/null | awk '/default/ {print $3; exit}')
[ -z "$GW" ] && { log "ERROR: no default gateway"; exit 1; }
if ping -c 2 -W 3 -I "$IFACE" "$GW" &>/dev/null; then
  echo 0 > "$STATE"; exit 0
fi

N=$(($(cat "$STATE" 2>/dev/null || echo 0) + 1)); echo "$N" > "$STATE"
log "WARN: gateway $GW unreachable via $IFACE (count $N/3)"
[ "$N" -lt 3 ] && exit 0

log "INFO: attempting WiFi recovery"
WPAD=$(command -v wpa_cli || echo /sbin/wpa_cli)
"$WPAD" -i "$IFACE" reconnect >/dev/null 2>&1 || true
sleep 2
"$IW" dev "$IFACE" disconnect >/dev/null 2>&1 || true
sleep 3
# NetworkManager hosts: nmcli con down/up <active-ssid> instead; or netplan apply.
networkctl renew "$IFACE" >/dev/null 2>&1 \
  || networkctl reconfigure "$IFACE" >/dev/null 2>&1 \
  || netplan apply >/dev/null 2>&1 || true

if ping -c 2 -W 3 -I "$IFACE" "$GW" &>/dev/null; then
  log "INFO: recovery successful"
else
  log "ERROR: recovery failed — still unreachable"
fi
echo 0 > "$STATE"
exit 0
# Pitfall: never use iwconfig in this script — wireless-tools is usually absent and
# the failure is silent; always use iw.
