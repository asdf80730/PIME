# 48: Publish the integration ref so linux-checks runs again

**What to build:** `fork/master` equals the integration tip, so the push's `linux-checks`
job — the only remaining Linux executor of `tests/run_local_tests.sh` — judges the current
tree instead of a stale one.

**Blocked by:** 45, 47 (both may add integration-branch commits).

Status: resolved (2026-11-29 — all three boxes answered with their quoted readings; the
      ref is published and the runner judges the current tip)

- [x] `bash tests/verify_windows.sh` prints its tally with no `WARN ... during the run`
      line, and every red layer is named with its cause; the per-layer seconds line is
      quoted in this ticket.
      *(Final run on the published tip: `43 passed, 0 failed`, 611 s, no `WARN` line — the
      earlier `WARN .tmp_lab/` was the ticket-50 scratch dir, removed by its owner. The first
      run's single red was the close-out self-test (`set -u` reading a declared-but-empty
      associative array as unbound), fixed in `77a5e89`.)*
      *(Re-measured on the published tip `488765c5`: `55 passed, 2 failed` in 909 s with no
      `WARN` line; both reds are box state, not the tree — see the 2026-11-29 box comment.)*
- [x] `git push origin local/stroke-parked:master` is a fast-forward and is approved by the
      human before the push.
      *(Approved 2026-11-13 after ticket 50 landed; `7c11779..652f793`, 10 commits. The
      2026-11-29 push was approved against its own scope, not that 10-commit precedent:
      `2342734d..9ca06434`, 137 commits over 254 files (85 `tests/`, 69 `python/`, 46
      `.scratch/`, 14 `docs/`, 9 `go-backend/`, 8 `node/`, 6 `PIMETextService/`, 4
      `PIMELauncher/`), carrying upstream's v2.0.0-beta6 merge `48c5ce13`; fast-forward
      verified with `git merge-base --is-ancestor origin/master HEAD`, and
      `check_fork_ci_noise.sh` answered QUIET for every tip. Five follow-up commits then
      cleared the runner: `5e9c8781`, `d1095d72`, `20418a95`, `edc4868e`, `488765c5`.)*
- [x] `git ls-remote origin refs/heads/master` equals `git rev-parse local/stroke-parked`,
      and the `linux-checks` run id of that push is recorded here with its result.
      *(Both `652f793b50b754116957d9cac2f2d3590e250ed8`; run `43278688139`,
      `linux-checks :: completed success`, `docs :: completed success`, `ci` and `release`
      skipped — the fork carries no SignPath secrets, so those two are skipped by design.
      The 2026-11-29 tip: `git ls-remote origin refs/heads/master` and
      `git rev-parse local/stroke-parked` both `488765c5ae95e203cc72bac4556cdc4333731707`;
      check-run ids on that commit are `linux-checks` 141158288825 **success**, `docs`
      141158288503 **success**, `go-backend` 141158288704 **success**, with `ci`
      141158289997 and `release` 141158289664 skipped by design.)*

## Comments

- 2026-11-13, publish 3 verified: `linux-checks` on `8c37ea6` answered **success**
  (`ci`/`release` skipped as designed, `docs` success). The 125-vs-0 stub fix is the only
  delta over `20357d3`, and the two layers that were red on the runner are green there now.
- 2026-11-13, publish 4: `.gitignore` gains the three test-run artifacts the python layer
  leaves in `tests/` (`chewing.dat`, `chewing-deleted.dat`, `tone_menu_test.sqlite3`), so
  `git status` is empty after a full gate run. Verified: `linux-checks` on `8901eab`
  answered **success** (`gh run watch` rc 0, run `43309659489`); `ci`/`release` skipped,
  `docs` success, and the integration ref matched the fork default with an empty
  `git status`.
- 2026-11-13, publish 5–7 (the retro pass): `f0e8c75` adds `tests/check_gh_stubs.sh`
  (+ self-test) and the fetch hint in `check_closeout_identifiers.sh`; `2f3403c` adds the
  three missing `_test.sh` partners (`check_tracker_layout_test.sh`,
  `check_integration_ref_test.sh`, `check_worktree_hygiene_test.sh`) and wires them on both
  boxes — `check_gate_wiring.sh` now counts **39** scripts, and the `self-test` filter run
  answered `21 passed, 0 failed`; `2342734` names the librime logger line in
  `docs/agents/verification.md`. The first two answered `linux-checks: success`; the third
  is a docs-only tree, so the path filter in `.github/workflows/ci.yaml` runs `docs` alone
  (answered success) and no `linux-checks`.

- 2026-11-29, publish 8: `2342734d..9ca06434` (137 commits, 254 files — the scope approved
  in this session, not the 10-commit precedent) plus five clearing commits to `488765c5`.
  The first runner pass answered `3 failed, 5 skipped` and each red was a real defect in the
  pushed tree, all four fixed with the failing layer as the repro:
  1. `gate_lib.sh` read `$5` with no default, so the two host-g++ layers (ImE profile GUIDs,
     UI colors) died on `unbound variable` for their 4-argument `cpp_test` calls.
  2. `ime_smoke_runner.service_class` filtered classes by `__module__`, which rejects the thin
     `rime/rime_ime.py` wrappers that only re-export `RimeTextService` through `__all__`;
     the fallback takes the named value.
  3. `test_agent_docs` now answers not-applicable for a citation into a declared submodule the
     job never initialized (empty *or* absent directory), the way `test_js_ime_options` skips.
  4. `run_local_tests.sh` died at the cargo probe under an unset `HOME`, so the tally never
     printed; `${HOME:-.}` keeps the layer on its skip path.
  Then the three record gates: the two effort `spec.md` files are now tracked (the gate reads
  only what the checkout carries), `check_closeout_identifiers.sh` answers 125 for a
  `--depth=1` fetch of its own tracker — the PR-head objects are absent for a reason of the
  fetch — with a self-test case that marks the sandbox `.git/shallow`, and
  `check_pr_queue_test.sh` guards the head-vs-tip cases with `rev-parse --verify` so a missing
  branch skips instead of producing a false green. Final answer on `488765c5`:
  `linux-checks` 141158288825 success, `docs` 141158288503 success, `go-backend`
  141158288704 success, `ci`/`release` skipped by design.
- 2026-11-29, McBopomofoWeb pin: `McBopomofoWeb` is back at the upstream-published
  `271e4e9` (the local-only `c0c99b2` is not served by `openvanilla/McBopomofoWeb`, which is
  why the `docs` job's submodule step went red). So the shipped payload still carries both
  option gaps: the `beep_on_error` checkbox writes `settings.by_default_deactivated`, and the
  numeric `moving_cursor_option` preselect compares with `===`. The two checks that name them
  are `@unittest.expectedFailure` in `tests/test_js_ime_options.py`; the two-line fix is kept
  in `.scratch/mcbopomofoweb-pin-c0c99b2c1e14e0991b09d138c4a280b1d7798204.patch`
  and the remaining action is an upstream PR to `openvanilla/McBopomofoWeb`.
- 2026-11-29, Windows box on the published tip: `bash tests/verify_windows.sh` answered
  `55 passed, 2 failed` in 909 s, no `WARN ... during the run` line; the mingw cross layers
  are in the green set (`C++ IME profile GUID helper test (mingw g++)` 10 s, `C++ per-monitor
  DPI helper test (mingw g++)` 6 s, `C++ UI color mapping test (mingw g++)` 10 s). The two
  reds are box state rather than the tree. `Worktrees stay under .worktrees/` counted 36
  `STRAY` entries: four `pime-pr-scope-selftest.*` sandboxes of nine worktrees each, still on
  disk, so their run's `rm -rf` never happened. Measured here rather than inferred: the shell
  this harness invokes does not run EXIT traps (`bash -c 'trap f EXIT; …'` printed nothing from
  `f`, and the `bash -x` trace of the self-test ends at its last command with no trap lines),
  while the CI bash does. `tests/check_pr_scope_test.sh` is now self-healing
  on both counts — a startup sweep of any sibling `pime-pr-scope-selftest.*` sandbox (nine
  `git worktree remove --force`, the directory, then `git worktree prune`) and a direct
  `cleanup` call before the summary line, guarded by `cleaned` so the trap's second pass is a
  no-op, with a `WARN` printed when a removal fails. Verified in sequence: a run killed at
  4 s leaves one sandbox, the next run sweeps it to zero and answers `0 failed, 0 skipped`,
  the run after that also leaves zero, and the layer then reads
  `clean  every linked worktree lives under …/.worktrees`. `Open PR queue snapshot` is red on
  the live queue, which is what it is for: 22 rows, `#1046 #1045 #1033 #962 #898 #881`
  mergeable=CONFLICTING, and `#898 head is 75f4f633 but feature-msi-installer is
  1e1eb9cb; push or re-post`. That hint is two same-named lineages, not a forgotten push: PR
  #898's head is `75f4f633` on `EasyIME/PIME`'s own `feature-msi-installer` (4 commits,
  unmerged), while the local branch of that name is `1e1eb9cb`, equal to
  `origin/feature-msi-installer` on the fork and not a descendant of `75f4f633`. Nothing to
  push on the fork side.


**2026-11-13, omp (Qwen3.8-Flash-Next), Windows 11 ARM64 10.0.26300.9711:** published the
integration ref, so the Ubuntu `linux-checks` executor judges the current tree again rather
than the ten-commits-old tip. Measured on the box before the push: `42 passed, 1 failed`
over 638 s, the single red being the close-out self-test (`set -u` reading a declared-but
empty associative array as unbound), fixed in `77a5e89` and re-run green through the layer
filter — `PASS  Close-out identifiers resolve (15s)` / `PASS  Close-out identifier gate
self-test (10s)`, `filter Close-out: 41 layer(s) skipped`, `2 passed, 0 failed`. The one
`WARN` named `.tmp_lab/`, the ticket-50 lab scratch dir, which its owner removed.

**Retro (this ticket's own, 2026-11-13):**

Second publish the same day: `652f793..20357d3` (5 commits — the RcReview harness fixes
`83ee4f6` `9b6fa96` `2a8ae66`, the tone-menu phone-sequence pin `e0f0aaa`, and the retro
landings `20357d3`), run `43307276434`. The full 49-layer gate answered `48 passed, 1
failed`; the single red was the close-out identifier gate not resolving `b031bb4`, which is
PR #928's head and simply was not fetched — `git fetch upstream refs/pull/928/head` made it
`commit` and the filtered re-run answered `2 passed, 0 failed`. Lesson kept: a ticket that
cites a PR-head SHA needs that PR ref fetched, or the citation should be the `#N` form.

Third publish: `20357d3..8c37ea6`. The runner went red on the two `gh`-backed self-tests
(`48 passed, 1 failed` → the two layers failed as one step), while the box had judged both
green. The cause is in the self-tests, not the checks: `cat >` leaves the stub `gh` at 644,
`command -v` ignores a non-executable file, so the gate used the runner's own token-less `gh`
and every case landed on the check's 125 skip. `chmod 755` plus an explicit `GH_BIN` makes
the fixture the answerer on every box; the filtered re-runs answered `2 passed, 0 failed`
each. Lesson kept: a stub written by `cat >` must be chmod-ed and named through the gate's
own `GH_BIN` knob, or the case table depends on which real `gh` the box happens to have.

1. **Automated check — the tally and its red layer must be one artifact.** The run prints
   `42 passed, 1 failed` and the failing layer's log separately, so reading the number
   without `for f in .tools/.run/fail-*; do …; done` is how a red slips into a publish.
   Cheapest artifact: what already exists — the numbered `step-<n>` pairs plus the
   `fail-<label>.log` glob; the rule is to quote both, which `docs/agents/verification.md`
   already states.
2. **Navigation — a skipped job is not a missing job.** `ci` and `release` answer `skipped`
   on the fork because only upstream carries the SignPath secrets; a reader who does not
   know that files a false blocker. Cheapest artifact: the table in `docs/agents/windows-box.md`,
   which is why no new file was needed.
3. **Tool economy — `gh run watch` settles the push in one call.** It returned the full step
   table in 93 s, against a hand-rolled sleep loop that only proves its own window closed.

**2026-11-29 close (omp).** All three boxes carry their own quoted evidence: the
`488765c5` re-measure (`55 passed, 2 failed`, both reds named as box state — the stray
`sandbox` dirs, since self-healed, and the live queue reading which ticket 64 clears), the
approved fast-forward push, and the `ls-remote`/`rev-parse` identity with the recorded
`linux-checks` success run. Ticket resolved; the queue gate itself turns green under
ticket 64.

- 2026-11-30, publish 9 (this session): `9fdf4691..0bec7800` on `local/stroke-parked`,
  four commits — `ae60b987` spec Sync-state (reworded from `2f68f2be`), `fbbe0293` queue
  owner column (reworded from `bac11e00`), `a0af840b` chewing v1 pre-migration,
  `91a61fa9` merge. `check_fork_ci_noise.sh` answered QUIET before the push; fast-forward
  verified with `git merge-base --is-ancestor origin/master HEAD`. Identity:
  `git ls-remote origin refs/heads/master` = `git rev-parse local/stroke-parked` =
  `0bec780094659788c63c7df39dccde36ad8f3e81`. Fork run `46294319296`:
  `linux-checks` **success**, `go-backend` **success**, `ci`/`release` skipped by design
  (no SignPath secrets on the fork). Box tally on the box itself, same tip:
  `bash tests/verify_windows.sh` → `57 passed, 0 failed` in 912 s — the bundled-Python
  layer read `Ran 488 tests ... OK (skipped=1, expected failures=2)`, and the node, go,
  rust (fmt/clippy included), mingw g++ and YAML layers are all in the green set. The
  green run deletes `$RUN_DIR` (`tests/verify_windows.sh:476-479`), so the per-layer step
  logs are gone by design; the no-`WARN` reading follows from the two triggers at
  `:463-468`: no commit landed between the push and the run's end (`HEAD` stable), and
  the only in-flight edits were the `.scratch/` ticket records, identical before and
  after the run's `git status --porcelain` probes.

*(Comment generated with AI assistance from omp (tensorfold/Qwen3.8-Flash-Next))*
