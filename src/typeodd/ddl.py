"""Finds the columns that a SQL file creates. Reads only; nothing is ever run."""

import re
from dataclasses import dataclass

_TOKEN = re.compile(
    r"""(?P<skip>\s+|--[^\n]*|\#[^\n]*|/\*.*?\*/)
      |(?P<string>[NEnBbXx]?'(?:[^'\\]|''|\\.)*')
      |(?P<dollar>\$(?P<tag>\w*)\$.*?\$(?P=tag)\$)
      |(?P<quoted>"(?:[^"]|"")*"|`(?:[^`]|``)*`|\[[^\]\n]*\])
      |(?P<word>[^\W\d][\w$\#@]*)
      |(?P<other>\d+(?:\.\d+)?|.)""",
    re.X | re.S,
)
_NOT_COLUMN = set("constraint primary foreign unique key index check fulltext spatial exclude like period inherits partition".split())
_TYPE_ENDS = set("not null default primary unique references check constraint comment auto_increment autoincrement collate generated as on character identity encode "
                 "sparse rowguidcol key virtual stored invisible visible after first using enable disable sortkey distkey charset with".split())  # fmt: skip


@dataclass
class Column:
    table: str
    name: str
    type: str
    line: int


def _tokens(sql):
    out, line, at = [], 1, 0
    for m in _TOKEN.finditer(sql):
        line += sql.count("\n", at, m.start())
        at = m.start()
        if m.lastgroup == "tag" or m["dollar"]:
            out.append(("string", "", line))
        elif m["string"]:
            out.append(("string", m[0], line))
        elif m["quoted"]:
            q = m[0]
            out.append(("quoted", q[1:-1].replace(q[-1] * 2, q[-1]), line))
        elif m["word"]:
            out.append(("word", m[0], line))
        elif not m["skip"]:
            out.append(("other", m[0], line))
    return out


def _is(tok, *values):
    return tok[0] != "quoted" and tok[0] != "string" and tok[1].lower() in values


def _dotted(t, i):
    """A table name such as "shop"."order item"; returns its last part and the next position."""
    name = None
    while i < len(t) and t[i][0] in ("word", "quoted"):
        name = t[i][1]
        i += 1
        if i < len(t) and t[i][1] == "." and t[i][0] == "other":
            i += 1
        else:
            break
    return name, i


def _type(t, i, end):
    """The declared type that starts at i, such as 'decimal(10,2)' or 'double precision'."""
    out, start = [], i
    while i < end:
        tok = t[i]
        if tok[0] == "string" or (i > start and _is(tok, *_TYPE_ENDS) and not (_is(tok, "with") and i + 2 < end and _is(t[i + 1], "time", "local"))):
            break
        if tok[0] == "other" and tok[1] == "(":
            depth, inside = 0, ""
            while i < end:
                depth += (t[i][1] == "(" and t[i][0] == "other") - (t[i][1] == ")" and t[i][0] == "other")
                inside += t[i][1]
                i += 1
                if not depth:
                    break
            if out:
                out[-1] += inside
            continue
        if tok[0] == "other" and tok[1] == ".":  # a type with a schema in front: [dbo].[Money]
            out, i = [], i + 1
            continue
        if tok[0] == "quoted" and i > start and tok[1] == "":  # integer[]
            out[-1] += "[]"
        elif tok[0] in ("word", "quoted"):
            out.append(tok[1])
        else:
            break
        i += 1
    return " ".join(out)


def _column(t, i, end, table):
    if i >= end or t[i][0] not in ("word", "quoted") or (t[i][0] == "word" and t[i][1].lower() in _NOT_COLUMN and not _really_a_column(t, i, end)):
        return None
    kind = _type(t, i + 1, end) if i + 1 < end and not _is(t[i + 1], *_TYPE_ENDS - {"character"}) else ""
    return Column(table, t[i][1], kind, t[i][2]) if kind else None


def _really_a_column(t, i, end):
    """'key varchar(20)' is a column called key; 'key (a, b)' and 'key idx (a)' are not."""
    from .names import family

    return i + 1 < end and t[i][1].lower() in ("key", "index", "period", "partition", "like") and t[i + 1][0] == "word" and family(t[i + 1][1]) is not None


def _statement_end(t, i):
    depth = 0
    while i < len(t):
        if t[i][0] == "other":
            depth += (t[i][1] == "(") - (t[i][1] == ")")
            if depth < 0 or (t[i][1] == ";" and depth <= 0):
                return i
        i += 1
    return i


def _pieces(t, i, end):
    """Splits on commas that aren't inside brackets."""
    depth, start = 0, i
    for j in range(i, end):
        if t[j][0] == "other":
            depth += (t[j][1] == "(") - (t[j][1] == ")")
            if t[j][1] == "," and not depth:
                yield start, j
                start = j + 1
    yield start, end


def columns(sql):
    """Every column in CREATE TABLE and ALTER TABLE ... ADD, in the order they appear."""
    t, out, i = _tokens(sql), [], 0
    while i < len(t):
        if _is(t[i], "create"):
            j = i + 1
            while j < len(t) and _is(t[j], "or", "replace", "global", "local", "temporary", "temp", "unlogged", "external", "foreign"):
                j += 1
            if j < len(t) and _is(t[j], "table"):
                j += 1
                if j + 2 < len(t) and _is(t[j], "if"):
                    j += 3
                table, j = _dotted(t, j)
                if table and j < len(t) and t[j][:2] == ("other", "("):
                    end = _statement_end(t, j + 1)
                    out += [c for a, b in _pieces(t, j + 1, end) if (c := _column(t, a, b, table))]
                    i = end
                    continue
        elif _is(t[i], "alter") and i + 1 < len(t) and _is(t[i + 1], "table"):
            j = i + 2
            while j < len(t) and _is(t[j], "if", "exists", "only"):
                j += 1
            table, j = _dotted(t, j)
            end = _statement_end(t, j)
            for a, b in _pieces(t, j, end):
                if table and a < b and _is(t[a], "add"):
                    a += 1
                    if a < b and _is(t[a], "column"):
                        a += 1
                    if a + 2 < b and _is(t[a], "if"):
                        a += 3
                    if a < b and t[a][:2] == ("other", "("):
                        out += [c for x, y in _pieces(t, a + 1, _statement_end(t, a + 1)) if (c := _column(t, x, y, table))]
                    elif c := _column(t, a, b, table):
                        out.append(c)
            i = max(end, i + 1)
            continue
        i += 1
    return out
