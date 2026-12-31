# Status

**State:** done.

**Tests:** `uv run pytest` from a clean copy: 45 passed.

**Demo:** `uv run typeodd demo`, offline, under a second, writes `demo/index.html`.

| Criterion | Evidence |
|---|---|
| 1. Reads four styles and SQLite files, safely | `test_reads_the_dialects`, `test_tables_that_are_only_mentioned_are_not_read`, `test_broken_sql_does_not_crash`, `test_agrees_with_sqlite`, `test_line_numbers`, `test_reads_a_sqlite_database_without_changing_it` |
| 2. Lists money, phones, post codes and dates with reasons and counts | `test_money_dates_and_phones_are_listed`, `test_names_that_only_sound_like_money`, `test_check_command` |
| 3. Leaves sound choices alone | `test_sound_choices_are_left_alone`, `test_text_ids_are_shown_only_on_request` |
| 4. Guesses for new names | `test_a_name_never_seen_before_still_gets_a_sensible_guess` |
| 5. Fair score | `scripts/study.py`, `test_readme_numbers_match_the_results` |
| 6. One offline page | `test_demo_page_is_self_contained`, page viewed at 1000 and 500 pixels wide |

**Known gaps**

- The default list has no accuracy score. Only 4 of its flags were in the blind reading.
- Flagging by rarity alone finds no more real problems than counting names does (9 of 50 against 10 of 50).
- The SQL reader was not tested on a large set of real files.
- The money rule was corrected after the set-aside projects had been scored. The README says so.
