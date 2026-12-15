---
title: "Router Diagnostics Optimization — Diagnose and optimize home router performance"
sidebar_label: "Router Diagnostics Optimization"
description: "Diagnose and optimize home router performance"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Router Diagnostics Optimization

Diagnose and optimize home router performance.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/devops/router-diagnostics-optimization` |
| Path | `optional-skills/devops/router-diagnostics-optimization` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `router`, `wifi`, `bufferbloat` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Router Diagnostics and Optimization

Use when a home router is suspected of causing latency, throughput, or stability issues. Covers diagnosis from the Linux host, WiFi power-save fixes, bufferbloat detection, and router UI optimization (Honor/Huawei CD28 pattern documented in references/). Always verify before and after each change with real tool output.

## When to Use

- Latency or throughput complaints on a home network
- Router ping spikes (>10 ms idle, >30 ms spikes) to the default gateway
- Suspected bufferbloat (latency jumps under load)
- WiFi instability on 2.4 GHz band
- Before and after router configuration changes

## Procedure

### 1. Diagnose from the host

1. **Identify gateway and interface.**
   ```
   ip route | grep default
   ip -brief addr
   ```
   Note the default gateway IP and the active interface (wlan0/eno1). If Ethernet (eno1) shows NO-CARRIER, the host is on WiFi only.

2. **Check WiFi link quality and power save.**
   ```
   iw dev wlan0 link
   iw dev wlan0 get power_save
   ```
   Signal above -60 dBm is good. Power save ON causes latency spikes on the LAN — a common, fixable cause of 50–100 ms router ping spikes.

3. **Ping the gateway idle.**
   ```
   ping -c 5 <gateway-ip>
   ```
   LAN gateway should answer ~1–3 ms. Anything above ~10 ms idle, or spikes above ~30 ms, indicates local WiFi or router bufferbloat.

4. **Test for bufferbloat under load.**
   Ping the gateway continuously while saturating the download (4+ parallel downloads or speedtest). If gateway latency jumps >20 ms under load (e.g. idle ~3 ms → 100 ms under load), the router has bufferbloat and needs QoS/SQM.

5. **Check DNS resolution.**
   ```
   cat /etc/resolv.conf
   resolvectl status
   ```
   Slow DNS lookup masquerades as network slowness.

### 2. Fix WiFi power save (immediate, host-side)

1. **Disable now.**
   ```
   sudo iw dev wlan0 set power_save off
   iw dev wlan0 get power_save   # verify: off
   ```

2. **Make persistent across reboots.**
   Write a NetworkManager dispatcher script:
   ```
   #!/bin/sh
   if [ "$1" = "wlan0" ] && [ "$2" = "up" ]; then
       /usr/sbin/iw dev wlan0 set power_save off
   fi
   ```
   Save to `/etc/NetworkManager/dispatcher.d/99-wifi-powersave-off`, `chmod +x`, `sh -n` to validate syntax.

3. **Validate.** Re-ping the gateway — idle should be ~1–3 ms with no spikes.

### 3. Optimize router WiFi settings

Log into the router web UI at the gateway IP (default Honor/Huawei: `http://192.168.101.1`). Use the admin password from the router sticker.

1. **Dual-band:** Enable 5G if available. Move the host to the 5G SSID to bypass 2.4 GHz interference and CTS-protection entirely.
2. **2.4 GHz channel:** Set fixed to 1, 6, or 11 (not auto/adaptive). Pick the channel with fewest neighbors.
3. **2.4 GHz mode:** Avoid legacy 802.11b if the option exists (it forces CTS-protection, halving throughput). `802.11g/n` is acceptable; `802.11b/g/n` is acceptable if no g/n-only option exists.
4. **Apply and reboot** the router.

### 4. Configure QoS to fix bufferbloat

On the router UI, navigate to QoS/Network Speed Limit / Terminal Management:

1. **Enable QoS / Smart QoS.**
2. **Set device priority:** the host's MAC/IP → High.
3. **Set bandwidth caps:** set upload/download slightly below the plan speed (90–95%) so the router queue never fills.
4. **Save and reboot.**

### 5. Verify

- `ping <gateway>` idle: ~1–3 ms.
- `ping <gateway>` under download load: stays under ~10 ms (was ~100 ms before QoS).
- WiFi link: strong signal, no power save, 5G preferred.

## Pitfalls

- **Do not trust the first idle ping sample.** Bufferbloat only appears under load. Always test under download load to confirm. (Mechanism: router queues fill under saturation, adding queuing delay before the first hop.)
- **Do not disable legacy 802.11b mode unless the router offers an 802.11g/n-only alternative.** `802.11g` alone caps at 54 Mbps. `802.11b/g/n` is acceptable if no narrower option exists. (Mechanism: dropping b support on some firmwares removes n/ac compatibility entirely.)
- **WiFi power save ON causes LAN latency spikes even with strong signal.** The radio dozes between packets; ping to the own gateway can spike to 100 ms. (Mechanism: the NIC sleeps and misses/delays ACKs.)
- **Ember-based router UIs (Honor/Huawei CD28) do not expose `<select>` elements reliably to automation.** Toggle states live in `div[class*="ic-bt"]` elements with IDs like `...__addblackbtn` (internet allow) and `...__qosoff` (QoS off). `ic-bt_on` = enabled, `ic-bt_off` = disabled. Coordinate clicks are fragile; prefer manual UI navigation or the JSON API at `/api/...` endpoints. (Mechanism: Ember re-renders DOM between calls, element IDs shift.)
- **Do not report untested router UI changes as complete.** If clicks don't register or the session ends before verification, tell the user the exact manual steps rather than claiming the change was applied.

## User preferences

- Terse, direct replies — no filler, greetings, or recaps.
- Act autonomously on reversible work; report outcomes, not process.
- English only.
- Lead with the next action; context after, if at all.

## References

- `references/honor-cd28-router-ui.md` — Honor/Huawei CD28 menu structure, toggle element IDs, API endpoints, and Chinese-to-English menu translation.
