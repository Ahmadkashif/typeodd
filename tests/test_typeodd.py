import json
import re
import sqlite3
from pathlib import Path

import pytest
from typeodd import cli, ddl
from typeodd.guess import CUT, chances, check, model, oddness
from typeodd.names import DATE, EXACT, FAMILIES, FLAG, INEXACT, TEXT, WHOLE, family, looks_like_money, words

ROOT = Path(__file__).parent.parent
RESULTS = json.loads((ROOT / "src/typeodd/data/results.json").read_text())


def flags(sql, **kw):
    return {f.column.name: f for f in check(ddl.columns(sql), **kw)}


def names(sql):
    return [(c.table, c.name, c.type) for c in ddl.columns(sql)]


@pytest.mark.parametrize("declared, want", [
    ("VARCHAR(20)", TEXT), ("[nvarchar](max)", None), ("int unsigned", WHOLE), ("UnsignedBigInt", WHOLE), ("decimal(10,2)", EXACT), ("double precision", INEXACT),
    ("DoublePrecision", INEXACT), ("timestamp with time zone", DATE), ("timestamp(3)", DATE), ("bit", FLAG), ("bit(1)", FLAG), ("bit(8)", "bytes"), ("TINYINT(1)", None),
    ("NUMBER(10)", None), ("uuid", None), ("jsonb", None), ("text[]", None), ("my_domain", None),
])  # fmt: skip
def test_type_families(declared, want):
    assert family(declared) == want


def test_words():
    assert words("unitPrice2") == words("UNIT_PRICE_2") == words("[unit price]") == ["unit", "price"]
    assert words("HTMLBody") == ["html", "body"]
    assert words("123") == []


def test_reads_the_dialects():
    assert names('create table "a"."b c" (x int, "y ""q""" text);') == [("b c", "x", "int"), ("b c", 'y "q"', "text")]
    assert names("CREATE TABLE `t` (`a` int(11) unsigned NOT NULL AUTO_INCREMENT, `b` enum('x,(','y') DEFAULT 'x', PRIMARY KEY (`a`), KEY `k` (`b`)) ENGINE=InnoDB;") == [
        ("t", "a", "int(11) unsigned"), ("t", "b", "enum('x,(','y')")]  # fmt: skip
    assert names("CREATE TABLE [dbo].[T]([Pay] [dbo].[money] NULL, [At] [datetime2](7) NOT NULL)\nGO") == [("T", "Pay", "money"), ("T", "At", "datetime2(7)")]
    assert names("create table if not exists t (a timestamp without time zone default now(), b character varying(9) collate \"C\", tags text[]);") == [
        ("t", "a", "timestamp without time zone"), ("t", "b", "character varying(9)"), ("t", "tags", "text[]")]  # fmt: skip
    assert names("alter table only s.t add column if not exists p real, add constraint c check (p > 0), add q int; alter table t add (r date, z text)") == [
        ("t", "p", "real"), ("t", "q", "int"), ("t", "r", "date"), ("t", "z", "text")]  # fmt: skip


def test_tables_that_are_only_mentioned_are_not_read():
    sql = """-- create table a (x int);
    /* create table b (x int); */ insert into t values ('create table c (x int);', 'it''s');
    create function f() returns void as $body$ begin create table d (x int); end $body$ language plpgsql;
    create table real_one (x int, note text default '); create table e (y int)');"""
    assert names(sql) == [("real_one", "x", "int"), ("real_one", "note", "text")]


@pytest.mark.parametrize("sql", ["", "create table", "create table t", "create table t (", "create table t (a", "create table t (a int, , b (", "alter table", "alter table t add", "'", "create table t as select 1"])
def test_broken_sql_does_not_crash(sql):
    ddl.columns(sql)


def test_agrees_with_sqlite():
    sql = """create table orders (id integer primary key, "unit price" real not null default (1 + 2), [when] text check ([when] <> 'a,b'),
      total decimal(10, 2) default -1.5, kind varchar(9) references kinds (id) on delete cascade, key text, ok boolean, unique (kind, ok), foreign key (kind) references kinds (id));"""
    db = sqlite3.connect(":memory:")
    db.execute(sql)
    truth = [(r[1], re.sub(r"\s", "", r[2]).lower()) for r in db.execute("pragma table_info(orders)")]
    assert [(c.name, re.sub(r"\s", "", c.type).lower()) for c in ddl.columns(sql)] == truth


def test_line_numbers():
    assert [(c.name, c.line) for c in ddl.columns("-- hi\ncreate table t (\n a int, /* x\n y */ b text,\n c date)")] == [("a", 3), ("b", 4), ("c", 5)]


def test_money_dates_and_phones_are_listed():
    got = flags("create table t (unit_price float, amountPaid real, signup_date varchar(20), phone bigint, zip_code int)")
    assert {n: (f.level, f.usual) for n, f in got.items()} == {
        "unit_price": ("loses", EXACT), "amountPaid": ("loses", EXACT), "signup_date": ("loses", DATE), "phone": ("loses", TEXT), "zip_code": ("loses", TEXT)}  # fmt: skip


def test_sound_choices_are_left_alone():
    sql = """create table t (id bigint, price decimal(9,2), created_at timestamp, phone varchar(20), is_active boolean, latitude double precision, weight_kg float,
             discount_rate real, phone_id int, amount_type int, photo blob, price_cents int, total uuid)"""
    assert flags(sql) == {}


def test_text_ids_are_shown_only_on_request():
    sql = "create table t (row_count varchar(36))"
    assert flags(sql) == {} and flags(sql, everything=True)["row_count"].level == "unusual"


def test_names_that_only_sound_like_money():
    assert looks_like_money("shippingFee") and looks_like_money("UNIT_PRICE")
    assert not any(looks_like_money(n) for n in ["cost_center", "payment_method", "invoice_no", "coffee", "price_list_id", "salary_date", "feedback"])


def test_a_name_never_seen_before_still_gets_a_sensible_guess():
    m = model()
    assert "zorbl_departure_date" not in m["names"]
    p = chances(m["weights"], "zorbl_departure_date")
    assert max(p, key=p.get) == DATE and sum(p.values()) == pytest.approx(1)


def test_oddness_is_zero_for_the_usual_type():
    p = dict.fromkeys(FAMILIES, 0.0) | {TEXT: 0.97, WHOLE: 0.03}
    assert oddness(p, TEXT) == 0 and oddness(p, WHOLE) > CUT


def test_the_model_file_has_only_counts():
    m = model()
    assert set(m) == {"weights", "names", "last", "projects", "columns"}
    assert all(len(v) == len(FAMILIES) and sum(v) >= 5 and all(isinstance(x, int) for x in v) for t in ("names", "last") for v in m[t].values())


def test_check_command(tmp_path, capsys):
    f = tmp_path / "a.sql"
    f.write_text("create table t (price real, x_uid tinyint)")
    cli.main(["check", str(f)])
    said = capsys.readouterr().out
    assert "t.price is real" in said and "PostgreSQL manual" in said and "1 columns were skipped" in said
    with pytest.raises(SystemExit) as stop:
        cli.main(["check", str(f), "--fail"])
    assert stop.value.code == 1
    f.write_text("create table t (price decimal(9,2))")
    cli.main(["check", str(f), "--fail"])


def test_reads_a_sqlite_database_without_changing_it(tmp_path, capsys):
    f = tmp_path / "odd #1.db"
    with sqlite3.connect(f) as db:
        db.execute('create table "my table" (salary real, name text)')
    before = f.read_bytes()
    cli.main(["check", str(f)])
    assert "my table.salary is REAL" in capsys.readouterr().out and f.read_bytes() == before


def test_bad_input_gets_a_clear_message(tmp_path):
    with pytest.raises(SystemExit, match="Can't read"):
        cli.main(["check", str(tmp_path / "none.sql")])
    (tmp_path / "e.sql").write_text("select 1")
    with pytest.raises(SystemExit, match="No table definitions"):
        cli.main(["check", str(tmp_path / "e.sql")])


def test_demo_page_is_self_contained(tmp_path):
    cli.main(["demo", "--out", str(tmp_path / "x" / "index.html")])
    page = (tmp_path / "x" / "index.html").read_text()
    assert not re.search(r"(?:src|href)\s*=|https?://|@import", page) and "/*DATA*/" not in page and "made up" in page


def test_readme_numbers_match_the_results():
    text = (ROOT / "README.md").read_text()
    for part in ("new tables", "all tables"):
        for share in RESULTS["guess"][part]["right"].values():
            assert f"{share:.1%}" in text
    assert f"{RESULTS['found']['projects_with_any']} of {RESULTS['found']['projects']:,}" in text
    assert f"{RESULTS['review']['typeodd'][1]} of 50" in text and f"{RESULTS['review']['same name, else last word'][1]} of 50" in text
    m = RESULTS["money"]
    assert f"{m['inexact number']} of {sum(m.values()):,}" in text
    for way in RESULTS["flags"].values():
        assert f"{way['caught_planted']['all'][1]:.1%}" in text and f"{way['flagged_as_found']:.1%}" in text
