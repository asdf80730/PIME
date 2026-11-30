# Verifying through CI

## CI (GitHub Actions)

`.github/workflows/ci.yaml` runs two kinds of check for non-tag refs:

- `linux-checks` (`ubuntu-latest`) checks out `libIME2`, installs Go from
  `go-backend/go.mod`, adds Bun for the YAML parse, installs `libopencc-dev`,
  then runs `tests/run_local_tests.sh`. This is the same command as local; it
  covers the GitHub YAML parse, Python, Node, Go (tests plus Windows/386
  cross-build), and the host C++ `JsonUtils` test. Layers needing Wine or the
  bundled runtimes report `SKIP` here and run in the Windows job.
  The fetches sit behind two `actions/cache` entries keyed on this workflow file
  (the apt archives plus `/var/lib/apt/lists`, and `~/.cache/pip`), so
  `apt-get update` runs only on a cold cache and a warm runner answers the whole
  fetch from disk. Editing the package list moves the key, which is what makes
  the lists and the install agree.
- `ci` calls `.github/workflows/build-and-sign.yaml` (`windows-2025`), which runs,
  in order:

  1. `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, then
     `cargo test` in `PIMELauncher/`
  2. `python -m unittest ...` on the runner and on the bundled
     `python\python3\python.exe`
  3. `npm test` on Node 22.x and both Node tests on the bundled `node\node.exe`
  4. `build.bat` (x86 + x64 text service, launcher, backends)
  5. sign the built binaries, then build the NSIS installer

`.github/workflows/docs.yaml` runs `test_docs_pages.py` on changes to `docs/**`
or the test itself.

**Waiting for a run: `gh run watch <id>`.** It blocks to the finish and prints the
step table, so one call settles it; a hand-rolled `for i in $(seq 1 N) … sleep`
loop under-reports whenever the job outruns the window, and the only signal it
gives back is its own `END`. Size a window from the measurement instead when a
watch is unavailable: `linux-checks` takes 106 s warm, 142 s cold, and 568 s with
an empty cache on a degraded runner (`43063679955` attempts 1–2, `43061539705`).
The AppVeyor side answers only at the bare project URL,
`https://ci.appveyor.com/api/projects/easyime/pime`, whose JSON carries the
latest build and its PR head SHA; `.../builds` and `.../build/<n>` return the
HTML SPA shell or `Build not found`, so a numbered build is read as
`build/<branch> build <n>-<jobsuffix>` taken verbatim from the project JSON's
`Version` field. One more form does answer, and it is the cheap one for a
multi-PR comparison: the numeric `BuildId` at the end of the check's
`details_url` — `https://ci.appveyor.com/api/projects/EasyIME/pime/builds/55084565`
— returns that build's JSON, whose `PullRequestHeadCommitId` ties it to a head
and whose job carries `started`/`finished`, `compilationErrorsCount` and
`testsCount`. Those four numbers grade a red on their own: an environment abort
is seconds with zero errors and zero tests, a real failure carries a count. The
job-level pair `/api/jobs/<JobId>` and `/api/jobs/<JobId>/log` answers 404
without a token, so the per-step text is unavailable — name the missing half
rather than guessing at it.
Reading the GitHub side: `gh api "repos/EasyIME/PIME/commits/<sha>/check-runs"`
is the per-commit verdict table, and `gh run view --log` prefixes every line with
`<job>\t<step>\t<timestamp>`, so the text is field three —
`awk -F'\t' '{print $3}'` — which is how the `makensis` block in
`docs/agents/verification-cpp.md` was read
without the `UNKNOWN STEP` column burying it.
Per-step durations come from the jobs payload, each step's `started_at` and
`completed_at`:

```
gh api "repos/asdf80730/PIME/actions/runs/<id>/jobs" \
  --jq '.jobs[] | select(.name=="linux-checks") | .steps[] |
        "\(.name) :: \(.started_at) -> \(.completed_at)"'
```

So the feedback loop for C++/TSF, MSVC-only helpers, or installer changes is:
push a branch, or run the workflow on it, and read the `build-and-sign` job. Do
not claim such a change verified without a green run there.


