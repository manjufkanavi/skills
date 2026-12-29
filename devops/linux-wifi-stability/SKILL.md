---
name: linux-wifi-stability
description: Use when Linux WiFi drops repeatedly or fails after reboot.
---

# Linux WiFi Stability — Diagnose & Fix

For making a Linux machine's WiFi (especially USB dongles) stable across disconnects and reboots. Works over SSH on remote hosts.

## Diagnosis order (batch into few SSH calls)

0. **Identify the managing stack FIRST**: `systemctl status NetworkManager systemd-networkd wpa_supplicant`, `which nmcli`. Servers/minimal images often use netplan + systemd-networkd + wpa_supplicant with NO NetworkManager — `nmcli` rules simply don't apply; edit `/etc/netplan/*.yaml` instead.
1. **Identify hardware + driver**: `lspci | grep -i wireless`, `lsusb` (for USB), onboard SoC WiFi shows in NEITHER — use `lsmod | grep -E 'rtw|iwl|ath|mt7|brcm'` and `journalctl -k | grep -iE 'brcmfmac|firmware'` to get chip + firmware version.
2. **Link state**: `iw dev <if> link`, `iw dev <if> station dump` (signal, bitrate, tx failed, beacon loss).
3. **Disconnect pattern**: `dmesg | grep -iE 'deauth|denied authentication|disassoc|beacon loss|firmware|usb.*(reset|disconnect)'`. The pattern tells you the cause: auth-denied loops = profile/AP issue; `deauth by local choice` = power save or driver; firmware errors = driver bug.
4. **NetworkManager state**: `nmcli device status`, `nmcli -f ... connection show <profile>` — check `autoconnect-priority`, `band`, `bssid`, `ipv4.method`, `powersave`.
5. **Power state**: `iw dev <if> get power_save`, USB `power/control` + `autosuspend` under `/sys/bus/usb/devices/*/`, `cat /sys/module/<mod>/parameters/*`, `iw reg get`.
6. **Check existing hardening**: `/etc/modprobe.d/*`, `/etc/udev/rules.d/*`, `/etc/NetworkManager/conf.d/*` — someone may have partially fixed this before; conflicting files cause confusion.

## Ubuntu Server on Raspberry Pi 5 (netplan + systemd-networkd, no NetworkManager)

- Pi 5 onboard WiFi = BCM4345/6 (CYW43455), driver `brcmfmac` + `brcmfmac_cyw` plugin (SDIO, not USB — USB autosuspend rules don't apply).
- Ubuntu server images ship WITHOUT the RPi OS stability params. Fix: `/etc/modprobe.d/brcmfmac.conf` → `options brcmfmac roamoff=1 feature_disable=0x282000` (exact RPi OS `rpi-brcmfmac.conf` values; fixes #6049/#7730 class bugs). `brcmfmac_cyw` takes no params.
- Verify after reboot: `cat /sys/module/brcmfmac/parameters/roamoff` → 1. `feature_disable` has no sysfs entry; modprobe success + roamoff=1 proves the options line parsed.
- Ubuntu Pi uses sudo-rs: `sudo -n` fails even for sudo-group users; pipe password via `sudo -S -p ''` stdin instead.
- WiFi config lives in netplan (`/etc/netplan/60-wifi.yaml`, renderer networkd) → generates wpa_supplicant config at runtime. Edit netplan, NOT /etc/wpa_supplicant/*.conf.
- Static-IP migration safety net: keep DHCP backup yaml in /root, enable a oneshot service that after ~75s checks for IPv4 and auto-restores DHCP + `netplan apply` if missing; self-disables on success. Log the outcome.
- Power save may come back ON after assoc even with driver params; keep the 60s watchdog's `iw set power_save off` as enforcement.

## Always-on rules

- **Check ALL NM profiles' autoconnect-priority before blaming the driver.** Multiple profiles for the same AP (e.g. a 2.4G and a 5G profile) where the higher-priority one gets auth-denied by the AP produces a reconnect loop that looks exactly like driver instability. Delete the losing profile or pin bands.
- **Pin the good profile**: `802-11-wireless.band a` (5GHz) or `bg` (2.4G), pin `bssid` to the AP radio MAC, `connection.autoconnect-retries 0` (forever), raise priority.
- **nmcli writes require root**: plain `nmcli connection modify/delete/up` fails with "Insufficient privileges" / "Not authorized to control networking" even when the SSH user has sudo — polkit blocks unprivileged writes while reads work fine. Always use `sudo nmcli`.
- **Never switch a remote host to static IP with a new address** — reuse the machine's CURRENT DHCP address (`ipv4.addresses <current>/24`, gateway/DNS from `ip route`) so SSH survives. Run `nmcli connection up` detached (`setsid nohup ... &`) since it blips the link and can kill the SSH session mid-script.
- **Static IP beats DHCP for WiFi servers**: DHCP renewal during a radio blip = total outage; static removes that failure mode.
- **USB WiFi: kill power save in all three places** — NetworkManager (`wifi.powersave = 2` in `/etc/NetworkManager/conf.d/zz-*.conf` so it wins alphabetically), driver deep-LPS params, and USB autosuspend (udev rule setting `power/control=on` for the exact idVendor:idProduct + `usbcore.autosuspend=-1` kernel cmdline via GRUB).
- **After editing `/etc/modprobe.d/`**: remove old/conflicting files for the same module, then `update-initramfs -u` (Ubuntu/elementary) or distro equivalent, else params may not apply at boot. Verify live state via `/sys/module/<mod>/parameters/<param>` — the file existing with the right value proves the param loaded.
- **Install a watchdog** for any dongle with a known driver-bug history: ping the gateway periodically; on repeated failure do NM reconnect, then module rmmod/modprobe as escalation (see templates/).
- **Be honest about chipset limits**: budget Realtek chips have unresolved in-kernel driver bugs; if fixes don't hold, recommend Ethernet or an Intel PCIe card rather than claiming victory.
- **Onboard Broadcom (Pi 3/4/5, brcmfmac): Ubuntu-family images miss the RPi OS stability options.** RPi OS ships `/lib/modprobe.d/rpi-brcmfmac.conf` with `options brcmfmac roamoff=1 feature_disable=0x282000`; Ubuntu does not, so you get `-52` set-chanspec spam, scan failures, and auth flakiness. Recreate the options file — but remember `/etc/modprobe.d/` SILENTLY OVERRIDES `/lib/modprobe.d/` per-file, so your file must carry the COMPLETE option line (plus `options brcmfmac_cyw roamoff=1` — the Pi 5 uses the `brcmfmac_cyw`/`brcmfmac_wcc` plugin module too). See `references/bcm4345-brcmfmac-onboard.md`.
- **Probe with `sudo -n true` before spending sudo attempts**: on hosts with sudo-rs, failed interactive auths LOCK OUT after 3 tries. Most diagnosis works unprivileged: `iw dev info/link`, `iw reg get`, `iw dev get power_save`, `journalctl -k`, `/proc/net/wireless`, `ip addr/route`. Batch those; ask the user for sudo only for writes.

## References & templates

- `references/rtw88-usb-dongles.md` — Realtek rtw88 family (RTL88xxCU/AU/BU): known firmware failure modes, exact module params, watchdog rationale.
- `references/bcm4345-brcmfmac-onboard.md` — Broadcom BCM4345/6 onboard WiFi (Pi 3/4/5): failure-mode table (-52 chanspec, Country IE 60s disconnect loop, auth-no-ACK), canonical modprobe config, escalation ladder.
- `templates/wifi-watchdog.sh` + `templates/wifi-watchdog.service` — gateway-ping watchdog with NM-reconnect → driver-reload escalation; install as systemd service (run as root so modprobe works without sudo).
