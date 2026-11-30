# Verifying the Node, Go and Rust layers

- **Node backend** — `cd node && npm test`: three scripts. Upstream's
  `tests/nimeServer.test.js` covers the line protocol under `node --test`;
  `server.test.js` spawns `node/server.js` and speaks the launcher's
  `<client_id>|<json>` framing over stdin/stdout; `loadServices.test.js`
  discovers services from a temporary `input_methods` tree (both loaders accept
  an optional `baseDir` for this).
  The bundled `node/node.exe` is v22.23.4 (32-bit); CI runs Node 22.x. Wine
  cannot run that Node build (`EBADF` while loading builtins), so the bundled
  runtime is exercised on Windows CI instead: `server.test.js` spawns
  `process.execPath`, which is the shipped `node.exe` there.

  The three JavaScript Services are submodules (`McBopomofoWeb`, `McFoximWeb`,
  `McTabimWeb`); their PIME payload is `<submodule>/output/pime/`, tracked in
  each submodule except `index.js`, the webpack bundle of `src/<name>.ts`
  (`webpack.config.pime.js`). So a page file such as
  `McBopomofoWeb/output/pime/config_tool.py` is edited in the submodule and
  `git status` there shows it, while `index.js` is rebuilt by `build.bat`,
  which also copies the directory into `node/input_methods/<Name>/`.
  `tests/test_js_ime_options.py` parses those page scripts and pins each
  `onchange` key against its control id.
- **Go backend** — `cd go-backend && set "APPDATA=" && go.exe test -count=1 ./...`
  (4 packages), the exact form `tests/verify_windows.sh` runs: the rime runtime
  test resolves `rime.dll` from `APPDATA`, so leaving the variable set makes that
  package answer `RimeInit failed` / `%1 is not a valid Win32 application` on a
  tree whose DLL bitness the 64-bit toolchain cannot load — a false red the
  harness avoids by clearing it. `go.mod`
  requires Go 1.21; Debian bookworm's 1.19 is too old. `tests/run_local_tests.sh`
  looks in `PATH`, `/usr/local/go/bin`, and `/opt/go/bin`. To install:

  ```
  curl -sSLo /tmp/go.tgz https://go.dev/dl/go1.21.13.linux-amd64.tar.gz
  sudo rm -rf /usr/local/go && sudo tar -C /usr/local -xzf /tmp/go.tgz
  export PATH=/usr/local/go/bin:$PATH
  ```

  The Linux `linux-checks` job installs Go from `go.mod` and runs this same
  command through the script, so a missing package or registration fails PR CI.
  The script also cross-compiles the shipped target:
  `CGO_ENABLED=0 GOOS=windows GOARCH=386 go build ./...`.
  The rime package's `TestRealRime*` tests are the Go layer's machine-dependent
  corner: the engine they drive is the committed x64
  `go-backend/input_methods/rime/rime.dll`, so they need an amd64 test process
  (`GOARCH=amd64`), and the brise-driven form also wants an initialised
  `python/input_methods/rime/brise`. `tests/verify_windows.sh` pins `APPDATA=`
  and `-count=1` for that step so both the skip and the non-skipped set are
  deterministic, and the runtime pass is driven per-SHA at PR-delivery time —
  never inherited from a test cache.

- **Rust launcher** — cross-build for `i686-pc-windows-gnu` and run under Wine
  (`docs/agents/wine.md`; the run prints its own test counts). Treat that as a
  smoke check, not Windows. The same block runs `cargo fmt --check` and
  `cargo clippy --target i686-pc-windows-gnu --all-targets -- -D warnings`
  when `rustfmt`/`clippy` are installed (`rustup component add rustfmt clippy`).
  Corrosion copies `<bin>.pdb` after the Windows release build, so a release profile
  that emits none breaks `build.bat` while the build itself reports success; only
  `windows-2025` sees that half.

On a worktree cut from the product master, the two Rust style gates need a
wider base than this branch offers. The vendored `rustfmt` disagrees with the
runner's rustfmt — the same drift `upstream-pr.md` hits when syncing — so run
`cargo fmt` / `rustfmt --check` scoped to the files your branch touches: a
whole-crate pass rewrites files the PR must not carry. And
`cargo clippy -- -D warnings` fails on warnings only local master has fixed
(e.g. `BackendRegistry`'s `new_without_default`); run clippy without `-D` and
judge your change by the warning set against the base commit.


