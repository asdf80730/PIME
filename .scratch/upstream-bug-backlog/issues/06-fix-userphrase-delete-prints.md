# 06: User-phrase editor stops silently failing on rare characters

**What to build:** deleting a user phrase containing a non-console character (e.g. 髙, 㩐, 栞)
from the 詞庫編輯 page actually deletes it and the dialog tells the truth. One root cause: the
chewing config tool still prints candidate data to a Windows console inside the delete loop,
the print throws, and the result defaults to success. Three upstream reports die together:
#393 (second delete silently fails), #417 (rare-char delete claims success), #456 (POST
user_phrases 500). Fix removes/redirects the debug prints so the loop completes, and make the
result reflect the library's actual return instead of a success default.

**Blocked by:** None (can start immediately).

Status: resolved (2026-11-29 — all three boxes met; PR #1022 MERGED, head
      `ffec9d5`, fork CI green, dialog path answered on hardware 2026-11-13)

- [x] A regression test at the delete-loop seam feeds a rare-char phrase through add/remove
      with a stubbed chewing context: deletion succeeds and the reported result matches the
      library return (success default removed or corrected)
- [x] No console print of phrase data survives on the delete/enumerate paths
- [x] One PR, issue numbers in the title per house pattern (#393, #417, #456); CI green

## Comments

Tests precedent: the repo ships `tests/test_cinbase_*.py` modules run under the bundled
interpreter; follow the #933–#935 shape (fix + test per house pattern §3.2).

2026-10-30 (omp): implemented on `local/stroke-parked` — `3777cd4` (server: dropped
`print(chewing_ctx, ret)` and `print("add", …, "remove", …)`; the POST result now consults
every `userphrase_add`/`userphrase_remove` return — verified against pinned libchewing
0.5.1 `chewingio.c`/`userphrase-sql.c`: add returns 1/0/−1, remove returns rows-deleted —
so <1 reports failure and no last-call masking) and `69b1bb7` (client: `onRemovePhrase`
reads `{"result": …}` like the add dialog, treats non-200 as failure, and reloads either
way). Regression seam: `tests/test_chewing_user_phrase_editor.py`, 5 tests — rare chars
髙㩐栞 through add/remove against a stubbed context and an ASCII-hostile stdout;
red-before-green confirmed per slice (print raise, console residue, [0,1]/−1/add-fail
masking). Bundled python.exe suite 147 OK (4 platform skips); user_phrase.js added to the
node parse check. Two-axis review clean; its batch-partial-delete reload point was adopted.
Follow-up candidate, deliberately not bundled: `onAddPhrase` still reads
`response.responseJSON.result` unguarded, so a non-JSON 500 there shows nothing (#456
class symptom on the add path). PR title per house pattern; push and CI still pending.

2026-10-30 (omp): delivered upstream as **PR #1022** — branch `pr/chewing-userphrase-393`,
head `0c0e68a`, cut from `upstream/master` `3697f88`, product-only diff (two files:
`config_tool.py`, `user_phrase.js`); `check_pr_scope.sh` PASS, `check_fork_ci_noise.sh` PASS
(NOTE: product workflows unchanged). The PR carries reworded commit messages: the two-axis
review's one Standards finding was that the local messages promised the test and parse-check
files, which by house rule stay on `local/stroke-parked` — the local commits keep theirs.
Validation on this tree: `tests/verify_windows.sh` 21 layers 0 failed (bundled Python 153
tests OK, 4 platform skips); `tests/test_chewing_user_phrase_editor.py` 5/5 against the
worktree through `tests/run_worktree_tests.py` (`cinbase` bound from the worktree).
Review axes: Standards — one finding (commit-message accuracy), fixed; two judgement calls
left alone (the two `jQueryDialogAlert` branches differing only in message/icon, and the
repeated encode pair in the loops). Spec — correct, plus two P3 notes kept as follow-up
candidates rather than bundled: `userphrase_enumerate`'s return is now unobserved (the print
was only its observer; a failed enumerate rendered an empty list before too), and a
partially-deleted batch still reports one boolean rather than deleted/failed counts.
CI: run [41065021878](https://github.com/EasyIME/PIME/actions/runs/41065021878) sits queued
with `jobs: 0` — the first fork run awaiting maintainer approval; approval asked in the PR
thread. The third checkbox stays open until that run is green.
**2026-11-08 state refresh:** #1022 still open, `mergeable_state` clean, head
`0c0e68a`; `check-suites` still empty, so the first fork run remains queued for
maintainer approval (asked again in the PR thread this date).

**2026-11-09 count refresh (this tree).** The bundled-interpreter layer is now
`Ran 298 tests … OK (skipped=3)` — `python/python3/python.exe -m unittest discover -s tests`,
three consecutive runs, same numbers. The 147/4 and 153/4 above are the counts of their own
dated snapshots. The three skips today are all still open: the two
`test_cinbase_config_isolation.CinbaseServiceConfigTests` cases, which stay skipped while #1014
is unrebased, and `test_input_methods_smoke.test_services_activate_and_dispatch_key_events`,
whose Linux shims stand in for the Windows-only `tests/chewing_test.py`.

**2026-11-13 state refresh (Windows lab, ticket 50).** #1022 still open, head `0c0e68a`,
and the fork run is green — `ci / build-and-sign` SUCCESS plus
`continuous-integration/appveyor/pr` SUCCESS with `release` skipped — so the third box is
ticked. The dialog path was then exercised on hardware: add 髙㩐栞 → `{"result": 1}`, the
row reads back from `GET /user_phrases`, the matching remove → `{"result": 1}`, a 0-row
remove → `{"result": 0}`, and the whole run's server stdout carried no phrase print.
Comment `6831954312` on the PR.

**2026-11-29 close (omp).** `gh pr view 1022` answers `MERGED` (head `ffec9d5`), so the
last open box (CI green) is settled by the merged run; the hardware dialog evidence is the
2026-11-13 record above. Ticket resolved.

*(Comment generated with AI assistance from omp (tensorfold/Qwen3.8-Flash-Next))*
