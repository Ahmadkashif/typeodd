"""Counts what `typeodd check` would list by default in the projects set aside. A description, not a score."""

import collections
import json
import sys

from data import tables
from typeodd.ddl import Column
from typeodd.guess import check
from typeodd.names import DATE, EXACT, INEXACT

held, by, homes, listed, sample = list(tables(sys.argv[1], {0})), collections.Counter(), collections.defaultdict(set), 0, 0
for repo, table, cols in held:
    sample += len(cols)
    for f in check([Column(table, c, t, 0) for c, t in cols]):
        if f.level == "loses":
            why = "money as an inexact number" if f.declared == INEXACT and f.usual == EXACT else "dates as text" if f.usual == DATE else "numbers as text" if f.usual == EXACT else "phone or post codes as numbers"
            listed += 1
            by[why] += 1
            homes[why].add(repo)
            homes["any"].add(repo)
path = "src/typeodd/data/results.json"
res = json.load(open(path))
res["found"] = {"projects": len({r for r, _, _ in held}), "columns": sample, "listed": listed, "by": {k: {"columns": n, "projects": len(homes[k])} for k, n in by.most_common()}, "projects_with_any": len(homes["any"])}
json.dump(res, open(path, "w"), indent=1)
print(res["found"])
