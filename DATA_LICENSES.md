# Data sources

## SchemaPile v0.2, the permissively licensed part

- Source: https://zenodo.org/records/12682521, file `schemapile-perm.json.gz` (28.3 MB)
- Authors as listed there: Till Döhmen, Geacu Radu, Madelon Hulsebos, Sebastian Schelter. "SchemaPile: A Large Collection of Relational Database Schemas", 2024.
- Licence, quoted from that page: "Creative Commons Attribution 4.0 International", https://creativecommons.org/licenses/by/4.0/
- Fetched: 2026-12-31, as one download. The page was read the same day.
- In this repo: no tables and no sample values. `src/typeodd/data/model.json.gz` holds, for names chosen at least five times, how many projects chose each broad type, plus fitted weights for parts of names. `results.json` holds scores.
- Changes made: names were split into words, types were put into seven families, and everything was counted per project. Sample values, defaults and comments were dropped on loading.

## PostgreSQL manual

- One sentence is quoted from https://www.postgresql.org/docs/current/datatype-numeric.html, read 2026-12-31.

## Made-up data

The shop in the demo (`src/typeodd/data/shop.sql`) and all SQL in the tests are invented.
