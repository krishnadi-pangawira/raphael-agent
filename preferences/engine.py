"""Preference engine — reference implementation.

Every formula here is machine-verified in Lean 4 + mathlib4:
  preference_engine/src/Verify.lean  (0 sorry)
Do not change formulas without re-running that file and test_engine.py.

Integration safety (loop-pro G-criteria): malformed/non-finite input is a no-op,
save() is atomic (tmp + os.replace), and SafeEngine never raises — the harness
can call it during a turn without risk of crashing or corrupting state.
"""
import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
VALUES_PATH = os.path.join(HERE, "values.json")
STATE_PATH = os.path.join(HERE, "state.json")


def _finite_vec(v):
    try:
        return all(math.isfinite(x) for x in v)
    except TypeError:
        return False


def softmax(logits):
    """Verify.lean `softmax`: output is a probability vector (requires n > 0)."""
    if not logits:
        raise ValueError("softmax: n ≠ 0 required (Lean hnz)")
    m = max(logits)
    e = [math.exp(x - m) for x in logits]
    s = sum(e)
    return [x / s for x in e]


def pref_sigmoid(x):
    """Verify.lean `prefSig`: strict (0,1) in R; float64 saturates past |x| ~ 36.74."""
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    ex = math.exp(x)
    return ex / (1.0 + ex)


def clamp01(x):
    """Verify.lean `clamp_mem_Icc`. Mandatory: `homeo_unclamped_can_escape`
    proves unclamped drift with |eps| <= 0.1 leaves [0,1]."""
    return min(1.0, max(0.0, x))


def deficit(s, h):
    """Verify.lean `deficit_mem_Icc`: max(0, s - h) stays in [0,1] for h,s in [0,1]."""
    return max(0.0, s - h)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


class PreferenceEngine:
    """State = (h, w, V_hat, setpoints s). Formulas per Verify.lean:

    h'  = clamp01(h - λ(h - s) + ε)            homeostasis (clamped)
    V   = w · ΔV                               subjective value (bilinear)
    V̂'  = V̂ + α(R + γV̂_next - V̂)             TD update (bounded: td_update_bound)
    w'  = softmax(logits + η_t·δ·ΔV)           signed: δ>0 reinforces, δ<0 weakens;
                                               η_t = η0/(1+t)^eta_p, eta_p>1 makes Ση
                                               summable so w converges (see Verify.lean)
    M   = σ(β·V + Σ κᵢ·deficitᵢ·I[a touches dim i]),  deficitᵢ = max(0, sᵢ−hᵢ)
    ΔV' = ΔV·(1-ρ) after use                   diminishing returns (dimret_decreasing)

    Salience scales with DEFICIT (s − h), not level h: the engine wants what it
    lacks and goes quiet once h reaches the setpoint — the loop actually closes.
    """

    def __init__(self, values=None, rng=None):
        with open(VALUES_PATH) as f:
            v = json.load(f)
        if values:
            v.update(values)
        self.v = v
        self.rng = rng or random.Random(0)
        n = len(v["dims"])
        self.logits = [0.0] * n
        self.likes = {}  # dim -> explicit user bias (like/dislike), separate from learned logits
        self.notes = []  # free-text standing preferences the user stated (e.g. "prefers concise answers")
        self.w = softmax(self.logits)
        self.h = [0.5] * n
        self.s = [0.5] * n
        self.V = {}  # "state|action" -> float
        self.t = 0

    @property
    def eta(self):
        """Summable decay η0/(1+t)^eta_p with eta_p>1: Ση_t < ∞, so logits converge
        and w converges to a fixed non-degenerate vector even under sustained bias
        (Verify.lean: pref_converges_of_summable)."""
        return self.v["eta0"] / (1.0 + self.t) ** self.v["eta_p"]

    def _dim_index(self, dim):
        dims = self.v["dims"]
        if isinstance(dim, int) and not isinstance(dim, bool) and 0 <= dim < len(dims):
            return dim
        if isinstance(dim, str) and dim.strip().lower() in dims:
            return dims.index(dim.strip().lower())
        return None

    def _effective_logits(self):
        """Learned logits plus the user's explicit like/dislike bias; w = softmax of this."""
        return [l + self.likes.get(d, 0.0) for l, d in zip(self.logits, self.v["dims"])]

    def like(self, dim, amount=1.0):
        """User explicitly likes *dim*: add a persistent bias to its weight. False on bad input."""
        i = self._dim_index(dim)
        try:
            amount = float(amount)
        except (TypeError, ValueError):
            return False
        if i is None or not math.isfinite(amount):
            return False
        name = self.v["dims"][i]
        self.likes[name] = self.likes.get(name, 0.0) + amount
        self.w = softmax(self._effective_logits())
        return True

    def dislike(self, dim, amount=1.0):
        """User dislikes *dim*: negative bias (see like)."""
        try:
            amount = -float(amount)
        except (TypeError, ValueError):
            return False
        return self.like(dim, amount)

    def set_setpoint(self, dim, value):
        """User sets what they want for *dim* (0..1): the homeostatic target s, clamped."""
        i = self._dim_index(dim)
        try:
            value = float(value)
        except (TypeError, ValueError):
            return False
        if i is None or not math.isfinite(value):
            return False
        self.s[i] = clamp01(value)
        return True

    def add_note(self, text, cap=20):
        """Record a free-text standing preference (deduped, newest kept, capped)."""
        t = str(text).strip()[:240]
        if not t:
            return False
        if t not in self.notes:
            self.notes.append(t)
            self.notes = self.notes[-cap:]
        return True

    def reset(self):
        """Drop everything learned and every explicit like/setpoint/note: back to defaults."""
        n = len(self.v["dims"])
        self.logits = [0.0] * n
        self.likes = {}
        self.notes = []
        self.w = softmax(self.logits)
        self.h = [0.5] * n
        self.s = [0.5] * n
        self.V = {}
        self.t = 0

    def observe(self, setpoint):
        """Homeostatic drift toward setpoint s with noise |ε| ≤ eps_max, clamped.
        Malformed setpoint (wrong length / non-finite) is a no-op."""
        if len(setpoint) != len(self.h) or not _finite_vec(setpoint):
            return self.h
        lam, eps_max = self.v["lam"], self.v["eps_max"]
        self.s = [clamp01(x) for x in setpoint]
        self.h = [clamp01(h - lam * (h - s) + self.rng.uniform(-eps_max, eps_max))
                  for h, s in zip(self.h, setpoint)]
        return self.h

    def value(self, delta_v):
        """V = w · ΔV (value_linear_in_w / value_linear_in_g). Malformed -> 0.0."""
        if len(delta_v) != len(self.w) or not _finite_vec(delta_v):
            return 0.0
        return dot(self.w, delta_v)

    def salience(self, delta_v, action_dims):
        """M = σ(β·V + Σ κᵢ·deficitᵢ·I[i ∈ action_dims]); strict (0,1), strictly
        increasing in its argument (prefSig_strictMono). Out-of-range dim indices
        are ignored; non-finite result -> 0.5 (neutral)."""
        v = self.value(delta_v)
        drive = 0.0
        for i in action_dims:
            if isinstance(i, int) and 0 <= i < len(self.h):
                drive += self.v["kappa"] * deficit(self.s[i], self.h[i])
        m = pref_sigmoid(self.v["beta"] * v + drive)
        return m if math.isfinite(m) else 0.5

    def td_update(self, key, delta_v, reward, next_key=None):
        """One TD step + signed weight update + diminishing returns.
        Malformed/non-finite input is a no-op (state unchanged).
        Returns (δ, decayed ΔV)."""
        n = len(self.logits)
        if (len(delta_v) != n or not _finite_vec(delta_v)
                or not math.isfinite(reward)):
            return 0.0, list(delta_v)
        a, g = self.v["alpha"], self.v["gamma"]
        v_cur = self.V.get(key, 0.0)
        v_next = self.V.get(next_key, 0.0) if next_key else 0.0
        delta = reward + g * v_next - v_cur
        if not math.isfinite(delta):
            return 0.0, list(delta_v)
        self.V[key] = v_cur + a * delta
        self.logits = [l + self.eta * delta * d for l, d in zip(self.logits, delta_v)]
        self.w = softmax(self._effective_logits())  # stays on simplex: softmax_is_prob_vector
        self.t += 1
        return delta, [d * (1.0 - self.v["rho"]) for d in delta_v]

    def choose(self, candidates, confirmed=False):
        """candidates: [{key, delta_v, action_dims, destructive?}].
        argmax salience; a destructive top choice requires confirmed=True."""
        scored = [(self.salience(c["delta_v"], c["action_dims"]), c) for c in candidates]
        scored.sort(key=lambda x: x[0], reverse=True)
        if not scored:
            return None
        _, best = scored[0]
        if best.get("destructive") and not confirmed:
            return None
        return best

    def save(self):
        """Atomic: write tmp then os.replace — readers never see a partial file."""
        tmp = STATE_PATH + ".tmp"
        with open(tmp, "w") as f:
            json.dump({"logits": self.logits, "likes": self.likes, "notes": self.notes,
                       "h": self.h, "s": self.s, "V": self.V, "t": self.t}, f)
        os.replace(tmp, STATE_PATH)

    @classmethod
    def load(cls):
        e = cls()
        try:
            with open(STATE_PATH) as f:
                st = json.load(f)
            e.logits, e.h, e.s, e.V, e.t = st["logits"], st["h"], st["s"], st["V"], st["t"]
            likes = st.get("likes", {})
            e.likes = likes if isinstance(likes, dict) else {}
            notes = st.get("notes", [])
            e.notes = [str(n) for n in notes] if isinstance(notes, list) else []
            e.w = softmax(e._effective_logits())
        except (OSError, json.JSONDecodeError, KeyError, TypeError):
            pass  # missing/corrupt state -> fresh engine
        return e


class SafeEngine:
    """Integration surface: wraps a PreferenceEngine and NEVER raises.
    Failing method calls return None; save() swallows errors."""

    def __init__(self, eng=None):
        self.eng = eng if eng is not None else PreferenceEngine.load()

    def __getattr__(self, name):
        attr = getattr(self.eng, name)
        if not callable(attr):
            return attr

        def wrapper(*a, **k):
            try:
                return attr(*a, **k)
            except Exception:
                return None
        return wrapper

    def save(self):
        try:
            self.eng.save()
        except Exception:
            pass
