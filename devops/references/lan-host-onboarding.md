# LAN Host Onboarding & Migration Feasibility

Workflow for bringing a fresh LAN host (e.g. Raspberry Pi) under management and assessing whether services can migrate onto it.

## 1. Password-only SSH bootstrap (before keys exist)

A fresh host often only accepts password auth. Automate it with an `expect` script driven from Python:

- Pass the credential via an **environment variable** read inside the expect script — never inline it in the spawn command string; secret-looking literals in tool calls can be rewritten pre-execution.
- Discriminate outcomes by exit code: match the password prompt → send credential and `exp_continue`; a denial message → distinct exit code (bad creds); timeout → another (host down/wrong IP). A wrong-password run then fails fast instead of burning retries.
- Probe with a trivial command first (`echo LOGIN_OK; hostname; uname -mr`) before any configuration work.
- For commands containing quotes or `$`, write a local script file, copy it to the host's `/tmp/`, then execute it — do not nest a heredoc inside the expect spawn string; nested quoting breaks it.

## 2. WiFi auto-connect on modern Ubuntu (netplan, not wpa_supplicant.conf)

Ubuntu 24.04+/Pi images manage WiFi through **netplan + systemd-networkd**. The old `/etc/wpa_supplicant/wpa_supplicant.conf` path is legacy — a manually started supplicant process may still be using it even though netplan is the configured manager.

Procedure:
1. Check which manager is live: look for running networkd/supplicant processes and `systemctl status systemd-networkd`.
2. Back up any existing conf before touching it.
3. Create a numbered netplan YAML above cloud-init's `50-cloud-init.yaml`, `renderer: networkd`, `wifis:` section with the access-point SSID + password, then restrict file permissions to owner-only (netplan complains about world-readable files holding credentials).
4. Apply netplan, then verify connectivity (ping an external IP, check the interface address).
5. Only after connectivity works through netplan, remove the legacy supplicant conf.

Note: the `wireless-tools` package does not exist on recent Ubuntu releases — install `iw` for wireless diagnostics instead.

## 3. Network tooling baseline

Fresh Ubuntu server images lack most diagnostic tools. Install as a batch (nmap, net-tools, traceroute, DNS utils, iperf3, iw) and verify each with `which` afterward.

## 4. Remote-access hardening sequence

Order matters — never weaken auth before the stronger method is proven:

1. Set up client-side access per the canonical runbook in the platform repo (`iacgenie-platform/infra/docs/HOME-SERVER.md` has the established shape; `RASPBERRY-PI.md` the newer variant): named client credential file, server-side trust entry, `Host` alias in the client SSH config.
2. **Test the new auth method works** before changing any server auth settings; keep an existing session open as a safety net while doing so.
3. Only then flip the server to key-only auth and restart the SSH daemon.
4. Make the client credential load automatically in every shell session (guarded auto-load in the shell profile) so the alias works everywhere.

### Elevated-script pitfall

When a setup script runs with elevated privileges, `~` resolves to the **admin** home, not the target user's — artifacts created there are invisible to the intended user. Run user-facing steps as the target user or use absolute user-home paths, and verify placement afterward.

## 5. Document in the platform repo

Per-user convention: every managed host gets a runbook doc at `iacgenie-platform/infra/docs/<HOST>.md` (VM details table, access setup, network config, installed tools, maintenance commands, troubleshooting, related-hosts table). Commit it — the repo is the source of truth for infra knowledge.

## 6. Migration feasibility assessment (RAM/CPU/host capabilities)

Before promising a service migration to a smaller host, gather facts on BOTH sides:

- **Source footprint**: measure real usage, not image size — per-container stats for each candidate; data-directory sizes.
- **Target capacity**: memory headroom, core count, load average; check for hardware virtualization support (decides whether Android emulators / VMs are viable at all); free disk; CPU model.
- **Rule-of-thumb idle footprints**: reverse proxy tens of MB, tunnel daemon tens of MB, Gitea binary ~200 MB, headless browser ~300–500 MB per instance, Android emulator (ARM64 + virtualization) multiple GB with heavy CPU during boot/builds. Running services as bare binaries instead of containers saves the runtime's own few-hundred-MB overhead.
- **CPU is usually the real bottleneck, not RAM**: fewer/slower cores turn minute-long builds into multi-minute ones even when memory fits. Call out contention scenarios (emulator + build + CI overlapping), not just worst-case sums.
- Present the verdict per-service (easy win / feasible-with-caveats / not recommended) rather than a single yes/no, and flag unknowns (e.g. a host that is offline and could not be measured) explicitly instead of guessing.
