#!/usr/bin/env python3
"""send_campaign_agentmail.py — fire campaign.json via AgentMail REST API (stdlib only).

  send_campaign_agentmail.py [campaign.json]        # dry run
  send_campaign_agentmail.py --send [campaign.json] # actually send

Hard guards: 50-125 words, subject <=7 words, no links, opt-out, dedupe vs sent.jsonl.
AgentMail: raphaelofficework@agentmail.to (verified).
"""
import os
import json, os, random, re, ssl, sys, time, urllib.request, urllib.error

SENT = os.path.join(os.path.expanduser("~"), "work/aiauto/out/sent.jsonl")
INBOX = "raphaelofficework@agentmail.to"
API = f"https://api.agentmail.to/v0/inboxes/{INBOX}/messages/send"
WORDS = re.compile(r"[A-Za-z0-9$'\-]+")
MAX_BODY, MAX_SUBJ = 125, 7

def check(c):
    errs = []
    body = c["body"]
    main = body.split("\n\nAlexander")[0]
    n = len(WORDS.findall(main))
    if n > MAX_BODY:
        errs.append(f"body {n} words > {MAX_BODY}")
    if n < 50:
        errs.append(f"body {n} words < {50}")
    s = len(c["subject"].split())
    if s > MAX_SUBJ:
        errs.append(f"subject {s} words > {MAX_SUBJ}")
    if re.search(r"\b(free|urgent|act now|guarantee)\b", c["subject"], re.I):
        errs.append("spam trigger word in subject")
    if "http" in body:
        errs.append("link in body")
    if "stop" not in body.lower():
        errs.append("no opt-out line")
    return errs

def agent_send(to, subject, body):
    key = os.environ.get("AGENTMAIL_API_KEY", "")
    payload = json.dumps({"to": [to], "subject": subject, "text": body}).encode()
    req = urllib.request.Request(API, data=payload, headers={
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    })
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=30) as resp:
            return resp.status == 200, resp.read().decode(), ""
    except urllib.error.HTTPError as e:
        return False, "", f"HTTP {e.code}: {e.read().decode()[:200]}"
    except Exception as e:
        return False, "", f"{type(e).__name__}: {e}"

def main():
    send = "--send" in sys.argv
    camp_path = None
    for i, a in enumerate(sys.argv):
        if a == "--camp" and i + 1 < len(sys.argv):
            camp_path = sys.argv[i + 1]
    camp_path = camp_path or os.path.join(os.path.expanduser("~"), "work/aiauto/out/campaign-w7.json")

    camp = json.load(open(camp_path))
    done = set()
    if os.path.exists(SENT):
        done = {json.loads(l)["to"] for l in open(SENT) if l.strip()}
    todo = [c for c in camp if c["to"] not in done]

    bad = {c["to"]: check(c) for c in todo}
    for to, errs in bad.items():
        if errs:
            print(f"BLOCK {to}: {'; '.join(errs)}")
    todo = [c for c in todo if not bad[c["to"]]]

    print(f"{len(todo)} ready, {len(done)} already sent")
    if not send:
        for c in todo:
            print(f"  would send -> {c['to']:<40} {c['subject']}")
        print("\ndry run. add --send to fire.")
        return

    for i, c in enumerate(todo, 1):
        ok, out, err = agent_send(c["to"], c["subject"], c["body"])
        print(f"[{i}/{len(todo)}] {c['to']} -> {'sent' if ok else 'FAILED'}")
        if not ok:
            print(out[-400:], err[-300:])
            break
        with open(SENT, "a") as f:
            f.write(json.dumps({"to": c["to"], "subject": c["subject"],
                                "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                "via": "agentmail"}) + "\n")
        if i < len(todo):
            time.sleep(random.randint(60, 120))

if __name__ == "__main__":
    main()