"""Column names and type names, turned into something that can be counted."""

import re

FAMILIES = ["text", "whole number", "exact decimal", "inexact number", "yes or no", "date or time", "bytes"]
TEXT, WHOLE, EXACT, INEXACT, FLAG, DATE, BYTES = FAMILIES

_TYPES = {
    TEXT: "char varchar varchar2 nvarchar nvarchar2 nchar text tinytext mediumtext longtext ntext citext clob nclob character charactervarying nationalcharactervarying "
    "string enum set longvarchar bpchar name sysname",
    WHOLE: "int integer bigint smallint mediumint int2 int4 int8 int16 int32 int64 serial bigserial smallserial serial4 serial8 identity",
    EXACT: "decimal numeric dec money smallmoney",
    INEXACT: "float double doubleprecision real float4 float8 float32 float64 binaryfloat binarydouble",
    FLAG: "boolean bool bit",
    DATE: "date time timestamp datetime datetime2 smalldatetime timestamptz timetz datetimeoffset timestampwithtimezone timestampwithouttimezone timewithtimezone timewithouttimezone "
    "timestampwithlocaltimezone year",
    BYTES: "blob tinyblob mediumblob longblob bytea binary varbinary image raw longvarbinary binarylargeobject",
}  # fmt: skip
_FAMILY = {t: f for f, ts in _TYPES.items() for t in ts.split()}


def family(declared):
    """The broad family of a declared type, or None when the type alone doesn't say.

    None covers MySQL's TINYINT (a small number or a yes/no), Oracle's NUMBER (whole or exact), and
    types such as UUID, JSON, arrays and a project's own types.
    """
    if "[" in declared or re.search(r"\barray\b", declared, re.I):
        return None
    inside = re.search(r"\(([^)]*)\)", declared)
    t = re.sub(r"\([^)]*\)", "", declared).lower()
    t = re.sub(r"\b(unsigned|zerofill|signed)\b|^unsigned", "", t)
    t = re.sub(r"[^a-z0-9]", "", t)
    if t == "bit" and inside and inside[1].strip() != "1":
        return BYTES
    return _FAMILY.get(t)


def words(name):
    """'unitPrice2' and 'UNIT_PRICE_2' both give ['unit', 'price']."""
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name)
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", s)
    return [w for w in re.split(r"[\W_\d]+", s.lower()) if w]


def key(name):
    return "_".join(words(name))


def clues(name):
    """What the model sees: the whole name, its words, where they stand, and how the name begins and ends."""
    w = words(name)
    if not w:
        return []
    k = "_".join(w)
    out = {"=" + k, "last:" + w[-1], "first:" + w[0]} | {"has:" + x for x in w}
    if len(w) > 1:
        out.add("end2:" + "_".join(w[-2:]))
    flat = "".join(w)
    out |= {f"ends:{flat[-n:]}" for n in (2, 3, 4) if len(flat) > n} | {f"begins:{flat[:n]}" for n in (2, 3) if len(flat) > n}
    return sorted(out)


MONEY = set("price prices amount salary wage wages cost costs fee fees balance payment revenue subtotal refund deposit invoice".split())
NOT_MONEY = set("id code type status date time name count number no rate ratio percent percentage factor method currency desc description center centre num qty quantity "
                "at by on key ref reference flag mode level".split())  # fmt: skip


def looks_like_money(name):
    w = words(name)
    return bool(MONEY & set(w)) and not NOT_MONEY & set(w) and w[-1] not in ("unit", "units")
