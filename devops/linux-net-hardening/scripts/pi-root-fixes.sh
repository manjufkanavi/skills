#!/bin/bash
# Proven root-fix pattern for netplan/networkd hosts WITHOUT interactive sudo
# (run via docker-group nsenter + systemd-run, see SKILL.md §2):
#   PART 1: install network debugging toolkit (apt-lock aware)
#   PART 2: wifi watchdog (power-save off enforcement + stale-link recovery)
#   PART 3: netplan consolidation to ONE ssid, with rollback safety pill
# Adapt: IFACE, package list, SSID/PSK extraction (<TARGET_SSID>), rollback paths.
set -u
export DEBIAN_FRONTEND=noninteractive
IFACE=wlan0
log() { echo "[$(date '+%F %T')] $*"; }

log "disk: $(df -h / | tail -1)"
log "=== PART 1: apt packages ==="
for i in $(seq 1 60); do
  flock -n /var/lib/dpkg/lock-frontend -c true 2>/dev/null && break
  log "apt lock busy, waiting... ($i/60)"; sleep 5
done
apt-get update -qq > /tmp/apt-update.log 2>&1; log "apt update rc=$?"
echo "wireshark-common wireshark-common/install-setuid boolean false" | debconf-set-selections
PKGS="iproute2 net-tools dnsutils whois traceroute mtr-tiny iputils-tracepath tcpdump tshark ngrep nmap masscan arp-scan iperf3 speedtest-cli fping hping3 netperf iftop nethogs bmon ifstat nload iptraf-ng vnstat iptables ipset conntrack bridge-utils iw rfkill strace ltrace bpftrace sysstat lsof ethtool socat ldnsutils ipcalc isc-dhcp-client wireguard-tools ndisc6"
AVAIL=""; SKIP=""
for p in $PKGS; do
  if apt-cache show "$p" >/dev/null 2>&1; then AVAIL="$AVAIL $p"; else SKIP="$SKIP $p"; fi
done
log "not-in-repo:$SKIP"
apt-get install -y $AVAIL > /tmp/apt-install.log 2>&1
log "apt install rc=$?"; tail -3 /tmp/apt-install.log
