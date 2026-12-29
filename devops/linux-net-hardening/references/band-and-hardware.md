# WiFi band decisions & hardware vetting for Linux servers

## Band choice procedure (per machine, evidence-based)

Never recommend a band switch without collecting all five facts:

1. `iw list` — does the phy actually expose Band 2 (5 GHz) with VHT? Note `VHT RX/TX highest supported` (0 Mbps entries = degraded/limited table).
2. `iw phy phy0 channels` — count ENABLED vs disabled 5 GHz channels. **Channel availability differs per chip/regdomain on the same LAN**: under one regulatory domain, ch 149–165 can be disabled on a Pi's brcmfmac while fully enabled on a Realtek rtw88 USB dongle. An AP broadcasting only on a channel disabled for that chip is invisible/unusable there.
3. Live scan for the target SSID on 5 GHz (`iw dev <if> scan | grep -c 'freq: 5'` or nmcli). Zero visible 5 GHz APs = cannot switch, regardless of capability claims.
4. Current link quality on the existing band: signal dBm, bitrate, `tx failed`, `beacon loss` (`iw dev <if> station dump`).
5. Workload bandwidth need: light infra (git/secrets/tunnel) does fine on clean 2.4 GHz; video streaming/emulator/TTS wants 5 GHz.

Recommendation rule: stay on the current band unless (a) signal < ~−70 dBm, (b) band congestion is measurably hurting, or (c) the target band is confirmed usable (steps 2–3). Stability beats throughput on infrastructure nodes.

## Chip quirks that drive band/driver decisions

- **Realtek RTL8821CU/8811CU (rtw88_8821cu, USB)**: works in-kernel since 6.2 (good since 6.12), but morrownr's USB-WiFi reference marks the CU family "Not recommended for Linux" due to IPS power-save quirks: `failed to get tx report from firmware`, `firmware failed to leave lps state`, auth timeouts, random drops. Mitigation = disable Wi-Fi power save + USB autosuspend (SKILL.md §3); verified fix restores TX rate adaptation (MCS1→MCS3) and stops firmware errors. 1×1, ~433 Mbps ceiling.
- **Broadcom BCM4345/6 (brcmfmac, Pi 5 onboard SDIO)**: mature driver; defaults power-save ON at every association — watchdog must enforce off. 5 GHz channel availability varies by regdomain/firmware (see step 2 above); live-scan before promising a 5 GHz switch.
- Composite USB devices (wifi+BT): after re-plug, wifi function can hang during probe with no interface appearing — try a different USB port.

## Consumer dongle purchase vetting ("should I buy this device?")

Workflow:
1. Resolve short links (amzn.in/d/…) via `curl -sL -o /dev/null -w '%{url_effective}'` to get the ASIN/product page; extract real specs from the listing (web_extract).
2. Red flags for Linux use: chipset undisclosed by manufacturer; official OS support says "Windows only"; nano form factor with tiny internal antenna (reviews mention weak signal); USB 2.0 interface with inflated "up to X Mbps" marketing math (1×1 AC reality ≈ 200–300 Mbps real).
3. Authority table: morrownr/USB-WiFi `USB_WiFi_Chipsets.md` lists in-kernel driver version + "Recommended for Linux" per chipset. Recommended picks: MediaTek MT7610U/MT7612U (in-kernel mt7610u/mt76x2u since 4.19), MT7921U (Wi-Fi 6, in-kernel since 5.18). Avoid buying Realtek CU-family sticks for servers.
4. Post-arrival decision (before configuring): `lsusb`. IDs starting `0bda:c8xx`/`0bda:b8xx` (Realtek CU family) = same driver-bug lineage as known-problem dongles → return within the return window. `0e8d:` (MediaTek) = keep.
5. For servers, rank options: wired Ethernet > MediaTek USB > onboard Wi-Fi > Realtek USB dongle. Ethernet eliminates the whole failure class for machines running tunnels/critical services.
