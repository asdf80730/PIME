# 59: Pre-migrate the legacy chewing userphrase DB before building ChewingContext

**What to build:** the shipped chewing backend shows an empty phrase list on a machine
that upgraded from the 0.5.1 pin to the 0.12 pin, because the legacy `userphrase_v1`
table is never carried into the 0.12 tables. Migrate the file in Python before the
`ChewingContext` is constructed, so both the editor list and the typing path see the
rows. Upstream issue: #640.

**Blocked by:** None (can start immediately).

Status: resolved (2026-11-30 — all three boxes met; `userphrase_migrate.py` runs before
      both `ChewingContext` constructions, 20 tests OK on the integration tip `0bec7800`)
Category: bug

- [x] A migration step runs before `ChewingContext(syspath=…, userpath=…)` in
      `python/input_methods/chewing/chewing_ime.py:171-180` and in
      `python/input_methods/chewing/config_tool.py:48-50`, backed up first: copy the file
      to `<name>.bak`, then create `dictionary_v1`, `userphrase_v2`, `migration_v1`,
      `info_v1` if missing, insert one `dictionary_v1` + `userphrase_v2` pair per
      `userphrase_v1` row (syllables from the non-empty `phone_0..phone_10`, `phrase`,
      `freq` from `user_freq`, `userphrase_id` linking the two), and insert
      `migrate_from_userphrase_v1` into `migration_v1`.
- [x] The `:memory:` fallback keeps its position but no longer hides data on a
      first-open-after-upgrade: after the migration step it must answer the pre-upgrade
      row count.
- [x] A test locks the behaviour: build a v1-only sqlite file with integer `phone_N`
      (the shape 0.5.1 writes), run the migration, then assert
      `config_tool._user_phrase_rows()` returns those phrases. No existing test covers
      this path.

## Comments

Measured on this box against the pinned submodule and the installed payload:

- `libchewing/src/dictionary/sqlite.rs:92-108` — the read-write `SqliteDictionary::open`
  is the only path that migrates: `initialize_tables` → `migrate_from_userphrase_v1` →
  `ensure_tables`.
- `libchewing/src/dictionary/sqlite.rs:188-200` — `ensure_tables` demands all four
  0.12 tables and returns `MissingTable` otherwise; `sqlite.rs:211-222` early-returns
  once `migrate_from_userphrase_v1` is in `migration_v1`, so rows appended to
  `userphrase_v1` after that marker are never picked up.
- `libchewing/src/dictionary/loader.rs:158-190` — `UserDictionaryManager::init()` sets
  `migrate_sqlite(true)`, so `guess_format_and_load` (`loader.rs:295-306`) does take the
  migrating `open`; `init_deleted()` (`loader.rs:241-260`) keeps the read-only loader.
- On this machine: `%APPDATA%\PIME\chewing\chewing.sqlite3` holds 2 rows in
  `userphrase_v1`, 2 in `userphrase_v2`, 2 in `dictionary_v1` and the marker, while
  `config_tool._user_phrase_rows()` on the same file returns 0 rows. A v1-only file gets
  the four tables created with nothing migrated.

**Outcome — 2026-11-29, branch `omp/chewing-userphrase-v1`** (worktree
`.worktrees/chewing-userphrase-v1`, run with the bundled interpreter
`python/python3/python.exe`).

- Box 1: `python/input_methods/chewing/userphrase_migrate.py` (new, shared by both call
  sites) is called at `chewing_ime.py:175` before the `ChewingContext` at :179 and at
  `config_tool.py:57` before the context at :59. `tests/test_chewing_userphrase_v1_migration.py`
  / `MigrationStepTests` pins, through a plain `sqlite3` read of the file: three legacy
  rows → three `dictionary_v1` + `userphrase_v2` pairs with the exact
  `(syllables BLOB, phrase, freq, userphrase_id)` and `(id, user_freq, time)` values,
  the `migrate_from_userphrase_v1` marker, `<name>.bak` holding the pre-upgrade v1-only
  file, a second run answering `0`, a file without `userphrase_v1` only getting the four
  tables, and `PRAGMA application_id = 0x43484557`.
- `dictionary_v1.freq` is `orig_freq`, not `user_freq` as the box text says. The pinned
  engine writes `orig_freq` (`sqlite.rs:224-240`) and the shipped dll agrees:
  `test_the_step_agrees_with_the_engine_migration` compares the step's file with the
  dll's own `SqliteDictionary::open` output row for row, and the fixture row whose two
  fields differ (`user_freq=5`, `orig_freq=7`) lands as `freq=7, user_freq=5` in both.
- Box 2: `ConfigToolRowsTests.test_editor_list_answers_the_pre_upgrade_row_count`
  answers `3 == PRE_UPGRADE_ROW_COUNT`, and
  `test_memory_fallback_keeps_its_place_behind_the_migration` pins that the step call
  precedes the `b":memory:"` literal in `chewing_ime.py` by source position.
- Box 3: `test_editor_list_sees_the_migrated_phrases` asserts
  `config_tool._user_phrase_rows()` returns the three phrases with their bopomofo,
  through the file-backed stub context that replays libchewing's own `entries()`
  statement (`sqlite.rs:359-386`) — the same stub seam
  `tests/test_chewing_user_phrase_editor.py` uses for that function.
- Real `python/libchewing/chewing.dll` (`RealChewingDllTests`): with the step, `注典詞`
  is in the engine's candidate list for ㄓㄨˋ ㄉㄧㄢˇ ㄘˊ and without it the same file
  answers only the system candidates. The two empty rows in the note above are the
  enumeration seam, not the migration: `SqliteDictionary::set_usage` is a no-op
  (`sqlite.rs:401`), so `about().usage` stays `Unknown` and `Layered::new`
  (`layered.rs:57-73`) indexes the in-memory `TrieBuf` as the user dict — measured `[]`
  for a file-backed context either way, while `lookup` (the typing path) does read the
  sqlite rows.
- A NULL in an unused `phone_N` slot aborts the Rust migration
  (`row.get(i)?`, `sqlite.rs:205-223`), which is why a hand-edited v1 file gets four
  empty tables; the step skips `NULL`/`0` slots and still fills all rows.
- Suite: `test_chewing_userphrase_v1_migration` 18 tests OK; regression
  `test_chewing_user_phrase_editor` 5 OK, `test_chewing_user_phrase_auto_bopomofo`
  12 OK, `test_input_methods_smoke` 5 OK with the one pre-existing Linux-shim skip.

**Retro**

- High — spec/implementation mismatch on a load-bearing column: the box text names
  `user_freq` for `dictionary_v1.freq`, the pinned engine writes `orig_freq`, and only a
  row where the two differ exposes it. Fixed in this branch: the fixture carries such a
  row and the test compares the Python step with the dll's own migration, so the engine
  — not the prose — is the authority. Cheapest artifact that would have prevented the
  miss: the two-value fixture row, already present at
  `libchewing/src/dictionary/sqlite.rs:678-681`.
- Medium — the flat-import fallback in `config_tool.py` first shipped as a bare
  `from userphrase_migrate import …` and died with `ModuleNotFoundError` under the
  neighbouring loaders, which exec the file with only four stub modules injected and
  `python/input_methods/chewing` off `sys.path`. Fixed: the `except` branch inserts the
  module's own directory. Cheapest artifact: the stub-injection list in
  `tests/test_chewing_user_phrase_editor.py` (lines 123-172) — it names the exact
  boundary the new import has to satisfy.
- Medium — two probe readings were mis-attributed because the dll logs to stderr while a
  piped stdout is block-buffered, so `Failed to load user dict` looked like it belonged
  to the neighbouring case; a third run died on the `%`-precedence trap inside
  `', '.join(...)`. Fixed: one case per process, parenthesised `%` operands, `flush=True`.
  Cheapest artifact: numbering each print and filtering `^\[20` in the same call.
- Low — the `Syllable` packing is 6/2/4/3 bits (`syllable.rs:163-186`); a paraphrased
  3-bit rime field decoded `1483` as ㄆㄩㄢˇ instead of the ㄉㄧㄢˇ the pinned test states.
  Reading the layout diagram instead of the paraphrase fixes it.
- Low — `chewing_cand_TotalChoice` answers 0 unless the editor is in `Selecting`
  (`editor/mod.rs:375-382`), so a candidate probe must press Down after the last key.
- Low — the source-position pin matched the bare symbol, whose first hit is the import
  line, so it passed even without the call. Fixed: the pin anchors on the call form
  `migrate_userphrase_db(cfg.getUserPhrase())` / `migrate_userphrase_db(chewingConfig.getUserPhrase())`
  ahead of `b":memory:"` / `ChewingContext(`. Cheapest artifact: the call line itself at
  `chewing_ime.py:176`.
- Low — the `.bak` was copied before the write-ahead log was flushed, so uncheckpointed
  `-wal` rows could be missing from the backup. Fixed: `PRAGMA wal_checkpoint(TRUNCATE)`
  on the open connection before `shutil.copyfile`.
- Low — the step kept syllable code `0x8000`, which `is_empty()` drops
  (`syllable.rs:36, 128-130`), and wrote `""` for a NULL phrase where the dll's
  `row.get(0)?` aborts. Fixed: the filter is `0 < code <= 0xFFFF and code != 0x8000` and
  NULL raises, leaving no marker; pinned by the fixture's fourth slot in the dll
  comparison and the two abort cases.
- Low — the stub tone table carried a fifth glyph although `TONE_MAP` is length 4 and
  `from_tone` rejects index >= 4 (`bopomofo.rs:126, 178-182`). Fixed: `˙ˊˇˋ` plus the
  `from_*` bound `0 < field <= len(names)` in the decoder.

**2026-11-30 close (omp).** All three boxes met on the records above; the covering module
reads `Ran 20 tests ... OK` with the dll comparisons non-skipped, and the whole gate on
the published tip is `57 passed, 0 failed` (ticket 48, publish 9). Ticket resolved; the
upstream issue is #640.

*(Comment generated with AI assistance from omp (tensorfold/Qwen3.8-Flash-Next))*
