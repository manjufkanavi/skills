# Broadcom BCM4345/6 (brcmfmac) — Raspberry Pi 3/4/5 onboard WiFi

Chip: CYW43455 (BCM4345/6), SDIO-attached, driver `brcmfmac` (+ `brcmfmac_cyw`/`brcmfmac_wcc` plugin on Pi 5). Not USB/PCI — invisible to lspci/lsusb; find it via `lsmod | grep brcmf` and `journalctl -k | grep brcmfmac` (prints chip id + firmware version, e.g. `using brcm/brcmfmac43455-sdio for chip BCM4345/6`).

## Known firmware/driver failure modes (all reproduce on stock configs)

| Symptom | Mechanism | Fix |
|---|---|---|
| `brcmf_set_channel: set chanspec ... fail, reason -52` bursts, log flooding, wake-up stalls | Survey/dump_obss feature retunes through regulatory-invalid channels after every scan | `feature_disable=0x282000` (disables dump_obss + SAE_EXT bits) |
| Random disconnects/reconnect loops, scan failures after boot | Roaming engine fights the AP / SAE external-auth handshake bugs | `roamoff=1`; on WPA3-SAE issues try adding bit 25 (`feature_disable=0x2282000`) to disable SAE_EXT |
| Self-disassociation every ~60s on 5GHz channels 149–165 when AP sends a Country IE | Firmware mishandles regulatory domain overwrite from AP Country IE on UNII-3 channels | Avoid UNII-3 channels on this AP, or use kernel build with `REGULATORY_COUNTRY_IE_IGNORE`; 2.4GHz/UNII-1/2A unaffected |
| After reboot: `ASSOC-REJECT status_code=16`, station never ACKs AP's auth response, headless box offline until power cycle | Firmware RX bug on auth frames (seen on fw 7.45.286) | Prefer firmware 7.45.265 over .286 (regressions reported); recovery = `modprobe -r brcmfmac_cyw brcmfmac && modprobe brcmfmac` without reboot |

## Canonical modprobe config

```bash
sudo tee /etc/modprobe.d/brcmfmac.conf <<'EOF'
options brcmfmac roamoff=1 feature_disable=0x282000
options brcmfmac_cyw roamoff=1
EOF
sudo update-initramfs -u   # then reboot; verify via /sys/module/brcmfmac/parameters/
```

Pitfalls:
- An `/etc/modprobe.d/` file REPLACES (not merges with) any same-named file under `/lib/modprobe.d/`. If a guide tells you to write only `roamoff=1` there, you've silently dropped `feature_disable=0x282000`. Always copy the full RPi OS line.
- Valid params (check with `modinfo brcmfmac`): `roamoff`, `feature_disable`, `debug`, `p2pon`, `fcmode`, `txglomsz`, `ignore_probe_fail`.
- Community-validated combo (firmware .265 + `roamoff=1 feature_disable=0x282000`) ran 12+ days with zero -52 errors — treat as the baseline, not a last resort.

## Escalation ladder when onboard WiFi still misbehaves

1. Apply canonical modprobe config + reboot, verify params loaded.
2. Watchdog with driver-reload escalation (`templates/wifi-watchdog.sh` pattern, adapted: `modprobe -r brcmfmac_cyw brcmfmac; modprobe brcmfmac` instead of NM reconnect).
3. Last resort users actually report success with: disable onboard WiFi (`dtoverlay=disable-wifi` in `/boot/firmware/config.txt`) + a quality USB adapter. Be honest that the onboard chip's support is historically poor; Ethernet > USB > onboard reliability-wise.
