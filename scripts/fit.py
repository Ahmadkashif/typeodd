"""A softmax regression over name clues, fitted with numpy in under a minute."""

import collections

import numpy as np
from typeodd.names import FAMILIES, clues


def fit(rows, least=4, epochs=6, l2=3e-6, step=0.25, seed=0):
    """rows: (project, column name, family). Returns {clue: [one weight per family]} with a '' entry for the bias."""
    homes = collections.defaultdict(set)
    seen = [clues(c) for _, c, _ in rows]
    for (repo, _, _), cs in zip(rows, seen):
        for c in cs:
            homes[c].add(repo)
    names = [""] + sorted(c for c, r in homes.items() if len(r) >= least)
    at = {c: i for i, c in enumerate(names)}
    width = max(len(c) for c in seen) + 1
    X = np.full((len(rows), width), len(names), np.int32)  # the last row of W is a dummy for empty places
    for i, cs in enumerate(seen):
        on = [0] + [at[c] for c in cs if c in at]
        X[i, : len(on)] = on
    y = np.array([FAMILIES.index(f) for _, _, f in rows])
    W = np.zeros((len(names) + 1, len(FAMILIES)), np.float32)
    G = np.full_like(W, 1e-3)
    rng = np.random.default_rng(seed)
    for _ in range(epochs):
        order = rng.permutation(len(y))
        for b in np.array_split(order, max(1, len(y) // 256)):
            z = W[X[b]].sum(1)
            p = np.exp(z - z.max(1, keepdims=True))
            p /= p.sum(1, keepdims=True)
            p[np.arange(len(b)), y[b]] -= 1
            ix = X[b].ravel()
            u, inv = np.unique(ix, return_inverse=True)
            g = np.zeros((len(u), W.shape[1]), np.float32)
            np.add.at(g, inv, np.repeat(p / len(b), width, 0))
            g += l2 * W[u]
            G[u] += g * g
            W[u] -= step * g / np.sqrt(G[u])
            W[-1] = 0
    return {c: [round(float(v), 2) for v in W[i]] for c, i in at.items()}
