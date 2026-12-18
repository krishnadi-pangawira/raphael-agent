"""Recording traffic store, replay and plain-HTTP recording proxy for engagement-guard.

Keeps the captured request/response that justifies a finding. An exchange is stored with the exact
request method, URL, headers and body and the response status, headers and body; bodies are capped
at 256 KiB like ARTEX's capture extension. ``replay_exchange`` re-issues the recorded request and
records the new exchange. ``RecordingProxy`` is a small opt-in HTTP forward proxy that records every
plain-HTTP exchange it forwards; ``CONNECT`` is refused with 501 (TLS interception needs a generated
CA, which this plugin does not ship — use ``browser_exec`` or an HTTPS-capable capture tool instead).

State lives at ``<raphael home>/engagement-guard/traffic.json`` (atomic replace, process lock).
"""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.parse import urlparse

from raphael_constants import get_raphael_home

MAX_BODY_BYTES = 256 * 1024
_LOCK = threading.Lock()
_HOP_HEADERS = frozenset(
    {
        "host",
        "content-length",
        "connection",
        "proxy-connection",
        "keep-alive",
        "transfer-encoding",
        "upgrade",
        "te",
        "trailer",
        "proxy-authenticate",
        "proxy-authorization",
        "accept-encoding",
    }
)


def _path():
    return get_raphael_home() / "engagement-guard" / "traffic.json"


def _load() -> dict[str, Any]:
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, ValueError):
        return {"exchanges": [], "next": 1}
    if not isinstance(data, dict) or not isinstance(data.get("exchanges"), list):
        return {"exchanges": [], "next": 1}
    data.setdefault("next", len(data["exchanges"]) + 1)
    return data


def _save(data: dict[str, Any]) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _clip(value: Any) -> tuple[Any, bool]:
    """Text body clipped to MAX_BODY_BYTES; returns (text, was_truncated)."""
    if value is None:
        return "", False
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="replace")
    if not isinstance(value, str):
        value = str(value)
    raw = value.encode("utf-8", errors="replace")
    if len(raw) <= MAX_BODY_BYTES:
        return value, False
    return raw[:MAX_BODY_BYTES].decode("utf-8", errors="ignore"), True


def _headers_dict(value: Any) -> dict[str, str]:
    if isinstance(value, dict):
        return {str(k): str(v) for k, v in value.items()}
    return {}


def record_exchange(
    method: str,
    url: str,
    *,
    request_headers: Optional[dict[str, str]] = None,
    request_body: Any = "",
    status: int = 0,
    response_headers: Optional[dict[str, str]] = None,
    response_body: Any = "",
    note: str = "",
) -> dict[str, Any]:
    if not isinstance(url, str) or not urlparse(url).hostname:
        raise ValueError("a valid absolute url is required")
    req_body, req_trunc = _clip(request_body)
    resp_body, resp_trunc = _clip(response_body)
    with _LOCK:
        data = _load()
        eid = f"T-{int(data.get('next', 1))}"
        data["next"] = int(data["next"]) + 1
        exchange = {
            "id": eid,
            "at": _now_iso(),
            "method": (method or "GET").upper(),
            "url": url,
            "request_headers": _headers_dict(request_headers),
            "request_body": req_body,
            "request_truncated": req_trunc,
            "status": int(status) if str(status).isdigit() else 0,
            "response_headers": _headers_dict(response_headers),
            "response_body": resp_body,
            "response_truncated": resp_trunc,
            "note": note if isinstance(note, str) else "",
        }
        data["exchanges"].append(exchange)
        _save(data)
        return exchange


def list_exchanges(host: str = "", limit: int = 50) -> list[dict[str, Any]]:
    with _LOCK:
        exchanges = _load()["exchanges"]
    if host:
        needle = host.lower()
        exchanges = [
            e
            for e in exchanges
            if (urlparse(e.get("url", "")).hostname or "").lower() == needle
        ]
    out = []
    for e in exchanges:
        item = {k: e.get(k) for k in ("id", "at", "method", "url", "status", "note")}
        item["request_body_bytes"] = len((e.get("request_body") or "").encode("utf-8"))
        item["response_body_bytes"] = len(
            (e.get("response_body") or "").encode("utf-8")
        )
        out.append(item)
    return out[: max(int(limit), 0)] if limit is not None else out


def get_exchange(exchange_id: str) -> dict[str, Any]:
    with _LOCK:
        for exchange in _load()["exchanges"]:
            if exchange.get("id") == exchange_id:
                return exchange
    raise ValueError(f"unknown exchange {exchange_id!r}")


def _forward_headers(headers: Any) -> dict[str, str]:
    out = {}
    for key, value in _headers_dict(headers).items():
        if key.lower() not in _HOP_HEADERS:
            out[key] = value
    return out


def _do_request(
    method: str, url: str, headers: Any, body: Any, timeout: float = 30.0
) -> dict[str, Any]:
    """Send one HTTP request with no system proxy; returns status, headers, body (bytes)."""
    data = None
    if body:
        data = body if isinstance(body, bytes) else str(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method=(method or "GET").upper(),
        headers=_forward_headers(headers),
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=timeout) as resp:
            return {
                "status": resp.status,
                "headers": dict(resp.headers.items()),
                "body": resp.read(MAX_BODY_BYTES + 1),
            }
    except urllib.error.HTTPError as err:
        return {
            "status": err.code,
            "headers": dict(err.headers.items()) if err.headers else {},
            "body": err.read(MAX_BODY_BYTES + 1) if err.fp else b"",
        }


def replay_exchange(exchange_id: str, timeout: float = 30.0) -> dict[str, Any]:
    """Re-issue the recorded request (method, URL, headers, stored body) and record the response."""
    original = get_exchange(exchange_id)
    result = _do_request(
        original["method"],
        original["url"],
        original.get("request_headers"),
        original.get("request_body"),
        timeout,
    )
    return record_exchange(
        original["method"],
        original["url"],
        request_headers=original.get("request_headers"),
        request_body=original.get("request_body"),
        status=result["status"],
        response_headers=result["headers"],
        response_body=result["body"],
        note=f"replay of {exchange_id}",
    )


class _ProxyHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args: Any) -> None:  # quiet
        pass

    def _handle(self) -> None:
        if self.command == "CONNECT":
            body = b"HTTPS interception is not supported by the plain-HTTP recording proxy; use browser_exec or replay."
            self.send_response(501)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        url = self.path
        if not url.lower().startswith("http://"):
            self.send_response(400)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        length = int(self.headers.get("Content-Length") or 0)
        req_body = self.rfile.read(length) if length > 0 else b""
        req_headers = dict(self.headers.items())
        try:
            result = _do_request(self.command, url, req_headers, req_body)
        except Exception as err:  # upstream down: record the failure too
            result = {
                "status": 502,
                "headers": {},
                "body": f"proxy upstream error: {err}".encode(),
            }
        record_exchange(
            self.command,
            url,
            request_headers=req_headers,
            request_body=req_body,
            status=result["status"],
            response_headers=result["headers"],
            response_body=result["body"],
            note="proxy capture",
        )
        body = result["body"]
        self.send_response(result["status"])
        for key, value in result["headers"].items():
            if key.lower() in _HOP_HEADERS or key.lower() == "content-encoding":
                continue
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = do_HEAD = do_OPTIONS = _handle


class RecordingProxy:
    """Plain-HTTP forward proxy that records every forwarded exchange into the traffic store."""

    def __init__(self, host: str = "127.0.0.1", port: int = 8788):
        self.httpd = ThreadingHTTPServer((host, port), _ProxyHandler)
        self.httpd.daemon_threads = True
        self.host, self.port = self.httpd.server_address[:2]
        self._thread: Optional[threading.Thread] = None

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def start(self) -> None:
        self._thread = threading.Thread(
            target=self.httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        if self._thread is not None:
            self._thread.join(timeout=5)
