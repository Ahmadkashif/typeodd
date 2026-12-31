"""The demo page: a made-up shop read live, beside recorded results."""

import json
from pathlib import Path

from . import ddl
from .guess import check, model
from .names import FAMILIES

DATA = Path(__file__).parent / "data"


def run(out):
    sql, m, results = (DATA / "shop.sql").read_text(), model(), json.loads((DATA / "results.json").read_text())
    flags = [f for f in check(ddl.columns(sql)) if f.level == "loses"]
    common = sorted(m["names"].items(), key=lambda x: (-sum(x[1]), x[0]))[:400]
    blob = json.dumps({
        "families": FAMILIES, "sql": sql.rstrip("\n").split("\n"), "names": dict(common), "results": results,
        "flags": [{"line": f.column.line, "declared": f.declared, "usual": f.usual, "why": f.why, "label": f.others_for, "counts": [f.others.get(x, 0) for x in FAMILIES]} for f in flags],
    }, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")  # fmt: skip
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text((DATA / "page.html").read_text().replace("/*DATA*/null", blob))
    say = ["Made-up shop, read just now:"] + [f"  line {f.column.line:>2}  {f.column.name:<14}{f.column.type:<18}better as {f.usual}" for f in flags]
    g = results["guess"]["new tables"]
    say += ["", f"Recorded test, {g['columns']:,} columns from {g['projects']:,} projects set aside. Type guessed right from the name:"]
    return "\n".join([*say, *(f"  {k:<28}{v:>6.1%}" for k, v in g["right"].items()), "", f"Wrote {out}"])
