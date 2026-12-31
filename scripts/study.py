"""Builds the model from the learning projects and, with --final, scores it once on the projects set aside.

uv run python scripts/study.py data/schemapile-perm.json.gz [--final]
"""

import collections
import gzip
import json
import random
import sys
from pathlib import Path

import numpy as np
from data import columns, shape, tables
from fit import fit
from typeodd.guess import CUT, chances, oddness
from typeodd.names import DATE, EXACT, FAMILIES, FLAG, INEXACT, TEXT, WHOLE, BYTES, family, key, looks_like_money, words

HERE = Path(__file__).parent.parent
OUT = HERE / "src/typeodd/data"
BACKOFF_CUT = 0.76  # flags 2% on the tuning projects, the same as CUT does for the model
PLANT = {DATE: [TEXT], WHOLE: [TEXT], EXACT: [INEXACT, TEXT], FLAG: [TEXT], TEXT: [WHOLE], INEXACT: [TEXT], BYTES: [TEXT]}


def counted(rows):
    names, last, homes = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), {}
    for repo, c, f in rows:
        for table, k in ((names, key(c)), (last, words(c)[-1])):
            if (repo, k, f) not in homes.setdefault(id(table), set()):
                homes[id(table)].add((repo, k, f))
                table[k][f] += 1
    return names, last


def pack(table, least):
    return {k: [v[f] for f in FAMILIES] for k, v in sorted(table.items()) if sum(v.values()) >= least}


class Backoff:
    """The strongest simple method found: count the exact name, or its last word when the name is new."""

    def __init__(self, names, last):
        self.names, self.last = names, last

    def counts(self, c, least=1):
        q = self.names.get(key(c))
        return q if q and sum(q.values()) >= least else self.last.get(words(c)[-1]) or q

    def usual(self, c):
        q = self.counts(c)
        return max(FAMILIES, key=lambda f: q[f]) if q else TEXT

    def odd(self, c, f):
        q = self.counts(c, 5)
        if not q:
            return 0.0
        top = max(FAMILIES, key=lambda x: q[x])
        return 0.0 if top == f else (q[top] - q[f]) / (sum(q.values()) + 3)


def interval(repos, a, b, rng, times=1000):
    """95% interval of the difference in share right, drawing whole projects."""
    sums = collections.defaultdict(lambda: [0, 0])
    for r, x, y in zip(repos, a, b):
        sums[r][0] += int(x) - int(y)
        sums[r][1] += 1
    s = np.array(list(sums.values()), float)
    pick = rng.integers(0, len(s), (times, len(s)))
    d = s[pick].sum(1)
    return [round(float(v), 4) for v in np.percentile(d[:, 0] / d[:, 1], [2.5, 97.5])]


def main(path, final):
    learn = list(tables(path, {1, 2, 3, 4}))
    rows = columns(learn)
    names, last = counted(rows)
    weights = {k: v for k, v in fit(rows, l2=1e-4, least=6).items() if any(v)}
    model = {"weights": weights, "names": pack(names, 5), "last": pack(last, 5), "projects": len({r for r, _, _ in learn}), "columns": len(rows)}
    OUT.mkdir(exist_ok=True)
    (OUT / "model.json.gz").write_bytes(gzip.compress(json.dumps(model, separators=(",", ":"), ensure_ascii=False).encode(), mtime=0))
    print("learned from", model["projects"], "projects,", len(rows), "columns,", len(weights), "clues")
    if not final:
        return
    held, known, rng, back = list(tables(path, {0})), {shape(t, c) for _, t, c in learn}, np.random.default_rng(0), Backoff(names, last)
    res = {"cut": CUT, "learning": {"projects": model["projects"], "columns": len(rows)}, "guess": {}, "flags": {}}
    fresh = [r for r in held if shape(*r[1:]) not in known]
    memo = {}

    def p(c):
        return memo.setdefault(c, None) or memo.__setitem__(c, chances(weights, c)) or memo[c]

    for part, some in (("new tables", fresh), ("all tables", held)):
        X = columns(some)
        right = {"always text": [f == TEXT for _, _, f in X], "same name": [f == (max(FAMILIES, key=lambda x: names[key(c)][x]) if key(c) in names else TEXT) for _, c, f in X],
                 "same name, else last word": [f == back.usual(c) for _, c, f in X], "typeodd": [max(p(c), key=p(c).get) == f for _, c, f in X]}  # fmt: skip
        repos = [r for r, _, _ in X]
        res["guess"][part] = {"projects": len(set(repos)), "tables": len(some), "columns": len(X), "right": {k: round(sum(v) / len(v), 4) for k, v in right.items()},
                              "lead": round((sum(right["typeodd"]) - sum(right["same name, else last word"])) / len(X), 4),
                              "lead_95": interval(repos, right["typeodd"], right["same name, else last word"], rng)}  # fmt: skip
        unseen = [i for i, (_, c, _) in enumerate(X) if key(c) not in names]
        res["guess"][part]["unseen_names"] = {"columns": len(unseen), "right": {k: round(sum(v[i] for i in unseen) / len(unseen), 4) for k, v in right.items()}}
    X, r = columns(fresh), random.Random(0)
    plants = [(c, f, r.choice(PLANT[f])) for _, c, f in X]
    ways = {"typeodd": (lambda c, f: oddness(p(c), f), CUT), "same name, else last word": (back.odd, BACKOFF_CUT)}
    picked = {}
    for way, (score, cut) in ways.items():
        real = [(score(c, f), repo, c, f) for repo, c, f in X]
        picked[way] = [x for x in real if x[0] >= cut]
        kinds = collections.defaultdict(lambda: [0, 0])
        for c, f, bad in plants:
            hit = score(c, bad) >= cut
            for k in ("all", f"{f} as {bad}"):
                kinds[k][0] += 1
                kinds[k][1] += hit
        res["flags"][way] = {"flagged_as_found": round(len(picked[way]) / len(X), 4), "caught_planted": {k: [n, round(h / n, 4)] for k, (n, h) in sorted(kinds.items())}}
    money = collections.Counter(f for _, c, f in columns(held) if looks_like_money(c))
    res["money"] = dict(money)
    review = [(way, c, f, max(p(c), key=p(c).get) if way == "typeodd" else back.usual(c)) for way, xs in picked.items() for _, _, c, f in r.sample(xs, 50)]
    r.shuffle(review)
    (HERE / "data/review-key.json").write_text(json.dumps(review))
    (HERE / "data/review.txt").write_text("\n".join(f"{i} {c} is {f}, usually {u}" for i, (_, c, f, u) in enumerate(review)))
    (OUT / "results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], "--final" in sys.argv)
