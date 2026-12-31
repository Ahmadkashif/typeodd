# typeodd

Every database column has a type, and some choices quietly go wrong: prices that drift by pennies, dates kept as text, phone numbers that lose their first zero. typeodd reads your table definitions, lists the columns whose type clashes with their name, and shows what other projects chose.

![The demo page](demo/screenshot.png)

## Quick start

```sh
uv run typeodd demo                   # offline, writes demo/index.html
uv run typeodd check schema.sql       # or a SQLite file, or - for a pipe
uv run typeodd check schema.sql --fail   # exit code 1 when it lists something, for a build check
uv run typeodd ask birth_date         # what do others choose for this name?
uv run pytest
```

Your SQL is only read. It is never run, and nothing leaves your computer.

## How it works

1. A small reader finds the columns in `CREATE TABLE` and `ALTER TABLE ... ADD`. It is written for PostgreSQL, MySQL, SQL Server and SQLite styles.
2. Each type is put into one of seven broad families, such as text, whole number or exact decimal.
3. The column's name is split into clues: the whole name, its words, how it begins and ends. A small softmax regression turns the clues into a chance for each family. It fits in about 20 seconds and no language model is used.
4. By default it lists only clashes that can lose or break something:
   - money as an inexact number (a rule on the name)
   - phone numbers and post codes as numbers (a rule on the name)
   - dates or exact amounts kept as text (when the model is sure)
5. `--all` adds every type that is only rare for its name. Most of those are fine.

On money, the PostgreSQL manual says: "If you require exact storage and calculations (such as for monetary amounts), use the numeric type instead" ([section 8.1](https://www.postgresql.org/docs/current/datatype-numeric.html), read 2026-12-31).

## Measured results

SchemaPile holds table definitions from open-source projects. One project in five was set aside by a hash of its name. The rest, 11,589 projects, were used for learning.

**Guessing a hidden type from the name.** Share right in the projects set aside:

| | Tables not seen while learning | All tables |
|---|---|---|
| Columns | 87,233 | 113,964 |
| Always text | 51.6% | 52.2% |
| Usual type for the same name | 69.0% | 73.6% |
| Same name, else same last word | 73.7% | 77.2% |
| **typeodd** | **76.4%** | **78.0%** |

- On new tables typeodd leads the best simple count by 2.8 points (95% interval 2.2 to 3.3). For names never seen before, the lead is larger: 67.6% against 59.7%.
- With copied tables left in, the lead is 0.8 points and could be luck (interval -0.1 to 1.5).

**Finding planted mistakes.** Each column in the new tables got a believable wrong type, such as a date as text. Ranking by oddness alone, typeodd caught 32.6% of them while flagging 2.1% of the untouched columns. The simple count caught 29.1% while flagging 1.9%.

**Most rare types are not mistakes.** 50 flags from each way were mixed and read without knowing which was which. Only 9 of 50 from typeodd looked worth fixing, and 10 of 50 from the simple count. So ranking by oddness alone doesn't find more real problems than counting does. One reader, the AI model that wrote this tool, judged them from the name and type alone.

That reading changed what the tool shows: only the "can lose or break something" list is on by default. That list has no accuracy score of its own. In the reading, all 4 flags of that kind looked worth fixing, which is far too few to count as proof.

**What it lists in real projects.** 299 of 3,008 projects set aside have at least one: 454 money columns as inexact numbers, 205 dates as text, 182 phone or post codes as numbers and 2 amounts as text. Of the distinct money-like names per project, 309 of 1,450 were inexact numbers.

### What was seen before the final score

- An early check of the simple counts used a different random fifth of all projects, so some set-aside projects were in those totals.
- The guessing and planted scores were made once. The fitted model did not change afterwards.
- After that, the default list was narrowed as described, and the money rule was corrected because it skipped `unit_price`. The money counts above were then made again.

## Limits

- It sees names and types, not data. An odd type is a question, not a verdict.
- It misses a lot. In the demo, `delivery_date TEXT` is not listed because the model isn't sure enough.
- SQLite has no date type and keeps decimals as inexact numbers, so its flags there mean less.
- Whole-number prices are left alone, since they may count cents.
- `TINYINT`, Oracle's `NUMBER`, `UUID`, `JSON`, arrays and custom types are skipped.
- Learned names are mostly English, with some Indonesian, Portuguese, Spanish and others. The money and phone rules are mainly English.
- The SQL reader was tested on small cases and against SQLite, not on a large set of real files.
- The 0 to 100% chances describe what projects do, not what is right.

## Data

[SchemaPile](https://zenodo.org/records/12682521) by Till Döhmen, Geacu Radu, Madelon Hulsebos and Sebastian Schelter, CC BY 4.0. This repo holds only counts and fitted weights, with no real table and no sample value. See [DATA_LICENSES.md](DATA_LICENSES.md). To repeat the study, download `schemapile-perm.json.gz` into `data/` and run:

```sh
uv run python scripts/study.py data/schemapile-perm.json.gz --final
uv run python scripts/found.py data/schemapile-perm.json.gz
```

Code is MIT.
