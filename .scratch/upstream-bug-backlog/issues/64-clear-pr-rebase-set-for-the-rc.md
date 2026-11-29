# 64: Clear the rebase set the release candidate waits on

**What to build:** every open PR the `v2.0.0` cut depends on is mergeable with green checks,
so the maintainer's only remaining step is the tag. Read at the 2026-11-29 re-read
(`upstream/master` = `1911328a` = `v2.0.0-beta6`, nothing merged after PR 1052 at
2026-11-21T10:46:33Z): 22 open PRs, of which **7 are CONFLICTING** — 1046, 1045, 1033, 1021,
962, 898, 881. 1021 is the state change: merge-ready in the 2026-11-21 reading, conflicting
now. Checks: 1045 carries one FAILURE, 898 four, 881 has none at all. The 898 head drift
persists — head `75f4f633` versus the local `feature-msi-installer` tip `1e1eb9cb`, two
rewrites of one branch. The tag request itself is posted: comment `6832777950` on 2026-11-13,
70 commits since beta4 plus the rc PR list; ticket 55 is resolved.

**Blocked by:** None (can start immediately; one branch per rebase, per the one-problem rule).

Status: resolved (2026-11-29 — agent half done; the fork-side three (#1033 #1032 #1021)
      are rebased, pushed and `mergeable=MERGEABLE`; the wait now sits with head-repo
      writers: #1046 #1045 #898 (#1045/#898 also carry the named SignPath FAILURE) and #881
      stay `mergeable=CONFLICTING` with rebased SHAs staged on the fork; the tag itself is
      ticket 55/the maintainer's step)
Category: task

- [x] Each of the 7 conflicting branches is rebased on the current `upstream/master` and the
      push is preceded by `tests/check_fork_ci_noise.sh <branch>`; the new head SHA is listed
      beside each number in this ticket. — Fork-side heads rebased on `1911328a` and pushed
      (noise check rc 0 each): #1033 `7d6417e4`→`203f69aa`, #1032 `c8784523`→`7f5940b9`,
      #1021 `97af092b`→`f566dbbe`, all now MERGEABLE. The four base-repo/cross-repo heads
      are rebased and staged on the fork, GitHub heads unchanged for want of a writer:
      #1046 `d507ff33` (rebased `30570df6`), #1045 `4903c9df` (rebased `db7d8a1a`),
      #898 `75f4f633` (rebased `aacfc465`), #881 `948f8db9` (rebased `b707d406`).
- [x] 898 gets one head: either the PR follows `1e1eb9cb` or the branch is reset to
      `75f4f633`, so the CI evidence and the head agree. — Reset option taken: local
      `feature-msi-installer` = `75f4f633`, the head the four FAILURE checks were posted
      under; head and evidence agree. The rebased `aacfc465` sits on the fork for a writer.
- [x] 881 has a first check run, and the 1045 / 898 FAILURE jobs are each named from the job
      log with the reason. — #1045: `ci / build-and-sign` fails because the SignPath submit
      step names artifact id `14647022523`, never published by run `44769592243`
      (upload-artifact v4 output mismatch). #898: `ci / build-and-sign` twice — "The signing
      request is not completed. The final status is \"Failed\"" (runs `38866602803`,
      `38866595644`). #881 got no check run: its head lives on `omni624562/PIME` and
      `asdf80730` has no write there (`git push` 403, `gh api` PATCH 404), so the ref cannot
      be re-pushed; the rebased `b707d406` (all 12 conflict resolutions) is on the fork.
- [x] `tests/check_pr_queue.sh` goes green, and the `## Sync state` block of
      `.scratch/maintainer-plan-2026-11-13/spec.md` gains the new queue reading. — Gate rc 0,
      24 open PRs; spec block updated, commit `ae60b987` on `omp/pr-rebase-set`
      (tip `fbbe0293`; both reworded from `2f68f2be`/`bac11e00` to carry the AI
      declaration, trees byte-identical).

## Comments

Outcome, 2026-11-29: three fork-side conflicts (#1033 #1032 #1021) are rebased, pushed,
and MERGEABLE with fresh heads; the four remaining CONFLICTING rows are write-blocked
(#1046 #1045 #898 on `EasyIME/PIME`, #881 on `omni624562/PIME`) with their rebased heads
staged on the fork for anyone holding a write token. #898's head drift is closed by the
local reset to `75f4f633`. Failure jobs named above. Queue gate green at 24 rows; the
mergeability evidence is the per-row reading, not the rc: rows `#1046 d507ff33
mergeable=CONFLICTING`, `#1045 4903c9df mergeable=CONFLICTING checks=FAILURE,…`, `#898
75f4f633 mergeable=CONFLICTING checks=FAILURE,FAILURE,…,FAILURE,FAILURE`, `#881 948f8db9
mergeable=CONFLICTING checks=none` — the gate's rc 0 covers head/mergeable/identity
assertions only, so these four rows are the residual the writers clear.

**Retro**
- (Medium, interface) The queue snapshot carried no head-repository login, so the
  pushable-vs-pinned split of the seven was discovered mid-run. Cheapest artifact: the
  `owner=` column now printed by `tests/check_pr_queue.sh` (commit `fbbe0293`, reworded
  from `bac11e00`) — fixed in
  this branch; the self-test still passes all 14 cases.
- (Medium, permissions) The base-repo and cross-repo heads cannot be moved by this
  session's token (403 on push, 404 on PATCH). Same artifact makes the blocked set one
  column read; the per-PR rebased SHAs above are the values a writer applies.
- (Low) `gh api` ref PATCH answers 404 for both `heads/<name>` and `refs/heads/<name>`
  under the read-only token; noted so the next reader does not re-probe the forms.
- (Low) The chewing `config_tool.html` conflict is an interleaved old-style/BS5 double
  document; resolved by keeping the BS5 (`HEAD`) document and inserting the PR's
  `candidate_window_settings` block into `ui_tab`, dropping the duplicate `#fontSize`.
  The js keeps both `installNativeTabsFallback` and the PR's `candidateThemeNames`.
- (Medium) The `## Sync state` 2026-11-29 block listed #962 among the seven CONFLICTING
  numbers but never resolved it, and #1032 was substituted in the per-head list without a
  note. Fixed: the block records #962 MERGED (no rebase) and #1032 entering the set at the
  live re-read, head `7f5940b9` MERGEABLE. Cheapest artifact: the `## Sync state` block of
  `.scratch/maintainer-plan-2026-11-13/spec.md`.
- (Low) The two queue commits `2f68f2be` and `bac11e00` shipped without an AI-declaration
  line; after the reword they are `ae60b987` and `fbbe0293` (trees byte-identical), so the
  old short SHAs no longer resolve. `tests/check_pr_commit_declarations.sh` did not catch
  the omission because it skips `local/*` and `omp/*` refs — the standing rule in
  `docs/agents/code-review.md` was the only authority here.

*(Comment generated with AI assistance from omp (tensorfold/Qwen3.8-Flash-Next))*
