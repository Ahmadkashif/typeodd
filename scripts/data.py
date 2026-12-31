"""Reads SchemaPile. Only names and types are kept: sample values, defaults, checks and comments are dropped on loading."""

import gzip
import hashlib
import json

from typeodd.names import family, key


def part(repo):
    """0 test, 1 tuning, 2 to 4 learning. Chosen by a hash of the project's name."""
    return int(hashlib.sha256(repo.lower().encode()).hexdigest(), 16) % 5


def tables(path, parts):
    """One (repo, table, ((column, type), ...)) for each distinct table of each project in the chosen parts."""
    seen = set()
    for entry in json.load(gzip.open(path)).values():
        repo = "/".join(entry["INFO"]["URL"].split("/")[3:5])
        if part(repo) not in parts:
            continue
        for table, t in entry["TABLES"].items():
            cols = tuple((c, str(x["TYPE"])) for c, x in t["COLUMNS"].items())
            row = (repo, table, cols)
            if row not in seen:
                seen.add(row)
                yield row


def shape(table, cols):
    """Two tables with the same shape are copies of each other, whatever project they sit in."""
    return key(table), tuple(sorted(key(c) for c, _ in cols))


def columns(rows):
    """One row per project, column name and family, so a project that repeats itself counts once."""
    return sorted({(repo, name, f) for repo, _, cols in rows for name, t in cols if (f := family(t)) and key(name)})
