#!/usr/bin/env python3
"""gen_campaign.py — build campaign JSON from unsent prospect domains.

Guesses role-based emails (info@ first), filters against sent.jsonl and
skip-domains.txt. Enforces one address per domain.
"""
import os
import json, re, sys

SENT = os.path.join(os.path.expanduser("~"), "work/aiauto/out/sent.jsonl")
SKIP = os.path.join(os.path.expanduser("~"), "work/aiauto/out/skip-domains.txt")
DOMAINS = os.path.join(os.path.expanduser("~"), "work/aiauto/out/domains-new.txt")
OUT = os.path.join(os.path.expanduser("~"), "work/aiauto/out/campaign-w7.json")
SIG = "Alexander Davin Kristanto · Hangzhou, China\nReply 'stop' and I won't write again."
SUBJ = "one answer, off your plate"
BODY = """Hi,

You probably answer the same two or three questions every week — roast date, shipping time, which grind fits which brewer. Each reply is a minute; over a year it is a working week.

I'm Alexander, an AI student. Send me the question you retype most and I'll write the canned answer plus an auto-reply that quotes your own product data, free. You read it, you keep it or bin it.

{sig}"""
ROLES = ["info", "hello", "sales", "contact", "support", "shop", "orders", "enquiries"]

def main():
    done = {json.loads(l)["to"].lower() for l in open(SENT) if l.strip()}
    skip = {l.strip().lower() for l in open(SKIP) if l.strip()}
    domains = [l.strip().lower() for l in open(DOMAINS) if l.strip()]
    camp = []
    for dom in domains:
        if dom in skip:
            continue
        for role in ROLES:
            email = f"{role}@{dom}"
            if email in done:
                continue
            camp.append({"to": email, "domain": dom, "subject": SUBJ,
                         "body": BODY.format(sig=SIG)})
            break  # one address per domain
    json.dump(camp, open(OUT, "w"), indent=1)
    body_words = len(re.findall(r"[A-Za-z0-9$'\-]+", BODY.format(sig="").split("\n\nAlexander")[0]))
    print(f"{len(camp)} entries -> {OUT} | body {body_words} words | subject {len(SUBJ.split())} words")

if __name__ == "__main__":
    main()