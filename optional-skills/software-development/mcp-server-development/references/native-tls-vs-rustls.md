# native-tls vs rustls for blocking HTTP clients

## Recommendation

Prefer `native-tls` for blocking HTTP clients in MCP servers.

| Factor | native-tls | rustls |
|--------|-----------|--------|
| Trust store | OS-native (Windows/macOS/Linux system roots) | Bundled (webpki-roots or custom)
| Async runtime | Not required (blocking) | Not required but more async-native
| API surface | `TlsConnector::connect(stream, host)` — simple | `ClientConnection` + `Stream` — more moving parts
| Root cert extraction | Automatic via OS | Must extract DER bytes from `webpki-roots`
| Best for | Blocking clients, system-trust simplicity | Async runtimes, custom root stores

## Why native-tls wins here

The MCP server's HTTP client is blocking (`TcpStream`, no async runtime). `native-tls` uses the operating system's native trust store, so remote model servers are reached over an encrypted connection without pulling in an async runtime or hand-rolling root-cert extraction. `rustls` requires extracting DER bytes from `webpki-roots` and managing `ClientConnection`/`Stream` wrappers — more code for no benefit in a blocking client.