#!/usr/bin/env python3
"""CDP client for driving AutoClaw (Electron) over Runtime.evaluate.

Usage:
  autoclaw_cdp.py eval "<js expression>" [--port 9223] [--match AutoClaw]
  autoclaw_cdp.py targets [--port 9223]

Connects to the page target whose title contains --match, evaluates the JS as
page script, prints the JSON result. Depends on websocket-client in Raphael's venv.
"""
import argparse
import json
import urllib.request

import websocket  # websocket-client


def http_json(url):
    with urllib.request.urlopen(url, timeout=5) as resp:
        return json.loads(resp.read().decode())


class CDP:
    def __init__(self, port, match):
        targets = http_json(f"http://127.0.0.1:{port}/json/list")
        page = None
        for t in targets:
            if t.get("type") != "page":
                continue
            if match.lower() in (t.get("title") or "").lower():
                page = t
                break
        if page is None:
            titles = [(t.get("title"), t.get("url", "")[:60]) for t in targets if t.get("type") == "page"]
            raise SystemExit(f"no page target matching {match!r}; pages: {titles}")
        # suppress_origin: CDP answers 403 to any WS handshake carrying an Origin header
        self.ws = websocket.create_connection(
            page["webSocketDebuggerUrl"], timeout=30, suppress_origin=True
        )
        self._id = 0

    def send(self, method, **params):
        self._id += 1
        self.ws.send(json.dumps({"id": self._id, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self._id:
                if "error" in msg:
                    raise RuntimeError(f"CDP error: {msg['error']}")
                return msg.get("result", {})

    def eval(self, expr):
        result = self.send(
            "Runtime.evaluate",
            expression=expr,
            returnByValue=True,
            awaitPromise=True,
        )
        if result.get("exceptionDetails"):
            exc = result["exceptionDetails"]
            raise RuntimeError(f"page exception: {exc.get('text')} {exc.get('exception', {}).get('description', '')}")
        return result.get("result", {}).get("value")

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["eval", "targets"])
    ap.add_argument("expr", nargs="?")
    ap.add_argument("--port", type=int, default=9223)
    ap.add_argument("--match", default="AutoClaw")
    args = ap.parse_args()

    if args.mode == "targets":
        print(json.dumps(http_json(f"http://127.0.0.1:{args.port}/json/list"), indent=1)[:4000])
        return
    if not args.expr:
        raise SystemExit("eval mode needs an expression")

    cdp = CDP(args.port, args.match)
    try:
        value = cdp.eval(args.expr)
    finally:
        cdp.close()
    if isinstance(value, (dict, list)):
        print(json.dumps(value, ensure_ascii=False, indent=1))
    else:
        print(value)


if __name__ == "__main__":
    main()