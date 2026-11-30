# Upstream pull requests

A PR to `EasyIME/PIME` carries the product change only. The local harness stays local.

A Windows 11 box verifies what this checkout cannot and pushes only `win/*`; ref
ownership and the SHA-not-branch rule are in `windows-box.md`.

## Syncing local `master`

`master` is the integration branch and the base of every PR branch, so bring upstream in
before branching. Merge on `master` itself: `git push fork master` pushes that ref, not
`HEAD`, so a merge parked on a side branch still ships the old tip and CI spends a run on
the stale SHA.

The fork carries ~150 stale remote branches, so `git branch -a` and `git branch -avv`
print kilobytes of noise. Ask ancestry and recency questions directly instead:
`git branch --contains <sha>`, `git log --all --oneline --since=<date>`, or
`git ls-remote fork refs/heads/master`.

```bash
git fetch origin
git switch master
git merge --no-ff origin/master      # the EasyIME remote, whatever this checkout names it; resolve here
tests/run_local_tests.sh             # all PASS before the push
git push fork master
git ls-remote fork refs/heads/master # must equal `git rev-parse master`
```

In a PR worktree the bare name `master` resolves to nothing, so an ancestry check
there uses the remote-tracking names — `git rev-parse upstream/master`, or
`git merge-base --is-ancestor <sha> upstream/master` — and the divergence count
comes from `git rev-list --left-right --count upstream/master...HEAD`.

Conflicts land in the same places every sync:

- Product code (launcher, node, Python): take upstream's side, then re-apply only the local
  seam a test needs — `loadServices(baseDir)` is the standing example.
- `node/package.json` — upstream owns the `test` script and names one file
  (`tests/nimeServer.test.js`), and its workflows install Node without ever running a
  test, so #999's `tests/emojime.test.js` runs only where the script names it. Name
  both: `node --test tests/nimeServer.test.js tests/emojime.test.js && node
  test/server.test.js && node test/loadServices.test.js`. A PR branch that adds a test
  under `node/tests/` merges its file into that list the same way.
- Rust: run `cargo fmt` after taking their hunks; upstream's formatting fails the local
  `cargo fmt --check` step.
- `AGENTS.md` and the workflows: re-add the local steps below upstream's workflow
  triggers. The upstream rules prose no longer rides in `AGENTS.md` — it lives
  verbatim in the standing rules of `code-review.md` (2026-10-30) — so fold
  upstream `AGENTS.md` rule edits into that block, and keep `AGENTS.md` itself
  the write-time floor plus the index.

## Before picking up an upstream issue

Open issues go stale: merged PRs resolve parts of a report faster than the
thread updates, so some stay open regardless (#973's `mode=0o700` removal and
NULL-context raise landed in #988; only the launcher elevation warning was
left). Before writing code, re-check the report against the product master —
`git grep` the named code, `git log -S <key>` for the fix — and record which
claim of the report is still true.

## Auditing a branch

A branch called orphanless is usually a draft PR nobody triaged: `gh pr list
--repo <product> --head <branch> --state all` names it before you plan a
replacement. Then `git cherry <product-master> <branch>` separates commits
already landed from commits still pending; the pending ones are superseded
when a newer PR rewrites the same files (`git log --oneline <product-master>
-- <path>` shows the merged side). Close the loop in the PR thread: state the
supersession facts and where the surviving half of the work landed.

## Delivering a PR

Review the diff before delivering it; the rules the reviewers work under are
`docs/agents/code-review.md`.

PR verbs on `gh` follow the credential in front of them. This Windows box has a
scoped gh login: `gh pr create` and `gh pr edit` worked (#1013). With
`--repo EasyIME/PIME` the head must be fork-qualified —
`--head asdf80730:pr/<topic>`; the bare branch name dies on `Head sha can't be
blank`. Checkouts holding
the fine-grained push-only token get 403 on `gh pr create`, `edit`, `comment`,
`ready`, label and close — when 403 comes back, do not retry; write the body file
and hand the compare URL plus body to the human.

- Branch from the product remote's master — whichever remote's URL is
  `EasyIME/PIME` (`upstream` on this box; `origin` is the fork, whose master *is*
  the integration branch and carries `docs/agents/`, `GLOSSARY.md`, research notes,
  and CI steps that run local test suites). The PR branch carries none of `docs/`,
  `tests/` or `AGENTS.md`, so read those and run the checks on the integration
  branch before branching, then switch back after pushing. A fresh worktree likewise lacks the harness under `tests/`
  (`ime_smoke_runner.py`, `run_local_tests.sh`): run the worktree's `python/` from the integration checkout with `python/python3/python.exe tests/run_worktree_tests.py tests/test_<issue>.py <worktree>` — it aborts unless `cinbase` binds from the worktree, so a run cannot silently test the wrong tree. The worktree also predates every unmerged local feature, so only the *new* issue's test file can pass against it; regression suites for features still awaiting their upstream PR (#890-style) go red on that base by design — run those on the integration checkout, where their product code lives.
- Before pushing a `pr/*` branch, run `tests/check_pr_scope.sh <branch>`; it judges the
  **named ref**, so any checkout answers identically — the integration checkout carries the
  script, a fresh `pr/*` worktree does not. It resolves the product master by remote URL —
  never by the fork — and fails when the branch does not sit on it, when the diff carries
  `docs/`, `tests/`, `AGENTS.md` or `GLOSSARY.md`, or — first, before any remote is
  consulted — when the named ref carries integration-only paths (`docs/agents/`,
  `GLOSSARY.md`, `.scratch/`). Push only after it prints `PASS`; recover with
  `git rebase --onto <product-base> <base>` or a fresh worktree plus cherry-picks. A branch
  claimed by a worktree cannot be `git checkout`-ed in the main checkout (git says it is
  already used): remove the worktree first, or judge it by name with the command above.
- Cut the branch and lift the product commits in one motion:
  `git worktree add -q -b pr/<topic> .worktrees/<topic> <product>/master` (`-q` keeps the
  800-line checkout progress out of the transcript), then `git cherry-pick -n <sha>` per
  commit and `git rm -f <path>` for every harness path the pick staged, then `git commit`.
  A harness file upstream never carried conflicts as **deleted in HEAD**, and `git rm` is
  the resolution; `git cherry-pick` returns non-zero for that conflict, so do not chain
  the cleanup behind `&&`. The one it already carries (`tests/test_cinbase_cand_per_page.py`
  is that case) restores with `git checkout HEAD -- <path>`, which leaves no diff; `git rm -f`
  on it registers a deletion and reddens `check_pr_scope.sh`. A pick answered with the *ours*
  side can drop the picked commit's own deletions, and the symmetry step of
  `tests/check_pr_scope.sh` is what catches that. Write the message yourself
  (`git commit -F <file>`): a
  `git commit -C <local-sha>` inherits the integration message, which describes the test
  and parse-check work the branch deliberately does not carry, and
  `tests/check_pr_commit_claims.sh <branch>` fails it for exactly that — run it next to
  `check_pr_scope.sh` before the push, and run
  `tests/check_pr_commit_declarations.sh <branch>` beside them: it fails any commit
  whose message holds none of the #996 declaration forms, the omission PR #1010's
  two commits slipped through unnoticed.
- Before any push to the fork — branch or PR — run
  `tests/check_fork_ci_noise.sh <branch>`: the pushed tree's own workflow files
  decide what GitHub runs, so refs cut before the ci.yaml hardening mail the
  owner a startup failure per push. The check names them; a rebase onto a state
  carrying the hardened ci.yaml ends the mails.
- Ship the smallest diff that fixes the issue. Regression tests, CI wiring and HACKING
  entries stay on local `master` unless the maintainer asks for them in the PR.
- Title: `type(scope): what it does (#<issue>)`. Body: `Fixes #<issue>` (or `Closes`), a
  short paragraph of why, bullets for the change, a `Validation:` list, then the AI
  declaration as the last line. The merged PRs here carry no
  `Summary`/`Evidence`/`Merge Danger` headings; do not import a generic template.
- Keep the body self-standing: justify naming and behaviour choices by the product
  facts that shaped them. Cite an unmerged PR you do not own only when its author
  has agreed to the link; otherwise state the behaviour as fact, so the PR never
  reads as dependent on someone else's pending work.
- The declaration follows the standing rules in `code-review.md` as rewritten upstream in #996, which splits code
  work three ways: `Architecture and design by <author>. Implementation generated with AI
  assistance from <agent> (<model>).` when the human set the approach,
  `Fully generated by <agent> (<model>) without human intervention.` when nothing human
  shaped the fix. The third case — the brief cannot tell the two apart — is answered in
  advance on this box: the human picking the candidate (handoff or issue list) is directed
  triage, so use the Supervised form credited to `asdf80730` and do not ask; reserve the
  question for a fix no human input touched at all. Do
  not write the pre-#996 one-liner (`Generated with assistance from …`) on a new PR.
- The first workflow run from a fork PR sits in `action_required` until a maintainer
  approves it. The API calls that state `"status": "queued"`, so the tell for a held run
  rather than a running one is `jobs: 0` from
  `gh api repos/EasyIME/PIME/actions/runs/<id>`. Check
  `gh api repos/EasyIME/PIME/commits/<sha>/check-runs` before claiming CI evidence, and
  ask for the approval in the PR conversation.
  Two `gh` shapes settle a run without a browser. `--jq` only works beside `--json`, and
  that listing spells its fields camelCase: `gh run list --json databaseId,headSha --jq
  ".[] | select(.headSha==\"<sha>\") | .databaseId"`; a bare `--jq` dies with `cannot use
  --jq without specifying --json` and `head_sha` with `Unknown JSON field`. `gh run watch`
  wants that `databaseId`; the `id` off the `check-runs` endpoint is a *check-run* id, and
  `watch` on it returns at once while the job is still `in_progress`.
- Write each `Validation:` line only after its run is green on the exact tree being
  committed: run `tests/verify_windows.sh` first, then compose the commit message.
  A green claim written before the run is credit taken before the sale; if the run
  fails after committing, fix and re-run before touching the message.
- Cite the form that still resolves after the merge. A worktree-only file is run
  through `tests/run_worktree_tests.py <file> <worktree>` while that directory
  lives; once the branch is folded into the integration ref, the same file answers
  the plain `python/python3/python.exe -m unittest discover -s tests -p "<file>"`,
  and `check_pr_bodies.sh` reddens the body for the vanished `<worktree>` path. So
  write the `discover` form into the body, and keep the driver form for the
  pre-merge transcript. `tests/verify_windows.sh <label-word>` re-runs just the
  layers you touched, which is what makes that re-check cheap.
- Verify on `master`: `tests/run_local_tests.sh` runs the Python, Node, C++ helper, Go and
  Rust layers plus the GitHub YAML parse, skipping toolchains this machine lacks. Use the
  narrow command in `docs/agents/verification-python.md` when that loop is too slow.
- Commit messages follow the standing rules in `code-review.md`, including the AI declaration.
- Deliver: push the branch to `fork`, write the PR body to
  `.scratch/pr-<number>-body.md`, then **print** the compare URL below for the
  human to open — never open it yourself, and never open a GitHub tab: a page left
  open is memory the user pays for, and `pr://`/`issue://` read the same
  discussion without a browser.
  A PR opened as a draft stays a draft until the human clicks "Ready for review".
  `gh api notifications` is 403 as well: list the work with
  `gh search prs --author @me --state open` and read discussion through
  `gh api repos/EasyIME/PIME/issues/<n>/comments` — the issue endpoint's
  `comments` field is only a count, so the list needs that second endpoint.
  Two number spaces live in that one repo: a backlog ticket's own entry names the
  *issue* (`gh issue view`/`gh issue comment`), and the PR that fixes it is a separate
  number (`gh pr view`, `pr://N/diff`) — `gh pr view 960` on an issue number answers
  `Could not resolve to a PullRequest`. Whether a posting landed is settled by the id
  set, not a substring: `--jq '.[-1].id'` against the id the posting script printed.
  The REST issues endpoint ignores a `numbers=` query filter (it returns the whole
  list), so a per-number check loops `gh api repos/EasyIME/PIME/issues/<n>` or reads
  the one paginated list and selects from it; `tests/check_retest_window.sh` is that
  shape.
  A posted comment needs a JSON
  envelope, so pipe it: `jq -Rs '{body:.}' .scratch/<file>.md | gh api
  repos/EasyIME/PIME/issues/<n>/comments --input -` — a bare
  `--input <file>.md` over a plain-text body is 400 `Problems parsing JSON`.
  Where `jq` is not on PATH, `gh` reads the file itself: `gh api
  repos/EasyIME/PIME/issues/<n>/comments -F body=@.scratch/<file>.md` (the `-F`
  field reads `@<path>` as its value). The Windows toolchain installs `jq` into
  `.tools/jq` with a `.tools/bin/jq` shim, so `source .tools/env.sh` puts it on
  PATH.
  Check the body gate after writing the body: `bash tests/check_pr_bodies.sh` on this
  box (both `tests/verify_windows.sh` and `tests/run_local_tests.sh` carry the step;
  `bash tests/check_pr_bodies_test.sh` pins its contract). It reads more than the
  declaration: a paragraph emitted twice fails, and so does a `Validation:` line citing
  a path no tree or ref carries — the artefacts of a hand-edited draft and of a claim
  written before its run. `PR_BODY_SKIP_PATHS=1` waives the path rule for a path this
  branch deletes. A body kept outside `.scratch` is judged without moving it:
  `PR_BODY=<path> bash tests/check_pr_bodies.sh`. The path rule judges the **first token**
  of each backtick span holding a slash, so one pair around a whole command and one pair
  around the path alone both settle on the program path.
- Read the whole open queue in one pass with `bash tests/check_pr_queue.sh`: one row per
  open PR with its head SHA, `mergeable`, and every check conclusion, plus two head
  assertions — one head per open PR, and the head equal to the tip of its own local
  branch. Those are the two ways a maintainer's `ready to merge` goes stale under a
  rewrite, so the gate is what settles a queue snapshot rather than a per-PR `gh` loop.
  Two `gh` families behave differently here: the GraphQL verbs (`gh pr list`, `gh pr
  view`) need a token and answer `HTTP 401: Requires authentication` without one, while
  `gh api <rest-path>` works tokenless — 60 calls per hour per IP, and the gate reads
  the snapshot from REST (`pulls?state=open` plus one `check-runs` per head), so its
  125 names the exhausted window. `read` on
  `https://github.com/EasyIME/PIME/pulls?q=is:pr+is:open` is the one-call alternative
  for a numbers-and-states list.
- Done means: branch pushed, body file written, compare URL printed:
  `https://github.com/EasyIME/PIME/compare/master...asdf80730:<branch>?expand=1`.

## Rewriting history

Only rewrite a commit you created moments ago. More than one agent session can hold this
checkout, so the tip may already carry someone else's commit. Read `git log --oneline -5`
before `--amend`, `--fixup` or `rebase`, and leave a commit alone when its message is not
yours: a rebase that replays it anyway rewrites its hash and detaches the other session's
branch from its own work.
