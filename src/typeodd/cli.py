import argparse
import sqlite3
import sys
from pathlib import Path

from . import ddl
from .guess import ADVICE, MANUAL, chances, check, evidence, model
from .names import family, words


def read(path):
    """Columns of a .sql file, of a SQLite database, or of standard input."""
    if path == "-":
        return ddl.columns(sys.stdin.read())
    raw = Path(path).read_bytes()
    if raw.startswith(b"SQLite format 3\0"):
        db = sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode=ro", uri=True)
        try:
            return [ddl.Column(t, r[1], r[2], 0) for (t,) in db.execute("select name from sqlite_master where type = 'table' and name not like 'sqlite_%'").fetchall()
                    for r in db.execute("select * from pragma_table_info(?)", (t,))]  # fmt: skip
        finally:
            db.close()
    return ddl.columns(raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", errors="replace"))


def tell(others, label, most=4):
    top = [(f, n) for f, n in sorted(others.items(), key=lambda x: -x[1]) if n][:most]
    return f"projects with {label}: " + ", ".join(f"{f} {n}" for f, n in top) if top else "no project in the data uses this name or its last word"


def cmd_check(args):
    cols = read(args.file)
    if not cols:
        sys.exit(f"No table definitions found in {args.file}.")
    flags = check(cols, everything=args.all)
    loses, unusual = [f for f in flags if f.level == "loses"], [f for f in flags if f.level == "unusual"]
    print(f"{len(cols)} columns read, {len(loses)} can lose or break something" + (f", {len(unusual)} more are only unusual" if args.all else ""))
    for title, some in (("Can lose or break something", loses), ("Only unusual, and often fine", unusual if args.all else [])):
        if some:
            print(f"\n{title}")
        for f in some:
            at = f"line {f.column.line}: " if f.column.line else ""
            print(f"\n  {at}{f.column.table}.{f.column.name} is {f.column.type} ({f.declared}). Usual or advised: {f.usual}.\n    {f.why}\n    {tell(f.others, f.others_for)}")
    if any("money" in f.why for f in loses):
        print(f'\nThe PostgreSQL manual on money: "{ADVICE}"\n{MANUAL}')
    unknown = sum(family(c.type) is None for c in cols)
    if unknown:
        print(f"\n{unknown} columns were skipped, because their type alone doesn't say what they hold (such as TINYINT, NUMBER, UUID or JSON).")
    if args.fail and loses:
        sys.exit(1)


def cmd_ask(args):
    if not words(args.name):
        sys.exit("Give a column name with letters in it.")
    for f, p in sorted(chances(model()["weights"], args.name).items(), key=lambda x: -x[1]):
        print(f"{f:<16}{p:>6.1%}")
    print(tell(*evidence(model(), args.name)))


def cmd_demo(args):
    from .demo import run

    print(run(args.out))


def main(argv=None):
    p = argparse.ArgumentParser(prog="typeodd", description="Spot database columns whose type is unusual for their name.")
    sub = p.add_subparsers(required=True)
    s = sub.add_parser("check", help="read a .sql file or a SQLite database and list the odd columns")
    s.add_argument("file", help="the file, or - to read SQL from a pipe")
    s.add_argument("--all", action="store_true", help="also list types that are only unusual (most of those are fine)")
    s.add_argument("--fail", action="store_true", help="exit with 1 if any column can lose or break something")
    s.set_defaults(run=cmd_check)
    s = sub.add_parser("ask", help="show which type is usual for one column name")
    s.add_argument("name")
    s.set_defaults(run=cmd_ask)
    s = sub.add_parser("demo", help="write the demo page")
    s.add_argument("--out", default="demo/index.html")
    s.set_defaults(run=cmd_demo)
    args = p.parse_args(argv)
    try:
        args.run(args)
    except OSError as e:
        sys.exit(f"Can't read or write {e.filename}: {e.strerror}")
    except sqlite3.Error as e:
        sys.exit(f"Can't read that database: {e}")
