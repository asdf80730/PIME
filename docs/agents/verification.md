# Verifying changes in this repo

The product is Windows-only. Verify each layer in the cheapest place it
actually runs. This checkout can be either a Linux box (Wine) or a Windows box
(native), and each has one entry point:

```
tests/run_local_tests.sh              # every Linux-verifiable layer, skips missing toolchains
bash tests/install_windows_toolchain.sh   # once, on a Windows checkout
bash tests/verify_windows.sh          # every time, on a Windows checkout
```

Each prints its own tally, so quote that line rather than a remembered total.
The branch base and the commit-message rules the run adds (`tests/check_pr_scope.sh`,
`tests/check_pr_commit_claims.sh`) are written up in `docs/agents/upstream-pr.md`.

Every step of `tests/run_local_tests.sh` is bounded (`STEP_TIMEOUT`, default 600s,
`INV-06` — the one gate-library implementation behind the step lines) and reports
`HANG` when the deadline fires, so one stuck Wine call cannot eat the run. A run
reads the script incrementally: leave `tests/run_local_tests.sh` untouched while a
background run is still going, or run a copy. Prove a harness change on both paths:
a synthetic `hang() { sleep 30; }` step under `STEP_TIMEOUT=2` must print `HANG`
within a couple of seconds, and a normal run must still finish in about 30s — a
watchdog that outlives its step holds the run's stdout, which only the pipeline's
wall time reveals.

## Which file answers what

| Layer | File | Reach for it when |
| --- | --- | --- |
| Python backend | `docs/agents/verification-python.md` | a `tests/test_*.py` run, the bundled interpreter and its narrow one-file form, the lint layer, the pre-commit gate |
| Node, Go, Rust | `docs/agents/verification-backends.md` | `npm test`, the Go packages plus the `GOARCH=386` cross-build, `cargo fmt` / `cargo clippy` / `cargo test` |
| C++ and NSIS | `docs/agents/verification-cpp.md` | the pure-helper gtests, the MSVC-only text service, `makensis`, the two build scripts |
| Docs pages and YAML | `docs/agents/verification-docs-yaml.md` | `tests/test_docs_pages.py`, the `docs/tour/` manual pass, the Bun YAML parse |
| Windows native | `docs/agents/verification-windows.md` | the `verify_windows.sh` tally and its layer filter, the `.tools/.run` step logs, the desktop instruments |
| CI | `docs/agents/verification-ci.md` | `linux-checks`, `build-and-sign`, `gh run watch`, the AppVeyor JSON |

The two per-box notes beside these: `docs/agents/windows-toolchain.md` for the
pinned tool versions and PATH helpers, `docs/agents/wine.md` for the Wine path,
`docs/agents/windows-box.md` for who writes which ref.

## Sandbox facts (Linux checkout)

- **YAML**: `python3` has no PyYAML. The Bun parse command is the `GitHub YAML
  parses` step in `docs/agents/verification-docs-yaml.md`.
- **Windows interop**: `cmd.exe` is not reachable from this WSL install. Run
  Windows binaries with Wine (`docs/agents/wine.md`), not through `/mnt/c`.
- **Go**: `gofmt` is not on `PATH`; use `go fmt` / `go test` through the Go
  toolchain when it is installed.

## Searching the tree

Two tracked trees are vendored third-party code and make a repo-wide search time
out before it reaches anything you wrote: `python/python3/` (the bundled
interpreter plus its `site-packages`) and `node/`. Name the trees you actually want
— `python/cinbase`, `python/input_methods`, `PIMETextService`, `libIME2`,
`go-backend`, `PIMELauncher`, `tests`, `docs`, `installer` — and a whole-tree grep
is unnecessary; `.tools/` is excluded through `.git/info/exclude`, so a search that
does reach it is looking for a toolchain you are not supposed to edit anyway.

## Ordering

Backend behaviour → local unittest first. Anything touching `PIMETextService/`,
`libIME2/`, or `PIMELauncher/` → CI. A change spanning both → local first, then CI.
