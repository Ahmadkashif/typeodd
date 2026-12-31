"""Decides which columns have an odd type, and says why it may matter."""

import gzip
import json
import math
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

from .names import DATE, EXACT, FAMILIES, FLAG, INEXACT, TEXT, WHOLE, clues, family, key, looks_like_money, words

CUT = 0.84  # chosen on the tuning projects, where it flags about 2% of columns
MANUAL = "https://www.postgresql.org/docs/current/datatype-numeric.html"
ADVICE = "If you require exact storage and calculations (such as for monetary amounts), use the numeric type instead"
DIGITS = set("phone telephone telefone telefono tel mobile cellphone fax zip zipcode postcode postal postalcode cep".split())


@cache
def model():
    return json.loads(gzip.decompress((Path(__file__).parent / "data" / "model.json.gz").read_bytes()))


def chances(weights, name):
    """{family: chance} for a column name, from the clues in it."""
    z = [0.0] * len(FAMILIES)
    for c in ["", *clues(name)]:
        for i, v in enumerate(weights.get(c, ())):
            z[i] += v
    top = max(z)
    e = [math.exp(v - top) for v in z]
    return {f: v / sum(e) for f, v in zip(FAMILIES, e)}


def oddness(p, declared):
    """0 when the declared family is the likeliest. Near 1 when another family is likely and the declared one is not."""
    usual = max(p, key=p.get)
    return 0.0 if usual == declared else p[usual] ** 2 / (p[usual] + p[declared])


@dataclass
class Flag:
    column: object
    declared: str
    usual: str
    odd: float
    level: str  # "loses" when the choice can lose or break something, "unusual" when it is only rare
    why: str
    others: dict = field(default_factory=dict)  # {family: projects}
    others_for: str = ""


def evidence(m, name):
    """What the learning projects chose for this exact name, or else for names with the same last word."""
    for table, k, label in ((m["names"], key(name), f"'{key(name)}'"), (m["last"], (words(name) or [""])[-1], f"names ending in '{(words(name) or [''])[-1]}'")):
        if k in table:
            return dict(zip(FAMILIES, table[k])), label
    return {}, ""


def check(columns, m=None, everything=False):
    """Flags, most serious first. Text ids are common and usually fine, so they are left out unless `everything`."""
    m = m or model()
    out = []
    for c in columns:
        f = family(c.type)
        if f is None or not words(c.name):
            continue
        p = chances(m["weights"], c.name)
        usual, odd, w = max(p, key=p.get), oddness(p, f), set(words(c.name))
        if f == INEXACT and looks_like_money(c.name):
            level, usual, why = "loses", EXACT, "This looks like money. An inexact number can't hold 0.10 exactly, so sums drift by small amounts."
        elif w & DIGITS and f in (WHOLE, EXACT, INEXACT) and not w & {"id", "count", "type", "num"}:
            level, usual, why = "loses", TEXT, "A number drops leading zeros, so 01234 becomes 1234. It can't hold a plus sign, a space or a letter either."
        elif odd < CUT:
            continue
        elif f == TEXT and usual == DATE:
            level, why = "loses", "Text accepts dates that don't exist and mixed styles, and it sorts by letters, not by time."
        elif f == TEXT and usual == EXACT:
            level, why = "loses", "Text sorts 10 before 9 and accepts things that aren't numbers."
        elif f == TEXT and usual == WHOLE:
            if not everything:
                continue
            level, why = "unusual", "Fine for ids such as UUIDs or outside codes. Counts kept as text sort 10 before 9."
        elif f == TEXT and usual == FLAG:
            level, why = "unusual", "Text lets 'Y', 'yes' and 'true' sit side by side."
        elif f == WHOLE and usual == DATE:
            level, why = "unusual", "Fine if it counts seconds or holds a year, but say which in the name."
        else:
            level, why = "unusual", "Rare for this name. Check that the name and the type both say what you mean."
        others, label = evidence(m, c.name)
        out.append(Flag(c, f, usual, odd, level, why, others, label))
    return sorted(out, key=lambda x: (x.level != "loses", -x.odd))
