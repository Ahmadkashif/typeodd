"""Tallies the blind reading of 100 flags: 50 from typeodd and 50 from the count, mixed before reading."""

import collections
import json

from typeodd.ddl import Column
from typeodd.guess import check
from typeodd.names import DATE, EXACT, FLAG, INEXACT, TEXT, WHOLE, BYTES

# Judged from the name and the type alone, before the key was opened: could this choice lose or break something?
WORTH = {0, 2, 10, 13, 17, 21, 29, 37, 38, 47, 55, 56, 57, 60, 61, 64, 66, 86, 88}
SQL = {TEXT: "text", WHOLE: "int", EXACT: "decimal", INEXACT: "real", FLAG: "boolean", DATE: "date", BYTES: "blob"}

rows, n = json.load(open("data/review-key.json")), collections.defaultdict(lambda: [0, 0])
for i, (way, name, f, _) in enumerate(rows):
    n[way][0] += 1
    n[way][1] += i in WORTH
    if way == "typeodd":
        level = [x.level for x in check([Column("t", name, SQL[f], 1)], everything=True)][0]
        n[f"typeodd, level '{level}'"][0] += 1
        n[f"typeodd, level '{level}'"][1] += i in WORTH
print(dict(n))
path = "src/typeodd/data/results.json"
res = json.load(open(path))
res["review"] = {k: v for k, v in sorted(n.items())}
json.dump(res, open(path, "w"), indent=1)
