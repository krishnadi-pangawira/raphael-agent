# WARP TUN vs Proxy Mode Selection

**On this host: TUN is forbidden.** A second TUN (WARP) fights the Clash Verge TUN for the default route; with the repo's leakguard chain (`-j DROP` on anything not leaving via the WARP iface) this produced total network loss. `OUC_WARP_MODE=warp` must never be set here. Isolated proxy mode only, or skip WARP entirely.

| Condition | Mode | Reason |
|-----------|------|--------|
| This host (Clash Verge mihomo TUN active) | None / proxy | A second TUN + leakguard DROPs all egress -> total network loss |
| App-only traffic through WARP | Proxy (port 40000) | Leaves system routing in place |
| Restricted network | proxy + WireGuard protocol | MASQUE uses UDP 443, easily throttled |
| Need real capacity (rate limit) | Clash node rotation | WARP /64 pool spent; relay needs routed IPv6 prefix or WarpGate VPS; neither present here. Use the 47 existing Clash nodes instead. |
