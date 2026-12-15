#!/usr/bin/env python3
"""Send a campaign json through the user's Gmail web UI over CDP (no SMTP password).

  gmail_send.py --dry          # list pending recipients
  gmail_send.py --send 5       # send up to 5, paced 35-70s
  gmail_send.py --sent         # ledger summary

Guards: account identity, ledger dedupe, compose-scoped Send button, polled result.
"""
import os
import json, os, random, sys, time, urllib.request

import websocket

CDP = "http://127.0.0.1:9222"
REQUIRED = os.environ.get("GMAIL_REQUIRED", "raphaelofficework@gmail.com")
OUT = os.environ.get("CAMPAIGN_DIR", os.path.join(os.path.expanduser("~"), "work/aiauto/out"))
CAMP = os.environ.get("CAMPAIGN", f"{OUT}/campaign-w6.json")
SENT = os.environ.get("SENT_LEDGER", f"{OUT}/sent.jsonl")


class Tab:
    def __init__(self, target):
        self.ws = websocket.create_connection(target["webSocketDebuggerUrl"], timeout=30,
                                              max_size=None, suppress_origin=True)
        self._id = 0

    def cmd(self, method, params=None):
        self._id += 1
        self.ws.send(json.dumps({"id": self._id, "method": method, "params": params or {}}))
        while True:
            r = json.loads(self.ws.recv())
            if r.get("id") == self._id:
                return r.get("result", {})

    def ev(self, expr):
        r = self.cmd("Runtime.evaluate", {"expression": expr, "returnByValue": True,
                                          "awaitPromise": True})
        res = r.get("result", {})
        return res.get("value") if "value" in res else res


def gmail_tab():
    targets = json.load(urllib.request.urlopen(f"{CDP}/json"))
    pages = [t for t in targets if t["type"] == "page" and "mail.google.com" in t.get("url", "")]
    if not pages:
        raise SystemExit("no Gmail tab open in the running browser")
    return Tab(pages[0])


def assert_account(t):
    label = t.ev("(document.querySelector('a[aria-label*=\"Google Account\"]')?.getAttribute('aria-label')||'')")
    if REQUIRED not in (label or ""):
        raise SystemExit(f"WRONG ACCOUNT: {label!r} - refusing to send")
    return label


def click(t, sel):
    return t.ev(f"(function(){{var e=document.querySelector({json.dumps(sel)});"
                f"if(!e)return 'missing';e.scrollIntoView({{block:'center'}});e.click();return 'ok';}})()")


def focus(t, sel):
    return t.ev(f"(function(){{var e=document.querySelector({json.dumps(sel)});"
                f"if(!e)return 'missing';e.focus();return 'ok';}})()")


def compose_and_send(t, to, subject, body):
    if click(t, 'div[gh="cm"]') != "ok":
        return "no compose button"
    time.sleep(1.2)

    for sel in ['input[aria-label="To recipients"]', 'input[peoplekit-id]', 'input[name="to"]']:
        if focus(t, sel) == "ok":
            break
    else:
        return "no To field"
    t.cmd("Input.insertText", {"text": to})
    time.sleep(0.8)
    for kind in ("keyDown", "keyUp"):
        t.cmd("Input.dispatchKeyEvent", {"type": kind, "key": "Enter", "code": "Enter",
                                        "windowsVirtualKeyCode": 13})
    time.sleep(0.8)

    if focus(t, 'input[name="subjectbox"]') != "ok":
        return "no subject field"
    t.cmd("Input.insertText", {"text": subject})

    for sel in ['div[aria-label="Message Body"]', 'div[contenteditable="true"][role="textbox"]']:
        if focus(t, sel) == "ok":
            break
    else:
        return "no body field"
    t.cmd("Input.insertText", {"text": body})
    time.sleep(0.6)

    shown = t.ev("(document.querySelector('input[aria-label=\"To recipients\"]')?.value||'')")
    if shown and to.lower() not in shown.lower():
        return f"recipient mismatch: {shown!r}"

    # The compose dialog's own Send button only - "Send feedback to Google" lives elsewhere
    # in the DOM and a bare aria-label^="Send" lands on it.
    label = t.ev("""(function(){
      var btns=[...document.querySelectorAll('div[role="dialog"] div[role="button"], div[role="dialog"] button')];
      var b=btns.find(function(e){
        var a=(e.getAttribute('aria-label')||e.getAttribute('data-tooltip')||'');
        return /^\\s*Send\\b/i.test(a) && !/feedback|support|comment/i.test(a);
      });
      if(!b) return 'none';
      b.scrollIntoView({block:'center'}); b.click(); return 'ok';
    })()""")
    if label != "ok":
        return "no send button in compose"

    for _ in range(12):
        time.sleep(0.8)
        if t.ev("!!document.querySelector('div[aria-label=\"Message Body\"]')") is False:
            return "sent"
        toast = t.ev("([...document.querySelectorAll('[role=\"alert\"]')].map(e=>e.innerText).join(' '))")
        if "Message sent" in (toast or ""):
            return "sent"
    return "compose still open"


def ledger():
    rows = []
    if os.path.exists(SENT):
        for line in open(SENT):
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return rows


def main():
    rows = ledger()
    done = {(r.get("to") or "").lower().strip() for r in rows}
    camp = json.load(open(CAMP))
    todo = [c for c in camp if (c.get("to") or "").lower().strip() not in done]

    if "--dry" in sys.argv:
        print(f"{len(todo)} to send of {len(camp)}")
        for c in todo:
            print(" ", c["to"], "|", c["subject"])
        return
    if "--sent" in sys.argv:
        from collections import Counter
        print("ledger lines:", len(rows), "| unique:", len(done),
              "|", dict(Counter(r.get("via", "legacy") for r in rows)))
        return

    n = 5
    if "--send" in sys.argv:
        i = sys.argv.index("--send")
        if i + 1 < len(sys.argv) and sys.argv[i + 1].isdigit():
            n = int(sys.argv[i + 1])

    t = gmail_tab()
    print("account:", assert_account(t))
    ok = fail = 0
    for c in todo[:n]:
        res = compose_and_send(t, c["to"], c["subject"], c["body"])
        print(f"[{ok + fail + 1}/{min(n, len(todo))}] {c['to']} -> {res}")
        if res == "sent":
            ok += 1
            with open(SENT, "a") as f:
                f.write(json.dumps({"to": c["to"], "subject": c["subject"],
                                    "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                                    "via": "gmail-web"}) + "\n")
            gap = random.randint(35, 70)
        else:
            fail += 1
            gap = 8
        time.sleep(gap)
    print(f"done: {ok} sent, {fail} failed")


if __name__ == "__main__":
    main()
