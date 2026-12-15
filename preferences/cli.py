"""CLI for the preference engine.
  python3 cli.py status
  python3 cli.py step KEY REWARD DV_CSV [NEXT_KEY]   # DV_CSV like 0.5,0.1,0,0,0
  python3 cli.py like DIM [N] | dislike DIM [N]      # explicit user preference (weight bias)
  python3 cli.py set DIM 0..1                         # user's setpoint for DIM
  python3 cli.py reset                                # back to defaults
  python3 cli.py roundtrip                            # save -> load -> compare
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import PreferenceEngine


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    p = sub.add_parser("step")
    p.add_argument("key")
    p.add_argument("reward", type=float)
    p.add_argument("dv")
    p.add_argument("next_key", nargs="?", default=None)
    p_like = sub.add_parser("like")
    p_like.add_argument("dim"); p_like.add_argument("amount", nargs="?", type=float, default=1.0)
    p_dis = sub.add_parser("dislike")
    p_dis.add_argument("dim"); p_dis.add_argument("amount", nargs="?", type=float, default=1.0)
    p_set = sub.add_parser("set")
    p_set.add_argument("dim"); p_set.add_argument("value", type=float)
    sub.add_parser("reset")
    sub.add_parser("roundtrip")
    a = ap.parse_args()

    eng = PreferenceEngine.load()
    if a.cmd == "status":
        print("dims:", eng.v["dims"])
        print("w:", [round(x, 4) for x in eng.w])
        print("h:", [round(x, 4) for x in eng.h])
        print("s:", eng.s, " t:", eng.t, " eta:", f"{eng.eta:.2e}")
    elif a.cmd == "step":
        dv = [float(x) for x in a.dv.split(",")]
        d, _ = eng.td_update(a.key, dv, a.reward, a.next_key)
        eng.save()
        print(f"delta={d:.4f}  w={[round(x, 4) for x in eng.w]}  saved")
    elif a.cmd in ("like", "dislike"):
        ok = eng.like(a.dim, a.amount) if a.cmd == "like" else eng.dislike(a.dim, a.amount)
        if ok:
            eng.save()
        print("likes:", eng.likes, "w:", [round(x, 4) for x in eng.w], "ok" if ok else "UNKNOWN DIM")
        sys.exit(0 if ok else 2)
    elif a.cmd == "set":
        ok = eng.set_setpoint(a.dim, a.value)
        if ok:
            eng.save()
        print("s:", [round(x, 4) for x in eng.s], "ok" if ok else "UNKNOWN DIM")
        sys.exit(0 if ok else 2)
    elif a.cmd == "reset":
        eng.reset()
        eng.save()
        print("reset: w=", [round(x, 4) for x in eng.w], "s=", eng.s)
    elif a.cmd == "roundtrip":
        eng.save()
        f = PreferenceEngine.load()
        ok = (f.logits == eng.logits and f.likes == eng.likes and f.notes == eng.notes and f.h == eng.h
              and f.s == eng.s and f.V == eng.V and f.t == eng.t and f.w == eng.w)
        print("roundtrip exact:", ok)
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
