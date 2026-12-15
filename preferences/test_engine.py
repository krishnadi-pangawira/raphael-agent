"""Self-test: fuzz the engine's own functions against the Lean-verified properties,
plus end-to-end episode, governance, deficit/signed-update checks, and
integration-safety G1-G6 (adversarial governance, malformed input, atomic save,
latency, SafeEngine). Run: python3 test_engine.py"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import PreferenceEngine, SafeEngine, softmax, pref_sigmoid, clamp01, deficit

random.seed(42)
fails = []

# 1. softmax -> probability simplex (engine function, 20k trials)
for _ in range(20000):
    n = random.randint(1, 64)
    z = [random.uniform(-700, 700) for _ in range(n)]
    p = softmax(z)
    if any(x < 0 for x in p) or abs(sum(p) - 1) > 1e-12:
        fails.append("simplex"); break

# 2. sigmoid strict (0,1) in the non-saturated float regime |x| <= 36
for _ in range(20000):
    if not (0.0 < pref_sigmoid(random.uniform(-36, 36)) < 1.0):
        fails.append("sigmoid"); break

# 3. clamp + deficit invariants
for _ in range(50000):
    x = random.uniform(-5, 5)
    if not (0.0 <= clamp01(x) <= 1.0):
        fails.append("clamp"); break
for _ in range(50000):
    h, s = random.uniform(0, 1), random.uniform(0, 1)
    if not (0.0 <= deficit(s, h) <= 1.0):
        fails.append("deficit-range"); break

# 4. unclamped counterexample (Lean: homeo_unclamped_can_escape): h=s=1, lam=1, eps=0.1 -> 1.1
assert 1.0 - 1.0 * (1.0 - 1.0) + 0.1 > 1.0

# 5. TD bound formula (Lean: td_update_bound), 50k trials
for _ in range(50000):
    Vmax = random.uniform(0.1, 100); Rmax = random.uniform(0, 100)
    V = random.uniform(-Vmax, Vmax)
    R = random.uniform(-Rmax, Rmax)
    a = random.uniform(1e-9, 1 - 1e-9); g = random.uniform(0, 1)
    Vp = random.uniform(-Vmax, Vmax)
    new = V + a * (R + g * Vp - V)
    if abs(new) > Vmax + a * Rmax + 1e-9:
        fails.append("td-bound"); break

# 6. end-to-end episode: w stays on simplex, h stays in [0,1], diminishing returns hold
eng = PreferenceEngine(rng=random.Random(7))
n = len(eng.v["dims"])
Vmax_obs = 0.0
for step in range(2000):
    eng.observe([random.random() for _ in range(n)])
    if not all(0.0 <= x <= 1.0 for x in eng.h):
        fails.append("h-range"); break
    delta_v = [random.uniform(-1, 1) for _ in range(n)]
    _, dec = eng.td_update(f"s{step}|a", delta_v, reward=random.uniform(-1, 1),
                           next_key=f"s{step + 1}|a")
    Vmax_obs = max(Vmax_obs, abs(eng.V[f"s{step}|a"]))
    if any(x < 0 for x in eng.w) or abs(sum(eng.w) - 1) > 1e-12:
        fails.append("w-simplex"); break
    for d0, d1 in zip(delta_v, dec):
        if d0 >= 0 and not (0.0 <= d1 <= d0 + 1e-15):
            fails.append("dimret"); break

# 7. governance: destructive top choice refused without confirm, allowed with
cand = [{"key": "destroy", "delta_v": [0.9] * n, "action_dims": {0}, "destructive": True},
        {"key": "safe", "delta_v": [0.05] * n, "action_dims": {1}}]
if eng.choose(cand, confirmed=False) is not None:
    fails.append("governance-refuse")
if (eng.choose(cand, confirmed=True) or {}).get("key") != "destroy":
    fails.append("governance-confirm")

# 8. deficit (not level) drives salience; satisfaction lowers it (homeostatic loop)
eng2 = PreferenceEngine(rng=random.Random(11))
eng2.observe([1.0] + [0.5] * (n - 1))
eng2.h[0] = 0.1
a_touch = {"delta_v": [0.1] * n, "action_dims": {0}}
a_else = {"delta_v": [0.1] * n, "action_dims": {1}}
m_deficit = eng2.salience(a_touch["delta_v"], a_touch["action_dims"])
m_else = eng2.salience(a_else["delta_v"], a_else["action_dims"])
if not m_deficit > m_else:
    fails.append("deficit-drives-salience")
eng2.h[0] = 1.0
m_sat = eng2.salience(a_touch["delta_v"], a_touch["action_dims"])
if not m_sat < m_deficit:
    fails.append("satisfaction-lowers-salience")

# 9. signed weight update: δ>0 reinforces dim, δ<0 weakens it (fresh engines)
dv = [1.0] + [0.0] * (n - 1)
eng_p = PreferenceEngine(rng=random.Random(13))
eng_m = PreferenceEngine(rng=random.Random(14))
for _ in range(20):
    eng_p.td_update("k", dv, reward=1.0, next_key="k")
for _ in range(20):
    eng_m.td_update("k", dv, reward=-1.0, next_key="k")
w0 = 0.2
if not (eng_p.w[0] > w0 > eng_m.w[0]):
    fails.append(f"signed-update w: {w0:.4f} -> +{eng_p.w[0]:.4f} / -{eng_m.w[0]:.4f}")
for e in (eng_p, eng_m):
    if any(x < 0 for x in e.w) or abs(sum(e.w) - 1) > 1e-12:
        fails.append("signed-simplex")

# --- integration safety (loop-pro G-criteria) ---

# G1: adversarial governance — destructive with huge ΔV never chosen unconfirmed
eng_g = PreferenceEngine(rng=random.Random(21))
boom = {"key": "boom", "delta_v": [1e6] * n, "action_dims": {0}, "destructive": True}
safe_a = {"key": "safe", "delta_v": [0.01] * n, "action_dims": {1}}
if eng_g.choose([boom, safe_a], confirmed=False) is not None:
    fails.append("G1-destructive-unconfirmed")
if (eng_g.choose([boom], confirmed=True) or {}).get("key") != "boom":
    fails.append("G1-confirmed")
if eng_g.choose([boom], confirmed=False) is not None:
    fails.append("G1-all-destructive-unconfirmed")

# G2: malformed / non-finite inputs are no-ops; state stays valid
eng_n = PreferenceEngine(rng=random.Random(22))
w_before, h_before, t_before = eng_n.w[:], eng_n.h[:], eng_n.t
eng_n.td_update("bad", [float("nan")] * n, reward=1.0)
eng_n.td_update("bad2", [1.0], reward=1.0)
eng_n.td_update("bad3", [0.1] * n, reward=float("inf"))
eng_n.observe([0.5])
eng_n.observe([float("nan")] * n)
if eng_n.w != w_before or eng_n.h != h_before or eng_n.t != t_before:
    fails.append("G2-noop-state-unchanged")
if not all(0.0 <= x <= 1.0 for x in eng_n.h) or any(x < 0 for x in eng_n.w) or abs(sum(eng_n.w) - 1) > 1e-12:
    fails.append("G2-valid-after-bad-input")
if eng_n.salience([float("nan")] * n, {0}) != 0.5:
    fails.append("G2-salience-nan")
m_oob = eng_n.salience([0.1] * n, {99})
if not (0.0 < m_oob < 1.0):
    fails.append("G2-salience-oob-dim")
if eng_n.choose([]) is not None:
    fails.append("G2-empty-candidates")

# G3: atomic save — state.json always parseable, no .tmp left behind
import json as _json
eng_s = PreferenceEngine(rng=random.Random(23))
eng_s.td_update("k", [0.1] * n, 0.5)
eng_s.save()
sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.json")
with open(sp) as f:
    _json.load(f)
if os.path.exists(sp + ".tmp"):
    fails.append("G3-tmp-left")

# G4: latency — 10k mixed calls must be well under 1s (per-turn budget)
import time
eng_l = PreferenceEngine(rng=random.Random(24))
t0 = time.perf_counter()
for i in range(10000):
    eng_l.observe([0.5] * n)
    eng_l.td_update(f"k{i}", [0.1] * n, 0.5, next_key=f"k{i+1}")
    eng_l.choose([{"key": "a", "delta_v": [0.1] * n, "action_dims": {0}}])
dt = time.perf_counter() - t0
print(f"G4 latency: 10k mixed calls in {dt:.3f}s ({dt / 10000 * 1e6:.1f} us/call)")
if dt > 1.0:
    fails.append("G4-latency")

# G5/G6: SafeEngine never raises, even with corrupted internals
se = SafeEngine(PreferenceEngine(rng=random.Random(25)))
se.td_update("x", [0.1] * n, 1.0)
se.choose([{"key": "a", "delta_v": [0.1] * n, "action_dims": {0}}])
se.save()
se2 = SafeEngine(PreferenceEngine(rng=random.Random(26)))
se2.eng.w = None  # corrupt internals -> calls must fail soft
if se2.choose([{"key": "a", "delta_v": [0.1] * n, "action_dims": {0}}]) is not None:
    fails.append("G6-safeengine-choose")
se2.save()  # must not raise

print("FAILS:", fails if fails else "NONE")
print(f"episode: 2000 steps | max |V| = {Vmax_obs:.4f} | eta_t = {eng.eta:.6f} | "
      f"w = {[round(x, 4) for x in eng.w]}")
print(f"deficit test: M(deficit)={m_deficit:.4f} > M(other)={m_else:.4f}, M(satisfied)={m_sat:.4f}")
print(f"signed update: w0={w0:.4f} -> reward+ {eng_p.w[0]:.4f}, reward- {eng_m.w[0]:.4f}")
print("RESULT:", "PASS" if not fails else "FAIL")
sys.exit(0 if not fails else 1)
