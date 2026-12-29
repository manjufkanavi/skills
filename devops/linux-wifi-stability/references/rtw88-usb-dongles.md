# Realtek rtw88 USB dongles (RTL8811AU/CU, 8821AU/CU, 8812AU/BU/CU, 8822BU/CU)

In-kernel `rtw88_*` drivers on modern kernels (≥6.14 recommended over the deprecated out-of-tree morrownr/8821cu driver). These chips share failure modes; fixes below apply across the family.

## Known firmware failure mode: TX report timeout → wedge

Symptom chain:
1. `rtw88_XXXX: failed to get tx report from firmware` in dmesg, often followed ~40s later by `deauthenticating ... by local choice (Reason: 3=DEAUTH_LEAVING)`.
2. When the dongle stops answering on the USB bus (register reads return `-110`/ETIMEDOUT), the driver's watchdog worker (`rtw_watch_dog_work` → IQK/TX-power-tracking) spins on failing USB I/O **while holding the wiphy mutex**. Everything queues behind it.
3. NetworkManager blocks in uninterruptible sleep (`D` state, "blocked for more than 122 seconds" traces) polling station info — network is dead until USB re-enumeration (reboot or replug).
4. Shutdown also hangs: D-state tasks can't be killed even by SIGKILL, so systemd-shutdown waits on NetworkManager/wpa_supplicant.

**Trigger is Wi-Fi power management.** Disabling it removes the trigger; the device never wedges.

## Fix checklist (all three layers)

1. **NetworkManager power-save off** — `/etc/NetworkManager/conf.d/zz-wifi-powersave-off.conf`:
   ```
   [connection]
   wifi.powersave = 2
   ```
   Many distros ship `default-wifi-powersave-on.conf` with `wifi.powersave = 3`; conf.d is read alphabetically so a `zz-` file wins. Per-profile `802-11-wireless.powersave 2` is NOT enough — set the global default too.
2. **Driver deep link-power-save off** — `/etc/modprobe.d/rtw88-stability.conf`:
   ```
   options rtw88_core disable_lps_deep=1
   options rtw88_usb switch_usb_mode=N
   ```
   Delete older `/etc/modprobe.d/rtw88*.conf` files with duplicate options (duplicate option files cause module-load failures), then `update-initramfs -u`. Verify at runtime: `/sys/module/rtw88_core/parameters/disable_lps_deep` should read `Y`/`1`.
3. **USB autosuspend off for the dongle** — udev rule matching exact IDs (e.g. `ATTR{idVendor}=="0bda", ATTR{idProduct}=="c820"`) setting `power/control=on`, plus kernel cmdline `usbcore.autosuspend=-1` in GRUB for belt-and-braces. Check current state under `/sys/bus/usb/devices/<bus-port>/power/`.

## Diagnostic shortcuts

- `iw dev <if> station dump`: watch `tx failed`, `beacon loss`, `rx drop misc` climbing = link degrading before a drop.
- `dmesg | grep 'denied authentication (status 33)'` in a loop against one BSSID while another profile wins = NM profile priority war, not a driver problem (see SKILL.md rule).
- Dongle on a USB 2.0 port vs 3.0: 3.0 gives steadier power but radiates 2.4/5 GHz RF noise near the antenna — a short extension cable away from the case/port helps both.
- Router side: keep 5GHz on a fixed non-DFS channel; disable band steering / merged SSIDs (merged SSIDs are a common source of status-33 auth denials for these chips); 40 MHz width trades throughput for stability in noisy RF environments.

## Watchdog escalation ladder

When power-save fixes still leave occasional wedges (firmware bugs are unresolved upstream):
1. Ping gateway every ~15s; after N consecutive failures (N≈3):
2. `nmcli device disconnect && nmcli device connect` (cheap, works for NM-level wedges).
3. If still down: `modprobe -r rtw88_<chip>` → `modprobe rtw88_<chip>` → reconnect (virtual replug, restores in seconds without reboot).
4. Run as a root systemd service (`Restart=always`) so modprobe needs no sudo; log each recovery via `logger -t wifi-watchdog` so frequency is measurable.

Templates: `templates/wifi-watchdog.sh`, `templates/wifi-watchdog.service`.

## Last resort

If drops persist after all layers: Ethernet, or replace with an Intel AX200/AX210 PCIe card (mature in-kernel driver, effectively zero-maintenance on Linux).
