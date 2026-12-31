# Spec

**User:** a developer who writes or reviews table definitions without a database specialist nearby.

## Acceptance criteria

1. Reads columns, types and line numbers from `CREATE TABLE` and `ALTER TABLE ... ADD` in PostgreSQL, MySQL, SQL Server and SQLite styles, and from a SQLite file. SQL inside comments, strings and function bodies is ignored, and nothing is run or changed.
2. Lists money kept as an inexact number, phone numbers and post codes kept as numbers, and dates kept as text. Each comes with the reason and the counts from other projects.
3. Leaves sound choices alone, and shows types that are only rare on request.
4. Guesses the usual type for a name it has never seen.
5. Is scored on projects set aside, against the strongest simple count, with tables also seen while learning left out.
6. The demo is one page that works offline and at phone width, and labels made-up data.

## Out of scope

Looking at stored data, sizes such as `VARCHAR(20)`, missing keys or indexes, and writing the migration.
