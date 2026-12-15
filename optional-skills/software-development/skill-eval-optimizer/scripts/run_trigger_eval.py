#!/usr/bin/env python3
"""
Trigger evaluation runner for Hermes Agent skills.

Tests whether skill descriptions correctly trigger (positive cases) and
correctly abstain (negative cases) against a set of prompts, using a
lexical relevance scorer (token-overlap with IDF weighting, BM25-style)
as a zero-dependency approximation of LLM trigger selection.

Outputs per-skill and overall precision / recall / F1, plus a misfire list
(false positives = wrong skill loaded; false negatives = skill missed).

Usage:
    run_trigger_eval.py --evals evals.json [--skills-dir ~/.raphael/skills]
                     [--threshold 0.10] [--top-k 1] [--verbose]

Test case format (evals.json):
    [
      {"prompt": "...", "expected_skill": "skill-name", "should_load": true},
      {"prompt": "...", "expected_skill": "skill-name", "should_load": false}
    ]

`expected_skill` names the skill under test for that case. A positive case
asserts that skill is the top match; a negative case asserts it is NOT.
"""
import argparse
import glob
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

STOPWORDS = {
    "a","an","the","and","or","but","if","then","else","for","of","to","in",
    "on","at","by","with","from","is","are","was","were","be","been","being",
    "this","that","these","those","it","its","my","your","our","their","i",
    "you","we","they","he","she","do","does","did","not","no","yes","so",
    "as","can","could","should","would","will","just","about","into","how",
    "what","when","where","which","who","whom","use","using","used","get",
    "make","me","up","down","out","over","more","some","any","all","than",
}

TOKEN_SPLIT = re.compile(r"[^a-z0-9]+")


def tokenize(text):
    text = text.lower()
    # hyphens in skill names map to spaces for matching
    text = text.replace("-", " ")
    tokens = TOKEN_SPLIT.split(text)
    return [t for t in tokens if t and len(t) > 1 and t not in STOPWORDS]


def load_skills(skills_dir):
    """Scan a skills tree, return [{name, description, path}] ."""
    skills = []
    for sk_md in glob.glob(os.path.join(skills_dir, "**", "SKILL.md"), recursive=True):
        try:
            with open(sk_md, "r", encoding="utf-8") as fp:
                content = fp.read()
        except OSError:
            continue
        m = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
        if not m:
            continue
        fm = m.group(1)
        name_m = re.search(r"^name:\s*([^\s#]+)", fm, re.MULTILINE)
        desc_m = re.search(r"^description:\s*[\"']?(.*?)[\"']?\s*$", fm, re.MULTILINE)
        if not name_m or not desc_m:
            continue
        skills.append({
            "name": name_m.group(1).strip(),
            "description": desc_m.group(1).strip(),
            "path": sk_md,
        })
    return skills


class Scorer:
    """BM25-style lexical scorer over skill (name+description) as documents."""

    def __init__(self, skills, k1=1.5, b=0.75):
        self.skills = skills
        self.docs = []
        self.k1 = k1
        self.b = b
        for s in skills:
            toks = tokenize(s["name"] + " " + s["description"])
            self.docs.append(toks)
        self.N = len(self.docs)
        self.avgdl = (sum(len(d) for d in self.docs) / self.N) if self.N else 0.0
        df = Counter()
        for toks in self.docs:
            for t in set(toks):
                df[t] += 1
        self.idf = {}
        for t, freq in df.items():
            self.idf[t] = math.log(1 + (self.N - freq + 0.5) / (freq + 0.5))
        self.tf = [Counter(toks) for toks in self.docs]

    def score(self, query):
        q_tokens = tokenize(query)
        scores = []
        for i, tf in enumerate(self.tf):
            dl = len(self.docs[i]) or 1
            s = 0.0
            for qt in q_tokens:
                if qt not in self.idf:
                    continue
                f = tf.get(qt, 0)
                if f == 0:
                    continue
                idf = self.idf[qt]
                s += idf * (f * (self.k1 + 1)) / (f + self.k1 * (1 - self.b + self.b * dl / (self.avgdl or 1)))
            scores.append(s)
        return scores


def run_eval(cases, skills, threshold=0.10, top_k=1, verbose=False):
    scorer = Scorer(skills)
    by_skill = defaultdict(lambda: {"tp":0,"fp":0,"fn":0,"tn":0})

    misfires = []
    for case in cases:
        prompt = case["prompt"]
        expected = case["expected_skill"]
        should_load = case.get("should_load", True)
        scores = scorer.score(prompt)
        ranked = sorted(enumerate(skills), key=lambda x: scores[x[0]], reverse=True)
        # predicted trigger = top_k skills whose score >= threshold
        triggered = [
            sk["name"] for idx, sk in ranked[:max(top_k,1)]
            if scores[idx] >= threshold
        ]
        predicted_load = expected in triggered

        if should_load and predicted_load:
            by_skill[expected]["tp"] += 1
        elif should_load and not predicted_load:
            by_skill[expected]["fn"] += 1
            misfires.append(("FN", expected, prompt, triggered or ["<none>"]))
        elif (not should_load) and predicted_load:
            by_skill[expected]["fp"] += 1
            misfires.append(("FP", expected, prompt, triggered))
        else:
            by_skill[expected]["tn"] += 1

        if verbose:
            top3 = [(sk["name"], round(scores[idx],3)) for idx, sk in ranked[:3]]
            print(f"  [{expected} should_load={should_load}] predicted={triggered or ['<none>']} top3={top3}")

    # per-skill metrics
    report = []
    for skill_name, c in sorted(by_skill.items()):
        tp, fp, fn = c["tp"], c["fp"], c["fn"]
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        report.append({
            "skill": skill_name,
            "precision": round(prec, 3),
            "recall": round(rec, 3),
            "f1": round(f1, 3),
            "tp": tp, "fp": fp, "fn": fn, "tn": c["tn"],
        })

    # overall
    tp_all = sum(r["tp"] for r in report)
    fp_all = sum(r["fp"] for r in report)
    fn_all = sum(r["fn"] for r in report)
    o_prec = tp_all / (tp_all + fp_all) if (tp_all + fp_all) else 0.0
    o_rec = tp_all / (tp_all + fn_all) if (tp_all + fn_all) else 0.0
    o_f1 = 2 * o_prec * o_rec / (o_prec + o_rec) if (o_prec + o_rec) else 0.0
    overall = {"precision": round(o_prec,3), "recall": round(o_rec,3), "f1": round(o_f1,3)}

    return report, overall, misfires


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--evals", default=None, help="Path to evals.json")
    ap.add_argument("--skills-dir", default=os.path.expanduser("~/.raphael/skills"),
                    help="Root skills directory to scan")
    ap.add_argument("--threshold", type=float, default=0.10,
                    help="Min BM25 score to count as a trigger")
    ap.add_argument("--top-k", type=int, default=1,
                    help="How many top skills count as 'triggered'")
    ap.add_argument("--verbose", action="store_true", help="Per-prompt ranking dump")
    args = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    default_evals = os.path.join(here, "evals.json")
    evals_path = args.evals or default_evals
    if not os.path.exists(evals_path):
        print(f"No evals file found at {evals_path}. Create one (see script docstring).", file=sys.stderr)
        return 1

    with open(evals_path, "r", encoding="utf-8") as fp:
        cases = json.load(fp)
    skills = load_skills(args.skills_dir)
    if not skills:
        print(f"No skills with parseable frontmatter found under {args.skills_dir}", file=sys.stderr)
        return 1

    print(f"Loaded {len(skills)} skills, {len(cases)} test cases, threshold={args.threshold}, top_k={args.top_k}\n")

    report, overall, misfires = run_eval(
        cases, skills, threshold=args.threshold, top_k=args.top_k, verbose=args.verbose
    )

    print("== PER-SKILL ==")
    print(f"{'skill':40} {'prec':>6} {'rec':>6} {'f1':>6} {'tp/fp/fn/tn':>14}")
    for r in report:
        counts = f"{r['tp']}/{r['fp']}/{r['fn']}/{r['tn']}"
        print(f"{r['skill']:40} {r['precision']:>6} {r['recall']:>6} {r['f1']:>6} {counts:>14}")
    print(f"\n== OVERALL ==  precision={overall['precision']}  recall={overall['recall']}  f1={overall['f1']}")

    if misfires:
        print(f"\n== MISFIRES ({len(misfires)}) ==")
        for kind, skill, prompt, triggered in misfires:
            t = ",".join(triggered)
            print(f"  [{kind}] skill={skill}  triggered=[{t}]")
            print(f"         prompt: {prompt[:100]}")
    else:
        print("\nNo misfires.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
